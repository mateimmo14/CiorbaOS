#!/usr/bin/env python3
# SPDX-License-Identifier: PolyForm-Strict-1.0.0
"""xfwm4 part of ciorba-theme-build.py, on a tiny synthetic Yaru made in a temp directory."""
import contextlib
import importlib.util
import io
import os
import struct
import sys
import tempfile
import zlib
from pathlib import Path

sys.dont_write_bytecode = True  # no __pycache__ inside overlay/, it is copied into the image
ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("theme_build", ROOT / "overlay/usr/lib/ciorba/ciorba-theme-build.py")
tb = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tb)
EXTRA = str(ROOT / "overlay/usr/share/ciorba")

GREYS = {"": {"active": 225, "inactive": 247, "disc": 198, "glyph": 70},
         "-dark": {"active": 34, "inactive": 44, "disc": 94, "glyph": 240}}


def grey(v, a=255):
    return (v, v, v, a)


def button(bg, disc, glyph):
    """36x36: title background, a disc of radius 9 and a 4x4 glyph in the middle."""
    return [[grey(glyph) if 16 <= x < 20 and 16 <= y < 20 else
             grey(disc) if (x - 17.5) ** 2 + (y - 17.5) ** 2 <= 81 else grey(bg)
             for x in range(36)] for y in range(36)]


