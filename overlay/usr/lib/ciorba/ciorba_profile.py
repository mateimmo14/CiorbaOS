# SPDX-License-Identifier: PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: 2026 mateimmo14
"""Pachet la pachet — `.ciorba` profile export/import for CiorbaOS (stdlib only).

Serializes and applies a user's CiorbaOS setup (look, accent, layout, dock,
Bors Desktop settings, wallpaper, and installed Flatpak/APT app lists) without
requiring `gi` in pure functions so unit tests run cleanly without a display.
"""
from datetime import datetime, timezone
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

try:
    import ciorba_theme
except ImportError:
    ciorba_theme = None

PROFILE_FORMAT = "ciorba-profile"
PROFILE_VERSION = 1
MAX_PROFILE_BYTES = 5 * 1024 * 1024

VALID_LAYOUTS = ("clasic", "traditional", "compact")
VALID_ACCENTS = ("tomato", "parsley", "lemon", "beet")
DEFAULT_ACCENT = "tomato"

ACCENT_HEXES = {
    "tomato": "#e2552b",
    "parsley": "#5b9a3c",
    "lemon": "#f2c14e",
    "beet": "#a8366e",
}
HEX_TO_ACCENT = {v.lower(): k for k, v in ACCENT_HEXES.items()}

LAYOUT_PRESETS = {
    "clasic": {
        "dock-position": "BOTTOM",
        "extend-height": False,
        "dock-fixed": True,
        "intellihide": False,
        "dash-max-icon-size": 48,
        "show-apps-at-top": False,
    },
    "traditional": {
        "dock-position": "BOTTOM",
        "extend-height": True,
        "dock-fixed": True,
        "intellihide": False,
        "dash-max-icon-size": 40,
        "show-apps-at-top": True,
    },
    "compact": {
        "dock-position": "LEFT",
        "extend-height": True,
        "dock-fixed": True,
        "intellihide": False,
        "dash-max-icon-size": 36,
        "show-apps-at-top": False,
    },
}

INTERFACE_KEY_TYPES = {
    "color-scheme": "s",
    "gtk-theme": "s",
    "icon-theme": "s",
    "enable-animations": "b",
    "clock-show-weekday": "b",
    "show-battery-percentage": "b",
    "enable-hot-corners": "b",
}

DOCK_KEY_TYPES = {
    "dock-position": "s",
    "dash-max-icon-size": "i",
    "dock-fixed": "b",
    "intellihide": "b",
    "extend-height": "b",
    "show-trash": "b",
    "show-apps-at-top": "b",
    "animation-time": "d",
    "show-delay": "d",
    "hide-delay": "d",
}

BORS_KEY_TYPES = {
    "bors-search": "as",
    "weather-city": "s",
    "weather-panel": "b",
    "widget-clock": "b",
    "widget-weather": "b",
    "widget-recipe": "b",
    "widget-radio": "b",
    "screensaver-video": "s",
    "screensaver-enabled": "b",
    "boiling-animation": "b",
    "soup-events-enabled": "b",
    "lunch-break-enabled": "b",
    "break-reminder-enabled": "b",
    "break-minutes": "u",
    "auto-theme-enabled": "b",
    "day-starts-hour": "u",
    "night-starts-hour": "u",
    "accent-color": "s",
    "app-grid-animations": "b",
    "animation-speed": "d",
    "bors-clipboard": "as",
    "bors-cheatsheet": "as",
    "bors-read-label": "as",
    "clipboard-history-enabled": "b",
    "caffeine-enabled": "b",
    "focus-mode-enabled": "b",
    "focus-start-timer": "b",
    "tiling-presets-enabled": "b",
    "theme-schedule-mode": "s",
    "desktop-layout": "s",
    "lite-mode-enabled": "b",
    "show-cpu-gauge": "b",
    "show-clipboard-panel": "b",
    "show-caffeine-menu": "b",
    "show-workspaces-menu": "b",
    "show-timer-menu": "b",
    "kitchen-calendar-enabled": "b",
    "show-screenshot-menu": "b",
    "vm-screensaver-override": "b",
}

