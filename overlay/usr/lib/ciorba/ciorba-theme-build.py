#!/usr/bin/python3
# SPDX-License-Identifier: PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: 2026 mateimmo14
"""Build the Ciorba / Ciorba-dark GTK3+GTK4 themes from Yaru-red / Yaru-red-dark.

Yaru keeps its CSS in a gresource, so it cannot be @import-ed and patched from outside. Before 0.5 we
only appended a few lines to a copy, which left every surface Yaru grey ("the themes barely do
anything"). Now the real stylesheet is read out of the gresource and every colour in it is re-cooked:

  * neutral greys  -> a warm ramp from broth (#2B1810) to sour cream (#FFF4DE), lightness kept
                      close to Yaru's so contrast stays what Yaru designed;
  * Yaru's crimson accent family -> tomato (#E2552B), the error/destructive reds -> paprika;
  * Yaru's green "success" -> parsley.  Other hues (links, warning orange) are left alone.

Relative url("assets/...") references are rewritten to absolute resource:// paths; the copied
gtk.gresource is still registered by GTK because it sits next to gtk.css. Our own extras
(gtk-extra-<ver>-<light|dark>.css palette + gtk-extra-<ver>.css rules) are appended last.

If anything goes wrong for one file, that file falls back to the old behaviour (Yaru's @import line
plus the appended extras), so the build never ends up without a theme.

xfwm4 (the window borders of the Polonic desktop): Yaru-red has none, so <variant>/xfwm4 is taken from
Yaru / Yaru-dark. The title bar grey of each state is mapped exactly onto the GTK3 header bar colour
from gtk-extra-3.0-<light|dark>.css, the other greys follow it, and the close button turns tomato when
hovered / paprika when pressed. The PNGs are read and written with zlib alone: this script also runs
from the ciorba-themes postinst, where no imaging library is guaranteed. All or nothing: if one image
cannot be re-cooked, the whole xfwm4 directory stays plain Yaru. No Yaru xfwm4 -> nothing to do.

Usage: ciorba-theme-build.py [--src /usr/share/themes] [--dst /usr/share/themes] [--extra /usr/share/ciorba]
Terminal output is English on purpose.
"""
import argparse
import collections
import colorsys
import os
import re
import shutil
import struct
import sys
import zlib

# ---------------------------------------------------------------- colour maths --
# Lightness remap: (Yaru lightness, Ciorba lightness). Dark greys get a little darker (broth is
# deeper than Yaru's #2c2c2c), the light end is pulled down to cream so white turns into smântână.
L_POINTS = [(0.0, 0.035), (0.094, 0.07), (0.173, 0.112), (0.30, 0.22), (0.60, 0.56), (0.80, 0.78),
            (0.98, 0.935), (1.0, 0.955)]
# hue / saturation for the warm ramp, by OUTPUT lightness (broth h17 s.46 l.116, cream h40 s1 l.935)
H_POINTS = [(0.0, 16.0), (0.12, 17.0), (0.5, 26.0), (0.85, 36.0), (1.0, 40.0)]
S_POINTS = [(0.0, 0.40), (0.12, 0.46), (0.30, 0.30), (0.50, 0.16), (0.70, 0.22), (0.86, 0.62),
            (0.93, 1.0), (1.0, 1.0)]

TOMATO_H, TOMATO_S = 14 / 360, 0.76
PAPRIKA_H = 7 / 360
PARSLEY_H = 100 / 360


def _interp(points, x):
    if x <= points[0][0]:
        return points[0][1]
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        if x <= x1:
            return y0 + (y1 - y0) * (x - x0) / (x1 - x0)
    return points[-1][1]


def recolor_rgb(r, g, b):
    """Map one Yaru colour (0..255 ints) to its Ciorba counterpart (0..255 ints)."""
    h, l, s = colorsys.rgb_to_hls(r / 255, g / 255, b / 255)
    chroma = (max(r, g, b) - min(r, g, b)) / 255
    deg = h * 360
    if chroma < 0.06:  # neutral grey -> warm ramp
        nl = _interp(L_POINTS, l)
        nh = _interp(H_POINTS, nl) / 360
        ns = _interp(S_POINTS, nl)
        out = colorsys.hls_to_rgb(nh, nl, ns)
    elif (deg >= 330 or deg < 6) and s > 0.3:  # Yaru-red: accent family vs. error reds
        if s >= 0.78:  # #c7162b, #991121, #6b0c17 ... (Ubuntu error red) -> paprika
            out = colorsys.hls_to_rgb(PAPRIKA_H, l, min(1.0, s * 0.92))
        else:  # #DA3450 and its shades -> tomato
            out = colorsys.hls_to_rgb(TOMATO_H, l, min(1.0, s * TOMATO_S / 0.69))
    elif 110 <= deg < 150 and s > 0.4:  # Yaru green #109b26 -> parsley
        out = colorsys.hls_to_rgb(PARSLEY_H, l, s * 0.62)
    else:
        return r, g, b
    return tuple(max(0, min(255, round(c * 255))) for c in out)


