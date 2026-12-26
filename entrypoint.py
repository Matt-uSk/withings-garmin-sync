"""
Docker entrypoint: runs sync_daemon.py in a loop every SYNC_INTERVAL seconds.
"""
import logging
import os
import subprocess
import sys
import time

VERSION = "1.0.0"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger("entrypoint")

INTERVAL = int(os.getenv("SYNC_INTERVAL", "7200"))  # default: every 2 hours

logger.info("Withings->Garmin sync v%s started (interval: %ds)", VERSION, INTERVAL)

while True:
    try:
        logger.info("--- Starting sync ---")
        result = subprocess.run(
            [sys.executable, "sync_daemon.py"],
            capture_output=False,
            timeout=120,
        )
        if result.returncode != 0:
            logger.error("Sync failed (exit code %d)", result.returncode)
    except Exception as e:
        logger.error("Sync error: %s", e)

    logger.info("Next sync in %ds", INTERVAL)
    time.sleep(INTERVAL)
