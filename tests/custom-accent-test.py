#!/usr/bin/python3.12
# SPDX-License-Identifier: PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: 2026 mateimmo14
"""Checks for custom hex accents in ciorba_theme.py (no display needed):

* normalize_custom_hex() formats and rejections;
* resolve_accent() named passthrough, custom tuple fields, WCAG contrast >= 4.5 for light/dark text, and fallback;
* managed CSS blocks, GTK4/GTK3/kitty generation, and write_accent/read_accent round-tripping with custom accents.

Run:  /usr/bin/python3.12 -I tests/custom-accent-test.py
"""
import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = os.path.join(ROOT, "overlay/usr/lib/ciorba")
SKEL = os.path.join(ROOT, "overlay/etc/skel/.config/gtk-4.0")
os.environ["CIORBA_KITTY_RELOAD"] = "0"
sys.path.insert(0, LIB)
import ciorba_theme as t  # noqa: E402

TESTS = []


def test(fn):
    TESTS.append(fn)
    return fn


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


@test
def normalize_custom_hex_formats():
    assert t.normalize_custom_hex("#3b82f6") == "#3B82F6"
    assert t.normalize_custom_hex("#3B82F6") == "#3B82F6"
    assert t.normalize_custom_hex("  #00ff0a  ") == "#00FF0A"
    assert t.normalize_custom_hex("custom:#3b82f6") == "#3B82F6"
    assert t.normalize_custom_hex("CUSTOM:#FF69B4") == "#FF69B4"
    assert t.normalize_custom_hex("custom-3B82F6") == "#3B82F6"
    assert t.normalize_custom_hex("custom-3b82f6") == "#3B82F6"
    assert t.normalize_custom_hex("CUSTOM-000000") == "#000000"

    for bad in (None, 123, "", "   ", "tomato", "kiwi", "3B82F6", "#123", "#1234567",
                "#GGGGGG", "custom-12345", "custom-GGGGGG", "custom:3B82F6", "custom:#123"):
        assert t.normalize_custom_hex(bad) is None, repr(bad)


@test
def resolve_accent_named_and_strict_accent_by_id():
    for entry in t.ACCENTS:
        assert t.resolve_accent(entry[0]) == entry
    assert t.accent_by_id("nope") is None
    assert t.accent_by_id("#3B82F6") is None
    assert t.accent_by_id("custom-3B82F6") is None


@test
def resolve_accent_custom_wcag_contrast():
    samples = ["#000000", "#FFFF00", "#3B82F6", "#FF69B4"]
    for raw in samples + ["custom:#3b82f6", "custom-ff69b4"]:
        resolved = t.resolve_accent(raw)
        accent_id, name, bg, fg, text_light, text_dark = resolved
        expected_bg = t.normalize_custom_hex(raw)
        assert accent_id == f"custom-{expected_bg[1:]}", resolved
        assert name == f"Personalizat ({expected_bg})", resolved
        assert bg == expected_bg, resolved
        expected_fg = "#2B1810" if t.contrast(bg, "#2B1810") >= t.contrast(bg, "#FFFFFF") else "#FFFFFF"
        assert fg == expected_fg, (raw, fg, expected_fg)
        assert t.contrast(text_light, "#FFF4DE") >= 4.5, (raw, text_light, t.contrast(text_light, "#FFF4DE"))
        assert t.contrast(text_dark, "#1B100C") >= 4.5, (raw, text_dark, t.contrast(text_dark, "#1B100C"))


@test
def resolve_accent_invalid_fallback():
    default_tuple = t.accent_by_id(t.DEFAULT_ACCENT)
    for bad in ("", None, "kiwi", "#12345", "#ZZZZZZ", "custom-123", "custom:#XYZ123"):
        assert t.resolve_accent(bad) == default_tuple, repr(bad)


@test
def managed_css_round_trip_and_writers():
    for raw, expected_id in (("#3b82f6", "custom-3B82F6"), ("custom:#ff69b4", "custom-FF69B4"),
                             ("custom-FFFF00", "custom-FFFF00"), ("#000000", "custom-000000")):
        _id, _name, bg, fg, text_light, text_dark = t.resolve_accent(raw)
        for dark in (False, True):
            user_css = "/* user rule */\nwindow { padding: 4px; }\n"
            out = t.apply_accent_block(user_css, raw, dark)
            assert f"/* ciorba-accent: {expected_id} */" in out
            assert f"@define-color accent_bg_color {bg};" in out
            assert f"@define-color accent_fg_color {fg};" in out
            assert f"@define-color accent_color {text_dark if dark else text_light};" in out
            assert t.read_accent_id(out) == expected_id
            assert user_css in out

            gtk3 = t.apply_gtk3_block(user_css, raw, dark)
            assert f"/* ciorba-accent: {expected_id} ({'dark' if dark else 'light'}) */" in gtk3
            assert f"theme_selected_bg_color {bg};" in gtk3

            kitty = t.kitty_look_conf(raw, dark)
            assert f"# ciorba-accent: {expected_id}" in kitty
            assert f"selection_background {bg}" in kitty

    # lowercase custom comment id in managed block normalizes on read-back
    lower_blk = t.accent_block("#3B82F6", False).replace("custom-3B82F6", "custom-3b82f6")
    assert t.read_accent_id(lower_blk) == "custom-3B82F6"

    # invalid accent in block / kitty falls back to default tomato
    assert t.read_accent_id(t.accent_block("bad-id", False)) == t.DEFAULT_ACCENT
    assert t.gtk3_block("bad-id", True) == ""
    assert t.kitty_look_conf("bad-id", True) == t.kitty_look_conf(t.DEFAULT_ACCENT, True)

    with tempfile.TemporaryDirectory() as tmp:
        g4 = os.path.join(tmp, "gtk-4.0")
        t.write_accent("#3b82f6", g4, SKEL)
        assert t.read_accent(g4) == "custom-3B82F6"
        assert "accent_bg_color #3B82F6" in read(os.path.join(g4, "gtk.css"))
        assert "accent_bg_color #3B82F6" in read(os.path.join(g4, "gtk-dark.css"))

        t.write_accent("custom-FF69B4", g4, SKEL)
        assert t.read_accent(g4) == "custom-FF69B4"

        bad_dir = os.path.join(tmp, "bad")
        try:
            t.write_accent("not-a-color", bad_dir, SKEL)
        except ValueError:
            pass
        else:
            raise AssertionError("expected ValueError for invalid accent")
        assert not os.path.exists(bad_dir)


def main():
    failed = 0
    for fn in TESTS:
        try:
            fn()
            print(f"ok    {fn.__name__}")
        except Exception as exc:  # noqa: BLE001 - a test runner
            import traceback
            failed += 1
            print(f"FAIL  {fn.__name__}: {type(exc).__name__}: {exc}")
            traceback.print_exc()
    print(f"{len(TESTS) - failed}/{len(TESTS)} passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
