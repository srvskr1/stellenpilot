"""The day an application was sent survives later status changes, so the weekly chart counts it in that week."""
import tempfile
import unittest
from pathlib import Path

from stellenpilot.db import DB


class AppliedAtTest(unittest.TestCase):
    def test_applied_day_is_kept_and_cleared_when_moved_back(self):
        with tempfile.TemporaryDirectory() as d:
            db = DB(Path(d) / "jobs.db")
            db.insert_job({"id": "a", "source": "T", "title": "Data Engineer", "dedupe_key": "a"})
            db.set_status("a", "applied", source="manual")
            sent = db.job("a")["applied_at"]
            self.assertTrue(sent)
            db.conn.execute("UPDATE jobs SET applied_at = '2026-11-02T10:00:00+01:00' WHERE id = 'a'")
            db.set_status("a", "interview", source="gmail")
            db.set_status("a", "rejected", source="gmail")
            self.assertEqual(db.job("a")["applied_at"], "2026-11-02T10:00:00+01:00")
            db.set_status("a", "ready", source="manual")
            self.assertEqual(db.job("a")["applied_at"], "")
            db.conn.close()

    def test_gmail_interview_without_applied_still_gets_a_day(self):
        with tempfile.TemporaryDirectory() as d:
            db = DB(Path(d) / "jobs.db")
            db.insert_job({"id": "b", "source": "T", "title": "Analyst", "dedupe_key": "b"})
            db.set_status("b", "interview", source="gmail")
            self.assertTrue(db.job("b")["applied_at"])
            db.conn.close()


if __name__ == "__main__":
    unittest.main()