BACKGROUND_KEY_TYPES = {
    "picture-uri": "s",
    "picture-uri-dark": "s",
    "picture-options": "s",
    "primary-color": "s",
}

_COLOR_SCHEMES = {"default", "prefer-dark", "prefer-light"}
_DOCK_POSITIONS = {"LEFT", "BOTTOM", "RIGHT", "TOP"}
_PICTURE_OPTIONS = {"none", "wallpaper", "centered", "scaled", "stretched", "zoom", "spanned"}
_SCREENSAVER_VIDEOS = {"maramures", "carpati"}
_SCHEDULE_MODES = {"day-night", "four-stage"}
_HEX_RE = re.compile(r"^#[0-9A-Fa-f]{6}$")
_CUSTOM_ACCENT_RE = re.compile(r"^(?:#|custom:#|custom-)([0-9A-Fa-f]{6})$", re.IGNORECASE)
_PKG_SAFE_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._+\-:]*$")
_CONTROL_CHARS_RE = re.compile(r"[\x00-\x1f\x7f]")

_BORS_COLLECT_KEYS = tuple(
    k for k in BORS_KEY_TYPES if k not in ("accent-color", "desktop-layout")
)


def _normalize_accent(value):
    if not isinstance(value, str):
        return None
    s = value.strip()
    if s in VALID_ACCENTS:
        return s
    m = _CUSTOM_ACCENT_RE.match(s)
    if m:
        return f"#{m.group(1).lower()}"
    return None


def _utc_now_iso():
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _valid_iso_timestamp(value):
    if not isinstance(value, str):
        return False
    s = value.strip()
    if not s:
        return False
    try:
        datetime.fromisoformat(s)
    except ValueError:
        return False
    return True


def _clean_str(value, max_len=512):
    if not isinstance(value, str) or len(value) > max_len:
        return None
    if _CONTROL_CHARS_RE.search(value):
        return None
    return value


def sanitize_package_name(name):
    """Return sanitized package name or Flatpak app ID, or None if invalid/unsafe."""
    if not isinstance(name, str):
        return None
    cleaned = name.strip()
    if not cleaned or len(cleaned) > 256:
        return None
    if cleaned.endswith("-") or ".." in cleaned:
        return None
    if not _PKG_SAFE_RE.match(cleaned):
        return None
    return cleaned


def _sanitize_app_list(items, label):
    if not isinstance(items, list):
        return False, f"apps.{label} must be a list."
    out = []
    seen = set()
    for item in items:
        pkg = sanitize_package_name(item)
        if pkg is not None and pkg not in seen:
            seen.add(pkg)
            out.append(pkg)
    return True, out


