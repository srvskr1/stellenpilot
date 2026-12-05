"""Built-in AI: download the llama.cpp engine and a small open model once, then run them on this computer.

Nothing to install by hand and no account or key. The files live in ~/.stellenpilot/ai (shared by all
workspaces). The engine is started when a search needs it and stopped after a few idle minutes.
"""
from __future__ import annotations

import atexit
import hashlib
import os
import platform
import secrets
import shutil
import socket
import subprocess
import sys
import tarfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path

from .http import USER_AGENT

# Pinned so every user gets the same, tested engine. Update together with a test run.
LLAMA_BUILD = "b11602"
RELEASES = f"https://github.com/ggml-org/llama.cpp/releases/download/{LLAMA_BUILD}/"
# SHA-256 of every engine download, as GitHub publishes them for this release. A file that does not
# match is deleted and never run. Update together with LLAMA_BUILD.
ENGINE_SHA256 = {
    f"llama-{LLAMA_BUILD}-bin-macos-arm64.tar.gz": "e56b49f658ffe6f1ec67af07728ecbd80618e532eaf5849df7f3593fe9dec846",
    f"llama-{LLAMA_BUILD}-bin-macos-x64.tar.gz": "b545554acc1e2554890483b6c26b78c2ea815aeb4983edfd5e437dfd5ab57827",
    f"llama-{LLAMA_BUILD}-bin-ubuntu-arm64.tar.gz": "442ddd53f40d7d84c996abe2c9f41829bfacf1a84f535d7964e56d62495cbcc1",
    f"llama-{LLAMA_BUILD}-bin-ubuntu-x64.tar.gz": "3dd92047a04a69c331fb3674d0b381b0234eadb2794b7496f6e315fa940b6ae6",
    f"llama-{LLAMA_BUILD}-bin-win-cpu-arm64.zip": "ae948d97623572f1a9a937a53c7e0cc1491fab4528f1ed0ee4d612895062bbf4",
    f"llama-{LLAMA_BUILD}-bin-win-cpu-x64.zip": "4f3da792ec5eee550eca467807bfc5f8bc3e30836870587fdd73dc4a4ea24a5f",
}
# Models are pinned to one commit of their Hugging Face repo (not "main", which can change) and checked
# against the SHA-256 Hugging Face lists for that file.
MODELS = {
    "standard": {"label": "Standard: Qwen3.5 4B", "file": "Qwen3.5-4B-Q4_K_M.gguf", "gb": 2.7,
                 "url": "https://huggingface.co/unsloth/Qwen3.5-4B-GGUF/resolve/e87f176479d0855a907a41277aca2f8ee7a09523/Qwen3.5-4B-Q4_K_M.gguf",
                 "sha256": "00fe7986ff5f6b463e62455821146049db6f9313603938a70800d1fb69ef11a4",
                 "note": "Better writing. Needs about 6 GB of free memory."},
    "light": {"label": "Light: Qwen3.5 2B", "file": "Qwen3.5-2B-Q4_K_M.gguf", "gb": 1.3,
              "url": "https://huggingface.co/unsloth/Qwen3.5-2B-GGUF/resolve/f6d5376be1edb4d416d56da11e5397a961aca8ae/Qwen3.5-2B-Q4_K_M.gguf",
              "sha256": "aaf42c8b7c3cab2bf3d69c355048d4a0ee9973d48f16c731c0520ee914699223",
              "note": "About twice as fast, simpler writing. For older computers or 8 GB of memory."},
}
CONTEXT = 8192
IDLE_STOP = 600  # seconds without a request before the engine is stopped to free memory


def ai_dir() -> Path:
    return Path(os.environ.get("STELLENPILOT_AI_DIR") or Path.home() / ".stellenpilot" / "ai").expanduser().resolve()


def engine_asset(system: str | None = None, machine: str | None = None) -> str | None:
    """File name of the CPU build for this computer, or None if llama.cpp has no ready build for it."""
    system = (system or platform.system()).lower()
    m = (machine or platform.machine()).lower()
    arm = m in ("arm64", "aarch64")
    if m not in ("x86_64", "amd64", "arm64", "aarch64"):
        return None
    if system == "windows":
        return f"llama-{LLAMA_BUILD}-bin-win-cpu-{'arm64' if arm else 'x64'}.zip"
    if system == "darwin":
        return f"llama-{LLAMA_BUILD}-bin-macos-{'arm64' if arm else 'x64'}.tar.gz"
    if system == "linux":
        return f"llama-{LLAMA_BUILD}-bin-ubuntu-{'arm64' if arm else 'x64'}.tar.gz"
    return None


def engine_path() -> Path | None:
    name = "llama-server.exe" if os.name == "nt" else "llama-server"
    found = sorted((ai_dir() / "engine").rglob(name)) if (ai_dir() / "engine").is_dir() else []
    return found[0] if found else None


