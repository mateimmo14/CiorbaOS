#!/usr/bin/env python3
# SPDX-License-Identifier: PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: 2026 mateimmo14
"""Unit tests for the pure parts of build/ci/ui-shots.py (stdlib only; run: python3 tests/ui-shots-test.py).
Booting and driving a guest is only proven by CI (ui-shots.yml)."""
import datetime
import importlib.util
import os
import socket
import threading
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("ui_shots", os.path.join(HERE, "..", "build", "ci", "ui-shots.py"))
us = importlib.util.module_from_spec(spec)
spec.loader.exec_module(us)


class KeyTest(unittest.TestCase):
    def test_keys(self):
        self.assertEqual(us.keys_for("a-B 1.=/"),
                         ["a", "minus", "shift-b", "spc", "1", "dot", "equal", "slash"])

    def test_layout_dependent_characters_are_refused(self):
        for ch in "[];'\\`ș_|":
            with self.assertRaises(ValueError, msg=ch):
                us.key_for(ch)


class FrameTest(unittest.TestCase):
    def test_changed_fraction(self):
        black = (60, 60, bytes(60 * 60 * 3))
        half = (60, 60, bytes(60 * 30 * 3) + b"\xff" * (60 * 30 * 3))
        self.assertEqual(us.changed_fraction(black, black), 0.0)
        self.assertAlmostEqual(us.changed_fraction(black, half), 0.5)
        self.assertEqual(us.changed_fraction(black, (30, 30, bytes(30 * 30 * 3))), 1.0)

    def test_abs_value(self):
        self.assertEqual(us.abs_value(0, 1920), 0)
        self.assertEqual(us.abs_value(1919, 1920), 32767)
        self.assertEqual(us.abs_value(5000, 1920), 32767)


SERIAL = ["-serial", "file:/log"]


class CommandTest(unittest.TestCase):
    def test_amd64_display_and_disk(self):
        cmd = us.qemu_args(["qemu", "-smp", "2", "-vga", "std", *SERIAL], "amd64", 1920, 1080, "/q", "/s", "/d.qcow2")
        self.assertIn("VGA,edid=on,xres=1920,yres=1080,vgamem_mb=64", cmd)
        self.assertEqual(cmd[cmd.index("-vga") + 1], "none")
        self.assertEqual(cmd[cmd.index("-smp") + 1], "4")
        self.assertIn("usb-tablet", cmd)
        self.assertIn("file=/d.qcow2,if=virtio,format=qcow2", cmd)
        self.assertIn("socket,id=ser0,path=/s,server=on,wait=off,logfile=/log", cmd)
        self.assertEqual(cmd[cmd.index("-serial") + 1], "chardev:ser0")

    def test_arm64_display(self):
        cmd = us.qemu_args(["qemu", "-smp", "2", "-device", "virtio-gpu-pci", *SERIAL], "arm64", 1920, 1080, "/q", "/s")
        self.assertIn("virtio-gpu-pci,edid=on,xres=1920,yres=1080", cmd)


class ConsoleTest(unittest.TestCase):
    def test_run_returns_status_and_output(self):
        ours, guest = socket.socketpair()

        def answer():
            sent = b""
            while b"$?\n" not in sent:
                sent += guest.recv(100)
            # the echo of the command line must not be taken for the marker
            guest.sendall(sent + b"hello\r\n@@1 3\r\n")

        threading.Thread(target=answer, daemon=True).start()
        status, output = us.Console(ours).run("false", timeout=5)
        self.assertEqual(status, 3)
        self.assertTrue(output.endswith("hello"), output)

    def test_wait_times_out(self):
        ours, _guest = socket.socketpair()
        with self.assertRaises(RuntimeError):
            us.Console(ours).wait("never", 0.2)


class ResetTest(unittest.TestCase):
    """A scene only starts from a desktop that matches the reference picture."""
    empty = (60, 60, bytes(60 * 60 * 3))
    busy = (60, 60, b"\xff" * (60 * 60 * 3))

    def guest(self, frames):
        guest = us.Guest.__new__(us.Guest)
        guest.desktop, guest.reference, guest.keys = "polonic", self.empty, []
        guest.kill_apps = guest.park_pointer = lambda: None
        guest.shot = lambda *a: None
        guest.wait_stable = lambda timeout: frames.pop(0)
        guest.key = lambda name, pause=0: guest.keys.append(name)
        return guest

    def test_retries_until_the_desktop_is_empty(self):
        guest = self.guest([self.busy, self.empty])
        self.assertIs(guest.reset(), self.empty)
        self.assertEqual(guest.keys, ["esc"])

    def test_gives_up_without_ever_pressing_alt_f4(self):
        guest = self.guest([self.busy] * 4)
        with self.assertRaises(RuntimeError):
            guest.reset()
        self.assertEqual(set(guest.keys), {"esc"})


class ClockTest(unittest.TestCase):
    def test_outside_the_lunch_break(self):
        self.assertEqual(us.rtc_base(datetime.date(2026, 1, 2)), "2026-01-02T09:05:00")


class SceneTest(unittest.TestCase):
    def test_selection_keeps_the_order(self):
        self.assertEqual([n for n, _ in us.select_scenes("store, desktop")], ["desktop", "store"])
        with self.assertRaises(ValueError):
            us.select_scenes("nope")

    def test_installer_never_leaves_the_last_page(self):
        self.assertEqual(us.INSTALLER_PAGES[-1][1], [])
        self.assertEqual(us.SCENES[-1][0], "installer")

    def test_installer_types_only_safe_characters(self):
        for _, actions in us.INSTALLER_PAGES:
            for action in actions:
                self.assertIn(action[0], ("key", "type", "erase"))
                if action[0] == "type":
                    us.keys_for(action[1])

    def test_erase_tries_until_the_next_button_is_active(self):
        width, height = 1920, 1080

        def frame(colour):
            return (width, height, bytes(colour) * (width * height))

        class Fake:
            def __init__(self, hit):
                self.hit, self.clicks = hit, []

            def click(self, x, y):
                self.clicks.append((x, y))

            def frame(self):
                return frame((168, 59, 42) if self.hit in self.clicks else (235, 222, 204))

            def park_pointer(self):
                pass

        with mock.patch.object(us.time, "sleep"):
            guest = Fake((654, 312))
            us.choose_erase(guest)
            self.assertEqual(guest.clicks, [(654, 326), (654, 312)])
            with self.assertRaises(RuntimeError):
                us.choose_erase(Fake(None))

    def test_a_failed_scene_gets_one_more_try(self):
        guest = us.Guest.__new__(us.Guest)
        guest.desktop, guest.shot = "bors", lambda *a: None
        calls = []

        def flaky(g, desktop):
            calls.append(desktop)
            if len(calls) == 1:
                raise RuntimeError("lost click")

        self.assertEqual(us.run_scene(guest, "x", flaky), "ok   x (second try)")

        def broken(g, desktop):
            raise RuntimeError("no")

        self.assertEqual(us.run_scene(guest, "x", broken), "FAIL x: no")


if __name__ == "__main__":
    unittest.main(verbosity=2)
