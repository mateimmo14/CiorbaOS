#!/usr/bin/env python3
# SPDX-License-Identifier: PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: 2026 mateimmo14
"""Generates the CiorbaOS artwork and renders it into a tree that mirrors the
root filesystem (the build copies that tree over the rootfs).

Usage: generate.py <output-root>

Where the pixels come from:
  assets/logo.svg           the vector brand logo           -> full-colour logo variants below
  assets/wallpaper-*.webp   photo wallpapers (supplied)      -> desktop wallpapers, GRUB background
                            (the newest release pair from releases.py, if present, is the default)
  everything else           drawn from code                  -> app icons (appicons.py), spinner, installer slides...

Needs: python3, python3-pil, rsvg-convert (package librsvg2-bin).
"""
import math
import os
import re
import subprocess
import sys

from PIL import Image, ImageEnhance, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import appicons  # noqa: E402  (stock-app icon set)
import releases  # noqa: E402  (per-release default wallpapers)
import sounds  # noqa: E402  (kitchen sound theme, stdlib only)

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(REPO, "assets")

# ---------------------------------------------------------------- palette --
TOMATO = "#E2552B"      # accent: the colour of a good ciorba
PAPRIKA = "#B8321E"     # deeper red
BROTH = "#2B1810"       # dark brown background
BROTH_2 = "#4A2418"
SMANTANA = "#FFF4DE"    # sour cream
SMANTANA_2 = "#F3E2BF"
PARSLEY = "#5B9A3C"     # patrunjel
LEMON = "#F2C14E"
CARROT = "#F08A24"


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def render(svg, png, w=None, h=None):
    os.makedirs(os.path.dirname(png), exist_ok=True)
    cmd = ["rsvg-convert", "-o", png]
    if w:
        cmd += ["-w", str(w)]
    if h:
        cmd += ["-h", str(h)]
    subprocess.run(cmd + [svg], check=True)