def model_path(key: str) -> Path:
    return ai_dir() / "models" / MODELS.get(key, MODELS["standard"])["file"]


def status(key: str = "standard") -> dict:
    key = key if key in MODELS else "standard"
    return {"model": key, "models": {k: {**{x: v[x] for x in ("label", "gb", "note")}, "ready": model_path(k).exists()}
                                     for k, v in MODELS.items()},
            "engine": bool(engine_path()), "ready": bool(engine_path()) and model_path(key).exists(),
            "supported": engine_asset() is not None, "running": _running(), "download": dict(_dl),
            "folder": str(ai_dir())}


# ------------------------------------------------------------------ download

_dl = {"active": False, "step": "", "done": 0, "total": 0, "error": "", "manual": []}

TRIES = 3
# Only asked "can a connection be opened at all" when a download fails, to tell "no internet" from
# "this one site is blocked". Nothing is sent to them.
PROBES = ("example.com", "www.wikipedia.org")


def _reachable(host: str) -> bool:
    try:
        socket.create_connection((host, 443), timeout=5).close()
        return True
    except OSError:
        return False


def _diagnose(host: str) -> str:
    """Why the download failed, in words the user can act on."""
    if _reachable(host):
        return (f"The download from {host} started but the connection kept dropping. "
                "Press Try again; it continues where it stopped.")
    if any(_reachable(h) for h in PROBES):
        return (f"Your internet works, but this network cannot reach {host}. A firewall, a VPN, an antivirus "
                "or the network itself is blocking it. Try another network such as a phone hotspot, switch "
                "your VPN off or on, or download the file in your browser.")
    return ("This computer is not connected to the internet right now. "
            "Check your Wi-Fi or network cable, then press Try again.")


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(1 << 20):
            h.update(chunk)
    return h.hexdigest()


def _from_downloads(dest: Path, sha256: str) -> bool:
    """Use a copy the user saved with the browser, when the app itself cannot download."""
    for f in (Path.home() / "Downloads" / dest.name, ai_dir() / dest.name):
        if f != dest and f.is_file() and _sha256(f) == sha256.lower():
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(f), dest)
            return True
    return False


def _get(url: str, part: Path) -> None:
    """One attempt. Continues a .part file left by an earlier attempt instead of starting over."""
    have = part.stat().st_size if part.exists() else 0
    headers = {"User-Agent": USER_AGENT, **({"Range": f"bytes={have}-"} if have else {})}
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=60) as r:  # noqa: S310 (fixed https URLs)
        if r.status != 206:  # server ignored the range: start from zero
            have = 0
        _dl.update(done=have, total=have + int(r.headers.get("Content-Length") or 0))
        with open(part, "ab" if have else "wb") as f:
            while chunk := r.read(1 << 20):
                f.write(chunk)
                _dl["done"] += len(chunk)
    if _dl["total"] and part.stat().st_size != _dl["total"]:
        raise ConnectionError("The download was cut off.")


def _fetch(urls: list[str], dest: Path, step: str, sha256: str) -> None:
    """Try each source a few times, resuming where it stopped. Keep the file only if its SHA-256 matches."""
    if not sha256:
        raise RuntimeError(f"No checksum is known for {dest.name}. Please report this as a bug.")
    _dl.update(step=step, done=0, total=0)
    if _from_downloads(dest, sha256):
        return
    dest.parent.mkdir(parents=True, exist_ok=True)
    part = dest.with_name(dest.name + ".part")
    last: Exception | None = None
    for url in urls:
        for attempt in range(TRIES):
            try:
                _get(url, part)
                break
            except OSError as e:
                if "No space left" in str(e):
                    raise
                last = e
                if attempt + 1 < TRIES:
                    time.sleep(2 * 2 ** attempt)  # 2, 4 seconds
        else:
            continue  # this source failed every try, use the next one
        if _sha256(part) == sha256.lower():
            part.replace(dest)
            return
        part.unlink(missing_ok=True)
        last = OSError(f"The downloaded {step} did not match its checksum, so it was deleted.")
    text = _plain(last)
    if text == NETWORK:  # a network problem: find out which kind
        text = _diagnose(urllib.parse.urlsplit(urls[0]).hostname)
    if "not connected to the internet" not in text:  # a browser link is no help without internet
        _dl["manual"].append({"name": dest.name, "url": urls[0]})
    raise RuntimeError(f"Could not download the AI {step}. {text}")