def _validate_typed_value(section, key, val, expected_type):
    if expected_type == "b":
        if type(val) is not bool:
            return False, f"{section}.{key} must be a boolean."
        return True, val

    if expected_type in ("i", "u"):
        if type(val) is not int:
            return False, f"{section}.{key} must be an integer."
        if expected_type == "u" and val < 0:
            return False, f"{section}.{key} must be non-negative."
        if section == "dock" and key == "dash-max-icon-size" and not (16 <= val <= 128):
            return False, "dock.dash-max-icon-size must be between 16 and 128."
        if section == "bors":
            if key == "break-minutes" and not (10 <= val <= 180):
                return False, "bors.break-minutes must be between 10 and 180."
            if key in ("day-starts-hour", "night-starts-hour") and not (0 <= val <= 23):
                return False, f"bors.{key} must be between 0 and 23."
        return True, val

    if expected_type == "d":
        if type(val) not in (int, float) or not math.isfinite(val):
            return False, f"{section}.{key} must be a finite number."
        fval = float(val)
        if section == "bors" and key == "animation-speed" and not (0.5 <= fval <= 2.0):
            return False, "bors.animation-speed must be between 0.5 and 2.0."
        if section == "dock" and key in ("animation-time", "show-delay", "hide-delay") and not (0.0 <= fval <= 10.0):
            return False, f"dock.{key} must be between 0.0 and 10.0."
        return True, fval

    if expected_type == "s":
        sval = _clean_str(val)
        if sval is None:
            return False, f"{section}.{key} must be a valid string."
        if section == "look":
            if key == "color-scheme" and sval not in _COLOR_SCHEMES:
                return False, f"look.color-scheme invalid: {sval!r}."
            if key in ("gtk-theme", "icon-theme") and not sval.strip():
                return False, f"look.{key} must not be empty."
        elif section == "dock":
            if key == "dock-position" and sval not in _DOCK_POSITIONS:
                return False, f"dock.dock-position invalid: {sval!r}."
        elif section == "bors":
            if key == "screensaver-video" and sval not in _SCREENSAVER_VIDEOS:
                return False, f"bors.screensaver-video invalid: {sval!r}."
            if key == "theme-schedule-mode" and sval not in _SCHEDULE_MODES:
                return False, f"bors.theme-schedule-mode invalid: {sval!r}."
            if key == "desktop-layout" and sval not in VALID_LAYOUTS:
                return False, f"bors.desktop-layout invalid: {sval!r}."
            if key == "accent-color":
                if not _HEX_RE.match(sval):
                    return False, f"bors.accent-color must be #rrggbb: {sval!r}."
                sval = sval.lower()
            if key == "weather-city" and not sval.strip():
                return False, "bors.weather-city must not be empty."
        elif section == "wallpaper":
            if key in ("picture-uri", "picture-uri-dark"):
                if sval == "":
                    return True, ""
                if sval.startswith("/"):
                    if ".." in sval.split("/"):
                        return False, f"wallpaper.{key} path traversal is not allowed."
                    sval = Path(sval).as_uri()
                elif sval.startswith("file://"):
                    if ".." in sval.split("/"):
                        return False, f"wallpaper.{key} path traversal is not allowed."
                else:
                    return False, f"wallpaper.{key} must be a file:// URI or absolute path."
            elif key == "picture-options" and sval not in _PICTURE_OPTIONS:
                return False, f"wallpaper.picture-options invalid: {sval!r}."
            elif key == "primary-color" and not _HEX_RE.match(sval):
                return False, f"wallpaper.primary-color must be #rrggbb: {sval!r}."
        return True, sval

    if expected_type == "as":
        if not isinstance(val, list):
            return False, f"{section}.{key} must be a list of strings."
        out = []
        for elem in val:
            celem = _clean_str(elem, max_len=256)
            if celem is None:
                return False, f"{section}.{key} elements must be valid strings."
            out.append(celem)
        return True, out

    return False, f"Unsupported schema type for {section}.{key}."


def _validate_section(obj, section_name, key_types):
    raw = obj.get(section_name, {})
    if not isinstance(raw, dict):
        return False, f"{section_name} must be a dict."
    cleaned = {}
    for key, val in raw.items():
        if key not in key_types:
            continue
        ok, res = _validate_typed_value(section_name, key, val, key_types[key])
        if not ok:
            return False, res
        cleaned[key] = res
    return True, cleaned


