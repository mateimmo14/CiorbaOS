# SPDX-License-Identifier: PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: 2026 mateimmo14
"""Helpers for inspecting and integrating .deb and .AppImage packages (stdlib only)."""
import hashlib
import os
from pathlib import Path
import re
import shutil

_CONTROL_FIELD_RE = re.compile(r"^([A-Za-z0-9][A-Za-z0-9-]*)\s*:\s*(.*)$")
_INFO_FIELD_RE = re.compile(r"^ ([A-Z][A-Za-z0-9-]*):\s*(.*)$")
_EXEC_NEEDS_QUOTES_RE = re.compile(r'[\s"\'\\$`;&|<>()*?#~=]')


def detect_package_kind(path):
    """Return 'deb', 'appimage', or None based on filename or magic bytes."""
    if not path:
        return None
    p = Path(path)
    try:
        if p.exists() and p.is_dir():
            return None
    except OSError:
        return None

    name = p.name.lower()
    if name.endswith(".deb"):
        return "deb"
    if name.endswith(".appimage"):
        return "appimage"

    try:
        if p.is_file():
            with p.open("rb") as fh:
                head = fh.read(16)
            if head.startswith(b"!<arch>\n"):
                return "deb"
            if head.startswith(b"\x7fELF") and head[8:11] == b"AI\x02":
                return "appimage"
    except OSError:
        pass
    return None


def _normalize_deb_lines(raw_text):
    lines = (raw_text or "").splitlines()
    has_unindented = any(_CONTROL_FIELD_RE.match(line) for line in lines)
    if has_unindented:
        return lines

    for idx, line in enumerate(lines):
        if _INFO_FIELD_RE.match(line):
            return [ln[1:] if ln.startswith(" ") else ln for ln in lines[idx:]]
    return lines


def parse_deb_info(raw_text):
    """Parse `dpkg-deb --field` or `dpkg-deb --info` text into package metadata fields."""
    result = {
        "package": "",
        "version": "",
        "architecture": "",
        "installed_size": "",
        "description": "",
    }
    if not raw_text:
        return result

    lines = _normalize_deb_lines(raw_text)
    current_key = None
    desc_lines = []

    for line in lines:
        if not line.strip() and current_key is None:
            continue
        if line.startswith((" ", "\t")):
            if current_key == "description":
                cont = line[1:] if line.startswith(" ") else line.lstrip()
                if cont.strip() == ".":
                    desc_lines.append("")
                else:
                    desc_lines.append(cont.rstrip())
            continue

        match = _CONTROL_FIELD_RE.match(line)
        if not match:
            current_key = None
            continue

        key = match.group(1).lower().replace("-", "_")
        val = match.group(2).strip()
        current_key = key
        if key == "description":
            desc_lines = [val] if val else []
        elif key in result:
            result[key] = val

    result["description"] = "\n".join(desc_lines).strip()
    return result


def appimage_slug(filename):
    """Return a safe lowercase slug matching [a-z0-9-]+ from an AppImage filename."""
    name = Path(str(filename or "")).name
    if name.lower().endswith(".appimage"):
        stem = name[:-len(".appimage")]
    else:
        stem = name
    slug = re.sub(r"[^a-z0-9]+", "-", stem.lower()).strip("-")
    return slug or "app"


def file_sha256(path):
    """Compute the lowercase hex SHA-256 digest of a file."""
    digest = hashlib.sha256()
    with open(path, "rb") as fh:
        while True:
            chunk = fh.read(1048576)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest()


def _clean_desktop_value(value):
    return re.sub(r"[\r\n\x00]+", " ", str(value or "")).strip()


def _format_desktop_exec(exec_path):
    clean = _clean_desktop_value(exec_path).replace("%", "%%")
    if not clean:
        return ""
    if _EXEC_NEEDS_QUOTES_RE.search(clean):
        escaped = (
            clean.replace("\\", "\\\\")
            .replace('"', '\\"')
            .replace("$", "\\$")
            .replace("`", "\\`")
        )
        return f'"{escaped}"'
    return clean


def build_appimage_desktop(name, exec_path, icon="application-x-executable"):
    """Build a valid freedesktop .desktop file string for an AppImage."""
    safe_name = _clean_desktop_value(name) or "AppImage"
    safe_exec = _format_desktop_exec(exec_path)
    safe_icon = _clean_desktop_value(icon) or "application-x-executable"
    return (
        "[Desktop Entry]\n"
        "Type=Application\n"
        f"Name={safe_name}\n"
        f"Exec={safe_exec}\n"
        f"Icon={safe_icon}\n"
        "Terminal=false\n"
        "Categories=Utility;\n"
        "StartupNotify=true\n"
    )


def _default_desktop_dir():
    xdg_data = os.environ.get("XDG_DATA_HOME")
    if xdg_data and os.path.isabs(xdg_data):
        return Path(xdg_data) / "applications"
    return Path.home() / ".local" / "share" / "applications"


def integrate_appimage(src_path, apps_dir=None, desktop_dir=None):
    """Copy an AppImage into ~/Applications, mark it executable, and create a .desktop entry."""
    src = Path(src_path)
    if not src.is_file():
        raise FileNotFoundError(f"Fișierul AppImage nu există: {src}")

    target_apps = Path.home() / "Applications" if apps_dir is None else Path(apps_dir)
    target_desktop = _default_desktop_dir() if desktop_dir is None else Path(desktop_dir)

    target_apps.mkdir(parents=True, exist_ok=True)
    target_desktop.mkdir(parents=True, exist_ok=True)

    slug = appimage_slug(src.name)
    dest_bin = target_apps / src.name
    if src.resolve() != dest_bin.resolve():
        shutil.copy2(src, dest_bin)
    os.chmod(dest_bin, 0o755)

    display_name = src.name
    if display_name.lower().endswith(".appimage"):
        display_name = display_name[:-len(".appimage")]
    display_name = _clean_desktop_value(display_name) or slug

    desktop_file = target_desktop / f"ciorba-appimage-{slug}.desktop"
    desktop_file.write_text(
        build_appimage_desktop(display_name, str(dest_bin)),
        encoding="utf-8",
    )
    return str(dest_bin), str(desktop_file)
