# SPDX-License-Identifier: PolyForm-Strict-1.0.0
import runpy
import tempfile
from pathlib import Path
from unittest.mock import Mock, patch

module = Path(__file__).resolve().parents[1] / "overlay/usr/lib/ciorba/calamares-modules/ciorbatarget/main.py"
cal = Mock()
with patch.dict("sys.modules", libcalamares=cal), tempfile.TemporaryDirectory() as target:
    check = runpy.run_path(str(module))["run"]
    cal.globalstorage.value.return_value = target
    assert "montată" in check()[1]
    with patch("os.path.ismount", return_value=True), patch.object(Path, "read_text", return_value="1024"), \
            patch("os.statvfs", return_value=Mock(f_bavail=0, f_frsize=4096)) as disk:
        assert "GiB" in check()[1]
        disk.return_value.f_bavail = 10**7
        assert check() is None
        with patch("os.fsync", side_effect=OSError("I/O error")):
            assert "I/O error" in check()[1]
    with patch.object(Path, "is_file", return_value=True), patch("os.path.ismount", side_effect=[True, False]):
        assert "Partiția de pornire a Raspberry Pi" in check()[1]
print("Target guard passed")

import yaml  # noqa: E402

partition_conf = Path(__file__).resolve().parents[1] / "overlay/etc/calamares/modules/partition.conf"
cfg = yaml.safe_load(partition_conf.read_text(encoding="utf-8"))
assert cfg.get("enableLuksAutomatedPartitioning") is True, (
    f"partition.conf must set enableLuksAutomatedPartitioning: true, got {cfg.get('enableLuksAutomatedPartitioning')!r}"
)
layout = cfg.get("partitionLayout")
assert isinstance(layout, list) and layout, "partition.conf must define a non-empty partitionLayout"
root_entries = [entry for entry in layout if isinstance(entry, dict) and entry.get("mountPoint") == "/"]
assert len(root_entries) == 1, f"expected one / entry in partitionLayout, got {root_entries!r}"
root_entry = root_entries[0]
assert isinstance(root_entry.get("name"), str) and root_entry["name"].strip(), "root entry needs a non-empty name"
assert root_entry.get("size") == "100%", f"unexpected root size: {root_entry.get('size')!r}"
assert root_entry.get("filesystem") == "unknown", f"unexpected root filesystem: {root_entry.get('filesystem')!r}"
assert root_entry.get("onlyPresentWithEncryption") is False, (
    f"root entry must set onlyPresentWithEncryption: false, got {root_entry.get('onlyPresentWithEncryption')!r}"
)
print("Partition layout regression check passed")

import subprocess  # noqa: E402
import sys  # noqa: E402

repo = Path(__file__).resolve().parents[1]
patch_script = repo / "build/chroot/patch-calamares-bootloader.py"
snippet = '''import os
import libcalamares


def get_disk_id(device_name, efi):
    by_id_path = "/dev/disk/by-id"

    if efi:
        partitions = libcalamares.globalstorage.value("partitions")
        device_name = None

        for partition in partitions:
            if "/boot/efi" in partition["mountPoint"]:
                device_name = partition["device"]
                break

    device_path = os.path.realpath(device_name)

    for entry in os.listdir(by_id_path):
        full_entry_path = os.path.join(by_id_path, entry)
        if os.path.realpath(full_entry_path) == device_path:
            return full_entry_path

    return None


def set_grub_debconf_config(device_name, efi=False):
    dev_id_path = get_disk_id(device_name, efi=efi)
    if not dev_id_path:
        return None
    return dev_id_path
'''

with tempfile.TemporaryDirectory() as tmpdir:
    sample = Path(tmpdir) / "main.py"
    sample.write_text(snippet, encoding="utf-8")
    res1 = subprocess.run([sys.executable, "-I", str(patch_script), str(sample)], capture_output=True, text=True, check=True)
    assert "patched" in res1.stdout, res1.stdout
    patched_text = sample.read_text(encoding="utf-8")
    res2 = subprocess.run([sys.executable, "-I", str(patch_script), str(sample)], capture_output=True, text=True, check=True)
    assert "already patched" in res2.stdout, res2.stdout
    assert sample.read_text(encoding="utf-8") == patched_text

    with patch.dict("sys.modules", libcalamares=Mock()):
        get_disk_id = runpy.run_path(str(sample))["get_disk_id"]
        with patch("os.path.isdir", return_value=False):
            assert get_disk_id("/dev/sda1", False) is None
        assert get_disk_id(None, False) is None

customize_sh = (repo / "build/stages/40-customize.sh").read_text(encoding="utf-8")
setup_sh = (repo / "build/chroot/setup.sh").read_text(encoding="utf-8")
assert "patch-calamares-bootloader.py" in customize_sh
assert "patch-calamares-bootloader.py" in setup_sh
print("Bootloader /dev/disk/by-id patch test passed")
