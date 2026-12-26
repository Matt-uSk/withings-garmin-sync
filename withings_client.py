"""
Withings API client -- authentication and measurement fetching.
"""

import logging
from datetime import datetime, timezone
from typing import Dict, List

import requests

logger = logging.getLogger(__name__)

TOKEN_URL = "https://wbsapi.withings.net/v2/oauth2"
GETMEAS_URL = "https://wbsapi.withings.net/measure"


class WithingsClient:
    def __init__(self, config):
        self.config = config
        self.access_token = None
        self._authenticate()

    def _authenticate(self) -> None:
        client_id = self.config.get("WITHINGS_CLIENT_ID")
        client_secret = self.config.get("WITHINGS_CLIENT_SECRET")
        refresh_token = self.config.get("WITHINGS_REFRESH_TOKEN")

        if not (client_id and client_secret):
            raise RuntimeError("WITHINGS_CLIENT_ID / WITHINGS_CLIENT_SECRET are not set")
        if not refresh_token:
            raise RuntimeError("Withings is not connected yet, run: python connect_withings.py")

        logger.info("Authenticating with Withings using refresh token")

        params = {
            "action": "requesttoken",
            "grant_type": "refresh_token",
            "client_id": client_id,
            "client_secret": client_secret,
            "refresh_token": refresh_token,
        }

        response = requests.post(TOKEN_URL, data=params, timeout=30)
        resp_json = response.json()

        status = resp_json.get("status")
        if status != 0:
            logger.error(f"Withings API returned error status: {status}")
            logger.error(f"Withings error: {resp_json.get('error')}")
            raise Exception(f"Withings auth failed with status {status}")

        body = resp_json.get("body", {})
        self.access_token = body.get("access_token")
        new_refresh_token = body.get("refresh_token")

        self.config.save_refresh_token(new_refresh_token or refresh_token)

        logger.info("Successfully authenticated with Withings")

    def get_measurements(self, start_timestamp: int, end_timestamp: int) -> List[Dict]:
        """
        Get weight measurements for a specific time range.

        Args:
            start_timestamp: Unix timestamp for start
            end_timestamp: Unix timestamp for end

        Returns:
            List of measurement dicts with 'timestamp', 'weight', and body
            composition keys (percent_fat, percent_hydration, bone_mass,
            muscle_mass, visceral_fat, metabolic_age), plus optionally
            'height' and 'bmi'.
        """
        try:
            logger.info(f"Fetching Withings measurements from {start_timestamp} to {end_timestamp}")

            params = {
                "action": "getmeas",
                "access_token": self.access_token,
                "category": 1,  # Real measurements
                "startdate": start_timestamp,
                "enddate": end_timestamp,
            }

            measuregrps = []
            while True:
                # POST body, so that tokens never end up in a logged URL
                resp_json = requests.post(GETMEAS_URL, data=params, timeout=30).json()
                status = resp_json.get("status")
                if status != 0:
                    logger.error(f"Withings API returned error status: {status}")
                    raise Exception(f"Withings getmeas failed with status {status}")

                body = resp_json.get("body", {})
                measuregrps.extend(body.get("measuregrps", []))
                if not body.get("more"):
                    break
                params["offset"] = body["offset"]

            results = []
            for group in measuregrps:
                timestamp_unix = group.get("date")
                if timestamp_unix:
                    timestamp = datetime.fromtimestamp(timestamp_unix, tz=timezone.utc)
                else:
                    continue

                # Withings measure types (verified against real API responses --
                # some differ from what you'd naively assume):
                # 1   = weight (kg)
                # 4   = height (m)
                # 6   = fat ratio (%)
                # 76  = muscle mass (kg)          <- NOT visceral fat
                # 77  = hydration (KG, not %) -- converted to % below
                # 88  = bone mass (kg)
                # 170 = visceral fat index         <- the actual visceral fat field
                # 227 = metabolic age (years)
                weight_kg = None
                height_m = None
                percent_fat = None
                hydration_kg = None
                bone_mass = None
                muscle_mass = None
                visceral_fat = None
                metabolic_age = None

                for measure in group.get("measures", []):
                    measure_type = measure.get("type")
                    value = measure.get("value")
                    unit = measure.get("unit")

                    if value is None or unit is None:
                        continue

                    actual_value = value * (10 ** unit)

                    if measure_type == 1:
                        weight_kg = actual_value
                    elif measure_type == 4:
                        height_m = actual_value
                    elif measure_type == 6:
                        percent_fat = actual_value
                    elif measure_type == 77:
                        hydration_kg = actual_value
                    elif measure_type == 88:
                        bone_mass = actual_value
                    elif measure_type == 76:
                        muscle_mass = actual_value
                    elif measure_type == 170:
                        visceral_fat = actual_value
                    elif measure_type == 227:
                        metabolic_age = actual_value

                if weight_kg:
                    percent_hydration = (
                        hydration_kg / weight_kg * 100 if hydration_kg is not None else None
                    )
                    measurement = {
                        'timestamp': timestamp,
                        'weight': weight_kg,
                        'percent_fat': percent_fat,
                        'percent_hydration': percent_hydration,
                        'bone_mass': bone_mass,
                        'muscle_mass': muscle_mass,
                        'visceral_fat': visceral_fat,
                        'metabolic_age': metabolic_age,
                    }

                    if height_m is not None and height_m > 0:
                        measurement['bmi'] = weight_kg / (height_m ** 2)
                        measurement['height'] = height_m

                    body_comp_fields = sum(
                        1 for v in [percent_fat, percent_hydration, bone_mass, muscle_mass, visceral_fat, metabolic_age]
                        if v is not None
                    )
                    logger.debug(f"Found measurement: {weight_kg}kg + {body_comp_fields} body comp fields at {timestamp}")

                    results.append(measurement)

            # Withings returns newest first. Oldest first is required: the batch
            # limit plus the watermark would otherwise skip old measurements.
            results.sort(key=lambda m: m["timestamp"])
            logger.info(f"Retrieved {len(results)} weight measurements")
            return results

        except requests.RequestException as e:
            logger.error(f"Withings API request failed: {e}")
            raise
