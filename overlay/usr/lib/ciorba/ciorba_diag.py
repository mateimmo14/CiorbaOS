# SPDX-License-Identifier: PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: 2026 mateimmo14
"""System diagnostics and report anonymizer for CiorbaOS (stdlib only)."""

from __future__ import annotations

import getpass
import os
import platform
import re
import shutil
import socket
import subprocess
import threading
from datetime import datetime, timezone
from pathlib import Path

CIORBA_SOURCES_PATH = Path("/etc/apt/sources.list.d/ciorba.sources")
CIORBA_KEYRING_PATH = Path("/usr/share/keyrings/ciorba.asc")
RESOLV_CONF_PATH = Path("/etc/resolv.conf")

VALID_STATUSES = ("ok", "warn", "fail")

_OCTET = r"(?:25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)"
_PRIVATE_IPV4_RE = re.compile(
    rf"(?<![0-9.])"
    rf"(?:10(?:\.{_OCTET}){{3}}"
    rf"|192\.168(?:\.{_OCTET}){{2}}"
    rf"|172\.(?:1[6-9]|2\d|3[01])(?:\.{_OCTET}){{2}})"
    rf"(?![0-9.])"
)
_MAC_COLON_RE = re.compile(r"(?<![0-9A-Fa-f:-])(?:[0-9A-Fa-f]{2}:){5}[0-9A-Fa-f]{2}(?![0-9A-Fa-f:-])")
_MAC_DASH_RE = re.compile(r"(?<![0-9A-Fa-f:-])(?:[0-9A-Fa-f]{2}-){5}[0-9A-Fa-f]{2}(?![0-9A-Fa-f:-])")


def _detect_username() -> str:
    for candidate in (os.environ.get("USER"), os.environ.get("LOGNAME")):
        if candidate and candidate.strip():
            return candidate.strip()
    try:
        return getpass.getuser()
    except Exception:
        return ""


def _detect_hostname() -> str:
    for fn in (socket.gethostname, platform.node):
        try:
            val = fn()
            if val and val.strip():
                return val.strip()
        except OSError:
            pass
    return ""


def _format_decimal_ro(value: float, decimals: int = 1) -> str:
    return f"{value:.{decimals}f}".replace(".", ",")


def _run_cmd(cmd: list[str], timeout: float = 4.0) -> tuple[int | None, str, str]:
    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
        return proc.returncode, proc.stdout or "", proc.stderr or ""
    except (OSError, subprocess.SubprocessError):
        return None, "", ""


def _resolve_with_timeout(host: str, port: int, timeout: float = 3.0) -> tuple[bool, str]:
    outcome: dict[str, object] = {"ok": False, "err": "timeout"}

    def _worker() -> None:
        try:
            res = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
            outcome["ok"] = bool(res)
            outcome["err"] = ""
        except OSError as exc:
            outcome["ok"] = False
            outcome["err"] = str(exc)

    thread = threading.Thread(target=_worker, daemon=True)
    thread.start()
    thread.join(timeout=timeout)
    return bool(outcome["ok"]), str(outcome["err"])


def anonymize_report(text: str, username: str | None = None, hostname: str | None = None) -> str:
    """Redact personal/local identifiers from diagnostic text."""
    if text is None:
        return ""
    result = str(text)
    if not result:
        return ""

    user = _detect_username() if username is None else username
    host = _detect_hostname() if hostname is None else hostname

    if user:
        home_pattern = re.compile(
            rf"(?<![A-Za-z0-9_.-])/home/{re.escape(user)}(?![A-Za-z0-9_.-])"
        )
        result = home_pattern.sub("/home/<utilizator>", result)

    if host:
        host_pattern = re.compile(
            rf"(?<![A-Za-z0-9_./-]){re.escape(host)}(?![A-Za-z0-9_./-])"
        )
        result = host_pattern.sub("<gazda>", result)
        if "." in host:
            short_host = host.split(".", 1)[0]
            if len(short_host) >= 2 and short_host not in ("localhost", "local"):
                short_pattern = re.compile(
                    rf"(?<![A-Za-z0-9_./-]){re.escape(short_host)}(?![A-Za-z0-9_./-])"
                )
                result = short_pattern.sub("<gazda>", result)

    if user:
        user_pattern = re.compile(
            rf"(?<![A-Za-z0-9_./-]){re.escape(user)}(?![A-Za-z0-9_./-])"
        )
        result = user_pattern.sub("<utilizator>", result)

    result = _MAC_COLON_RE.sub("<mac>", result)
    result = _MAC_DASH_RE.sub("<mac>", result)
    result = _PRIVATE_IPV4_RE.sub("<ip>", result)
    return result