_HEX = re.compile(r"#([0-9A-Fa-f]{6}|[0-9A-Fa-f]{3})\b")
_RGB = re.compile(r"rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*(,\s*[0-9.]+\s*)?\)")
_BLACK = re.compile(r"(?<![-\w])black(?![-\w])")


def _hex(rgb):
    return "#%02X%02X%02X" % rgb


def recolor_css(css):
    def hex_sub(m):
        v = m.group(1)
        if len(v) == 3:
            v = "".join(c * 2 for c in v)
        return _hex(recolor_rgb(int(v[0:2], 16), int(v[2:4], 16), int(v[4:6], 16)))

    def rgb_sub(m):
        r, g, b = (int(m.group(i)) for i in (1, 2, 3))
        nr, ng, nb = recolor_rgb(r, g, b)
        if m.group(4):
            return "rgba(%d, %d, %d%s)" % (nr, ng, nb, m.group(4))
        return "rgb(%d, %d, %d)" % (nr, ng, nb)

    css = _HEX.sub(hex_sub, css)
    css = _RGB.sub(rgb_sub, css)
    css = _BLACK.sub("#140A06", css)  # warm near-black for text/shadows written as the keyword
    return css


def absolute_urls(css, resource_dir):
    """url("assets/x.svg") -> url("resource:///com/ubuntu/themes/Yaru-red/3.0/assets/x.svg")."""
    def sub(m):
        q, path = m.group(1), m.group(2)
        if re.match(r"^[a-z]+:", path) or path.startswith("/"):
            return m.group(0)
        return 'url(%s%s/%s%s)' % (q, resource_dir, path, q)
    return re.sub(r"""url\((["']?)([^"')]+)\1\)""", sub, css)


# ------------------------------------------------------------------- the build --
_IMPORT = re.compile(r'@import url\("(resource:///[^"]+)"\);')


def read_resource_css(theme_dir, gtk_dir, css_file):
    """Return (resource css text, resource dir) for the @import inside theme_dir/gtk_dir/css_file."""
    from gi.repository import Gio  # imported late: the colour maths is testable without gi
    with open(os.path.join(theme_dir, gtk_dir, css_file), encoding="utf-8") as f:
        m = _IMPORT.search(f.read())
    if not m:
        raise ValueError("no resource @import in %s/%s" % (gtk_dir, css_file))
    uri = m.group(1)
    res = Gio.Resource.load(os.path.join(theme_dir, gtk_dir, "gtk.gresource"))
    path = uri[len("resource://"):]
    data = res.lookup_data(path, Gio.ResourceLookupFlags.NONE).get_data().decode("utf-8")
    return data, "resource://" + os.path.dirname(path)