def validate_profile(obj):
    """Validate and sanitize a `.ciorba` profile object.

    Returns `(True, cleaned_dict)` or `(False, error_message)`.
    """
    if not isinstance(obj, dict):
        return False, "Profile must be a JSON object."

    if obj.get("format") != PROFILE_FORMAT:
        return False, f"Invalid format: expected {PROFILE_FORMAT!r}."

    version = obj.get("version")
    if type(version) is not int or version != PROFILE_VERSION:
        return False, f"Unsupported version: expected {PROFILE_VERSION}."

    if "exported_at" in obj:
        if not _valid_iso_timestamp(obj["exported_at"]):
            return False, "exported_at must be a valid ISO-8601 timestamp."
        exported_at = obj["exported_at"].strip()
    else:
        exported_at = _utc_now_iso()

    layout = obj.get("layout")
    if not isinstance(layout, str) or layout not in VALID_LAYOUTS:
        return False, f"Invalid layout {layout!r}; must be one of {VALID_LAYOUTS}."

    raw_accent = obj.get("accent", DEFAULT_ACCENT)
    accent = _normalize_accent(raw_accent)
    if accent is None:
        return False, f"Invalid accent {raw_accent!r}; must be one of {VALID_ACCENTS} or #rrggbb."

    ok, look_res = _validate_section(obj, "look", INTERFACE_KEY_TYPES)
    if not ok:
        return False, look_res

    ok, dock_res = _validate_section(obj, "dock", DOCK_KEY_TYPES)
    if not ok:
        return False, dock_res

    ok, bors_res = _validate_section(obj, "bors", BORS_KEY_TYPES)
    if not ok:
        return False, bors_res

    ok, wallpaper_res = _validate_section(obj, "wallpaper", BACKGROUND_KEY_TYPES)
    if not ok:
        return False, wallpaper_res

    raw_apps = obj.get("apps", {})
    if not isinstance(raw_apps, dict):
        return False, "apps must be a dict."
    ok, flatpaks = _sanitize_app_list(raw_apps.get("flatpak", []), "flatpak")
    if not ok:
        return False, flatpaks
    ok, apts = _sanitize_app_list(raw_apps.get("apt", []), "apt")
    if not ok:
        return False, apts

    cleaned = {
        "format": PROFILE_FORMAT,
        "version": PROFILE_VERSION,
        "exported_at": exported_at,
        "look": look_res,
        "accent": accent,
        "layout": layout,
        "dock": dock_res,
        "bors": bors_res,
        "wallpaper": wallpaper_res,
        "apps": {
            "flatpak": flatpaks,
            "apt": apts,
        },
    }
    return True, cleaned


def build_profile(data):
    """Validate and build a canonical JSON-serializable `.ciorba` profile dict."""
    if not isinstance(data, dict):
        raise ValueError("Profile data must be a dict.")

    candidate = {
        "format": data["format"] if "format" in data else PROFILE_FORMAT,
        "version": data["version"] if "version" in data else PROFILE_VERSION,
        "exported_at": data["exported_at"] if "exported_at" in data else _utc_now_iso(),
        "look": data["look"] if "look" in data else {},
        "accent": data["accent"] if "accent" in data else DEFAULT_ACCENT,
        "layout": data["layout"] if "layout" in data else "clasic",
        "dock": data["dock"] if "dock" in data else {},
        "bors": data["bors"] if "bors" in data else {},
        "wallpaper": data["wallpaper"] if "wallpaper" in data else {},
        "apps": data["apps"] if "apps" in data else {"flatpak": [], "apt": []},
    }
    ok, result = validate_profile(candidate)
    if not ok:
        raise ValueError(result)
    return result