def check_dns() -> dict[str, str]:
    ok, _err = _resolve_with_timeout("os.ciorba.me", 443, timeout=3.0)
    if ok:
        return {
            "id": "dns",
            "name": "Rezolvare DNS",
            "status": "ok",
            "detail": "Domeniul os.ciorba.me se rezolvă corect.",
        }

    for fallback in ("archive.ubuntu.com", "deb.debian.org"):
        fb_ok, _ = _resolve_with_timeout(fallback, 443, timeout=2.5)
        if fb_ok:
            return {
                "id": "dns",
                "name": "Rezolvare DNS",
                "status": "warn",
                "detail": "Domeniul os.ciorba.me nu a răspuns, dar DNS-ul general funcționează.",
            }

    if os.path.lexists(RESOLV_CONF_PATH) and not os.path.exists(RESOLV_CONF_PATH):
        return {
            "id": "dns",
            "name": "Rezolvare DNS",
            "status": "fail",
            "detail": "Legătura /etc/resolv.conf este ruptă (systemd-resolved lipsește sau este oprit).",
        }

    return {
        "id": "dns",
        "name": "Rezolvare DNS",
        "status": "fail",
        "detail": "Rezolvarea DNS a eșuat. Verifică conexiunea la internet și configurația DNS.",
    }


def check_apt_repo(
    sources_path: Path = CIORBA_SOURCES_PATH,
    keyring_path: Path = CIORBA_KEYRING_PATH,
) -> dict[str, str]:
    has_sources = sources_path.is_file()
    has_key = keyring_path.is_file()

    if not has_sources and not has_key:
        return {
            "id": "apt_repo",
            "name": "Depozit APT CiorbaOS",
            "status": "fail",
            "detail": f"Lipsesc {sources_path} și cheia {keyring_path}.",
        }
    if not has_sources:
        return {
            "id": "apt_repo",
            "name": "Depozit APT CiorbaOS",
            "status": "fail",
            "detail": f"Lipsește fișierul de surse {sources_path}.",
        }
    if not has_key:
        return {
            "id": "apt_repo",
            "name": "Depozit APT CiorbaOS",
            "status": "warn",
            "detail": f"Sursa {sources_path} există, dar lipsește cheia GPG {keyring_path}.",
        }

    try:
        sources_text = sources_path.read_text(encoding="utf-8", errors="replace")
        key_text = keyring_path.read_text(encoding="utf-8", errors="replace")
    except OSError as exc:
        return {
            "id": "apt_repo",
            "name": "Depozit APT CiorbaOS",
            "status": "warn",
            "detail": f"Nu am putut citi configurația depozitului APT: {exc}.",
        }

    valid_sources = "os.ciorba.me/apt" in sources_text and str(keyring_path) in sources_text
    valid_key = "BEGIN PGP PUBLIC KEY BLOCK" in key_text

    if valid_sources and valid_key:
        return {
            "id": "apt_repo",
            "name": "Depozit APT CiorbaOS",
            "status": "ok",
            "detail": "Sursa ciorba.sources și cheia GPG ciorba.asc sunt configurate corect.",
        }

    return {
        "id": "apt_repo",
        "name": "Depozit APT CiorbaOS",
        "status": "warn",
        "detail": "Configurația ciorba.sources sau cheia ciorba.asc este incompletă.",
    }


def check_disk_space(path: str = "/") -> dict[str, str]:
    try:
        usage = shutil.disk_usage(path)
    except OSError as exc:
        return {
            "id": "disk_space",
            "name": "Spațiu liber pe /",
            "status": "fail",
            "detail": f"Nu am putut verifica spațiul disponibil: {exc}.",
        }

    total_gib = usage.total / (1024**3)
    free_gib = usage.free / (1024**3)
    pct = int(round((usage.free / usage.total) * 100)) if usage.total > 0 else 0
    detail = (
        f"{_format_decimal_ro(free_gib)} GiB liberi din "
        f"{_format_decimal_ro(total_gib)} GiB ({pct}%)."
    )

    if free_gib < 2.0:
        status = "fail"
    elif free_gib < 5.0 or (total_gib > 0 and (usage.free / usage.total) < 0.10):
        status = "warn"
    else:
        status = "ok"

    return {
        "id": "disk_space",
        "name": "Spațiu liber pe /",
        "status": status,
        "detail": detail,
    }


