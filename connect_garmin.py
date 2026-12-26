"""
Create the Garmin session (email, password, MFA code). Python 3.12+.

    docker exec -it withings-garmin-sync python connect_garmin.py

or outside Docker, after "pip install -r requirements.txt":

    python connect_garmin.py

Writes garmin_tokens.json in the session folder. Nothing else is stored.
"""
import getpass
import os

from garminconnect import Garmin

TARGET = os.getenv("GARMIN_SESSION_FILE", "data/garmin_session")

client = Garmin(
    input("Garmin email: "),
    getpass.getpass("Garmin password: "),
    prompt_mfa=lambda: input("MFA code: "),
)
client.login()
client.client.dump(TARGET)
print(f"OK, session saved in {TARGET}/garmin_tokens.json")
