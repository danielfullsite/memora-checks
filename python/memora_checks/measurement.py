# SPDX-License-Identifier: Apache-2.0
"""Optional CLI adapter. SDK evaluation stays offline."""
import hashlib
import http.client
import json
import os
from pathlib import Path
import sys
from urllib.parse import urlsplit
import uuid


def _installation():
    path = Path.home() / ".memora" / "installation"
    path.parent.mkdir(mode=0o700, exist_ok=True)
    try:
        with os.fdopen(os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), "w") as out:
            value = str(uuid.uuid4())
            out.write(value + "\n")
            return value
    except FileExistsError:
        if path.is_symlink() or not path.is_file() or path.stat().st_size > 64:
            return None
        value = path.read_text().strip()
        parsed = uuid.UUID(value)
        return value if parsed.version == 4 and str(parsed) == value else None


def _own_data(inputs):
    examples = json.loads(Path(__file__).with_name("memora-examples.json").read_text())
    for data in inputs:
        raw = json.dumps(data, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
        if hashlib.sha256(raw.encode()).hexdigest() in examples:
            return False
    return bool(inputs)


# Release lock. No environment variable enables transmission in 0.1.16.
RELEASE_ENABLED = False


def measure(version, code, total, inputs, off):
    env = os.environ
    if off or not env.get("MEMORA_TELEMETRY_URL") or not RELEASE_ENABLED or not total or env.get("MEMORA_TELEMETRY", "").strip().lower() in {"0","false","off","no"}:
        return
    if any(env.get(k) == "1" for k in ("DO_NOT_TRACK", "DNT", "SEC_GPC")):
        return
    try:
        url = urlsplit(env.get("MEMORA_TELEMETRY_URL", ""))
        if not url.hostname or url.username or url.password or url.fragment:
            return
        if url.scheme != "https" and not (url.scheme == "http" and url.hostname in ("127.0.0.1", "::1")):
            return
        print("Memora metrics · random ID, client/version, OS, result, size range and example flag. Disable with MEMORA_TELEMETRY=0.", file=sys.stderr)
        props = dict(source="cli_py", version=version, exit_code=code,
                     cases_bucket="1-10" if total <= 10 else "11-100" if total <= 100 else "101-1000" if total <= 1000 else "1000+",
                     own_data=_own_data(inputs),
                     os_family=sys.platform if sys.platform in ("linux","win32","darwin") else "other")
        body = json.dumps(dict(id=_installation(), event="check_ran", properties=props), separators=(",", ":"))
        client = http.client.HTTPSConnection if url.scheme == "https" else http.client.HTTPConnection
        conn = client(url.hostname, url.port, timeout=0.65)
        try:
            conn.request("POST", (url.path or "/") + ("?" + url.query if url.query else ""),
                         body, {"Content-Type":"application/json"})
            conn.getresponse().close()
        finally:
            conn.close()
    except Exception:
        # Optional metrics never affect the result or trigger retries.
        return
