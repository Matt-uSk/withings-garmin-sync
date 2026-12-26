"""
Withings -> Garmin sync entry point.

Invoked repeatedly by entrypoint.py (Docker) or directly for manual/backfill
runs. Reads last_sync_timestamp.json from /data (persisted across container
restarts), asks Withings for measurements newer than that watermark, uploads
each to Garmin Connect, and advances the watermark on success.

Usage:
    python sync_daemon.py            # live run
    python sync_daemon.py --dry      # fetch and log, no Garmin writes
    python sync_daemon.py --since 2026-04-12T00:00:00+00:00   # override watermark for backfill

On a fresh install (no last_sync file), defaults to "1 hour ago" so the
first run picks up only very recent measurements rather than backfilling
arbitrary history. Use --since to backfill explicitly.
"""

import argparse
import fcntl
import json
import logging
import logging.handlers
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

from config import DATA_DIR, Config
from sync_service import SyncService

LAST_SYNC_FILE = DATA_DIR / "last_sync_timestamp.json"
LOG_FILE = DATA_DIR / "sync.log"
LOCK_FILE = DATA_DIR / "sync.lock"
LAST_SUCCESS_FILE = DATA_DIR / "last_success"  # read by healthcheck.py
DEFAULT_LOOKBACK = timedelta(hours=1)


def setup_logging() -> None:
    handler = logging.handlers.RotatingFileHandler(
        LOG_FILE, maxBytes=1_000_000, backupCount=2, encoding="utf-8"
    )
    stream = logging.StreamHandler(sys.stdout)
    fmt = logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s")
    handler.setFormatter(fmt)
    stream.setFormatter(fmt)
    root = logging.getLogger()
    root.setLevel(logging.INFO)
    root.addHandler(handler)
    root.addHandler(stream)


def load_last_sync() -> datetime:
    if not LAST_SYNC_FILE.exists():
        return datetime.now(timezone.utc) - DEFAULT_LOOKBACK
    try:
        with open(LAST_SYNC_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        ts = data.get("last_sync_timestamp")
        if not ts:
            return datetime.now(timezone.utc) - DEFAULT_LOOKBACK
        parsed = datetime.fromisoformat(ts)
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return parsed
    except Exception as e:
        logging.getLogger(__name__).warning(
            "Could not parse %s, defaulting to %s ago: %s",
            LAST_SYNC_FILE, DEFAULT_LOOKBACK, e,
        )
        return datetime.now(timezone.utc) - DEFAULT_LOOKBACK


def save_last_sync(ts: datetime) -> None:
    if ts.tzinfo is None:
        ts = ts.replace(tzinfo=timezone.utc)
    payload = {
        "last_sync_timestamp": ts.isoformat(),
        "saved_at": datetime.now(timezone.utc).isoformat(),
    }
    with open(LAST_SYNC_FILE, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)


def main() -> int:
    parser = argparse.ArgumentParser(description="Withings -> Garmin sync daemon")
    parser.add_argument("--dry", action="store_true", help="dry run -- fetch but do not write to Garmin")
    parser.add_argument("--since", help="ISO 8601 watermark override (e.g. 2026-04-12T00:00:00+00:00)")
    parser.add_argument("--limit", type=int, help="max uploads for this run (default: 5)")
    args = parser.parse_args()

    setup_logging()
    logger = logging.getLogger("sync_daemon")
    logger.info("=" * 60)
    logger.info("sync_daemon starting (dry=%s)", args.dry)

    # Garmin and Withings tokens rotate: two runs at once can invalidate them.
    lock = open(LOCK_FILE, "w")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        logger.error("Another sync is already running, try again in a moment")
        return 1

    if args.since:
        try:
            since = datetime.fromisoformat(args.since)
            if since.tzinfo is None:
                since = since.replace(tzinfo=timezone.utc)
        except Exception as e:
            logger.error("Invalid --since value: %s", e)
            return 1
        logger.info("Watermark override: %s", since.isoformat())
    else:
        since = load_last_sync()
        logger.info("Loaded watermark: %s", since.isoformat())

    try:
        config = Config()
        service = SyncService(config, limit=args.limit)
        result = service.sync_since(since, dry_run=args.dry)
    except Exception as e:
        logger.error("Sync run failed: %s", e, exc_info=True)
        return 1

    logger.info(
        "Sync complete: synced=%d errors=%d high_water=%s",
        result["synced"], result["errors"], result["high_water_mark"].isoformat(),
    )

    # The high-water mark stops just before the first failed upload.
    if not args.dry and result["high_water_mark"] > since:
        save_last_sync(result["high_water_mark"])
        logger.info("Persisted new watermark: %s", result["high_water_mark"].isoformat())
    elif args.dry:
        logger.info("Dry run -- not persisting watermark")
    if result["errors"] > 0:
        logger.warning("Garmin error -- next run will retry from the same point")
    elif not args.dry:
        LAST_SUCCESS_FILE.write_text(datetime.now(timezone.utc).isoformat())

    return 0 if result["errors"] == 0 else 2


if __name__ == "__main__":
    sys.exit(main())
