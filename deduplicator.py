"""
Deduplicator -- in-batch defense-in-depth against Withings returning the
same measurement twice in one API response. The primary dedup mechanism is
the last_sync_timestamp watermark in sync_daemon.py; this is a secondary
safety net.
"""

import logging
from datetime import timedelta
from typing import Dict, List

logger = logging.getLogger(__name__)


class Deduplicator:
    def __init__(self, timestamp_tolerance_minutes: int = 2, weight_tolerance_kg: float = 0.1):
        self.timestamp_tolerance = timedelta(minutes=timestamp_tolerance_minutes)
        self.weight_tolerance = weight_tolerance_kg
        logger.info(
            "Deduplicator configured with timestamp tolerance: ±%dmin, weight tolerance: ±%.1fkg",
            timestamp_tolerance_minutes, weight_tolerance_kg,
        )

    def filter_duplicates(self, new_measurements: List[Dict], existing_measurements: List[Dict]) -> List[Dict]:
        """Return new_measurements minus any that look like duplicates of
        existing_measurements or of each other, based on timestamp+weight
        proximity."""
        logger.info(
            "Filtering duplicates from %d new measurements against %d existing measurements",
            len(new_measurements), len(existing_measurements),
        )

        def is_duplicate(m, others):
            for o in others:
                if abs((m["timestamp"] - o["timestamp"]).total_seconds()) <= self.timestamp_tolerance.total_seconds():
                    if abs(m["weight"] - o["weight"]) <= self.weight_tolerance:
                        return True
            return False

        unique = []
        for m in new_measurements:
            if is_duplicate(m, existing_measurements) or is_duplicate(m, unique):
                continue
            unique.append(m)

        logger.info("Found %d unique measurements", len(unique))
        return unique