def _safe_extract(archive: Path, target: Path) -> None:
    target = target.resolve()
    if archive.suffix == ".zip":
        with zipfile.ZipFile(archive) as z:
            for n in z.namelist():
                if not (target / n).resolve().is_relative_to(target):
                    raise OSError(f"Unsafe path in the engine archive: {n}")
            z.extractall(target)
    else:
        with tarfile.open(archive) as t:
            for m in t.getmembers():
                if not (target / m.name).resolve().is_relative_to(target) or m.isdev():
                    raise OSError(f"Unsafe path in the engine archive: {m.name}")
                if (m.issym() or m.islnk()) and not (target / m.name).parent.joinpath(m.linkname).resolve().is_relative_to(target):
                    raise OSError(f"Unsafe link in the engine archive: {m.name}")
            if hasattr(tarfile, "data_filter"):
                t.extractall(target, filter="data")
            else:
                t.extractall(target)  # noqa: S202 (members checked above)


def install_engine() -> Path:
    if engine_path():
        return engine_path()
    asset = engine_asset()
    if not asset:
        raise RuntimeError(f"There is no ready made AI engine for {platform.system()} on {platform.machine()}. "
                           "Use Ollama or an API key instead.")
    archive = ai_dir() / asset
    _fetch([RELEASES + asset], archive, "engine", ENGINE_SHA256.get(asset, ""))
    _dl["step"] = "unpack"
    target = ai_dir() / "engine"
    shutil.rmtree(target, ignore_errors=True)
    _safe_extract(archive, target)
    archive.unlink(missing_ok=True)
    exe = engine_path()
    if not exe:
        raise RuntimeError("The engine download did not contain llama-server. Please report this as a bug.")
    if os.name != "nt":
        for f in exe.parent.iterdir():
            if f.is_file():
                f.chmod(f.stat().st_mode | 0o755)
    return exe


def download(key: str = "standard") -> None:
    """Engine plus model. Blocking; the dashboard runs it in a thread and reads _dl for progress."""
    key = key if key in MODELS else "standard"
    _dl.update(active=True, error="", step="", done=0, total=0, manual=[])  # start_download sets this first; the CLI path needs it too
    try:
        install_engine()
        if not model_path(key).exists():
            _fetch([MODELS[key]["url"]], model_path(key), "model", MODELS[key]["sha256"])
        _dl["step"] = "done"
    except Exception as e:
        _dl["error"] = _plain(e)
        raise
    finally:
        _dl["active"] = False


_dl_lock = threading.Lock()


def start_download(key: str) -> bool:
    # Check and set in one step, so two quick clicks never start two downloads into the same file.
    with _dl_lock:
        if _dl["active"]:
            return False
        _dl.update(active=True, error="", step="", done=0, total=0, manual=[])
    threading.Thread(target=lambda: _quiet(download, key), daemon=True).start()
    return True


def remove() -> None:
    """Delete only what Stellenpilot put there, never the whole folder: STELLENPILOT_AI_DIR may point
    at a folder that holds other files too."""
    if _dl["active"]:
        raise RuntimeError("Wait until the download is finished.")
    stop()
    root = ai_dir()
    shutil.rmtree(root / "engine", ignore_errors=True)
    for f in [root / "engine.log", *[model_path(k) for k in MODELS],
              *root.glob("llama-*-bin-*"), *(root / "models").glob("*.part")]:
        f.unlink(missing_ok=True)
    for d in (root / "models", root):
        try:
            d.rmdir()  # only if empty
        except OSError:
            pass


def _quiet(fn, *a):
    try:
        fn(*a)
    except Exception:  # noqa: BLE001 (the error is kept in _dl for the dashboard)
        pass


NETWORK = "The connection timed out or was cut off. Check the internet connection and try again."


def _plain(e: Exception | None) -> str:
    text = str(e)
    if "CERTIFICATE_VERIFY_FAILED" in text or "SSL" in text:
        return ("Could not check the secure connection to the download site. This usually means an antivirus "
                "or a company network is inspecting web traffic. Update Stellenpilot (it now uses the same "
                "certificate check as your browser), or allow Python in the antivirus web shield, then try again.")
    if "No space left" in text:
        return "Not enough free disk space. The AI needs about 3 GB."
    if isinstance(e, OSError) and "checksum" not in text:  # timeouts, refused, DNS, cut off (WinError 10060 too)
        return NETWORK
    from .http import friendly_error
    return friendly_error(e)


# ------------------------------------------------------------------ engine process

_proc: subprocess.Popen | None = None
_log = None
_token = ""
_port = 0
_key = ""
_last = 0.0
_lock = threading.Lock()


def _running() -> bool:
    return _proc is not None and _proc.poll() is None


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def _healthy(port: int) -> bool:
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/health", timeout=2) as r:  # noqa: S310
            return r.status == 200
    except OSError:
        return False


