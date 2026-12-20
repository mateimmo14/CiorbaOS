# SPDX-License-Identifier: PolyForm-Strict-1.0.0
import runpy
import tempfile
from pathlib import Path
from subprocess import CompletedProcess
from unittest.mock import patch

helper = Path(__file__).resolve().parents[1] / "overlay/usr/lib/ciorba/boot-status"
boot = runpy.run_path(str(helper))

state = """Id=systemd-udev-trigger.service
ActiveState=active
InactiveExitTimestampMonotonic=1000000
ActiveEnterTimestampMonotonic=1250000

Id=NetworkManager.service
ActiveState=activating
InactiveExitTimestampMonotonic=1500000
ActiveEnterTimestampMonotonic=0

Id=systemd-logind.service
ActiveState=failed
"""
assert boot["snapshot"](state, 2_500_000).splitlines() == [
    "Detectarea dispozitivelor  ·  0,2 s",
    "Pornirea rețelei  ·  În curs · 1,0 s",
    "Pregătirea autentificării  ·  Eșuat",
]
assert "În așteptare" in boot["snapshot"]("", 0)
assert boot["failed_unit"]("foo.service loaded failed failed", 'broken\n{"UNIT":"bar.service"}') == "bar.service"
assert boot["failed_unit"]("foo.service loaded failed failed", "") == "foo.service"
assert boot["failed_unit"]("", "") is None
assert boot["failure_message"]("NetworkManager.service").splitlines() == [
    "S-a ars ciorba!", "Pornire eșuată · Pornirea rețelei", "Esc pentru mesajele de pornire.",
]
assert "journalctl -b -p err" in boot["failure_message"](None, console=True)


def check_finish(events):
    def command(*args):
        return CompletedProcess(args, 0, events if args[0] == "journalctl" else "")

    with tempfile.TemporaryDirectory() as work:
        with patch.dict(boot["finish"].__globals__, FINISHED=Path(work) / "finished"):
            with patch.dict(boot["finish"].__globals__, command=command), patch("time.sleep") as delay:
                boot["finish"]()
                first = delay.call_count
                boot["finish"]()
                assert delay.call_count == first
                return first


assert check_finish("") == 0
assert check_finish('{"UNIT":"bar.service"}') == 1
print("Boot status timing, failure and recovery checks passed")