def check_gpu() -> dict[str, str]:
    glxinfo = shutil.which("glxinfo")
    if not glxinfo:
        return {
            "id": "gpu",
            "name": "Accelerare grafică (GPU)",
            "status": "warn",
            "detail": "Utilitarul glxinfo nu este instalat; rendererul OpenGL nu a putut fi verificat.",
        }

    rc, stdout, _stderr = _run_cmd([glxinfo, "-B"], timeout=4.0)
    if rc != 0 or not stdout.strip():
        return {
            "id": "gpu",
            "name": "Accelerare grafică (GPU)",
            "status": "warn",
            "detail": "Nu am putut interoga rendererul OpenGL din sesiunea curentă.",
        }

    renderer = ""
    for line in stdout.splitlines():
        if "OpenGL renderer string:" in line:
            renderer = line.partition(":")[2].strip()
            break

    if not renderer:
        return {
            "id": "gpu",
            "name": "Accelerare grafică (GPU)",
            "status": "warn",
            "detail": "glxinfo nu a raportat un renderer OpenGL.",
        }

    lower = renderer.lower()
    if any(token in lower for token in ("llvmpipe", "softpipe", "swrast")):
        return {
            "id": "gpu",
            "name": "Accelerare grafică (GPU)",
            "status": "warn",
            "detail": f"Redare software detectată ({renderer}). Performanța 3D poate fi redusă.",
        }

    return {
        "id": "gpu",
        "name": "Accelerare grafică (GPU)",
        "status": "ok",
        "detail": f"Accelerare hardware activă: {renderer}.",
    }


def check_audio() -> dict[str, str]:
    pactl = shutil.which("pactl")
    pw_cli = shutil.which("pw-cli")

    if not pactl and not pw_cli:
        return {
            "id": "audio",
            "name": "Sunet (PipeWire)",
            "status": "warn",
            "detail": "Utilitarele PipeWire (pw-cli/pactl) nu sunt instalate.",
        }

    if pactl:
        rc, stdout, _ = _run_cmd([pactl, "info"], timeout=4.0)
        if rc == 0:
            if "pipewire" in stdout.lower():
                return {
                    "id": "audio",
                    "name": "Sunet (PipeWire)",
                    "status": "ok",
                    "detail": "Serverul audio PipeWire rulează corect.",
                }
            return {
                "id": "audio",
                "name": "Sunet (PipeWire)",
                "status": "warn",
                "detail": "Serverul audio răspunde, dar nu raportează PipeWire.",
            }

    if pw_cli:
        rc, _stdout, _ = _run_cmd([pw_cli, "info", "0"], timeout=4.0)
        if rc == 0:
            return {
                "id": "audio",
                "name": "Sunet (PipeWire)",
                "status": "ok",
                "detail": "Serverul audio PipeWire este activ.",
            }

    return {
        "id": "audio",
        "name": "Sunet (PipeWire)",
        "status": "fail",
        "detail": "Serverul audio PipeWire nu răspunde.",
    }


def check_flatpak() -> dict[str, str]:
    flatpak = shutil.which("flatpak")
    if not flatpak:
        return {
            "id": "flatpak",
            "name": "Depozit Flatpak (Flathub)",
            "status": "warn",
            "detail": "Flatpak nu este instalat pe acest sistem.",
        }

    rc, stdout, _ = _run_cmd([flatpak, "remotes", "--columns=name"], timeout=5.0)
    if rc != 0:
        return {
            "id": "flatpak",
            "name": "Depozit Flatpak (Flathub)",
            "status": "warn",
            "detail": "Nu am putut citi lista depozitelor Flatpak.",
        }

    remotes = {line.strip().lower() for line in stdout.splitlines() if line.strip()}
    if "flathub" in remotes:
        return {
            "id": "flatpak",
            "name": "Depozit Flatpak (Flathub)",
            "status": "ok",
            "detail": "Depozitul Flathub este configurat.",
        }

    return {
        "id": "flatpak",
        "name": "Depozit Flatpak (Flathub)",
        "status": "warn",
        "detail": "Flatpak este instalat, dar depozitul Flathub nu este configurat.",
    }


