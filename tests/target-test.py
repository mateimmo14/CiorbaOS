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