# ------------------------------------------------------- folk pattern band --
def folk_band(x0, y, width, unit, fg, bg, accent):
    """A row of embroidered rhombi, like the ones on a traditional 'ie' blouse."""
    n = int(width // unit) + 2
    out = [f'<rect x="{x0}" y="{y}" width="{width}" height="{unit*1.5}" fill="{bg}"/>']
    out.append(f'<rect x="{x0}" y="{y}" width="{width}" height="{unit*0.12}" fill="{fg}"/>')
    out.append(f'<rect x="{x0}" y="{y+unit*1.38}" width="{width}" height="{unit*0.12}" fill="{fg}"/>')
    for i in range(n):
        cx = x0 + i * unit + unit / 2
        cy = y + unit * 0.75
        r = unit * 0.55
        out.append(f'<path d="M{cx} {cy-r} L{cx+r} {cy} L{cx} {cy+r} L{cx-r} {cy} Z" fill="{fg}"/>')
        r2 = r * 0.6
        out.append(f'<path d="M{cx} {cy-r2} L{cx+r2} {cy} L{cx} {cy+r2} L{cx-r2} {cy} Z" fill="{bg}"/>')
        r3 = r * 0.25
        out.append(f'<path d="M{cx} {cy-r3} L{cx+r3} {cy} L{cx} {cy+r3} L{cx-r3} {cy} Z" fill="{accent}"/>')
        # little dots between rhombi
        out.append(f'<circle cx="{cx+unit/2}" cy="{cy}" r="{unit*0.07}" fill="{accent}"/>')
    return "\n".join(out)


# ------------------------------------------------------------------- bowl --
def bowl(cx, cy, scale=1.0, steam=True, rim="#FFF4DE", body="#FFF4DE", shade="#E6CFA3",
         stripe=TOMATO, soup1="#D9481F", soup2="#F2793A", uid="b"):
    """Draws a bowl of ciorba centred on (cx, cy) = centre of the soup surface."""
    s = scale
    rx, ry = 620 * s, 150 * s
    depth = 620 * s
    base_rx = 300 * s
    top = cy
    bot = cy + depth
    g = []
    g.append(f'''
<defs>
  <linearGradient id="{uid}body" x1="0" x2="1" y1="0" y2="0">
    <stop offset="0" stop-color="{shade}"/><stop offset="0.35" stop-color="{body}"/>
    <stop offset="0.75" stop-color="{body}"/><stop offset="1" stop-color="{shade}"/>
  </linearGradient>
  <radialGradient id="{uid}soup" cx="0.5" cy="0.4" r="0.7">
    <stop offset="0" stop-color="{soup2}"/><stop offset="1" stop-color="{soup1}"/>
  </radialGradient>
  <filter id="{uid}blur" x="-400%" y="-30%" width="900%" height="160%"><feGaussianBlur stdDeviation="{22*s}"/></filter>
  <filter id="{uid}soft" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="{60*s}"/></filter>
  <clipPath id="{uid}clip"><path d="M{cx-rx} {top} C{cx-rx} {top+depth*0.85} {cx-base_rx*1.3} {bot} {cx-base_rx} {bot}
     L{cx+base_rx} {bot} C{cx+base_rx*1.3} {bot} {cx+rx} {top+depth*0.85} {cx+rx} {top} Z"/></clipPath>
</defs>''')
    # contact shadow
    g.append(f'<ellipse cx="{cx}" cy="{bot+25*s}" rx="{base_rx*1.9}" ry="{50*s}" fill="#000" opacity="0.35" filter="url(#{uid}soft)"/>')
    # foot
    g.append(f'<ellipse cx="{cx}" cy="{bot}" rx="{base_rx}" ry="{40*s}" fill="{shade}"/>')
    # body
    g.append(f'<path d="M{cx-rx} {top} C{cx-rx} {top+depth*0.85} {cx-base_rx*1.3} {bot} {cx-base_rx} {bot} '
             f'L{cx+base_rx} {bot} C{cx+base_rx*1.3} {bot} {cx+rx} {top+depth*0.85} {cx+rx} {top} Z" fill="url(#{uid}body)"/>')
    # folk stripes on the body (clipped to the bowl shape)
    g.append(f'<g clip-path="url(#{uid}clip)">')
    for k, (yy, h, col, op) in enumerate([(0.30, 0.05, stripe, 1), (0.40, 0.14, stripe, 1), (0.57, 0.04, stripe, 1)]):
        g.append(f'<rect x="{cx-rx}" y="{top+depth*yy}" width="{rx*2}" height="{depth*h}" fill="{col}" opacity="{op}"/>')
    unit = 64 * s
    yy = top + depth * 0.405
    for i in range(-12, 13):
        x = cx + i * unit
        r = unit * 0.34
        yc = yy + depth * 0.065
        g.append(f'<path d="M{x} {yc-r} L{x+r} {yc} L{x} {yc+r} L{x-r} {yc} Z" fill="{body}"/>')
        g.append(f'<circle cx="{x}" cy="{yc}" r="{r*0.28}" fill="{stripe}"/>')
    g.append('</g>')
    # rim
    g.append(f'<ellipse cx="{cx}" cy="{top}" rx="{rx}" ry="{ry}" fill="{rim}"/>')
    g.append(f'<ellipse cx="{cx}" cy="{top+8*s}" rx="{rx*0.93}" ry="{ry*0.9}" fill="{shade}"/>')
    # soup
    g.append(f'<ellipse cx="{cx}" cy="{top+14*s}" rx="{rx*0.9}" ry="{ry*0.84}" fill="url(#{uid}soup)"/>')
    # soup highlights / oil droplets
    for (dx, dy, r) in [(-300, -20, 34), (-150, 40, 22), (260, 10, 40), (120, -40, 18), (-40, 62, 28), (340, 50, 20)]:
        g.append(f'<ellipse cx="{cx+dx*s}" cy="{top+14*s+dy*s}" rx="{r*s*1.6}" ry="{r*s*0.7}" fill="#FFC36B" opacity="0.55"/>')
    # carrots
    for (dx, dy) in [(-380, 10), (-60, -45), (230, 30), (390, -10), (-210, 55)]:
        x, y = cx + dx * s, top + 14 * s + dy * s
        g.append(f'<ellipse cx="{x}" cy="{y}" rx="{44*s}" ry="{22*s}" fill="{CARROT}"/>')
        g.append(f'<ellipse cx="{x}" cy="{y}" rx="{26*s}" ry="{12*s}" fill="#FFB45E"/>')
    # noodles
    for (dx, dy, rot) in [(-120, 20, -10), (160, -15, 12), (30, 52, 4)]:
        x, y = cx + dx * s, top + 14 * s + dy * s
        g.append(f'<path d="M{x-120*s} {y} q{40*s} {-34*s} {80*s} 0 t{80*s} 0 t{80*s} 0" fill="none" stroke="{LEMON}" '
                 f'stroke-width="{12*s}" stroke-linecap="round" transform="rotate({rot} {x} {y})"/>')
    # parsley
    for (dx, dy, rot) in [(-280, -30, -30), (-20, 12, 20), (300, -35, 50), (80, -55, -60), (-420, 35, 70)]:
        x, y = cx + dx * s, top + 14 * s + dy * s
        for a in (-35, 0, 35):
            g.append(f'<ellipse cx="{x}" cy="{y}" rx="{26*s}" ry="{11*s}" fill="{PARSLEY}" '
                     f'transform="rotate({rot+a} {x} {y}) translate({16*s} 0)"/>')
    # sour cream dollop with swirl
    x, y = cx + 20 * s, top + 8 * s
    g.append(f'<ellipse cx="{x}" cy="{y}" rx="{120*s}" ry="{48*s}" fill="{SMANTANA}"/>')
    g.append(f'<ellipse cx="{x}" cy="{y-6*s}" rx="{85*s}" ry="{30*s}" fill="#FFFFFF" opacity="0.85"/>')
    pts = []
    for i in range(0, 90):
        t = i / 89
        a = t * 4.2 * math.pi
        r = t * 70 * s
        pts.append((x + math.cos(a) * r * 1.35, y - 6 * s + math.sin(a) * r * 0.5))
    d = "M" + " L".join(f"{px:.1f} {py:.1f}" for px, py in pts)
    g.append(f'<path d="{d}" fill="none" stroke="{SMANTANA_2}" stroke-width="{7*s}" stroke-linecap="round"/>')
    # lemon wedge on the rim
    lx, ly = cx + 470 * s, top - 4 * s
    g.append(f'<g transform="rotate(-18 {lx} {ly})"><path d="M{lx-95*s} {ly} A{95*s} {95*s} 0 0 1 {lx+95*s} {ly} Z" fill="{LEMON}"/>'
             f'<path d="M{lx-75*s} {ly-6*s} A{75*s} {75*s} 0 0 1 {lx+75*s} {ly-6*s} Z" fill="#FBE59A"/>'
             + "".join(f'<path d="M{lx} {ly-6*s} L{lx+75*s*math.cos(math.radians(a))} {ly-6*s-75*s*math.sin(math.radians(a))}" stroke="{LEMON}" stroke-width="{4*s}"/>' for a in (30, 60, 90, 120, 150))
             + '</g>')
    # steam
    if steam:
        for i, (dx, h, sway, w, op) in enumerate([(-360, 900, 90, 44, .30), (-170, 1150, -110, 52, .34), (40, 1000, 100, 48, .30),
                                                  (240, 1200, -90, 54, .34), (420, 850, 80, 40, .26)]):
            x = cx + dx * s
            y0 = top - 20 * s
            h = h * s
            sway = sway * s
            d = (f"M{x} {y0} C{x+sway} {y0-h*0.25} {x-sway} {y0-h*0.5} {x+sway*0.6} {y0-h*0.75} "
                 f"S{x-sway*0.4} {y0-h*0.95} {x+sway*0.2} {y0-h}")
            g.append(f'<path d="{d}" fill="none" stroke="#FFFFFF" stroke-width="{w*s}" stroke-linecap="round" '
                     f'opacity="{op}" filter="url(#{uid}blur)"/>')
    return "\n".join(g)


# ------------------------------------------------------ installer slides --
# 3:2 like the slide area of Calamares' slideshow; its caption bar covers the lowest fifth.
SLIDE_W, SLIDE_H = 1500, 1000


def place(svg, x, y, size):
    """Nest one of the 512 px app tiles (appicons.py) in a bigger drawing."""
    return svg.replace('width="512" height="512"', f'x="{x}" y="{y}" width="{size}" height="{size}"', 1)


def slide(kind):
    """One picture per caption: "seara" the desktop (a bowl of ciorba), "smantana" Ciorba Store (the store
    among apps), "bors" almost done (the pot is still on the flame). Everything sits above the caption bar."""
    W, H = SLIDE_W, SLIDE_H
    if kind == "seara":      # dark, dusk-red
        stops = [(0, "#1A0C09"), (0.55, "#3C1A12"), (1, "#6B2A1A")]
        glow = TOMATO
        band_fg, band_bg, band_ac = TOMATO, "#2B1810", LEMON
    elif kind == "smantana":  # light, creamy
        stops = [(0, "#FFF9EC"), (0.6, "#FBE8C4"), (1, "#F2CE98")]
        glow = "#FFD08A"
        band_fg, band_bg, band_ac = PAPRIKA, SMANTANA, PARSLEY
    else:                     # "bors": green/lemon, herby
        stops = [(0, "#10230F"), (0.55, "#27501E"), (1, "#4B7F2B")]
        glow = LEMON
        band_fg, band_bg, band_ac = LEMON, "#16300F", TOMATO
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">']
    svg.append('<defs><linearGradient id="bg" x1="0" y1="0" x2="0" y2="1">'
               + "".join(f'<stop offset="{o}" stop-color="{c}"/>' for o, c in stops) + '</linearGradient>'
               f'<radialGradient id="glow" cx="0.5" cy="0.45" r="0.55"><stop offset="0" stop-color="{glow}" stop-opacity="0.55"/>'
               f'<stop offset="1" stop-color="{glow}" stop-opacity="0"/></radialGradient></defs>')
    svg.append(f'<rect width="{W}" height="{H}" fill="url(#bg)"/>')
    svg.append(f'<rect width="{W}" height="{H}" fill="url(#glow)"/>')
    svg.append(folk_band(0, 0, W, 60, band_fg, band_bg, band_ac))
    if kind == "seara":
        svg.append(bowl(W / 2, 450, 0.55, uid="w", body="#FBEBCB", shade="#D9BE8E"))
    elif kind == "smantana":
        svg.append(place(badge_icon("store"), 560, 260, 380))
        apps = ("org.gnome.Nautilus", "org.gnome.Epiphany", "org.gnome.Totem",
                "org.gnome.Calculator", "org.gnome.eog", "org.gnome.TextEditor")
        spots = ((150, 180), (320, 380), (150, 570), (1150, 180), (980, 380), (1150, 570))
        for name, (x, y) in zip(apps, spots):
            svg.append(place(appicons.APP_ICONS[name](), x, y, 200))
    else:
        svg.append(place(appicons.startup(), 450, 160, 600))
    svg.append('</svg>')
    return "\n".join(svg)


# ------------------------------------------------------------- logo/icons --
def logo_parts():
    """Read the logo viewBox and SVG markup for embedding in app badges."""
    with open(os.path.join(ASSETS, "logo.svg"), encoding="utf-8") as f:
        text = f.read()
    root = re.search(r"<svg\b([^>]*)>", text, re.S)
    if not root:
        sys.exit("assets/logo.svg has no <svg> root")
    attrs = root.group(1)
    vb = re.search(r'viewBox="([^"]+)"', attrs)
    if vb:
        viewbox = vb.group(1)
    else:
        w = re.search(r'width="([\d.]+)', attrs)
        h = re.search(r'height="([\d.]+)', attrs)
        viewbox = f"0 0 {w.group(1) if w else 512} {h.group(1) if h else 512}"
    inner = text[root.end():text.rindex("</svg>")]
    # rsvg-convert cannot do everything: warn about what is likely to render differently
    for pat, why in ((r"<text\b", "<text> depends on installed fonts (convert text to paths)"),
                     (r"<foreignObject", "<foreignObject> is not supported by rsvg"),
                     (r"<filter\b", "<filter> effects can be slow/differ in rsvg"),
                     (r"font-family", "font-family used")):
        if re.search(pat, inner):
            print("WARNING: assets/logo.svg:", why, file=sys.stderr)
    return viewbox, inner


def badge_icon(glyph):
    """Our own apps: same tile as the stock-app icons (appicons.py), with the vector logo
    nested in a viewBox'd <svg> (so any logo size fits) and a small glyph badge."""
    viewbox, inner = logo_parts()
    return appicons.brand_badge(glyph, viewbox, inner)


def symbolic_svg():
    """Monochrome bowl for the panel, with the textile diamond cut out."""
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 64 64">'
            '<g fill="#bebebe">'
            '<path d="M32 24C18 15 36 11 32 2C46 11 28 15 32 24Z '
            'M18 24C6 18 20 14 17 8C30 15 16 18 18 24Z '
            'M46 24C34 18 48 14 45 8C58 15 44 18 46 24Z"/>'
            '<rect x="2" y="27" width="60" height="8" rx="4"/>'
            '<path fill-rule="evenodd" d="M4 32H60C60 44 52 54 42 57V58Q42 61 39 61H25'
            'Q22 61 22 58V57C12 54 4 44 4 32Z M32 37L39 44L32 51L25 44Z"/>'
            '</g></svg>')


