#!/usr/bin/env python3
# SPDX-License-Identifier: PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: 2026 mateimmo14
"""One-off (but rerunnable) import of the brand images into the repo.

    prepare_assets.py --logo LOGO.jpg --photo PHOTO.webp --dark DARK.webp --light LIGHT.webp
    prepare_assets.py --release-dark DARK.png --release-light LIGHT.png [--release SLUG] [--allow-upscale]

Produces:
  assets/logo.svg                     the logo as an SVG (see note below)
  assets/logo-original.jpg            the untouched file you supplied
  assets/ciorbafetch-source.png       the full photo, lossless
  assets/wallpaper-dark.webp          full-resolution originals, copied byte for byte
  assets/wallpaper-light.webp
  overlay/usr/share/ciorba/ciorbafetch.png   centred square crop, 600x600, size-optimised
  assets/wallpaper-<slug>-{dark,light}.webp   the release pair: borderless input cropped to 16:9, with the folk
                                              border drawn on (folk_border.py); slugs are listed in releases.py

The original import wrapped the supplied 512x512 JPEG in an SVG after cutting
out the disc. The current assets/logo.svg is a hand-drawn vector. Passing
--logo explicitly replaces it with a raster-backed SVG. Omit --logo when
importing other images to preserve the vector mark.

Needs: python3-pil
"""
import argparse
import base64
import io
import os
import shutil
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import folk_border  # noqa: E402
import releases  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, "assets")


def disc_png(src):
    """Cut the round logo out of its white JPEG background -> 512x512 RGBA."""
    im = Image.open(src).convert("RGB")
    w, h = im.size
    # locate the disc by scanning the middle row/column for the first non-white pixel
    def extent(line):
        idx = [i for i, p in enumerate(line) if sum(p) < 720]
        return idx[0], idx[-1]
    x0, x1 = extent([im.getpixel((x, h // 2)) for x in range(w)])
    y0, y1 = extent([im.getpixel((w // 2, y)) for y in range(h)])
    box = (x0, y0, x1 + 1, y1 + 1)
    side = min(box[2] - box[0], box[3] - box[1])
    box = (box[0], box[1], box[0] + side, box[1] + side)
    out = im.crop(box).resize((512, 512), Image.LANCZOS).convert("RGBA")
    # anti-aliased circular mask, 3px inside the edge to drop the JPEG's white fringe
    ss = 4
    mask = Image.new("L", (512 * ss, 512 * ss), 0)
    r = 253 * ss
    ImageDraw.Draw(mask).ellipse((256 * ss - r, 256 * ss - r, 256 * ss + r, 256 * ss + r), fill=255)
    out.putalpha(mask.resize((512, 512), Image.LANCZOS))
    return out


def write_logo(src):
    os.makedirs(ASSETS, exist_ok=True)
    shutil.copyfile(src, os.path.join(ASSETS, "logo-original.jpg"))
    buf = io.BytesIO()
    disc_png(src).save(buf, "PNG", optimize=True)
    b64 = base64.b64encode(buf.getvalue()).decode()
    svg = ('<?xml version="1.0" encoding="UTF-8"?>\n'
           '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
           'width="512" height="512" viewBox="0 0 512 512">\n'
           '  <title>CiorbaOS</title>\n'
           f'  <image width="512" height="512" xlink:href="data:image/png;base64,{b64}"/>\n'
           '</svg>\n')
    with open(os.path.join(ASSETS, "logo.svg"), "w", encoding="utf-8") as f:
        f.write(svg)
    print("logo.svg", len(svg) // 1024, "KiB")


def write_photo(src):
    im = Image.open(src).convert("RGB")
    im.save(os.path.join(ASSETS, "ciorbafetch-source.png"), optimize=True)
    w, h = im.size
    s = min(w, h)
    sq = im.crop(((w - s) // 2, (h - s) // 2, (w - s) // 2 + s, (h - s) // 2 + s)).resize((600, 600), Image.LANCZOS)
    dst = os.path.join(ROOT, "overlay/usr/share/ciorba/ciorbafetch.png")
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    sq.save(dst, optimize=True)
    size = os.path.getsize(dst)
    if size > 350 * 1024:
        # ciorbafetch sends the whole file to the terminal: fall back to a 256-colour palette
        sq.quantize(256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.FLOYDSTEINBERG).save(dst, optimize=True)
        print(f"photo was {size // 1024} KiB, quantised to 256 colours")
    print("ciorbafetch.png", os.path.getsize(dst) // 1024, "KiB")


def write_avatar(src):
    """Smiling bowl: cut the disc out of the white square -> assets/avatar.png (512) + skel files."""
    out = disc_png(src)
    out.save(os.path.join(ASSETS, "avatar.png"), optimize=True)
    for rel in ("overlay/etc/skel/.face", "overlay/usr/share/pixmaps/faces/ciorba-bowl.png"):
        dst = os.path.join(ROOT, rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        out.save(dst, "PNG", optimize=True)   # .face has no extension but is read as an image by content
    print("avatar", out.size, os.path.getsize(os.path.join(ASSETS, "avatar.png")) // 1024, "KiB")


def write_wallpaper(src, name):
    # Full resolution, no recompression: a WEBP source is copied as is (the owner's
    # 8000x4500 dark one is ~4.5 MB; the same pixels as PNG would be ~30 MB).
    dst = os.path.join(ASSETS, name)
    if src.lower().endswith(".webp") and name.endswith(".webp"):
        shutil.copyfile(src, dst)
    else:
        Image.open(src).convert("RGB").save(dst, **({"lossless": True, "method": 6} if name.endswith(".webp") else {"optimize": True}))
    print(name, Image.open(dst).size, os.path.getsize(dst) // 1024, "KiB")


def write_release_wallpapers(dark, light, slug, allow_upscale=False):
    """Both images are checked and bordered before either file is written."""
    done = {}
    for variant, src in (("dark", dark), ("light", light)):
        with Image.open(src) as im:
            done[variant] = folk_border.bordered(im, variant, allow_upscale)
    for variant, im in done.items():
        name = releases.asset_name(slug, variant)
        dst = os.path.join(ASSETS, name)
        im.save(dst, "WEBP", quality=95, method=6)
        print(name, im.size, os.path.getsize(dst) // 1024, "KiB")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--logo")
    ap.add_argument("--photo")
    ap.add_argument("--dark")
    ap.add_argument("--light")
    ap.add_argument("--avatar")
    ap.add_argument("--release-dark", help="borderless dark wallpaper of a major release")
    ap.add_argument("--release-light", help="borderless light wallpaper of a major release")
    slugs = [slug for slug, _title in releases.RELEASES]
    ap.add_argument("--release", choices=slugs, default=slugs[-1], help="release slug (default: %(default)s)")
    ap.add_argument("--allow-upscale", action="store_true", help="accept release images below 3840x2160")
    a = ap.parse_args()
    if bool(a.release_dark) != bool(a.release_light):
        ap.error("--release-dark and --release-light go together")
    os.makedirs(ASSETS, exist_ok=True)
    if a.logo: write_logo(a.logo)
    if a.photo: write_photo(a.photo)
    if a.dark: write_wallpaper(a.dark, "wallpaper-dark.webp")
    if a.light: write_wallpaper(a.light, "wallpaper-light.webp")
    if a.avatar: write_avatar(a.avatar)
    if a.release_dark:
        try:
            write_release_wallpapers(a.release_dark, a.release_light, a.release, a.allow_upscale)
        except ValueError as e:
            sys.exit(f"error: {e}")


if __name__ == "__main__":
    main()
