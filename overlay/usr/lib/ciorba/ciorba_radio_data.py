# SPDX-License-Identifier: PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: 2026 mateimmo14
"""Station catalog, URL validation, config persistence, and lock-screen status for Radio Ciorba."""
import json
import os
import tempfile
import urllib.parse

CATEGORIES = (
    "Manele",
    "Populară",
    "Rock românesc",
    "Lo-fi de gătit",
    "Știri & Chill",
)

DEFAULT_STATIONS = (
    {
        "name": "Radio Pro Manele",
        "url": "http://radiopromanele.zapto.org:8000/",
        "category": "Manele",
    },
    {
        "name": "Radiouri Manele",
        "url": "https://play.wrhradios.com/8044/stream",
        "category": "Manele",
    },
    {
        "name": "Radio VIP FM Manele",
        "url": "https://radio.sonicpanel.ro/8270/stream",
        "category": "Manele",
    },
    {
        "name": "RadioGoogleVirtual Manele Hit",
        "url": "https://radio.sonicpanel.ro/8104/stream",
        "category": "Manele",
    },
    {
        "name": "Radio Popular România",
        "url": "http://livemp3.radiopopular.ro:7777/;stream.mp3",
        "category": "Populară",
    },
    {
        "name": "Radio România Antena Satelor",
        "url": "http://89.238.227.6:8042/listen.pls",
        "category": "Populară",
    },
    {
        "name": "Rock FM România",
        "url": "https://live.rockfm.ro/rockfm.aacp",
        "category": "Rock românesc",
    },
    {
        "name": "Radio Guerrilla",
        "url": "http://live.guerrillaradio.ro:8010/guerrilla.aac",
        "category": "Rock românesc",
    },
    {
        "name": "SomaFM Groove Salad",
        "url": "https://ice1.somafm.com/groovesalad-128-aac",
        "category": "Lo-fi de gătit",
    },
    {
        "name": "SomaFM Fluid",
        "url": "https://ice1.somafm.com/fluid-128-aac",
        "category": "Lo-fi de gătit",
    },
    {
        "name": "SomaFM Lush",
        "url": "https://ice1.somafm.com/lush-128-aac",
        "category": "Lo-fi de gătit",
    },
    {
        "name": "Radio România Actualități",
        "url": "http://stream2.srr.ro:8000",
        "category": "Știri & Chill",
    },
    {
        "name": "ProFM România",
        "url": "http://edge126.rdsnet.ro:84/profm/profm.mp3",
        "category": "Știri & Chill",
    },
    {
        "name": "SomaFM Beat Blender",
        "url": "https://ice1.somafm.com/beatblender-128-aac",
        "category": "Știri & Chill",
    },
)


def config_path():
    """Return the user config file path, honoring XDG_CONFIG_HOME."""
    base = os.environ.get("XDG_CONFIG_HOME") or os.path.join(os.path.expanduser("~"), ".config")
    return os.path.join(base, "ciorba", "radio.json")


def validate_stream_url(url):
    """Accept only http:// or https:// URLs with a non-empty host and no spaces or control characters."""
    if not isinstance(url, str) or not url:
        return False
    if any(ch.isspace() or ord(ch) < 32 or ord(ch) == 127 for ch in url):
        return False
    lower = url.lower()
    if not (lower.startswith("http://") or lower.startswith("https://")):
        return False
    try:
        parsed = urllib.parse.urlsplit(url)
        port = parsed.port
    except ValueError:
        return False
    if port is not None and not (1 <= port <= 65535):
        return False
    return parsed.scheme.lower() in ("http", "https") and bool(parsed.hostname)


def _atomic_write(path, text, mode=0o644, dir_mode=0o755):
    target = os.path.realpath(path)
    directory = os.path.dirname(target)
    os.makedirs(directory, mode=dir_mode, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".ciorba-radio-", dir=directory)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(text)
            handle.flush()
            os.fsync(handle.fileno())
        os.chmod(tmp, mode)
        os.replace(tmp, target)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def _normalize_config(raw):
    if not isinstance(raw, dict):
        raw = {}
    favorites = []
    seen_favs = set()
    raw_favs = raw.get("favorites")
    if isinstance(raw_favs, list):
        for url in raw_favs:
            if isinstance(url, str) and validate_stream_url(url) and url not in seen_favs:
                seen_favs.add(url)
                favorites.append(url)

    custom = []
    seen_urls = set()
    raw_custom = raw.get("custom")
    if isinstance(raw_custom, list):
        for item in raw_custom:
            if not isinstance(item, dict):
                continue
            name = item.get("name")
            url = item.get("url")
            category = item.get("category")
            if not isinstance(name, str) or not name.strip():
                continue
            if not validate_stream_url(url) or url in seen_urls:
                continue
            clean_cat = category.strip() if isinstance(category, str) and category.strip() else CATEGORIES[0]
            seen_urls.add(url)
            custom.append({
                "name": name.strip(),
                "url": url,
                "category": clean_cat,
            })

    return {"favorites": favorites, "custom": custom}