def build_variant(src, dst, extra_dir, variant, log):
    src_dir = os.path.join(src, "Yaru-red" + variant)
    dst_dir = os.path.join(dst, "Ciorba" + variant)
    if os.path.realpath(src_dir) != os.path.realpath(dst_dir):
        shutil.rmtree(dst_dir, ignore_errors=True)
        shutil.copytree(src_dir, dst_dir, symlinks=True)
    ok = True
    for gtk_dir in ("gtk-3.0", "gtk-4.0"):
        ver = gtk_dir[len("gtk-"):]
        for css_file in ("gtk.css", "gtk-dark.css"):
            target = os.path.join(dst_dir, gtk_dir, css_file)
            if not os.path.isfile(target):
                continue
            dark = variant == "-dark" or css_file == "gtk-dark.css"
            extras = ""
            for name in ("gtk-extra-%s-%s.css" % (ver, "dark" if dark else "light"), "gtk-extra-%s.css" % ver):
                p = os.path.join(extra_dir, name)
                if os.path.isfile(p):
                    with open(p, encoding="utf-8") as f:
                        extras += "\n" + f.read()
            with open(target, encoding="utf-8") as f:
                original = f.read()
            try:
                css, res_dir = read_resource_css(dst_dir, gtk_dir, css_file)
                body = absolute_urls(recolor_css(css), res_dir)
                head = ("/* Ciorba%s %s/%s: generated at build time by /usr/lib/ciorba/ciorba-theme-build.py\n"
                        " * from Yaru-red%s (colours re-cooked: greys -> broth/cream, crimson -> tomato). */\n"
                        % (variant, gtk_dir, css_file, variant))
                text = head + body + extras
                log("recoloured %s" % os.path.relpath(target, dst))
            except Exception as e:  # never leave the image without a theme
                ok = False
                text = original.rstrip("\n") + "\n" + extras
                log("WARNING: %s: %s; kept Yaru's @import + extras" % (os.path.relpath(target, dst), e))
            with open(target, "w", encoding="utf-8") as f:
                f.write(text)
    return ok


# ----------------------------------------------------------------------- xfwm4 --
_PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
_CHANNELS = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}  # PNG colour type -> samples per pixel


def read_png(path):
    """Return (width, height, rows of (r, g, b, a)) for a non-interlaced PNG of up to 8 bits."""
    with open(path, "rb") as f:
        data = f.read()
    if not data.startswith(_PNG_MAGIC):
        raise ValueError("not a PNG: %s" % os.path.basename(path))
    chunks, idat, pos = {}, b"", len(_PNG_MAGIC)
    while pos + 8 <= len(data):
        length, kind = struct.unpack(">I4s", data[pos:pos + 8])
        body = data[pos + 8:pos + 8 + length]
        pos += length + 12
        if kind == b"IDAT":
            idat += body
        else:
            chunks[kind] = body
    width, height, depth, ctype, _, _, interlace = struct.unpack(">IIBBBBB", chunks[b"IHDR"])
    if interlace or ctype not in _CHANNELS or not (depth == 8 or (ctype in (0, 3) and depth in (1, 2, 4))):
        raise ValueError("unsupported PNG format: %s" % os.path.basename(path))
    channels = _CHANNELS[ctype]
    stride = (width * channels * depth + 7) // 8
    bpp = max(1, channels * depth // 8)
    raw = zlib.decompress(idat)
    palette, trns = chunks.get(b"PLTE", b""), chunks.get(b"tRNS", b"")
    rows, prev, pos = [], bytearray(stride), 0
    for _ in range(height):
        kind, line = raw[pos], bytearray(raw[pos + 1:pos + 1 + stride])
        pos += 1 + stride
        for x in range(stride):  # undo the scanline filter
            a = line[x - bpp] if x >= bpp else 0
            b = prev[x]
            c = prev[x - bpp] if x >= bpp else 0
            if kind == 1:
                line[x] = (line[x] + a) & 255
            elif kind == 2:
                line[x] = (line[x] + b) & 255
            elif kind == 3:
                line[x] = (line[x] + (a + b) // 2) & 255
            elif kind == 4:
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                line[x] = (line[x] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
        prev = line
        if depth < 8:
            samples = [(line[i * depth // 8] >> (8 - depth - i * depth % 8)) & ((1 << depth) - 1)
                       for i in range(width)]
        else:
            samples = line
        row = []
        for x in range(width):
            v = samples[x * channels:(x + 1) * channels]
            if ctype == 3:
                i = v[0]
                row.append(tuple(palette[3 * i:3 * i + 3]) + (trns[i] if i < len(trns) else 255,))
            elif ctype == 0:
                grey = v[0] * 255 // ((1 << depth) - 1)
                alpha = 0 if len(trns) == 2 and v[0] == struct.unpack(">H", trns)[0] else 255
                row.append((grey, grey, grey, alpha))
            elif ctype == 4:
                row.append((v[0], v[0], v[0], v[1]))
            elif ctype == 2:
                alpha = 0 if len(trns) == 6 and tuple(v) == struct.unpack(">HHH", trns) else 255
                row.append((v[0], v[1], v[2], alpha))
            else:
                row.append(tuple(v))
        rows.append(row)
    return width, height, rows


def write_png(path, width, height, rows):
    def chunk(kind, body):
        return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))
    raw = b"".join(b"\x00" + bytes(v for px in row for v in px) for row in rows)
    with open(path, "wb") as f:
        f.write(_PNG_MAGIC + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0))
                + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def _mix(a, b, t):
    """a at t=0, b at t=1."""
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b))


