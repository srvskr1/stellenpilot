"""Tiny JSON over HTTP helper on the standard library, with retries on 429 and 5xx."""
from __future__ import annotations

import json
import time
import urllib.error
import urllib.parse
import urllib.request

from . import __version__

USER_AGENT = f"stellenpilot/{__version__} (+https://github.com/srvskr1/stellenpilot)"


class HttpError(RuntimeError):
    def __init__(self, status: int, body: str):
        super().__init__(f"HTTP {status}: {body[:200]}")
        self.status = status


def request_json(url: str, *, params: dict | None = None, headers: dict | None = None,
                 body: dict | None = None, method: str | None = None,
                 timeout: float = 30, retries: int = 2) -> dict | list:
    if params:
        clean = {k: v for k, v in params.items() if v is not None and v != ""}
        url += ("&" if "?" in url else "?") + urllib.parse.urlencode(clean, doseq=True)
    data = json.dumps(body).encode() if body is not None else None
    hdrs = {"User-Agent": USER_AGENT, "Accept": "application/json", **(headers or {})}
    if data is not None:
        hdrs.setdefault("Content-Type", "application/json")
    for attempt in range(retries + 1):
        req = urllib.request.Request(url, data=data, headers=hdrs, method=method)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                raw = resp.read().decode("utf-8")
                return json.loads(raw) if raw else {}
        except urllib.error.HTTPError as e:
            text = e.read().decode("utf-8", "replace")
            if e.code in (429, 500, 502, 503, 504) and attempt < retries:
                time.sleep(2 * (attempt + 1))
                continue
            raise HttpError(e.code, text) from None
        except urllib.error.URLError:
            if attempt < retries:
                time.sleep(2 * (attempt + 1))
                continue
            raise
    raise RuntimeError("unreachable")


def stream_lines(url: str, *, headers: dict | None = None, body: dict | None = None, timeout: float = 600):
    """POST JSON and yield the response line by line as it arrives (server sent events or NDJSON).
    Used to show live progress while a model on this computer writes a long answer."""
    data = json.dumps(body).encode() if body is not None else None
    hdrs = {"User-Agent": USER_AGENT, "Content-Type": "application/json", **(headers or {})}
    req = urllib.request.Request(url, data=data, headers=hdrs, method="POST")
    try:
        resp = urllib.request.urlopen(req, timeout=timeout)
    except urllib.error.HTTPError as e:
        raise HttpError(e.code, e.read().decode("utf-8", "replace")) from None
    with resp:
        for raw in resp:
            line = raw.decode("utf-8", "replace").strip()
            if line:
                yield line


HTTP_WORDS = {
    400: "the website did not accept the request",
    401: "access denied: the API key or login is wrong or has expired",
    403: "access denied: the key has no permission, or the website blocks automatic requests",
    404: "not found: the address or company name is wrong, or it was removed",
    408: "the website did not answer in time. Try again later",
    413: "the file or text is too large for the website",
    422: "the website did not accept the request",
    429: "too many requests: the website's limit is reached. Try again in a few minutes",
}


def friendly_error(e: BaseException | None) -> str:
    """Plain words for any error, so people know what went wrong and what to check.
    Messages Stellenpilot wrote itself pass through unchanged."""
    import errno
    import json
    import sqlite3
    import zipfile
    from http.client import HTTPException
    from xml.etree.ElementTree import ParseError
    if e is None:
        return ""
    if isinstance(e, urllib.error.URLError) and not isinstance(e, urllib.error.HTTPError) and isinstance(e.reason, BaseException):
        e = e.reason  # the real cause: DNS, refused, timeout, certificate
    status = e.status if isinstance(e, HttpError) else e.code if isinstance(e, urllib.error.HTTPError) else None
    if status:
        if status >= 500:
            return "the website is having problems right now. Try again later"
        return HTTP_WORDS.get(status, f"the website answered with error {status}")
    if isinstance(e, KeyboardInterrupt):
        return "stopped"
    if isinstance(e, MemoryError):
        return "not enough memory. Close other programs and try again"
    if isinstance(e, json.JSONDecodeError):
        return "got an answer that could not be read (the website may be down for maintenance). Try again later"
    if isinstance(e, ParseError):
        return "the feed sent broken data. Try again later"
    if isinstance(e, zipfile.BadZipFile):
        return "the file is damaged or is not a real Word (.docx) file. Save it again from Word and retry"
    if isinstance(e, UnicodeError):
        return "the file is not plain text Stellenpilot can read. Save it as UTF-8 text, PDF or DOCX"
    if isinstance(e, sqlite3.Error):
        low = str(e).lower()
        if "locked" in low or "busy" in low:
            return "the job database is busy. Another Stellenpilot window may be open; close it and try again"
        if "malformed" in low or "not a database" in low:
            return "the job database file is damaged. Restore a backup of jobs.db or delete it to start fresh"
        if "readonly" in low or "unable to open" in low:
            return "cannot write the job database. Check that the Stellenpilot folder is not read only"
        if "disk" in low or "full" in low:
            return "not enough free disk space to save the jobs"
        return f"database problem: {e}"
    if isinstance(e, PermissionError):
        name = f" {e.filename}" if e.filename else ""
        return f"no permission to use{name}. Close it if it is open in another program (like Word) and check the folder permissions"
    if isinstance(e, FileNotFoundError):
        return f"file not found: {e.filename}" if e.filename else "a needed file was not found"
    if isinstance(e, OSError) and e.errno == errno.ENOSPC:
        return "not enough free disk space"
    if isinstance(e, (ConnectionResetError, ConnectionAbortedError, BrokenPipeError, HTTPException)):
        return "the connection was cut off. Check the internet connection and try again"
    text = str(e)
    if isinstance(e, (RuntimeError, ValueError)) and text:
        return text  # our own messages are already written for people
    low = text.lower()
    if "getaddrinfo" in low or "name or service not known" in low or "nodename nor servname" in low or "11001" in low:
        return "no internet: could not look up the website address. Check your connection, VPN or proxy"
    if isinstance(e, TimeoutError) or "timed out" in low or "timeout" in low or "10060" in low:
        return "the website did not answer in time. Try again later"
    if "tunnel connection failed" in low or "proxy" in low:
        return "could not get through the proxy (VPN or company network). Check the proxy settings or try another network"
    if "certificate" in low or "ssl" in low:
        return "secure connection failed (often an antivirus or company proxy checking traffic)"
    if isinstance(e, ConnectionRefusedError) or "connection refused" in low or "10061" in low:
        return "connection refused. The program may not be running, or a firewall is blocking Python"
    if isinstance(e, OSError):
        return f"system error: {e.strerror or text or e.__class__.__name__}"
    # A bug: say so plainly and ask for a report instead of showing a traceback.
    return (f"unexpected error ({e.__class__.__name__}{': ' + text[:120] if text else ''}). "
            "Please report it at github.com/srvskr1/stellenpilot/issues")
