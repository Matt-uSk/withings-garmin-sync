"""
Configuration: environment variables (or an optional .env file next to this
script). The Withings refresh token rotates, so its latest value lives in /data.
"""

import logging
import os
from pathlib import Path

from dotenv import load_dotenv

logger = logging.getLogger(__name__)

DATA_DIR = Path(os.getenv("DATA_DIR", "/data"))
TOKEN_FILE = DATA_DIR / "withings_refresh_token"


class Config:
    def __init__(self):
        load_dotenv(Path(__file__).parent / ".env")
        self.config = {
            "WITHINGS_CLIENT_ID": os.getenv("WITHINGS_CLIENT_ID"),
            "WITHINGS_CLIENT_SECRET": os.getenv("WITHINGS_CLIENT_SECRET"),
            "WITHINGS_CALLBACK_URI": os.getenv("WITHINGS_CALLBACK_URI") or "http://localhost:5000/callback",
            "WITHINGS_REFRESH_TOKEN": self._saved_token() or os.getenv("WITHINGS_REFRESH_TOKEN"),
        }

    @staticmethod
    def _saved_token():
        try:
            return TOKEN_FILE.read_text(encoding="utf-8").strip()
        except FileNotFoundError:
            return None

    def get(self, key: str, default=None):
        return self.config.get(key, default)

    def save_refresh_token(self, token: str) -> None:
        """Write the token atomically, readable by the owner only."""
        self.config["WITHINGS_REFRESH_TOKEN"] = token
        if token == self._saved_token():
            return
        tmp = TOKEN_FILE.with_suffix(".tmp")
        with open(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as f:
            f.write(token)
        tmp.replace(TOKEN_FILE)
        logger.info("Withings refresh token saved")
