# SPDX-License-Identifier: PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: 2026 mateimmo14
"""Pre-flight checks and system helpers for Actualizator CiorbaOS (stdlib only)."""
import os
import shutil

MIN_FREE_BYTES = 2 * 1024**3  # 2 GiB
RELEASE_ENV_PATH = "/usr/lib/ciorba/release.env"
REPO_HOST_MARKER = "os.ciorba.me/apt"
DEFAULT_KEYRING_PATH = "/usr/share/keyrings/ciorba.asc"


def format_gib_ro(num_bytes):
    """Format a byte count in GiB with Romanian decimal comma."""
    gib = max(0.0, float(num_bytes)) / (1024**3)
    return f"{gib:.1f} GiB".replace(".", ",")


def read_release_info(path=RELEASE_ENV_PATH):
    """Read OS_VERSION and OS_CODENAME from release.env if present."""
    info = {"version": "", "codename": "", "label": "CiorbaOS"}
    try:
        with open(path, encoding="utf-8") as f:
            fields = {}
            for line in f:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                fields[k.strip()] = v.strip().strip('"').strip("'")
    except OSError:
        return info

    version = fields.get("OS_VERSION", "")
    codename = fields.get("OS_CODENAME", "")
    info["version"] = version
    info["codename"] = codename
    if version and codename:
        info["label"] = f"CiorbaOS {version} „{codename}”"
    elif version:
        info["label"] = f"CiorbaOS {version}"
    return info


def detect_free_bytes(path="/"):
    """Return free bytes on the filesystem containing path, or None on error."""
    try:
        return shutil.disk_usage(path).free
    except OSError:
        return None


def detect_on_ac(base="/sys/class/power_supply"):
    """Read online status on AC/Mains/ADP supplies.

    Returns True if any AC supply is online, False if AC supplies exist and none
    are online, or None on desktop systems without AC/Mains/ADP supplies.
    """
    try:
        entries = sorted(os.listdir(base))
    except OSError:
        return None

    states = []
    for name in entries:
        entry_dir = os.path.join(base, name)
        if not os.path.isdir(entry_dir):
            continue

        supply_type = ""
        type_path = os.path.join(entry_dir, "type")
        try:
            with open(type_path, encoding="utf-8") as f:
                supply_type = f.read().strip().lower()
        except OSError:
            pass

        if supply_type == "battery":
            continue

        upper_name = name.upper()
        is_ac = (
            supply_type == "mains"
            or upper_name.startswith(("AC", "ADP"))
            or "MAINS" in upper_name
        )
        if not is_ac:
            continue

        online_path = os.path.join(entry_dir, "online")
        try:
            with open(online_path, encoding="utf-8") as f:
                val = f.read().strip()
        except OSError:
            continue

        if val == "1":
            states.append(True)
        elif val == "0":
            states.append(False)

    if not states:
        return None
    return any(states)


def _stanzas_from_deb822(text):
    stanzas = []
    current = {}
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            if current:
                stanzas.append(current)
                current = {}
            continue
        if line.startswith("#"):
            continue
        if ":" in line:
            key, val = line.split(":", 1)
            current[key.strip().lower()] = val.strip()
    if current:
        stanzas.append(current)
    return stanzas


def detect_repo_present(
    sources_dir="/etc/apt/sources.list.d",
    sources_file="/etc/apt/sources.list",
    keyring_path=DEFAULT_KEYRING_PATH,
):
    """Return True if the signed CiorbaOS APT repository is configured."""
    candidate_files = []
    if sources_file and os.path.isfile(sources_file):
        candidate_files.append(sources_file)
    try:
        for name in sorted(os.listdir(sources_dir)):
            if name.endswith((".sources", ".list")):
                full = os.path.join(sources_dir, name)
                if os.path.isfile(full):
                    candidate_files.append(full)
    except OSError:
        pass

    for path in candidate_files:
        try:
            with open(path, encoding="utf-8") as f:
                content = f.read()
        except OSError:
            continue

        if path.endswith(".sources"):
            for stanza in _stanzas_from_deb822(content):
                if stanza.get("enabled", "yes").lower() in ("no", "false", "0"):
                    continue
                uris = stanza.get("uris", "")
                if REPO_HOST_MARKER not in uris:
                    continue
                signed_by = stanza.get("signed-by", "").strip()
                if signed_by:
                    if os.path.isfile(signed_by) and os.path.getsize(signed_by) > 0:
                        return True
                    if "BEGIN PGP PUBLIC KEY BLOCK" in signed_by:
                        return True
                elif keyring_path and os.path.isfile(keyring_path) and os.path.getsize(keyring_path) > 0:
                    return True
        else:
            for raw_line in content.splitlines():
                line = raw_line.strip()
                if not line or line.startswith("#"):
                    continue
                if REPO_HOST_MARKER in line:
                    if keyring_path and os.path.isfile(keyring_path) and os.path.getsize(keyring_path) > 0:
                        return True
                    if "signed-by=" in line:
                        return True
    return False


