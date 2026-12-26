"""End-to-end tests with fake Withings and Garmin servers."""
import json
import os
import struct
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock
from zoneinfo import ZoneInfo

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))
TMP = Path(tempfile.mkdtemp())
os.environ.update(DATA_DIR=str(TMP), GARMIN_SESSION_FILE=str(TMP / "garmin_session"),
                  WITHINGS_CLIENT_ID="id", WITHINGS_CLIENT_SECRET="secret", WITHINGS_REFRESH_TOKEN="env-token")

import garmin_writer  # noqa: E402
import garminconnect  # noqa: E402
import sync_daemon  # noqa: E402

T0 = 1786000000
SINCE = ["--since", "2026-08-01T00:00:00+00:00"]
OK = {"detailedImportResult": {"successes": [{}], "failures": []}}


def weigh_ins(n):
    """Newest first, like Withings."""
    return [{"date": T0 + i * 86400, "measures": [
        {"type": 1, "value": 100000 + i * 500, "unit": -3},
        {"type": 77, "value": 5000, "unit": -2}]} for i in reversed(range(n))]


class SyncTest(unittest.TestCase):
    def setUp(self):
        for f in TMP.iterdir():
            if f.is_file():
                f.unlink()
        self.tokens = []

    def run_sync(self, groups, *argv, fail_at=None, answer=OK, login_error=None):
        sent = []

        def withings(url, data=None, timeout=None):
            if data["action"] == "requesttoken":
                self.tokens.append(data["refresh_token"])
                body = {"access_token": "a", "refresh_token": "new-token"}
            else:
                body = {"measuregrps": [g for g in groups if g["date"] >= data["startdate"]]}
            return mock.Mock(json=lambda: {"status": 0, "body": body})

        def upload(service, url, files, api):
            sent.append(files["file"][1])
            if len(sent) == fail_at:
                raise RuntimeError("boom")
            return answer

        def login(client, store):
            if login_error:
                raise login_error
            client.client = mock.Mock(post=upload)

        garmin_writer._client = None
        G = garminconnect.Garmin
        with mock.patch("requests.post", withings), mock.patch.object(G, "login", login), \
             mock.patch.object(G, "_user_tzinfo", lambda s: ZoneInfo("Europe/Zurich")), \
             mock.patch.object(sys, "argv", ["sync", *argv]):
            return sync_daemon.main(), sent

    def test_time_and_hydration(self):
        _, sent = self.run_sync(weigh_ins(1), *SINCE)
        self.assertIn(struct.pack("<I", T0 - 631065600), sent[0])
        self.assertIn(struct.pack("<H", 5000), sent[0])  # 50 kg of 100 kg = 50.00 %

    def test_backlog_is_sent_in_order_without_loss(self):
        total = len(self.run_sync(weigh_ins(12), *SINCE)[1])
        while sent := self.run_sync(weigh_ins(12))[1]:
            total += len(sent)
        self.assertEqual(total, 12)

    def test_limit(self):
        self.assertEqual(len(self.run_sync(weigh_ins(12), *SINCE, "--limit", "50")[1]), 12)

    def test_resume_after_failure(self):
        self.assertNotEqual(self.run_sync(weigh_ins(5), *SINCE, fail_at=3)[0], 0)
        self.assertEqual(len(self.run_sync(weigh_ins(5))[1]), 3)

    def test_empty_answer_is_an_error(self):
        self.assertNotEqual(self.run_sync(weigh_ins(1), *SINCE, answer={})[0], 0)

    def test_dead_session_is_detected_without_weigh_in(self):
        self.assertEqual(self.run_sync([])[0], 0)
        self.assertNotEqual(self.run_sync([], login_error=RuntimeError("expired"))[0], 0)

    def test_rotated_withings_token_is_kept(self):
        self.run_sync([])
        self.run_sync([])
        self.assertEqual(self.tokens, ["env-token", "new-token"])
        self.assertEqual((TMP / "withings_refresh_token").stat().st_mode & 0o777, 0o600)


if __name__ == "__main__":
    unittest.main()