def ensure_running(key: str = "standard") -> str:
    """Start the engine if needed and return its OpenAI compatible base URL."""
    global _proc, _port, _key, _last, _log, _token
    key = key if key in MODELS else "standard"
    with _lock:
        _last = time.time()
        if _running() and _key == key:
            return f"http://127.0.0.1:{_port}/v1"
        stop(locked=True)
        exe, model = engine_path(), model_path(key)
        if not exe or not model.exists():
            raise RuntimeError("The built-in AI is not downloaded yet. Open Settings, AI model, and press Download.")
        port = _free_port()
        _log = open(ai_dir() / "engine.log", "ab")  # noqa: SIM115 (kept open for the process, closed in stop)
        # A fresh key per start, so other programs and web pages on this computer cannot use the engine.
        _token = secrets.token_urlsafe(24)
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0
        _proc = subprocess.Popen([str(exe), "-m", str(model), "--host", "127.0.0.1", "--port", str(port),
                                  "-c", str(CONTEXT), "--reasoning-budget", "0", "--api-key", _token],
                                 stdout=_log, stderr=_log, stdin=subprocess.DEVNULL, cwd=str(exe.parent),
                                 creationflags=flags)
        _port, _key = port, key
        deadline = time.time() + 180  # loading a model from a slow disk can take a while
        while time.time() < deadline:
            if _proc.poll() is not None:
                raise RuntimeError(f"The built-in AI stopped while starting. Details are in {ai_dir() / 'engine.log'}")
            if _healthy(port):
                _watch()
                return f"http://127.0.0.1:{port}/v1"
            time.sleep(0.5)
        stop(locked=True)
        raise RuntimeError("The built-in AI took too long to start. Close other programs and try again.")


def speed_test(key: str = "standard") -> dict:
    """Start the engine and time a realistic request. Returns speeds and minutes per job and per document."""
    from .http import request_json
    t0 = time.time()
    base = ensure_running(key)
    started = time.time() - t0
    ad = ("We are looking for a working student in data engineering. You build Python and SQL pipelines, "
          "work with cloud tools and help the analytics team with reports. ") * 14
    body = {"model": key, "max_tokens": 160, "temperature": 0.2, "chat_template_kwargs": {"enable_thinking": False},
            "messages": [{"role": "system", "content": "You help a job seeker. Answer in plain English."},
                         {"role": "user", "content": ad + "\n\nIn about 100 words, say who would fit this job."}]}
    data = request_json(f"{base}/chat/completions", method="POST", timeout=600, body=body, retries=0,
                        headers=auth_headers())
    touch()
    t = data.get("timings") or {}
    pp, tg = float(t.get("prompt_per_second") or 0), float(t.get("predicted_per_second") or 0)
    if not (pp and tg):
        raise RuntimeError("The engine answered without timing data.")
    # Fitted to real runs with both models (October 2026, 2 core test server): scoring one job and
    # tailoring one CV plus cover letter, timed end to end. Within about 15 percent there.
    job = 1300 / pp + 140 / tg
    doc = 2500 / pp + 270 / tg
    return {"start_seconds": round(started), "read_per_second": round(pp), "write_per_second": round(tg, 1),
            "seconds_per_job": round(job), "minutes_per_document": round(doc / 60, 1),
            "minutes_daily": round((20 * job + 5 * doc) / 60)}  # 20 jobs read by the AI, up to 5 CVs a run


def auth_headers() -> dict:
    """Header the engine expects; empty when it is not running."""
    return {"Authorization": f"Bearer {_token}"} if _token else {}


def touch() -> None:
    global _last
    _last = time.time()


def stop(locked: bool = False) -> None:
    global _proc, _log
    if not locked:
        with _lock:
            return stop(locked=True)
    if _proc is not None:
        if _proc.poll() is None:
            _proc.terminate()
            try:
                _proc.wait(10)
            except subprocess.TimeoutExpired:
                _proc.kill()
        _proc = None
    if _log is not None:
        _log.close()
        _log = None


_watching = False


def _watch() -> None:
    global _watching
    if _watching:
        return
    _watching = True

    def loop():
        global _watching
        while _running():
            time.sleep(30)
            if time.time() - _last > IDLE_STOP:
                stop()
        _watching = False
    threading.Thread(target=loop, daemon=True).start()


atexit.register(stop)


def main(argv=None) -> int:
    """python -m stellenpilot.builtin [standard|light]: download from the terminal."""
    key = (argv or sys.argv[1:] or ["standard"])[0]
    t = threading.Thread(target=lambda: _quiet(download, key))
    t.start()
    while t.is_alive():
        time.sleep(1)
        if _dl["total"]:
            print(f"\r{_dl['step']}: {_dl['done'] / 1e6:.0f} of {_dl['total'] / 1e6:.0f} MB", end="", flush=True)
    print()
    if _dl["error"]:
        print("Problem:", _dl["error"])
        return 1
    print("Built-in AI ready in", ai_dir())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