# ------------------------------------------------------------- photo wallpapers --
WALLPAPERS = {  # output name -> (source asset, display name)
    "ciorba-de-seara": ("wallpaper-dark.webp", "Ciorbă de Seară"),
    "smantana": ("wallpaper-light.webp", "Smântână"),
    "patrunjel-de-seara": ("wallpaper-patrunjel-dark.webp", "Pătrunjel de Seară"),
    "patrunjel-de-zi": ("wallpaper-patrunjel-light.webp", "Pătrunjel de Zi"),
    "lamaie-de-seara": ("wallpaper-lamaie-dark.webp", "Lămâie de Seară"),
    "lamaie-de-zi": ("wallpaper-lamaie-light.webp", "Lămâie de Zi"),
    "sfecla-de-seara": ("wallpaper-sfecla-dark.webp", "Sfeclă de Seară"),
    "sfecla-de-zi": ("wallpaper-sfecla-light.webp", "Sfeclă de Zi"),
}


def photo_wallpaper(src, dst, size=(3840, 2160), quality=90):
    """Resize to 4K and write an optimised progressive JPEG (a 4K PNG photo would be ~10 MB)."""
    im = Image.open(src).convert("RGB").resize(size, Image.LANCZOS)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    im.save(dst, "JPEG", quality=quality, optimize=True, progressive=True)