def _rgb(hex_colour):
    return tuple(int(hex_colour[i:i + 2], 16) for i in (1, 3, 5))


def _contrast(a, b):
    def lum(c):
        lin = [v / 3294.6 if v <= 10 else ((v / 255 + 0.055) / 1.055) ** 2.4 for v in c]
        return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]
    hi, lo = sorted((lum(a), lum(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


INK, CREAM_WHITE, SMANTANA = (0x14, 0x0A, 0x06), (0xFF, 0xFA, 0xF0), (0xFF, 0xF4, 0xDE)
TOMATO, PAPRIKA, WHITE = (0xE2, 0x55, 0x2B), (0xB8, 0x32, 0x1E), (0xFF, 0xFF, 0xFF)
# used only if gtk-extra-3.0-<light|dark>.css does not define them
HEADER_FALLBACK = {
    False: {"ciorba_headerbar": "#F8E7CB", "ciorba_headerbar_backdrop": "#FFF3DE", "ciorba_fg": "#2B1810"},
    True: {"ciorba_headerbar": "#22130D", "ciorba_headerbar_backdrop": "#291710", "ciorba_fg": "#FFF1D9"},
}


def header_colours(extra_dir, dark):
    """The colours GTK3 header bars use, so that xfwm4 title bars match them."""
    colours = dict(HEADER_FALLBACK[dark])
    path = os.path.join(extra_dir, "gtk-extra-3.0-%s.css" % ("dark" if dark else "light"))
    if os.path.isfile(path):
        with open(path, encoding="utf-8") as f:
            for name, value in re.findall(r"@define-color\s+(\w+)\s+(#[0-9A-Fa-f]{6})\s*;", f.read()):
                if name in colours:
                    colours[name] = value
    return {name: _rgb(value) for name, value in colours.items()}


def title_grey(xfwm_dir, state):
    """The grey Yaru fills the title bar with in this state."""
    _, _, rows = read_png(os.path.join(xfwm_dir, "title-1-%s.png" % state))
    return collections.Counter(px[0] for row in rows for px in row if px[3] == 255).most_common(1)[0][0]


def warm_pixel(px, grey, title):
    """Neutral greys: black -> ink, the title bar grey -> the header colour, white -> cream white."""
    r, g, b, a = px
    if a == 0:
        return px
    if max(r, g, b) - min(r, g, b) >= 16:
        return recolor_rgb(r, g, b) + (a,)
    if r <= grey:
        return _mix(INK, title, r / grey if grey else 1) + (a,)
    return _mix(title, CREAM_WHITE, (r - grey) / (255 - grey)) + (a,)


def accent_button(rows, grey, title, accent):
    """Repaint a hovered/pressed close button: Yaru's grey disc -> accent, its cross -> white."""
    top = 3  # the rows above hold the title bar's edge lines
    counts = collections.Counter(px[0] for row in rows[top:] for px in row if px[3] == 255 and px[0] != grey)
    fill = counts.most_common(1)[0][0]
    disc = [(x, y) for y, row in enumerate(rows) if y >= top for x, px in enumerate(row) if px[0] == fill]
    xs, ys = [p[0] for p in disc], [p[1] for p in disc]
    wide, high = max(xs) - min(xs) + 1, max(ys) - min(ys) + 1
    if min(wide, high) < 8 or abs(wide - high) > 2:
        raise ValueError("no round button to accent")
    cx, cy, radius = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, (wide + high) / 4

    def dist(x, y):
        return ((x - cx) ** 2 + (y - cy) ** 2) ** 0.5

    inner = {(x, y) for y, row in enumerate(rows) for x in range(len(row)) if dist(x, y) <= radius - 2}
    glyph = max((rows[y][x][0] for x, y in inner), key=lambda v: abs(v - fill))
    out = []
    for y, row in enumerate(rows):
        new = []
        for x, px in enumerate(row):
            ink, cover = 0.0, 0.0
            if (x, y) in inner:
                cover = 1.0
                if glyph != fill:
                    ink = max(0.0, min(1.0, (px[0] - fill) / (glyph - fill)))
            elif y >= top and dist(x, y) <= radius + 1.5 and fill != grey:  # Yaru's own smooth edge
                cover = max(0.0, min(1.0, (px[0] - grey) / (fill - grey)))
            if cover == 0:
                new.append(warm_pixel(px, grey, title))
            else:
                new.append(_mix(title, _mix(accent, WHITE, ink), cover) + (px[3],))
        out.append(new)
    return out


def themerc_colours(text, colours):
    values = {"active_text_color": colours[0], "active_text_shadow_color": colours[0],
              "inactive_text_color": colours[1], "inactive_text_shadow_color": colours[1]}
    lines = [ln for ln in text.splitlines() if ln.split("=", 1)[0].strip() not in values]
    lines += ["%s=%s" % (key, _hex(value).lower()) for key, value in values.items()]
    return "\n".join(lines) + "\n"


def cook_xfwm4(xfwm_dir, extra_dir, dark):
    """Return {file name: (width, height, rows) or themerc text} without touching the directory."""
    head = header_colours(extra_dir, dark)
    titles = {"active": head["ciorba_headerbar"], "inactive": head["ciorba_headerbar_backdrop"]}
    greys = {state: title_grey(xfwm_dir, state) for state in titles}
    fg = SMANTANA if dark else head["ciorba_fg"]
    # inactive text: faded towards its title bar, but never below WCAG AA
    faded = 0.3
    while faded > 0 and _contrast(_mix(fg, titles["inactive"], faded), titles["inactive"]) < 4.5:
        faded -= 0.05
    text_colours = (fg, _mix(fg, titles["inactive"], max(faded, 0)))

    out = {}
    for name in sorted(os.listdir(xfwm_dir)):
        path = os.path.join(xfwm_dir, name)
        if name == "themerc":
            with open(path, encoding="utf-8") as f:
                out[name] = themerc_colours(f.read(), text_colours)
        elif name.endswith(".png"):
            width, height, rows = read_png(path)
            # hover/pressed images are drawn on the active title bar
            state = "inactive" if name.endswith("-inactive.png") else "active"
            grey, title = greys[state], titles[state]
            accent = {"close-prelight.png": TOMATO, "close-pressed.png": PAPRIKA}.get(name)
            if accent:
                rows = accent_button(rows, grey, title, accent)
            else:
                rows = [[warm_pixel(px, grey, title) for px in row] for row in rows]
            out[name] = (width, height, rows)
        else:
            raise ValueError("unexpected file in xfwm4: %s" % name)
    if "themerc" not in out:
        raise ValueError("no themerc")
    return out


def build_xfwm4(src, dst, extra_dir, variant, log):
    src_dir = os.path.join(src, "Yaru" + variant, "xfwm4")
    dst_dir = os.path.join(dst, "Ciorba" + variant, "xfwm4")
    if not os.path.isdir(src_dir):
        return True  # nothing to copy; only the XFCE window manager would read it
    try:
        shutil.rmtree(dst_dir, ignore_errors=True)
        shutil.copytree(src_dir, dst_dir)  # plain Yaru first: that is also the fallback
    except OSError as e:
        log("WARNING: xfwm4%s: %s" % (variant, e))
        return False
    try:
        cooked = cook_xfwm4(dst_dir, extra_dir, variant == "-dark")
        for name, content in cooked.items():
            path = os.path.join(dst_dir, name)
            if isinstance(content, str):
                with open(path, "w", encoding="utf-8") as f:
                    f.write(content)
            else:
                write_png(path, *content)
    except Exception as e:  # keep the window borders consistent: all Yaru rather than half of each
        shutil.rmtree(dst_dir, ignore_errors=True)
        shutil.copytree(src_dir, dst_dir)
        log("WARNING: xfwm4%s: %s; kept plain Yaru window borders" % (variant, e))
        return False
    log("recoloured Ciorba%s/xfwm4" % variant)
    return True


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--src", default="/usr/share/themes")
    ap.add_argument("--dst", default="/usr/share/themes")
    ap.add_argument("--extra", default="/usr/share/ciorba")
    args = ap.parse_args(argv)
    ok = True
    for variant in ("", "-dark"):
        def log(s):
            print("ciorba-theme-build: " + s)
        ok = build_variant(args.src, args.dst, args.extra, variant, log) and ok
        ok = build_xfwm4(args.src, args.dst, args.extra, variant, log) and ok
    return 0 if ok else 2


if __name__ == "__main__":
    sys.exit(main())
