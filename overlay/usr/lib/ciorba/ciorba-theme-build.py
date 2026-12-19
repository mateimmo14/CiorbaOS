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

Usage: ciorba-theme-build.py [--src /usr/share/themes] [--dst /usr/share/themes] [--extra /usr/share/ciorba]
Terminal output is English on purpose.
"""
import argparse
import colorsys
import os
import re
import shutil
import sys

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


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--src", default="/usr/share/themes")
    ap.add_argument("--dst", default="/usr/share/themes")
    ap.add_argument("--extra", default="/usr/share/ciorba")
    args = ap.parse_args(argv)
    ok = True
    for variant in ("", "-dark"):
        ok = build_variant(args.src, args.dst, args.extra, variant, lambda s: print("ciorba-theme-build: " + s)) and ok
    return 0 if ok else 2


if __name__ == "__main__":
    sys.exit(main())
