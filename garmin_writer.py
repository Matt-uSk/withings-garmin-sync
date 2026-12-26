"""
Garmin Connect weight writer via cyberjunky/python-garminconnect (>= 0.3.4).

IMPORTANT: requires garminconnect >= 0.3.4 (Python 3.12+). Older 0.2.x
versions accept body-composition uploads without error (HTTP 200, empty
body) but silently fail to write anything to Garmin Connect -- a hard-to-spot
bug. The modern version returns a `detailedImportResult` with explicit
successes/failures, which this module checks.
"""

import logging
import os
from datetime import datetime
from pathlib import Path
from typing import Optional

from garminconnect import Garmin

logger = logging.getLogger(__name__)

SESSION_DIR = os.getenv("GARMIN_SESSION_FILE", "/data/garmin_session")


_client: Optional[Garmin] = None


def _get_client() -> Garmin:
    """Log in once per run (renewed tokens are saved back to SESSION_DIR)."""
    global _client
    if _client is None:
        client = Garmin()
        client.login(SESSION_DIR)
        _client = client
    return _client


def keep_alive() -> bool:
    """Open the session even with nothing to upload.

    login() renews tokens that are about to expire and saves them. Without this,
    a few months without a weigh-in could let the saved session die unnoticed.
    """
    try:
        _get_client()
        return True
    except Exception as e:
        logger.error("Garmin session is not usable, run connect_garmin.py: %s", e)
        return False


def is_enabled() -> bool:
    return Path(SESSION_DIR).exists()


def upload(
    weight_kg: float,
    timestamp: datetime,
    percent_fat: Optional[float] = None,
    percent_hydration: Optional[float] = None,
    bone_mass: Optional[float] = None,
    muscle_mass: Optional[float] = None,
    visceral_fat_rating: Optional[float] = None,
    metabolic_age: Optional[float] = None,
) -> dict:
    if timestamp.tzinfo is None:
        return {
            "success": False,
            "action": "error",
            "reason": "timestamp must be timezone-aware",
            "timestamp_iso": None,
            "response": None,
        }

    timestamp_iso = timestamp.isoformat()

    try:
        client = _get_client()
        result = client.add_body_composition(
            # Keep the UTC offset: recent garminconnect versions read a naive
            # timestamp as the user's local time, which shifts it by 1-2 hours.
            timestamp=timestamp_iso,
            weight=weight_kg,
            percent_fat=percent_fat,
            percent_hydration=percent_hydration,
            bone_mass=bone_mass,
            muscle_mass=muscle_mass,
            visceral_fat_rating=visceral_fat_rating,
            metabolic_age=metabolic_age,
        )

        # Require explicit confirmation: an empty answer with HTTP 200 is how
        # uploads used to be lost silently.
        detail = result.get("detailedImportResult") if isinstance(result, dict) else None
        detail = detail or {}
        failures = detail.get("failures")
        if failures or not detail.get("successes"):
            failures = failures or f"upload not confirmed by Garmin: {result!r}"
            logger.error("Garmin upload failures: %s", failures)
            return {
                "success": False,
                "action": "error",
                "reason": str(failures),
                "timestamp_iso": timestamp_iso,
                "response": None,
            }

        logger.info("Uploaded %.2fkg at %s to Garmin", weight_kg, timestamp_iso)
        return {
            "success": True,
            "action": "uploaded",
            "reason": "File processed",
            "timestamp_iso": timestamp_iso,
            "response": None,
        }
    except Exception as e:
        logger.error("Garmin upload exception: %s", e)
        return {
            "success": False,
            "action": "error",
            "reason": str(e),
            "timestamp_iso": timestamp_iso,
            "response": None,
        }