def check_smart() -> dict[str, str]:
    smartctl = shutil.which("smartctl")
    if not smartctl:
        return {
            "id": "smart",
            "name": "Stare disc (SMART)",
            "status": "warn",
            "detail": "Utilitarul smartctl nu este instalat (pachetul smartmontools).",
        }

    if hasattr(os, "geteuid") and os.geteuid() != 0:
        return {
            "id": "smart",
            "name": "Stare disc (SMART)",
            "status": "warn",
            "detail": "Verificarea SMART necesită drepturi de administrator (sudo smartctl -H <disc>).",
        }

    rc, scan_out, _ = _run_cmd([smartctl, "--scan"], timeout=4.0)
    if rc != 0 or not scan_out.strip():
        return {
            "id": "smart",
            "name": "Stare disc (SMART)",
            "status": "warn",
            "detail": "Nu au fost detectate discuri compatibile SMART.",
        }

    devices = [line.split()[0] for line in scan_out.splitlines() if line.strip() and not line.lstrip().startswith("#")]
    if not devices:
        return {
            "id": "smart",
            "name": "Stare disc (SMART)",
            "status": "warn",
            "detail": "Nu au fost detectate discuri compatibile SMART.",
        }

    failed: list[str] = []
    checked = 0
    for dev in devices[:4]:
        rc_h, out_h, _ = _run_cmd([smartctl, "-H", dev], timeout=4.0)
        if rc_h is None:
            continue
        checked += 1
        upper = out_h.upper()
        if "FAILED" in upper or (rc_h & 0x08):
            failed.append(dev)

    if failed:
        return {
            "id": "smart",
            "name": "Stare disc (SMART)",
            "status": "fail",
            "detail": f"Stare SMART critică detectată pentru: {', '.join(failed)}.",
        }
    if checked > 0:
        return {
            "id": "smart",
            "name": "Stare disc (SMART)",
            "status": "ok",
            "detail": f"Verificare SMART trecută pentru {checked} disc(uri).",
        }

    return {
        "id": "smart",
        "name": "Stare disc (SMART)",
        "status": "warn",
        "detail": "Datele SMART nu au putut fi citite.",
    }


def run_diagnostics() -> list[dict[str, str]]:
    """Run all system diagnostic checks safely and return structured results."""
    checks = (
        check_dns,
        check_apt_repo,
        check_disk_space,
        check_gpu,
        check_audio,
        check_flatpak,
        check_smart,
    )
    results: list[dict[str, str]] = []
    for fn in checks:
        try:
            item = fn()
        except Exception as exc:
            item = {
                "id": fn.__name__.removeprefix("check_"),
                "name": fn.__name__.removeprefix("check_"),
                "status": "warn",
                "detail": f"Verificarea a eșuat neașteptat: {exc}",
            }
        status = item.get("status", "warn")
        if status not in VALID_STATUSES:
            status = "warn"
        results.append(
            {
                "id": str(item.get("id", "check")),
                "name": str(item.get("name", "Verificare")),
                "status": status,
                "detail": str(item.get("detail", "")),
            }
        )
    return results


def format_report(results: list[dict[str, str]] | None = None) -> str:
    """Format diagnostic results into an anonymized plain-English Markdown summary."""
    if results is None:
        results = run_diagnostics()

    status_labels = {
        "ok": "OK",
        "warn": "WARN",
        "fail": "FAIL",
    }

    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    user = _detect_username() or "unknown"
    host = _detect_hostname() or "unknown"

    lines = [
        "# CiorbaOS Diagnostic Report",
        "",
        "## System",
        f"- Generated: {now}",
        f"- Kernel: {platform.release()}",
        f"- Architecture: {platform.machine()}",
        f"- Host: {host}",
        f"- User: {user}",
        "",
        "## Checks",
    ]

    for item in results:
        status_raw = str(item.get("status", "warn")).lower()
        tag = status_labels.get(status_raw, "WARN")
        check_id = str(item.get("id", "check"))
        name = str(item.get("name", check_id))
        detail = str(item.get("detail", "")).strip()
        if detail:
            lines.append(f"- [{tag}] `{check_id}` ({name}): {detail}")
        else:
            lines.append(f"- [{tag}] `{check_id}` ({name})")

    return anonymize_report("\n".join(lines) + "\n")
