"""Offline exercises of the monitor entry point; no external clients."""
from contextlib import ExitStack
from datetime import datetime, timezone
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from zoneinfo import ZoneInfo

import online


class MonitorBufferHoldTests(unittest.TestCase):
    def run_monitor(self, stamp, hold, mode="run", *, v13="true"):
        with TemporaryDirectory() as temp, ExitStack() as stack:
            root = Path(temp)
            db_path, encrypted = root / "state.sqlite", root / "present.enc"
            encrypted.touch()
            with online.open_db(db_path) as db:
                online.set_meta(db, "publication_guard_initialized_v1", "baseline")
                for key, status, buffer_id in [("prior", "accepted", "existing-buffer-id"), ("next", "draft", None)]:
                    db.execute("INSERT INTO publish_jobs(key,event_json,status,text,buffer_id,created_at) VALUES (?,?,?,?,?,?)",
                               (key,"{}",status,"fixture",buffer_id,0))
            (root / "history-seed.json").write_text("[]")
            ledger = root / online.BUFFER_HOLD_LEDGER
            ledger.parent.mkdir()
            ledger.write_text(json.dumps({"schema":"editorial-buffer-slots-v1","buffer_resume_utc":hold}))
            stack.enter_context(patch.dict("os.environ", {"STATE_PASSWORD":"offline-fixture-only", "DATABASE":str(db_path),
                 "ENCRYPTED_STATE":str(encrypted), "RUN_MODE":mode, "AUTO_PUBLISH":"true",
                 "EDITORIAL_V13_ENABLED":v13, "EDITORIAL_V13_AUTOPUBLISH":v13,
                 "INTELLIGENCE_V12_ENABLED":"false", "WEEKLY_RADAR_V12_ENABLED":"false"}))
            stack.enter_context(patch("sys.argv",["online.py","--once"]))
            stack.enter_context(patch("online.ROOT",root))
            stack.enter_context(patch("online.datetime", wraps=datetime)).now.return_value = stamp
            stack.enter_context(patch("cloud_state.restore_state"))
            stack.enter_context(patch("cloud_state.save_state"))
            stack.enter_context(patch("state_health.load_health"))
            stack.enter_context(patch("state_health.save_health"))
            stack.enter_context(patch("online.sources.load_config",return_value={"sources":[]}))
            poll = stack.enter_context(patch("online.sources.poll",return_value=0))
            stack.enter_context(patch("online.collect_system_updates",return_value=0))
            client = stack.enter_context(patch("online.BufferClient"))
            client.return_value.list_channels.return_value=[]
            host = stack.enter_context(patch("github_assets.GitHubAssetHost"))
            deliver = stack.enter_context(patch("online.deliver"))
            def research(db):
                db.execute("CREATE TABLE editorial_v13_articles (status TEXT)")
                db.execute("INSERT INTO editorial_v13_articles VALUES ('accepted')")
                return dict(checked=1,baseline=0,new=0,eligible=1,errors=0)
            v13_research = stack.enter_context(patch("editorial_v13.research",side_effect=research))
            stack.enter_context(patch("editorial_v13.report"))
            v13_deliver = stack.enter_context(patch("editorial_v13.deliver_ready",
                                      return_value=dict(sent=0,accepted=0,review=0,deferred=0)))
            online.main()
            with online.open_db(db_path) as db:
                rows = [tuple(row) for row in db.execute("SELECT key,status,buffer_id FROM publish_jobs ORDER BY key")]
            return (poll.call_count, v13_research.call_count, client.call_count, host.call_count,
                    deliver.call_count, v13_deliver.call_count), rows

    def test_in_window_hold_skips_both_clients_and_preserves_receipt(self):
        stamp = datetime(2026,12,5,7,33,tzinfo=ZoneInfo("Europe/Rome"))
        calls, rows = self.run_monitor(stamp,"2026-12-17T20:44:21+00:00")
        self.assertEqual(calls,(1,1,0,0,0,0))
        self.assertEqual(rows,[("next","draft",None),("prior","accepted","existing-buffer-id")])

    def test_invalid_hold_also_skips_buffer_and_setup_respects_real_hold(self):
        stamp = datetime(2026,12,5,6,33,tzinfo=timezone.utc)
        self.assertEqual(self.run_monitor(stamp,"2026-12-17T20:44:21")[0],(1,1,0,0,0,0))
        self.assertEqual(self.run_monitor(stamp,"2026-12-17T20:44:21Z",mode="setup")[0],(0,0,0,0,0,0))

    def test_elapsed_hold_keeps_normal_guards_and_v13_opt_in(self):
        stamp = datetime(2026,12,18,8,tzinfo=timezone.utc)
        self.assertEqual(self.run_monitor(stamp,"2026-12-17T20:44:21+00:00",v13="false")[0],(1,0,1,1,1,0))
        self.assertEqual(self.run_monitor(stamp,"2026-12-17T20:44:21+00:00")[0],(1,1,2,1,1,1))


if __name__ == "__main__":
    unittest.main()
