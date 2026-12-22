# SPDX-License-Identifier: PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: 2026 mateimmo14
"""Daily National Bank of Romania (BNR) exchange rates with a small on-disk cache (stdlib only).

Rates are dicts {"date": "YYYY-MM-DD", "rates": {code: Decimal RON per 1 unit}, "fetched_at": epoch}.
Only `refresh` / `refresh_async` touch the network; call them for currency queries only.
"""
import datetime
from decimal import Decimal
import http.client
import json
import os
import re
import tempfile
import threading
import time
import urllib.request
import xml.etree.ElementTree as ET

FEED_URL = "https://curs.bnr.ro/nbrfxrates.xml"
USER_AGENT = "CiorbaOS"
TIMEOUT = 8
MAX_BYTES = 256 * 1024
FRESH_SECONDS = 6 * 3600
BACKOFF_SECONDS = 15 * 60

_CODE_RE = re.compile(r"[A-Z]{3}")
_DATE_RE = re.compile(r"\d{4}-\d{2}-\d{2}")
_BAD_DATA = (ValueError, TypeError, KeyError, AttributeError, ArithmeticError, RecursionError)

_lock = threading.Lock()
# In-memory copies, so an unwritable cache directory cannot cause a fetch on every query.
_memory = None
_failed_at = 0.0
_thread = None


def cache_path():
    base = os.environ.get("XDG_CACHE_HOME", "")
    if not os.path.isabs(base):
        base = os.path.join(os.path.expanduser("~"), ".cache")
    return os.path.join(base, "ciorba", "bnr.json")


def _check_date(text):
    if not isinstance(text, str) or not _DATE_RE.fullmatch(text):
        raise ValueError("missing or invalid date")
    datetime.date.fromisoformat(text)
    return text


def _check_rate(code, value):
    if not _CODE_RE.fullmatch(code) or not value.is_finite() or value <= 0:
        raise ValueError(f"invalid rate for {code!r}")
    return value


def parse(data):
    """Parse the BNR XML (bytes) into {"date", "rates"}; raise ValueError if anything is off."""
    if len(data) > MAX_BYTES:
        raise ValueError("feed too large")
    try:
        # Decode first, so the DOCTYPE check cannot be dodged with another encoding.
        text = data.decode("utf-8-sig")
        if "<!DOCTYPE" in text or "<!ENTITY" in text:
            raise ValueError("DTD not allowed")
        root = ET.fromstring(text)
        cube = next((el for el in root.iter() if el.tag.rsplit("}", 1)[-1] == "Cube"), None)
        if cube is None:
            raise ValueError("no Cube element")
        date = _check_date(cube.get("date"))
        rates = {}
        for el in cube:
            if el.tag.rsplit("}", 1)[-1] != "Rate":
                continue
            code = el.get("currency", "")
            multiplier = int(el.get("multiplier", "1"))
            if multiplier <= 0:
                raise ValueError("invalid multiplier")
            rate = _check_rate(code, Decimal((el.text or "").strip()))
            rates[code] = rate / multiplier
    except ET.ParseError as exc:
        raise ValueError(f"malformed XML: {exc}") from exc
    except ArithmeticError as exc:
        raise ValueError("invalid number") from exc
    if "EUR" not in rates:
        raise ValueError("EUR rate missing")
    return {"date": date, "rates": rates}


def _read_file():
    try:
        with open(cache_path(), "rb") as handle:
            data = json.loads(handle.read(MAX_BYTES))
        return data if isinstance(data, dict) else {}
    except (OSError, *_BAD_DATA):
        return {}


def _write_file(data):
    path = cache_path()
    tmp = None
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=os.path.dirname(path), prefix=".bnr-")
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(data, handle)
        os.replace(tmp, path)
    except OSError:
        if tmp and os.path.exists(tmp):
            os.unlink(tmp)


def _rates_from(data):
    try:
        rates = {code: _check_rate(code, Decimal(value)) for code, value in data["rates"].items()}
        if "EUR" not in rates:
            return None
        return {"date": _check_date(data["date"]), "rates": rates, "fetched_at": float(data["fetched_at"])}
    except _BAD_DATA:
        return None


def load_cache():
    """Return the last known rates, however old, or None. Never touches the network."""
    found = [r for r in (_rates_from(_read_file()), _memory) if r is not None]
    return max(found, key=lambda r: r["fetched_at"]) if found else None


def needs_refresh(now=None):
    now = time.time() if now is None else now
    try:
        failed_at = max(float(_read_file().get("failed_at", 0)), _failed_at)
    except _BAD_DATA:
        failed_at = _failed_at
    # A timestamp in the future (clock was changed) counts as old.
    if 0 <= now - failed_at < BACKOFF_SECONDS:
        return False
    cached = load_cache()
    return cached is None or not 0 <= now - cached["fetched_at"] < FRESH_SECONDS


def _download():
    request = urllib.request.Request(FEED_URL, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
        return response.read(MAX_BYTES + 1)


def refresh():
    """Blocking fetch when stale. Return the new rates, or None if nothing new was fetched."""
    global _memory, _failed_at
    if not needs_refresh():
        return None
    try:
        parsed = parse(_download())
    except (OSError, ValueError, http.client.HTTPException):
        _failed_at = time.time()
        data = _read_file()
        data["failed_at"] = _failed_at
        _write_file(data)
        return None
    _memory = dict(parsed, fetched_at=time.time())
    _failed_at = 0.0
    _write_file(dict(_memory, rates={code: str(rate) for code, rate in parsed["rates"].items()}))
    return _memory


def refresh_async(on_updated=None):
    """Refresh in a daemon thread if stale and none is running; return True if one was started.

    `on_updated()` is called from that thread, only after new rates arrived.
    """
    global _thread

    def work():
        if refresh() is not None and on_updated is not None:
            on_updated()

    with _lock:
        if (_thread is not None and _thread.is_alive()) or not needs_refresh():
            return False
        _thread = threading.Thread(target=work, name="ciorba-bnr", daemon=True)
        _thread.start()
    return True
