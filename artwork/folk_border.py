#!/usr/bin/env python3
# SPDX-License-Identifier: PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: 2026 mateimmo14
"""Cross-stitch borders for the release wallpapers, matching the ones baked into the classic pair.

The band is drawn on a grid of square "stitches": REPEATS whole pattern periods of PERIOD stitches span the
image, so its height follows the width. Cells have hard edges (no anti-aliasing); at 3840 px one stitch is
exactly 6 px. The bottom band is the top one mirrored.

Needs: python3-pil
"""
from PIL import Image, ImageDraw

MIN_SIZE = (3840, 2160)
PERIOD = 20     # stitches per pattern repeat
REPEATS = 32    # repeats across the width
ROWS = {"dark": 23, "light": 31}

COLOURS = {
    # sampled from the classic pair
    "dark": {".": "#19120D", "r": "#A8391F", "p": "#70190F", "c": "#D9C29C"},
    "light": {".": "#F7F1E2", "r": "#CE4322", "g": "#5F7D2C"},
}


def _dark_cell(u, v):
    """One stitch of the dark band. u: column in the period, v: row from the image edge."""
    if v < 4 or v > 18:                          # fringe + rule, mirrored around the field
        k = v if v < 4 else ROWS["dark"] - 1 - v
        if k == 0:
            return "p" if u % 4 in (1, 2) else "."
        if k == 1:
            return "r" if u % 4 in (1, 2) else "p"
        return "c" if k == 2 else "."
    dy = abs(v - 11)
    dx = int(abs(u + 0.5 - 10))                  # distance from the rhombus centre (middle of the period)
    d = dx + dy
    if d <= 5:
        if d >= 4:
            return "r"
        if d >= 2:
            return "c"
        return "c" if d == 0 else "."
    if dx == 0 and d == 6:                       # stitched tips
        return "r"
    ex = int(PERIOD / 2 - abs(u + 0.5 - 10))     # distance from the period edge (the X motif)
    if dy == 0:                                  # its waist, tied to the rhombi with red thread
        return "c" if ex <= 1 else "r"
    if dy <= 5 and ex == abs(dy - 3):
        return "c"
    return "."


def _light_cell(u, v):
    """One stitch of the light band."""
    rows = ROWS["light"]
    if v < 2:
        return "."
    k = v - 2 if v < 5 else (rows - 1 - v if v > 27 else None)
    if k is not None:
        if k == 0:
            return "r" if u % 4 in (1, 2) else "."
        if k == 1:
            return "r" if u % 4 in (0, 3) else "."
        return "r"
    dy = abs(v - 16)
    dx = int(abs(u + 0.5 - 10))
    d = dx + dy
    if d <= 9:
        if d >= 7:
            return "r"
        if d == 4:                               # one diagonal of stitches reads as a dotted ring
            return "g"
        return "r" if d <= 1 else "."
    # small triangles hanging from both rules, centred between two rhombi
    ex = int(PERIOD / 2 - abs(u + 0.5 - 10))
    t = min(v - 6, 26 - v)                       # rows away from the nearest rule
    if 0 <= t <= 4:
        if ex + t == 4 or (t == 0 and ex == 3):
            return "g"
        if t <= 1 and ex <= 1 - t:
            return "r"
    return "."


def edges(count, size):
    """count + 1 pixel boundaries for `count` cells over `size` px, mirror-symmetric."""
    cell = size / count
    return [int(i * cell + 0.5) if i <= count / 2 else size - int((count - i) * cell + 0.5) for i in range(count + 1)]


def band_height(variant, width):
    return int(ROWS[variant] * width / (PERIOD * REPEATS) + 0.5)


def band(variant, width):
    """The top border as an RGB image of `width` x band_height(variant, width)."""
    cell_of = {"dark": _dark_cell, "light": _light_cell}[variant]
    rows, cols = ROWS[variant], PERIOD * REPEATS
    height = band_height(variant, width)
    xs, ys = edges(cols, width), edges(rows, height)
    colours = COLOURS[variant]
    im = Image.new("RGB", (width, height), colours["."])
    draw = ImageDraw.Draw(im)
    for v in range(rows):
        for u in range(PERIOD):
            key = cell_of(u, v)
            if key == ".":
                continue
            for n in range(REPEATS):
                i = n * PERIOD + u
                draw.rectangle((xs[i], ys[v], xs[i + 1] - 1, ys[v + 1] - 1), fill=colours[key])
    return im


def crop_16_9(im):
    """The largest exact 16:9 rectangle around the centre."""
    k = min(im.width // 16, im.height // 9)
    w, h = 16 * k, 9 * k
    left, top = (im.width - w) // 2, (im.height - h) // 2
    return im.crop((left, top, left + w, top + h))


def bordered(im, variant, allow_upscale=False):
    """`im` cropped to 16:9 with the variant's border at the top and bottom."""
    small = im.width < MIN_SIZE[0] or im.height < MIN_SIZE[1]
    if small and not allow_upscale:
        raise ValueError(f"the {variant} image is {im.width}x{im.height}, smaller than {MIN_SIZE[0]}x{MIN_SIZE[1]} "
                         "(pass --allow-upscale to enlarge it anyway)")
    out = crop_16_9(im.convert("RGB"))
    if out.width < MIN_SIZE[0]:
        out = out.resize(MIN_SIZE, Image.LANCZOS)
    top = band(variant, out.width)
    out.paste(top, (0, 0))
    out.paste(top.transpose(Image.FLIP_TOP_BOTTOM), (0, out.height - top.height))
    return out