def detect_btrfs_root(mounts_path="/proc/mounts"):
    """Return True if / is mounted with the btrfs filesystem."""
    try:
        with open(mounts_path, encoding="utf-8") as f:
            for line in f:
                parts = line.split()
                if len(parts) >= 3 and parts[1] == "/" and parts[2] == "btrfs":
                    return True
    except OSError:
        pass
    return False


def preflight_checks(free_bytes=None, on_ac=None, repo_present=None, is_btrfs_root=None):
    """Run pre-flight checks before starting a system upgrade."""
    if free_bytes is None:
        free_bytes = detect_free_bytes("/")
    if on_ac is None:
        on_ac = detect_on_ac()
    if repo_present is None:
        repo_present = detect_repo_present()
    if is_btrfs_root is None:
        is_btrfs_root = detect_btrfs_root()

    checks = []

    if free_bytes is None:
        checks.append({
            "id": "free_space",
            "label": "Spațiu liber pe disc",
            "status": "fail",
            "detail": "Nu s-a putut verifica spațiul liber disponibil pe partiția rădăcină (/).",
        })
    elif free_bytes >= MIN_FREE_BYTES:
        checks.append({
            "id": "free_space",
            "label": "Spațiu liber pe disc",
            "status": "ok",
            "detail": f"{format_gib_ro(free_bytes)} disponibili pe / (minim necesar: 2,0 GiB).",
        })
    else:
        checks.append({
            "id": "free_space",
            "label": "Spațiu liber pe disc",
            "status": "fail",
            "detail": (
                f"Spațiu insuficient pe /: {format_gib_ro(free_bytes)} disponibili, "
                "sunt necesari cel puțin 2,0 GiB."
            ),
        })

    if on_ac is True:
        checks.append({
            "id": "ac_power",
            "label": "Alimentare electrică",
            "status": "ok",
            "detail": "Calculatorul este conectat la priză.",
        })
    elif on_ac is False:
        checks.append({
            "id": "ac_power",
            "label": "Alimentare electrică",
            "status": "warn",
            "detail": (
                "Calculatorul funcționează pe baterie. Este recomandat să conectezi "
                "alimentarea înainte de a începe actualizarea."
            ),
        })
    else:
        checks.append({
            "id": "ac_power",
            "label": "Alimentare electrică",
            "status": "ok",
            "detail": "Sistem desktop sau sursă de alimentare continuă (fără baterie detectată).",
        })

    if repo_present:
        checks.append({
            "id": "ciorba_repo",
            "label": "Depozit oficial CiorbaOS",
            "status": "ok",
            "detail": "Depozitul APT semnat CiorbaOS (os.ciorba.me/apt) este configurat.",
        })
    else:
        checks.append({
            "id": "ciorba_repo",
            "label": "Depozit oficial CiorbaOS",
            "status": "fail",
            "detail": (
                "Depozitul APT semnat CiorbaOS nu este configurat. Verifică existența "
                "fișierului /etc/apt/sources.list.d/ciorba.sources și a cheii de semnare."
            ),
        })

    if is_btrfs_root:
        checks.append({
            "id": "btrfs_snapshot",
            "label": "Instantaneu Btrfs",
            "status": "ok",
            "detail": (
                "Partiția rădăcină folosește Btrfs. Poți crea un instantaneu (snapshot) "
                "înainte de actualizare pentru a putea reveni la starea anterioară."
            ),
        })

    return checks


def can_proceed(checks):
    """Return True if and only if no pre-flight check has status 'fail'."""
    return all(check.get("status") != "fail" for check in checks)