def export_profile(path, data):
    """Atomically write a validated `.ciorba` JSON profile to `path`."""
    profile = build_profile(data)
    payload = json.dumps(profile, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
    target = os.path.realpath(os.fspath(path))
    directory = os.path.dirname(target) or "."
    os.makedirs(directory, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".ciorba-profile-", suffix=".tmp", dir=directory)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(payload)
            f.flush()
            os.fsync(f.fileno())
        os.chmod(tmp, 0o644)
        os.replace(tmp, target)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise
    return profile


def import_profile(path):
    """Read a `.ciorba` JSON file, validate it, and return the cleaned profile dict."""
    target = os.fspath(path)
    if os.path.getsize(target) > MAX_PROFILE_BYTES:
        raise ValueError("Profile file exceeds maximum allowed size.")
    with open(target, encoding="utf-8") as f:
        obj = json.load(f)
    ok, result = validate_profile(obj)
    if not ok:
        raise ValueError(result)
    return result


def _has_key(settings, key):
    if settings is None:
        return False
    has_key_attr = getattr(settings, "has_key", None)
    if callable(has_key_attr):
        return bool(has_key_attr(key))
    props = getattr(settings, "props", None)
    schema = getattr(props, "settings_schema", None) if props is not None else None
    if schema is not None and callable(getattr(schema, "has_key", None)):
        return bool(schema.has_key(key))
    return True


def _is_writable(settings, key):
    if settings is None:
        return False
    writable_attr = getattr(settings, "is_writable", None)
    if callable(writable_attr):
        return bool(writable_attr(key))
    return True


def _read_setting(settings, key, expected_type):
    if not _has_key(settings, key):
        return None
    try:
        if expected_type == "b":
            return bool(settings.get_boolean(key))
        if expected_type == "i":
            return int(settings.get_int(key))
        if expected_type == "u":
            return int(settings.get_uint(key))
        if expected_type == "d":
            return float(settings.get_double(key))
        if expected_type == "s":
            return str(settings.get_string(key))
        if expected_type == "as":
            return list(settings.get_strv(key))
    except (AttributeError, KeyError, TypeError, ValueError):
        return None
    return None


def _write_setting(settings, key, value, expected_type):
    if not (_has_key(settings, key) and _is_writable(settings, key)):
        return False
    try:
        if expected_type == "b":
            settings.set_boolean(key, bool(value))
            return True
        if expected_type == "i":
            settings.set_int(key, int(value))
            return True
        if expected_type == "u":
            settings.set_uint(key, int(value))
            return True
        if expected_type == "d":
            settings.set_double(key, float(value))
            return True
        if expected_type == "s":
            settings.set_string(key, str(value))
            return True
        if expected_type == "as":
            settings.set_strv(key, list(value))
            return True
    except (AttributeError, KeyError, TypeError, ValueError):
        return False
    return False


def _collect_section(settings, key_types, keys=None):
    out = {}
    if settings is None:
        return out
    for key in (keys if keys is not None else key_types):
        val = _read_setting(settings, key, key_types[key])
        if val is not None:
            out[key] = val
    return out


def _infer_layout(bors_s, dock_s):
    if bors_s is not None:
        cur = _read_setting(bors_s, "desktop-layout", "s")
        if cur in VALID_LAYOUTS:
            return cur
    if dock_s is not None:
        for lid, preset in LAYOUT_PRESETS.items():
            checks = []
            for key in ("dock-position", "extend-height", "dash-max-icon-size", "show-apps-at-top"):
                val = _read_setting(dock_s, key, DOCK_KEY_TYPES[key])
                if val is not None:
                    checks.append(val == preset[key])
            if checks and all(checks):
                return lid
    return "clasic"


def _collect_accent(bors_s):
    if bors_s is not None:
        hex_val = _read_setting(bors_s, "accent-color", "s")
        if isinstance(hex_val, str):
            mapped = HEX_TO_ACCENT.get(hex_val.strip().lower())
            if mapped in VALID_ACCENTS:
                return mapped
            norm = _normalize_accent(hex_val)
            if norm is not None:
                return norm
    if ciorba_theme is not None:
        try:
            accent = _normalize_accent(ciorba_theme.read_accent())
            if accent is not None:
                return accent
        except OSError:
            pass
    return DEFAULT_ACCENT


def _run_pkg_command(cmd):
    if not shutil.which(cmd[0]):
        return []
    try:
        res = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=10,
            stdin=subprocess.DEVNULL,
        )
    except (OSError, subprocess.SubprocessError):
        return []
    if res.returncode != 0:
        return []
    return res.stdout.splitlines()


