#!/usr/bin/env python3
# SPDX-License-Identifier: PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: 2026 mateimmo14
"""Unit tests for build/ci/boot-test.py (stdlib only; run: python3 tests/boot-test-test.py).

Covers the success and failure patterns on sample serial logs, the near-black frame check on synthetic
frames, the default guest memory, and the --memory option. It cannot prove that a real machine boots:
that needs CI (build-iso.yml boot tests, install-test.yml)."""
import importlib.util
import os
import subprocess
import sys
import tempfile
import unittest
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "..", "build", "ci", "boot-test.py")


def load_boot_test():
    spec = importlib.util.spec_from_file_location("boot_test", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


bt = load_boot_test()

# ---- sample serial logs (shaped like systemd output on the live system) ----

GDM_OK = """\
[  OK  ] Started Ubuntu Snappy (?)
[  OK  ] Started Cups Scheduler.
[  OK  ] Started GNOME Display Manager.
[  OK  ] Reached target Graphical Interface.
"""

LIGHTDM_OK = """\
[  OK  ] Started Light Display Manager.
[  OK  ] Reached target Graphical Interface.
"""

LIGHTDM_FAILED = """\
[  OK  ] Started Hardware Monitor.
lightdm.service: Failed with result 'exit-code'.
[FAILED] Failed to start Light Display Manager.
"""

LIGHTDM_FAILED_STATUS_ONLY = """\
[  OK  ] Started Hardware Monitor.
lightdm.service: Failed with result 'signal'.
"""

GDM_FAILED = """\
gdm.service: Failed with result 'exit-code'.
[FAILED] Failed to start GNOME Display Manager.
"""

SDDM_OK = """\
[  OK  ] Started Simple Desktop Display Manager.
[  OK  ] Reached target Graphical Interface.
"""

SDDM_FAILED = """\
sddm.service: Failed with result 'exit-code'.
"""

CUPS_FAILED_STILL_OK = """\
[  OK  ] Started Light Display Manager.
[  OK  ] Reached target Graphical Interface.
cups.service: Failed with result 'exit-code'.
[FAILED] Failed to start CUPS Scheduler.
bluetooth.service: Failed with result 'exit-code'.
"""

KERNEL_PANIC = """\
[    3.120001] Kernel panic - not syncing: VFS: Unable to mount root fs
[    3.120010] Rebooting in 10 seconds..
"""


def png_frame(path):
    """(w, h, rgb) of a PNG made by write_png (RGB, no row filters)."""
    with open(path, "rb") as f:
        data = f.read()
    w, h = int.from_bytes(data[16:20], "big"), int.from_bytes(data[20:24], "big")
    pos, body = 8, b""
    while pos < len(data):
        size, tag = int.from_bytes(data[pos:pos + 4], "big"), data[pos + 4:pos + 8]
        if tag == b"IDAT":
            body += data[pos + 8:pos + 8 + size]
        pos += size + 12
    raw = zlib.decompress(body)
    rows = [raw[y * (w * 3 + 1):(y + 1) * (w * 3 + 1)] for y in range(h)]
    assert not any(row[0] for row in rows), "filtered PNG"
    return w, h, b"".join(row[1:] for row in rows)


def solid_frame(w, h, rgb):
    return w, h, bytes(rgb) * (w * h)


def dark_wallpaper_with_bright_panel(w, h):
    """A dark brown wallpaper (#2B1810) with a bright 6 % top panel: a normal desktop, not black."""
    px = bytearray(b"\x2b\x18\x10" * (w * h))
    panel_rows = max(1, h * 6 // 100)
    for i in range(panel_rows * w):
        px[i * 3:i * 3 + 3] = b"\xf0\xf0\xf0"
    return w, h, bytes(px)


def normal_desktop(w, h):
    """A light-grey desktop with a dark panel and a mid-tone window: nothing close to black."""
    px = bytearray(b"\x9a\x9a\x9a" * (w * h))
    for y in range(h):
        for x in range(w):
            i = (y * w + x) * 3
            if y < h // 25:
                px[i:i + 3] = b"\x20\x20\x20"
            elif w // 4 <= x < w * 3 // 4 and h // 4 <= y < h * 3 // 4:
                px[i:i + 3] = b"\xf4\xf1\xe8"
    return w, h, bytes(px)


class SerialLogTests(unittest.TestCase):
    def test_success_gdm(self):
        self.assertIsNone(bt.serial_fatal(GDM_OK))
        self.assertTrue(bt.SUCCESS.search(GDM_OK))

    def test_success_lightdm(self):
        self.assertIsNone(bt.serial_fatal(LIGHTDM_OK))
        self.assertTrue(bt.SUCCESS.search(LIGHTDM_OK))

    def test_success_sddm(self):
        self.assertIsNone(bt.serial_fatal(SDDM_OK))
        self.assertTrue(bt.SUCCESS.search(SDDM_OK))

    def test_graphical_target_alone_is_success(self):
        self.assertTrue(bt.SUCCESS.search("[  OK  ] Reached target Graphical Interface."))

    def test_lightdm_failed_is_fatal(self):
        reason = bt.serial_fatal(LIGHTDM_FAILED)
        self.assertIsNotNone(reason)
        self.assertIn("login manager failed", reason)
        self.assertIn("lightdm.service: Failed", reason)

    def test_lightdm_failed_status_line_only_is_fatal(self):
        self.assertIsNotNone(bt.serial_fatal(LIGHTDM_FAILED_STATUS_ONLY))

    def test_gdm_failed_is_fatal(self):
        self.assertIsNotNone(bt.serial_fatal(GDM_FAILED))

    def test_sddm_failed_is_fatal(self):
        self.assertIsNotNone(bt.serial_fatal(SDDM_FAILED))

    def test_cups_and_bluetooth_failed_are_not_fatal(self):
        # Optional units print "Failed" too; they must not fail an otherwise good Polonic boot.
        self.assertIsNone(bt.serial_fatal(CUPS_FAILED_STILL_OK))
        self.assertTrue(bt.SUCCESS.search(CUPS_FAILED_STILL_OK))

    def test_kernel_panic_is_fatal(self):
        reason = bt.serial_fatal(KERNEL_PANIC)
        self.assertIsNotNone(reason)
        self.assertIn("Kernel panic", reason)

    def test_warning_pattern_is_not_fatal(self):
        text = "Dependency failed for Mount point for VMware shares.\n"
        self.assertIsNone(bt.serial_fatal(text))
        self.assertTrue(bt.WARNING.search(text))


class FrameTests(unittest.TestCase):
    W, H = 320, 180

    def test_black_frame_is_near_black(self):
        self.assertTrue(bt.near_black(*solid_frame(self.W, self.H, (0, 0, 0))))

    def test_almost_black_frame_with_small_text_is_near_black(self):
        w, h, rgb = solid_frame(self.W, self.H, (0, 0, 0))
        rgb = bytearray(rgb)
        for i in range(0, 2 * self.W * 3):            # two bright rows: about 1 % of the frame
            rgb[i] = 255
        self.assertTrue(bt.near_black(w, h, bytes(rgb)))

    def test_dark_wallpaper_with_bright_panel_is_not_black(self):
        self.assertFalse(bt.near_black(*dark_wallpaper_with_bright_panel(self.W, self.H)))

    def test_normal_desktop_is_not_black(self):
        self.assertFalse(bt.near_black(*normal_desktop(self.W, self.H)))

    def test_plain_dark_grey_half_drawn_desktop_is_not_black(self):
        # a bare dark-grey desktop before the wallpaper loads (#303030): dark, but not near-black
        self.assertFalse(bt.near_black(*solid_frame(self.W, self.H, (0x30, 0x30, 0x30))))

    def test_short_or_empty_data_is_not_black(self):
        self.assertFalse(bt.near_black(self.W, self.H, b"\x00" * 10))
        self.assertFalse(bt.near_black(0, 0, b""))

    def test_load_frame_round_trip_and_partial_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            w, h, rgb = normal_desktop(self.W, self.H)
            good = os.path.join(tmp, "good.ppm")
            with open(good, "wb") as f:
                f.write(b"P6\n%d %d\n255\n" % (w, h) + rgb)
            loaded = bt.load_frame(good)
            self.assertIsNotNone(loaded)
            self.assertEqual(loaded[:2], (w, h))
            self.assertEqual(loaded[2], rgb)

            partial = os.path.join(tmp, "partial.ppm")
            with open(partial, "wb") as f:
                f.write(b"P6\n%d %d\n255\n" % (w, h) + rgb[:1000])
            self.assertIsNone(bt.load_frame(partial))
            self.assertIsNone(bt.load_frame(os.path.join(tmp, "missing.ppm")))


class PolonicLookTests(unittest.TestCase):
    """Real CI screenshots, every 8th pixel: tests/fixtures/polonic-*.png."""

    def problem(self, name, polonic=True):
        return bt.frame_problem(png_frame(os.path.join(HERE, "fixtures", name + ".png")), polonic)

    def test_stock_desktop_fails(self):
        self.assertIn("not our look", self.problem("polonic-stock-desktop"))

    def test_stock_desktop_half_covered_by_a_window_fails(self):
        self.assertIn("not our look", self.problem("polonic-stock-window"))

    def test_our_desktop_passes(self):
        self.assertIsNone(self.problem("polonic-ours-desktop"))
        self.assertIsNone(self.problem("polonic-ours-window"))

    def test_light_panel_under_our_wallpaper_fails(self):
        w, h, rgb = png_frame(os.path.join(HERE, "fixtures", "polonic-ours-desktop.png"))
        panel = h * 36 // 800
        rgb = rgb[:(h - panel) * w * 3] + b"\xf6\xf5\xf4" * (panel * w)
        self.assertIn("panel is light", bt.frame_problem((w, h, rgb), True))

    def test_bors_is_not_checked_for_the_polonic_look(self):
        self.assertIsNone(self.problem("polonic-stock-desktop", polonic=False))

    def test_black_fails_on_both(self):
        for polonic in (True, False):
            self.assertIn("near-black", bt.frame_problem(solid_frame(320, 180, (0, 0, 0)), polonic))


class MemoryTests(unittest.TestCase):
    def _mem_value(self, cmd):
        return cmd[cmd.index("-m") + 1]

    def test_default_memory_is_todays_value(self):
        self.assertEqual(bt.DEFAULT_MEMORY_MB, 4096)

    def test_default_command_uses_4096(self):
        with tempfile.TemporaryDirectory() as tmp:
            cmd, _ = bt.qemu_cmd("x.iso", "bios", tmp, os.path.join(tmp, "s.log"), os.path.join(tmp, "m.sock"))
            self.assertEqual(self._mem_value(cmd), "4096")

    def test_polonic_2048_command(self):
        with tempfile.TemporaryDirectory() as tmp:
            cmd, _ = bt.qemu_cmd("x.iso", "bios", tmp, os.path.join(tmp, "s.log"), os.path.join(tmp, "m.sock"),
                                 memory=2048)
            self.assertEqual(self._mem_value(cmd), "2048")

    def test_memory_below_minimum_is_rejected(self):
        res = subprocess.run(
            [sys.executable, "-I", SCRIPT, "x.iso", "--mode", "bios", "--out", tempfile.gettempdir(), "--memory", "100"],
            capture_output=True, text=True,
        )
        self.assertEqual(res.returncode, 2)
        self.assertIn("--memory", res.stderr)


if __name__ == "__main__":
    unittest.main(verbosity=2)
