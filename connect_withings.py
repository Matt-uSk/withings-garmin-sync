"""
Connect the Withings account (OAuth2). Run it once, and again if Withings ever
rejects the refresh token:

    docker exec -it withings-garmin-sync python connect_withings.py
"""

import sys
from urllib.parse import parse_qs, urlencode, urlparse

import requests

from config import Config

AUTHORIZE_URL = "https://account.withings.com/oauth2_user/authorize2"
TOKEN_URL = "https://wbsapi.withings.net/v2/oauth2"
SCOPE = "user.metrics"


def reauth() -> bool:
    config = Config()

    client_id = config.get("WITHINGS_CLIENT_ID")
    client_secret = config.get("WITHINGS_CLIENT_SECRET")
    callback_uri = config.get("WITHINGS_CALLBACK_URI")

    if not client_id or not client_secret or not callback_uri:
        print("ERROR: WITHINGS_CLIENT_ID and WITHINGS_CLIENT_SECRET must be set")
        return False

    authorize_params = {
        "response_type": "code",
        "client_id": client_id,
        "scope": SCOPE,
        "redirect_uri": callback_uri,
        "state": "reauth",
    }
    authorize_url = f"{AUTHORIZE_URL}?{urlencode(authorize_params)}"

    print("\n" + "=" * 80)
    print("WITHINGS AUTHENTICATION")
    print("=" * 80)
    print(f"\nOpen this link in your browser:\n\n{authorize_url}")
    print("\nAfter authorizing, you'll land on a page that may show an error")
    print("(e.g. if the callback URL points to localhost) -- that's fine.")
    print("Paste the FULL resulting URL below (it contains the auth code).")
    print("=" * 80 + "\n")

    redirect_url = input("Paste the redirect URL here: ").strip()

    parsed = urlparse(redirect_url)
    params = parse_qs(parsed.query)
    auth_code = params.get("code", [None])[0]

    if not auth_code:
        print("ERROR: Could not extract authorization code from URL")
        return False

    token_params = {
        "action": "requesttoken",
        "grant_type": "authorization_code",
        "client_id": client_id,
        "client_secret": client_secret,
        "code": auth_code,
        "redirect_uri": callback_uri,
    }

    response = requests.post(TOKEN_URL, data=token_params, timeout=30)
    resp_json = response.json()

    if resp_json.get("status") != 0:
        print(f"ERROR: Withings token exchange failed: {resp_json}")
        return False

    body = resp_json.get("body", {})
    refresh_token = body.get("refresh_token")
    if not refresh_token:
        print("ERROR: No refresh_token in the Withings response")
        return False

    config.save_refresh_token(refresh_token)

    print("\n" + "=" * 80)
    print("SUCCESS! Withings is connected")
    print("=" * 80 + "\n")
    return True


if __name__ == "__main__":
    sys.exit(0 if reauth() else 1)