def _collect_apps(source, default_cmd):
    if source is None:
        raw = _run_pkg_command(default_cmd)
    elif callable(source):
        try:
            raw = source()
        except (OSError, subprocess.SubprocessError):
            return []
    else:
        raw = source

    if isinstance(raw, str):
        items = raw.splitlines()
    elif isinstance(raw, (list, tuple, set)):
        items = list(raw)
    else:
        return []

    cleaned = []
    seen = set()
    for item in items:
        pkg = sanitize_package_name(item)
        if pkg is not None and pkg not in seen:
            seen.add(pkg)
            cleaned.append(pkg)
    return sorted(cleaned)


def collect_current_profile(
    interface_s=None,
    bors_s=None,
    dock_s=None,
    bg_s=None,
    list_flatpaks=None,
    list_apt=None,
):
    """Safely collect current GSettings and installed app lists into a canonical profile dict."""
    data = {
        "look": _collect_section(interface_s, INTERFACE_KEY_TYPES),
        "accent": _collect_accent(bors_s),
        "layout": _infer_layout(bors_s, dock_s),
        "dock": _collect_section(dock_s, DOCK_KEY_TYPES),
        "bors": _collect_section(bors_s, BORS_KEY_TYPES, keys=_BORS_COLLECT_KEYS),
        "wallpaper": _collect_section(bg_s, BACKGROUND_KEY_TYPES),
        "apps": {
            "flatpak": _collect_apps(
                list_flatpaks, ["flatpak", "list", "--app", "--columns=application"]
            ),
            "apt": _collect_apps(list_apt, ["apt-mark", "showmanual"]),
        },
    }
    return build_profile(data)


def apply_profile(
    profile,
    interface_s=None,
    bors_s=None,
    dock_s=None,
    bg_s=None,
):
    """Safely apply a validated profile to GSettings and return an applied/skipped/apps summary."""
    ok, result = validate_profile(profile)
    if not ok:
        raise ValueError(result)

    applied = []
    skipped = []

    for key, val in result["look"].items():
        if _write_setting(interface_s, key, val, INTERFACE_KEY_TYPES[key]):
            applied.append(f"look.{key}")
        else:
            skipped.append(f"look.{key}")

    accent_hex = ACCENT_HEXES.get(result["accent"], result["accent"])
    if _write_setting(bors_s, "accent-color", accent_hex, "s"):
        applied.append("accent")
    else:
        skipped.append("accent")

    layout_id = result["layout"]
    preset = LAYOUT_PRESETS[layout_id]
    layout_wrote = False
    for key, val in preset.items():
        if _write_setting(dock_s, key, val, DOCK_KEY_TYPES[key]):
            layout_wrote = True
    if _write_setting(bors_s, "desktop-layout", layout_id, "s"):
        layout_wrote = True
    if layout_wrote:
        applied.append("layout")
    else:
        skipped.append("layout")

    for key, val in result["dock"].items():
        if _write_setting(dock_s, key, val, DOCK_KEY_TYPES[key]):
            applied.append(f"dock.{key}")
        else:
            skipped.append(f"dock.{key}")

    for key, val in result["bors"].items():
        if key in ("accent-color", "desktop-layout"):
            continue
        if _write_setting(bors_s, key, val, BORS_KEY_TYPES[key]):
            applied.append(f"bors.{key}")
        else:
            skipped.append(f"bors.{key}")

    for key, val in result["wallpaper"].items():
        if _write_setting(bg_s, key, val, BACKGROUND_KEY_TYPES[key]):
            applied.append(f"wallpaper.{key}")
        else:
            skipped.append(f"wallpaper.{key}")

    return {
        "applied": applied,
        "skipped": skipped,
        "apps": {
            "flatpak": list(result["apps"]["flatpak"]),
            "apt": list(result["apps"]["apt"]),
        },
    }