def grub_background(src, dst):
    """Dark wallpaper, softened and dimmed so the menu text stays readable."""
    im = Image.open(src).convert("RGB").resize((1920, 1080), Image.LANCZOS)
    im = im.filter(ImageFilter.GaussianBlur(2.5))
    im = ImageEnhance.Brightness(im).enhance(0.55)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    im.save(dst, "PNG", optimize=True)


# ------------------------------------------------------------------ main --
SEASONS = {
    "primavara": ("Primăvară", "#89c6bd", "#ffedbb", "#88b074", "#39786a", "#19464a"),
    "vara": ("Vară", "#428cc2", "#ffeaba", "#d0bf54", "#748d40", "#264934"),
    "toamna": ("Toamnă", "#ac4761", "#ffcc78", "#db7439", "#913837", "#401e34"),
    "iarna": ("Iarnă", "#22294f", "#e7bce3", "#babddd", "#68769e", "#23304b"),
}


def landscape(sky, horizon, far, near, ink):
    """Layered Carpathian ridges with a little village and fir silhouettes."""
    trees = []
    for i in range(52):
        x = i * 32
        y = 735 + 65 * math.sin(x / 300)
        scale = 0.4 + (i * 37 % 23) / 22
        trees.append(f'<path transform="translate({x} {y}) scale({scale})" '
                     'd="M-5 10V-28H-38L-16-65H-30L-12-99H-20L0-153 20-99H12L30-65H16L38-28H5V10Z"/>')
    ridge = " ".join(f"{x},{734 + 65 * math.sin(x / 300)}" for x in range(0, 1601, 16))
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1600 900">
    <defs><linearGradient id="sky" x2="0" y2="1">
    <stop stop-color="{sky}"/><stop offset="1" stop-color="{horizon}"/></linearGradient></defs>
    <rect width="1600" height="900" fill="url(#sky)"/>
    <circle cx="1120" cy="324" r="115" fill="#fff4de"/>
    <path fill="{far}" d="M0 450L350 240 585 432 820 290 1130 480 1430 275 1600 390V900H0Z"/>
    <path fill="{near}" d="M0 370Q520 730 1050 490T1600 450V900H0Z"/>
    <g fill="{ink}"><path d="M1030 625V568L1070 530 1110 568V625Z M1090 555V532H1100V565"/>
    <path fill="#ffe2a1" d="M1050 570h12v17h-12z M1075 570h12v17h-12z"/>
    <path d="M0 640Q420 770 960 620T1600 590V900H0Z"/>
    </g><g fill="#130f23" opacity=".35">{''.join(trees)}
    <polygon points="{ridge} 1600,900 0,900"/></g></svg>"""


def sound_theme(root):
    # The kitchen sound theme is synthesised in artwork/sounds.py (stdlib only, deterministic).
    sounds.write_theme(os.path.join(root, "sounds", "Ciorba"))


def main(out):
    import shutil
    tmp = os.path.join(out, ".svg-src")
    sh = "usr/share"
    logo_svg_path = os.path.join(ASSETS, "logo.svg")
    for need in ["logo.svg"] + [v[0] for v in WALLPAPERS.values()]:
        if not os.path.isfile(os.path.join(ASSETS, need)):
            sys.exit(f"missing assets/{need}")

    # --- wallpapers (supplied photos) -------------------------------------------------
    wdir = os.path.join(out, sh, "backgrounds/ciorba")
    xml = ['<?xml version="1.0"?>', '<!DOCTYPE wallpapers SYSTEM "gnome-wp-list.dtd">', "<wallpapers>"]
    sound_theme(os.path.join(out, sh))
    try:
        images, defaults = releases.release_wallpapers(ASSETS)
    except ValueError as e:
        sys.exit(str(e))
    images.update({name: (os.path.join(ASSETS, asset), title) for name, (asset, title) in WALLPAPERS.items()})
    default_dark_source = images[defaults["dark"]][0]
    for name, (title, *colors) in SEASONS.items():
        svg = os.path.join(tmp, name + ".svg")
        write(svg, landscape(*colors))
        src = os.path.join(tmp, name + ".png")
        render(svg, src, 3840, 2160)
        images[name] = (src, title)
    for name, (src, title) in images.items():
        photo_wallpaper(src, os.path.join(wdir, f"{name}.jpg"))
        photo_wallpaper(src, os.path.join(out, sh, "ciorba-welcome/previews", f"{name}.jpg"), size=(480, 270), quality=85)
        xml.append(f"""  <wallpaper deleted="false"><name>{title}</name>
    <filename>/usr/share/backgrounds/ciorba/{name}.jpg</filename><options>zoom</options>
    <shade_type>solid</shade_type><pcolor>#2B1810</pcolor><scolor>#2B1810</scolor></wallpaper>""")
    xml.append("</wallpapers>")
    # default-dark/-light.jpg: what the defaults point at, so a new release changes nothing outside artwork/
    for folder in (wdir, os.path.join(out, sh, "ciorba-welcome/previews")):
        for variant, alias in releases.ALIASES.items():
            link = os.path.join(folder, alias + ".jpg")
            if os.path.lexists(link):
                os.remove(link)
            os.symlink(defaults[variant] + ".jpg", link)
    write(os.path.join(out, sh, "gnome-background-properties/ciorba-wallpapers.xml"), "\n".join(xml))

    # --- logo, icon theme -----------------------------------------------------------------
    icons = os.path.join(out, sh, "icons/hicolor")
    scal = os.path.join(icons, "scalable/apps")
    os.makedirs(scal, exist_ok=True)
    shutil.copyfile(logo_svg_path, os.path.join(scal, "ciorba-logo.svg"))
    for alias in ("distributor-logo-ciorba.svg", "start-here.svg"):  # symlinks keep the image in the ISO once
        os.symlink("ciorba-logo.svg", os.path.join(scal, alias))
    write(os.path.join(icons, "symbolic/apps/bors-menu-symbolic.svg"), symbolic_svg())
    for sz in (48, 64, 128, 256):
        for name in ("ciorba-logo", "start-here", "distributor-logo-ciorba"):
            render(logo_svg_path, os.path.join(icons, f"{sz}x{sz}/apps/{name}.png"), w=sz, h=sz)
    for glyph, name in (("store", "os.ciorba.Store"), ("welcome", "os.ciorba.Welcome"), ("install", "ciorba-installer")):
        svg = os.path.join(tmp, f"{name}.svg")
        write(svg, badge_icon(glyph))
        for sz in (48, 64, 128, 256):
            render(svg, os.path.join(icons, f"{sz}x{sz}/apps/{name}.png"), w=sz, h=sz)
    ciorba_icons = os.path.join(out, sh, "icons/Ciorba/scalable")
    os.makedirs(os.path.join(ciorba_icons, "places"), exist_ok=True)
    os.makedirs(os.path.join(ciorba_icons, "apps"), exist_ok=True)
    shutil.copyfile(logo_svg_path, os.path.join(ciorba_icons, "places/start-here.svg"))
    os.symlink("start-here.svg", os.path.join(ciorba_icons, "places/distributor-logo.svg"))
    shutil.copyfile(logo_svg_path, os.path.join(ciorba_icons, "apps/distributor-logo-ciorba.svg"))
    # Yaru ships the Ubuntu mark as *symbolic* "start here" / distributor icons too (panel menus, app
    # pickers); give those the monochrome bowl so no Ubuntu logo can leak through the inheritance.
    for name in ("start-here-symbolic", "distributor-logo-symbolic", "ubuntu-logo-icon-symbolic"):
        write(os.path.join(ciorba_icons, f"places/{name}.svg"), symbolic_svg())
    # icons for the stock apps, under their real icon names, so the Ciorba theme beats Yaru's
    appicons.write_theme_icons(os.path.join(ciorba_icons, "apps"))
    write(os.path.join(ciorba_icons, "apps/os.ciorba.About.svg"), badge_icon("about"))

    # shell extension icon (monochrome, hand-drawn)
    ext = os.path.join(out, sh, "gnome-shell/extensions/bors-shell@ciorba.os/icons")
    write(os.path.join(ext, "bors-symbolic.svg"), symbolic_svg())

    # GDM login screen logo
    render(logo_svg_path, os.path.join(out, sh, "ciorba/logo-256.png"), w=256, h=256)
    render(logo_svg_path, os.path.join(out, sh, "ciorba/logo-128.png"), w=128, h=128)
    # GDM puts the logo under the password box at its natural size; 256 px sat on top of the box (seen in 0.4)
    render(logo_svg_path, os.path.join(out, sh, "ciorba/logo-login.png"), w=72, h=72)

    # --- plymouth boot splash (vector logo, spinner hand-drawn) ----------------------------
    ply = os.path.join(out, sh, "plymouth/themes/ciorba")
    render(logo_svg_path, os.path.join(ply, "logo.png"), w=240, h=240)
    for i in range(0, 8):  # spinner frames: a ring of dots
        dots = []
        for k in range(8):
            a = k / 8 * 2 * math.pi
            fade = ((i - k) % 8) / 8
            dots.append(f'<circle cx="{32+26*math.sin(a):.2f}" cy="{32-26*math.cos(a):.2f}" r="{4.5-2.5*fade:.2f}" '
                        f'fill="{SMANTANA}" opacity="{1-0.85*fade:.2f}"/>')
        s = f'<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64" viewBox="0 0 64 64">{"".join(dots)}</svg>'
        p = os.path.join(tmp, f"spin{i}.svg")
        write(p, s)
        render(p, os.path.join(ply, f"spinner-{i}.png"), w=64, h=64)

    # --- GRUB (ISO menu) background, 1920x1080, from the dark wallpaper -----------------------
    grub_background(default_dark_source, os.path.join(out, "grub-bg.png"))

    # --- Calamares branding: logo from the SVG, welcome art + slides drawn from code -----------
    cal = os.path.join(out, sh, "calamares/branding/ciorba")
    render(logo_svg_path, os.path.join(cal, "logo.png"), w=256, h=256)
    render(logo_svg_path, os.path.join(cal, "icon.png"), w=128, h=128)
    # pictures for the installer's "Pachet de aplicații" step (same tiles as the app icons)
    appicons.write_preset_svgs(os.path.join(tmp, "presets"))
    for ident in appicons.PRESET_ICONS:
        render(os.path.join(tmp, "presets", f"preset-{ident}.svg"), os.path.join(cal, f"preset-{ident}.png"), w=256, h=256)
    wel = os.path.join(tmp, "cal-welcome.svg")
    W, H = 1000, 560
    write(wel, f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">'
               f'<defs><linearGradient id="g" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{BROTH}"/>'
               f'<stop offset="1" stop-color="{BROTH_2}"/></linearGradient></defs><rect width="{W}" height="{H}" fill="url(#g)"/>'
               + bowl(500, 320, 0.45, uid="c", soup1="#D9481F") + '</svg>')
    render(wel, os.path.join(cal, "welcome.png"))
    for n, (kind, cap) in enumerate((("seara", "slide1"), ("smantana", "slide2"), ("bors", "slide3")), 1):
        sl = os.path.join(tmp, f"{cap}.svg")
        write(sl, slide(kind))
        render(sl, os.path.join(cal, f"{cap}.png"), w=SLIDE_W, h=SLIDE_H)

    shutil.rmtree(tmp)
    print("artwork rendered into", out)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