def load_config(path=None):
    """Load radio configuration from disk, returning clean defaults if missing or invalid."""
    target = path if path is not None else config_path()
    try:
        with open(target, encoding="utf-8") as handle:
            parsed = json.load(handle)
    except (FileNotFoundError, OSError, json.JSONDecodeError):
        return {"favorites": [], "custom": []}
    return _normalize_config(parsed)


def save_config(cfg, path=None):
    """Persist radio configuration safely using an atomic write."""
    target = path if path is not None else config_path()
    normalized = _normalize_config(cfg)
    _atomic_write(target, json.dumps(normalized, ensure_ascii=False, indent=2) + "\n", mode=0o644)
    return target


def toggle_favorite(cfg, url):
    """Toggle a stream URL in cfg['favorites']. Returns True if now favorite, False otherwise."""
    favs = cfg.setdefault("favorites", [])
    if not isinstance(url, str) or not validate_stream_url(url):
        return False
    if url in favs:
        cfg["favorites"] = [item for item in favs if item != url]
        return False
    favs.append(url)
    return True


def add_custom_station(cfg, name, url, category):
    """Validate and add (or update) a custom station in cfg['custom']."""
    clean_name = name.strip() if isinstance(name, str) else ""
    if not clean_name:
        raise ValueError("Numele postului nu poate fi gol.")
    if not validate_stream_url(url):
        raise ValueError("Adresa fluxului trebuie să fie un URL valid http:// sau https://.")
    clean_cat = category.strip() if isinstance(category, str) and category.strip() else CATEGORIES[0]
    custom = cfg.setdefault("custom", [])
    entry = {"name": clean_name, "url": url, "category": clean_cat}
    for idx, existing in enumerate(custom):
        if isinstance(existing, dict) and existing.get("url") == url:
            custom[idx] = entry
            return dict(entry)
    custom.append(entry)
    return dict(entry)


def remove_custom_station(cfg, url):
    """Remove any custom station matching url from cfg['custom']. Returns True if removed."""
    custom = cfg.get("custom")
    if not isinstance(custom, list):
        return False
    kept = [item for item in custom if not (isinstance(item, dict) and item.get("url") == url)]
    removed = len(kept) != len(custom)
    cfg["custom"] = kept
    return removed


def all_stations(cfg=None):
    """Return all default stations followed by user custom stations."""
    stations = [dict(s) for s in DEFAULT_STATIONS]
    if isinstance(cfg, dict):
        for item in cfg.get("custom", []):
            if isinstance(item, dict) and item.get("name") and validate_stream_url(item.get("url")):
                stations.append({
                    "name": item["name"],
                    "url": item["url"],
                    "category": item.get("category") or CATEGORIES[0],
                })
    return stations


def filter_stations(stations, category, favorites=None):
    """Filter station dicts by 'Toate', 'Favorite', or a specific category name."""
    if not category or category == "Toate":
        return list(stations)
    if category == "Favorite":
        fav_set = set(favorites or ())
        return [s for s in stations if s.get("url") in fav_set]
    return [s for s in stations if s.get("category") == category]


def is_custom_station(cfg, url):
    """Return True if url is present in cfg['custom']."""
    if not isinstance(cfg, dict):
        return False
    return any(isinstance(item, dict) and item.get("url") == url for item in cfg.get("custom", []))


def update_lock_radio_status(text, runtime_dir=None):
    """Safely merge 'radio': text (or remove key when empty/None) into lock-status.json."""
    base = runtime_dir if runtime_dir is not None else os.environ.get("XDG_RUNTIME_DIR")
    if not base:
        return None
    ciorba_dir = os.path.join(base, "ciorba")
    os.makedirs(ciorba_dir, mode=0o700, exist_ok=True)
    os.chmod(ciorba_dir, 0o700)
    status_path = os.path.join(ciorba_dir, "lock-status.json")

    data = {}
    try:
        with open(status_path, encoding="utf-8") as handle:
            parsed = json.load(handle)
        if isinstance(parsed, dict):
            data = parsed
    except (FileNotFoundError, OSError, json.JSONDecodeError):
        data = {}

    cleaned = text.strip() if isinstance(text, str) else ""
    if cleaned:
        data["radio"] = cleaned
    else:
        data.pop("radio", None)

    _atomic_write(status_path, json.dumps(data, ensure_ascii=False), mode=0o600, dir_mode=0o700)
    return status_path