def palette_png(path, colours, rows, depth):
    """Colour type 3 with tRNS and sub-byte depths, as optimised Yaru images may be."""
    def chunk(kind, body):
        return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))
    raw = b""
    for row in rows:
        bits = "".join(format(i, "0%db" % depth) for i in row)
        bits += "0" * (-len(bits) % 8)
        raw += b"\x00" + bytes(int(bits[i:i + 8], 2) for i in range(0, len(bits), 8))
    path.write_bytes(b"\x89PNG\r\n\x1a\n"
                     + chunk(b"IHDR", struct.pack(">IIBBBBB", len(rows[0]), len(rows), depth, 3, 0, 0, 0))
                     + chunk(b"PLTE", b"".join(bytes(c[:3]) for c in colours))
                     + chunk(b"tRNS", bytes(c[3] for c in colours))
                     + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


def make_themes(src):
    for variant, g in GREYS.items():
        red = src / ("Yaru-red" + variant)
        red.mkdir(parents=True)
        (red / "index.theme").write_text("[X-GNOME-Metatheme]\n")
        d = src / ("Yaru" + variant) / "xfwm4"
        d.mkdir(parents=True)
        (d / "themerc").write_text("# comment\nactive_text_color=#1d1d1d\ninactive_text_color=#565656\n"
                                   "button_offset=4\n")
        for state in ("active", "inactive"):
            tb.write_png(str(d / ("title-1-%s.png" % state)), 2, 36, [[grey(g[state])] * 2 for _ in range(36)])
            tb.write_png(str(d / ("close-%s.png" % state)), 36, 36, button(g[state], g["disc"], g["glyph"]))
        for name in ("close-prelight", "close-pressed", "hide-prelight"):
            tb.write_png(str(d / (name + ".png")), 36, 36, button(g["active"], g["disc"], g["glyph"]))
        palette_png(d / "top-left-active.png", [grey(0, 0), grey(g["active"])], [[0, 1, 1]] * 3, 2)


def pixel(path, x, y):
    return tb.read_png(str(path))[2][y][x]


def run(src, dst):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = tb.main(["--src", str(src), "--dst", str(dst), "--extra", EXTRA])
    return code, out.getvalue()


def snapshot(directory):
    return {p.name: p.read_bytes() for p in sorted(directory.iterdir())}


with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    src, dst = tmp / "src", tmp / "dst"
    make_themes(src)
    dst.mkdir()
    code, log = run(src, dst)
    assert code == 0, log
    assert "WARNING" not in log, log

    for variant, g in GREYS.items():
        dark = variant == "-dark"
        out = dst / ("Ciorba" + variant) / "xfwm4"
        assert sorted(os.listdir(out)) == sorted(os.listdir(src / ("Yaru" + variant) / "xfwm4")), "file list"

        # title bars are exactly the GTK3 header colours
        head = tb.header_colours(EXTRA, dark)
        expected = {False: ("#F8E7CB", "#FFF3DE"), True: ("#22130D", "#291710")}[dark]
        assert (head["ciorba_headerbar"], head["ciorba_headerbar_backdrop"]) == tuple(map(tb._rgb, expected))
        assert pixel(out / "title-1-active.png", 0, 10)[:3] == head["ciorba_headerbar"]
        assert pixel(out / "title-1-inactive.png", 0, 10)[:3] == head["ciorba_headerbar_backdrop"]
        assert pixel(out / "close-active.png", 0, 10)[:3] == head["ciorba_headerbar"]
        assert pixel(out / "close-inactive.png", 0, 10)[:3] == head["ciorba_headerbar_backdrop"]

        # tomato only on the hovered/pressed close button, with a white cross
        assert pixel(out / "close-prelight.png", 12, 18)[:3] == tb.TOMATO
        assert pixel(out / "close-pressed.png", 12, 18)[:3] == tb.PAPRIKA
        assert pixel(out / "close-prelight.png", 17, 17)[:3] == tb.WHITE
        assert pixel(out / "close-prelight.png", 0, 0)[:3] == head["ciorba_headerbar"]
        for plain in ("close-active.png", "hide-prelight.png"):
            title = head["ciorba_headerbar"]
            disc = tb.warm_pixel(grey(g["disc"]), g["active"], title)
            assert pixel(out / plain, 12, 18) == disc, "no accent expected in " + plain

        # palette input: transparency kept, fill recoloured
        assert pixel(out / "top-left-active.png", 0, 0)[3] == 0
        assert pixel(out / "top-left-active.png", 1, 0)[:3] == head["ciorba_headerbar"]

        rc = dict(line.split("=") for line in (out / "themerc").read_text().splitlines() if "=" in line)
        assert rc["button_offset"] == "4"
        for state, bg in (("active", "ciorba_headerbar"), ("inactive", "ciorba_headerbar_backdrop")):
            text = tb._rgb(rc[state + "_text_color"])
            assert rc[state + "_text_shadow_color"] == rc[state + "_text_color"]
            assert tb._contrast(text, head[bg]) >= 4.5, (variant, state, rc)
        assert rc["active_text_color"] != rc["inactive_text_color"]

    # idempotent
    first = {v: snapshot(dst / ("Ciorba" + v) / "xfwm4") for v in GREYS}
    assert run(src, dst)[0] == 0
    assert first == {v: snapshot(dst / ("Ciorba" + v) / "xfwm4") for v in GREYS}, "second run differs"

    # one broken image: the whole directory stays plain Yaru, logged, exit code 2
    (src / "Yaru" / "xfwm4" / "hide-prelight.png").write_bytes(b"not a png")
    code, log = run(src, dst)
    assert code == 2 and "kept plain Yaru window borders" in log, log
    assert snapshot(dst / "Ciorba" / "xfwm4") == snapshot(src / "Yaru" / "xfwm4")
    assert snapshot(dst / "Ciorba-dark" / "xfwm4") == first["-dark"], "the other variant is unaffected"

    # no Yaru xfwm4 at all: skipped quietly
    for variant in GREYS:
        directory = src / ("Yaru" + variant) / "xfwm4"
        for p in directory.iterdir():
            p.unlink()
        directory.rmdir()
    code, log = run(src, dst)
    assert code == 0 and "xfwm4" not in log, log
    assert not (dst / "Ciorba" / "xfwm4").exists()
    assert (dst / "Ciorba" / "index.theme").is_file()

print("xfwm4-theme-test: OK")
