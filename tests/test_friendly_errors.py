"""Every kind of failure becomes plain words, not a traceback or raw library text."""
import errno
import json
import socket
import sqlite3
import unittest
import urllib.error
import zipfile
from http.client import RemoteDisconnected
from xml.etree.ElementTree import ParseError

from stellenpilot.http import HttpError, friendly_error


class FriendlyErrorTests(unittest.TestCase):
    def check(self, e, words):
        self.assertIn(words, friendly_error(e), repr(e))

    def test_http_status(self):
        self.check(HttpError(401, '{"error":"invalid x-api-key"}'), "API key or login is wrong")
        self.check(HttpError(403, ""), "access denied")
        self.check(HttpError(404, "<html>"), "not found")
        self.check(HttpError(429, ""), "Try again in a few minutes")
        self.check(HttpError(503, ""), "having problems right now")
        self.check(HttpError(418, ""), "error 418")
        self.check(urllib.error.HTTPError("https://x.jobs.personio.de/xml", 404, "Not Found", {}, None), "not found")
        self.assertNotIn("invalid x-api-key", friendly_error(HttpError(401, '{"error":"invalid x-api-key"}')))

    def test_network(self):
        self.check(urllib.error.URLError(socket.gaierror(-2, "Name or service not known")), "no internet")
        self.check(urllib.error.URLError(ConnectionRefusedError(111, "Connection refused")), "connection refused")
        self.check(urllib.error.URLError(TimeoutError("timed out")), "did not answer in time")
        self.check(socket.timeout("timed out"), "did not answer in time")
        self.check(ConnectionResetError(104, "Connection reset by peer"), "cut off")
        self.check(urllib.error.URLError(OSError("Tunnel connection failed: 502 Bad Gateway")), "proxy")
        self.check(RemoteDisconnected("Remote end closed connection"), "cut off")
        self.check(urllib.error.URLError(OSError("[SSL: CERTIFICATE_VERIFY_FAILED]")), "secure connection failed")

    def test_bad_answers(self):
        try:
            json.loads("<html>maintenance</html>")
        except json.JSONDecodeError as e:
            self.check(e, "could not be read")
        self.check(ParseError("not well-formed"), "broken data")

    def test_files_and_disk(self):
        self.check(PermissionError(13, "Permission denied", "cv.docx"), "no permission to use cv.docx")
        self.check(FileNotFoundError(2, "No such file", "cv.pdf"), "file not found: cv.pdf")
        self.check(OSError(errno.ENOSPC, "No space left on device"), "disk space")
        self.check(zipfile.BadZipFile("File is not a zip file"), "not a real Word")
        self.check(UnicodeDecodeError("utf-8", b"\xff", 0, 1, "invalid start byte"), "UTF-8")
        self.check(MemoryError(), "not enough memory")

    def test_database(self):
        self.check(sqlite3.OperationalError("database is locked"), "Another Stellenpilot window")
        self.check(sqlite3.DatabaseError("database disk image is malformed"), "damaged")
        self.check(sqlite3.OperationalError("attempt to write a readonly database"), "read only")

    def test_own_messages_pass_through(self):
        self.assertEqual(friendly_error(RuntimeError("No AI is turned on.")), "No AI is turned on.")
        self.assertEqual(friendly_error(None), "")

    def test_bugs_ask_for_a_report(self):
        msg = friendly_error(KeyError("title"))
        self.assertIn("unexpected error (KeyError", msg)
        self.assertIn("github.com/srvskr1/stellenpilot/issues", msg)

    def test_real_locked_database(self):
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "jobs.db"
            a = sqlite3.connect(path, timeout=0)
            a.execute("create table t(x)")
            a.execute("begin exclusive")
            b = sqlite3.connect(path, timeout=0)
            with self.assertRaises(sqlite3.OperationalError) as cm:
                b.execute("select * from t")
            self.check(cm.exception, "Another Stellenpilot window")
            a.rollback()
            a.close()
            b.close()


if __name__ == "__main__":
    unittest.main()


class DashboardCrashTest(unittest.TestCase):
    def test_route_crash_answers_in_plain_words(self):
        import sys
        import tempfile
        import urllib.request
        from pathlib import Path
        from unittest import mock
        sys.path.insert(0, str(Path(__file__).parent))
        from helpers import http_error, running
        from stellenpilot.config import Settings
        from stellenpilot.server import make_handler
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d, running(make_handler(Settings(Path(d)))) as srv:
            with mock.patch("stellenpilot.db.DB.jobs", side_effect=sqlite3.OperationalError("database is locked")):
                code, body = http_error(urllib.request.Request(f"{srv.base}/api/state"))
        self.assertEqual(code, 500)
        self.assertIn("Another Stellenpilot window", body["error"])
