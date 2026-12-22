#!/usr/bin/python3
# SPDX-License-Identifier: PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: 2026 mateimmo14
"""Unit tests for the BNR rates module: parsing, cache, back-off and background refresh (no network)."""
from decimal import Decimal
import json
import os
from pathlib import Path
import sys
import tempfile
import time
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "overlay/usr/lib/ciorba"))

import ciorba_bnr as bnr  # noqa: E402
import ciorba_convert as conv  # noqa: E402

FEED = b"""<?xml version="1.0" encoding="utf-8"?>
<DataSet xmlns="https://www.bnr.ro/xsd"><Header><PublishingDate>2026-12-22</PublishingDate></Header>
<Body><Subject>Reference rates</Subject><OrigCurrency>RON</OrigCurrency><Cube date="2026-12-22">
<Rate currency="EUR">5.3492</Rate><Rate currency="HUF" multiplier="100">1.4624</Rate>
<Rate currency="USD">4.9988</Rate></Cube></Body></DataSet>"""


def fresh_state(directory):
    os.environ["XDG_CACHE_HOME"] = directory
    bnr._memory, bnr._failed_at, bnr._thread = None, 0.0, None


def test_parse():
    parsed = bnr.parse(FEED)
    assert parsed["date"] == "2026-12-22"
    assert parsed["rates"] == {
        "EUR": Decimal("5.3492"), "HUF": Decimal("0.014624"), "USD": Decimal("4.9988"),
    }
    assert bnr.parse(FEED.replace(b"https://www.bnr.ro/xsd", b"http://www.bnr.ro/xsd")) == parsed

    bad = [b"", b"<html>404</html>", FEED[:200], b"x" * (bnr.MAX_BYTES + 1),
           FEED.replace(b"EUR", b"EUX"), FEED.replace(b' date="2026-12-22"', b""),
           FEED.replace(b"2026-12-22", b"2026-13-40"),
           FEED.replace(b"<DataSet", b'<!DOCTYPE x [<!ENTITY a "b">]><DataSet'),
           FEED.decode().replace("utf-8", "utf-16").encode("utf-16"),
           FEED.replace(b'multiplier="100"', b'multiplier="0"')]
    for value in (b"NaN", b"Infinity", b"0", b"-1", b"abc", b""):
        bad.append(FEED.replace(b"4.9988", value))
    for data in bad:
        try:
            bnr.parse(data)
        except ValueError:
            continue
        raise AssertionError(f"accepted {data[:300]!r}")


def test_cache_and_refresh():
    with tempfile.TemporaryDirectory() as tmp:
        fresh_state(tmp)
        assert bnr.load_cache() is None and bnr.needs_refresh()
        with patch.object(bnr, "_download", return_value=FEED) as download:
            assert bnr.refresh()["date"] == "2026-12-22"
            assert bnr.refresh() is None
            assert bnr.refresh_async() is False
            assert download.call_count == 1
        assert os.listdir(os.path.dirname(bnr.cache_path())) == ["bnr.json"]

        bnr._memory = None
        cached = bnr.load_cache()
        assert cached["rates"]["EUR"] == Decimal("5.3492") and cached["fetched_at"] > 0
        assert conv.convert_query("10 eur", rates=cached)[0]["value"] == "53,49 RON"

        now = time.time()
        assert not bnr.needs_refresh(now)
        assert bnr.needs_refresh(now + bnr.FRESH_SECONDS + 1)
        assert bnr.needs_refresh(cached["fetched_at"] - 60)  # clock moved back

        # A failure keeps the old rates and backs off, also across processes.
        data = json.loads(Path(bnr.cache_path()).read_text())
        data["fetched_at"] = now - bnr.FRESH_SECONDS - 1
        Path(bnr.cache_path()).write_text(json.dumps(data))
        bnr._memory = None
        with patch.object(bnr, "_download", side_effect=OSError("down")) as download:
            assert bnr.refresh() is None
            bnr._failed_at = 0.0
            assert bnr.refresh() is None
            assert download.call_count == 1
        assert bnr.load_cache()["rates"]["EUR"] == Decimal("5.3492")
        assert bnr.needs_refresh(time.time() + bnr.BACKOFF_SECONDS + 1)


def test_corrupt_and_unwritable_cache():
    with tempfile.TemporaryDirectory() as tmp:
        fresh_state(tmp)
        path = Path(bnr.cache_path())
        path.parent.mkdir(parents=True)
        for junk in ("", "{", "[1]", "[" * 100000, '{"rates": 5}', '{"failed_at": "x"}',
                     '{"date": "2026-12-22", "fetched_at": 1, "rates": {"EUR": "NaN"}}',
                     '{"date": "2026-12-22", "fetched_at": 1, "rates": {"EUR": "-5"}}'):
            path.write_text(junk)
            assert bnr.load_cache() is None, junk[:80]
            assert bnr.needs_refresh(), junk[:80]

        fresh_state(str(path))  # a file, so the cache directory cannot be created
        with patch.object(bnr, "_download", return_value=FEED):
            assert bnr.refresh() is not None
        assert bnr.load_cache()["date"] == "2026-12-22" and not bnr.needs_refresh()


def test_refresh_async():
    for payload, expected_calls in ((FEED, 1), (b"nonsense", 0)):
        with tempfile.TemporaryDirectory() as tmp:
            fresh_state(tmp)
            calls = []
            with patch.object(bnr, "_download", return_value=payload):
                assert bnr.refresh_async(lambda: calls.append(1)) is True
                bnr._thread.join(5)
                assert bnr.refresh_async() is False
            assert len(calls) == expected_calls


def main():
    test_parse()
    test_cache_and_refresh()
    test_corrupt_and_unwritable_cache()
    test_refresh_async()
    print("All bnr-test.py checks passed!")
    return 0


if __name__ == "__main__":
    sys.exit(main())
