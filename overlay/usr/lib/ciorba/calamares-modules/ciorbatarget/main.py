# SPDX-License-Identifier: PolyForm-Strict-1.0.0
"""Check the actual target, not the size of the VM's whole virtual disk."""
import os
from pathlib import Path
import tempfile

import libcalamares


def pretty_name():
    return "Se verifică partiția de sistem"


def run():
    target = libcalamares.globalstorage.value("rootMountPoint")
    title = "Nu se poate copia sistemul"
    if not target or os.path.realpath(target) == "/" or not os.path.ismount(target):
        parts = libcalamares.globalstorage.value("partitions")
        libcalamares.utils.warning(
            f"ciorbatarget: root not mounted (rootMountPoint={target!r}, partitions={parts!r})"
        )
        return title, "Partiția rădăcină (/) nu este montată. Verifică partițiile alese."
    if Path("/usr/share/ciorba/raspi5/config.txt").is_file() and not os.path.ismount(
        Path(target) / "boot/firmware"
    ):
        return title, (
            "Partiția de pornire a Raspberry Pi nu este montată. "
            "Alege ștergerea cardului SD pentru a crea automat partițiile."
        )
    try:
        size = int(Path("/cdrom/casper/filesystem.size").read_text())
        stats = os.statvfs(target)
        free = stats.f_bavail * stats.f_frsize
        needed = size + 1024**3
        if free < needed:
            return title, (f"Pe partiția / sunt liberi {free / 1024**3:.1f} GiB. "
                           f"Sunt necesari cel puțin {needed / 1024**3:.1f} GiB pentru copiere și configurare.")
        with tempfile.TemporaryFile(dir=target) as probe:
            probe.write(bytes(4096))
            probe.flush()
            os.fsync(probe.fileno())
    except (OSError, ValueError) as error:
        return title, f"Verifică imaginea de instalare și discul de destinație. Detalii: {error}"
