#!/usr/bin/env python3
# SPDX-License-Identifier: PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: 2026 mateimmo14
"""The default wallpaper pair of each major release (stdlib only).

Every major version has its own dark and light wallpaper, named after the release:
assets/wallpaper-<slug>-{dark,light}.webp, imported with `prepare_assets.py --release-dark/--release-light`.
For a new major version append ONE line to RELEASES; keep the old ones so their wallpapers stay selectable.
The newest release whose pair exists is the default; with none, the classic pair is.

This is a list and not OS_CODENAME from build/config.env on purpose: minor releases have an empty codename and
must keep the wallpapers of their major version.
"""
import os

RELEASES = [  # (slug, display name), oldest first
    ("perisoare", "Perișoare"),
]

CLASSIC = {"dark": "ciorba-de-seara", "light": "smantana"}
# Stable names the rest of the system points at: symlinks to whichever pair is the default.
ALIASES = {"dark": "default-dark", "light": "default-light"}
SUFFIXES = {"dark": ("de-seara", "de Seară"), "light": ("de-zi", "de Zi")}


def asset_name(slug, variant):
    return f"wallpaper-{slug}-{variant}.webp"


def release_wallpapers(assets, releases=None):
    """(wallpapers, defaults) for the releases whose images are in `assets`.

    wallpapers: {output name: (source path, title)}, newest release first
    defaults:   {"dark": output name, "light": output name}
    A release with only one of its two images is an error."""
    wallpapers, defaults = {}, None
    for slug, title in reversed(RELEASES if releases is None else releases):
        paths = {v: os.path.join(assets, asset_name(slug, v)) for v in SUFFIXES}
        present = [v for v, p in paths.items() if os.path.isfile(p)]
        if not present:
            continue
        if len(present) != len(paths):
            missing = [asset_name(slug, v) for v in paths if v not in present]
            raise ValueError(f"release '{slug}' needs both wallpapers, missing assets/{missing[0]}")
        names = {v: f"{slug}-{SUFFIXES[v][0]}" for v in paths}
        for v, path in paths.items():
            wallpapers[names[v]] = (path, f"{title} {SUFFIXES[v][1]}")
        defaults = defaults or names
    return wallpapers, defaults or dict(CLASSIC)
