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
print("Target guard passed")

import yaml  # noqa: E402

partition_conf = Path(__file__).resolve().parents[1] / "overlay/etc/calamares/modules/partition.conf"
cfg = yaml.safe_load(partition_conf.read_text(encoding="utf-8"))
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
