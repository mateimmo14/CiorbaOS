#!/usr/bin/env python3
# SPDX-License-Identifier: PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: 2026 mateimmo14
"""Release wallpapers: 16:9 crop, folk border geometry, size check and default selection.

Needs python3-pil; skips without it. Run: python3 tests/wallpaper-test.py
"""
import os
import sys
import tempfile

try:
    from PIL import Image, ImageChops
except ImportError:
    print("SKIP wallpaper-test: Pillow (python3-pil) is not installed")
    sys.exit(0)

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "artwork"))
import folk_border as fb  # noqa: E402
import releases  # noqa: E402

GREY = (90, 100, 110)


def same(a, b):
    return ImageChops.difference(a, b).getbbox() is None


def raises(fn, text):
    try:
        fn()
    except ValueError as e:
        assert text in str(e), e
    else:
        raise AssertionError("expected ValueError")


def crop():
    for size, want in (((4000, 3000), (4000, 2250)), ((5000, 2160), (3840, 2160)), ((3840, 2400), (3840, 2160)),
                       ((8000, 4500), (8000, 4500)), ((4097, 2305), (4096, 2304))):
        assert fb.crop_16_9(Image.new("RGB", size)).size == want, size
    im = Image.new("RGB", (400, 300), "black")
    im.putpixel((200, 150), (255, 0, 0))
    out = fb.crop_16_9(im)
    assert out.getpixel((200, 150 - (300 - 225) // 2)) == (255, 0, 0), "crop must be centred"


def size_check():
    for size in ((3839, 2160), (3840, 2159), (1920, 1080)):
        raises(lambda: fb.bordered(Image.new("RGB", size), "dark"), "smaller than 3840x2160")
    assert fb.bordered(Image.new("RGB", (1920, 1080), GREY), "dark", allow_upscale=True).size == (3840, 2160)


def geometry():
    for variant in ("dark", "light"):
        colours = {tuple(int(h[i:i + 2], 16) for i in (1, 3, 5)) for h in fb.COLOURS[variant].values()}
        for width in (3840, 4096, 8000):
            height = width * 9 // 16
            out = fb.bordered(Image.new("RGB", (width, height), GREY), variant)
            h = fb.band_height(variant, width)
            assert 0.055 < h / height < 0.095, (variant, width, h)
            top, bottom = out.crop((0, 0, width, h)), out.crop((0, height - h, width, height))
            assert same(bottom, top.transpose(Image.FLIP_TOP_BOTTOM)), "top/bottom symmetry"
            assert same(top, top.transpose(Image.FLIP_LEFT_RIGHT)), "left/right symmetry"
            assert {c for _n, c in top.getcolors(256)} == colours, "hard edges: only palette colours"
            assert out.getpixel((width // 2, h)) == GREY and out.getpixel((width // 2, height - h - 1)) == GREY
        # whole repeats: shifting a 3840 px band by one period changes nothing
        band = fb.band(variant, 3840)
        period = 3840 // fb.REPEATS
        assert period * fb.REPEATS == 3840
        assert same(band.crop((period, 0, 3840, band.height)), band.crop((0, 0, 3840 - period, band.height)))


def selection():
    two = [("aaa", "Aaa"), ("bbb", "Bbb")]
    with tempfile.TemporaryDirectory() as d:
        def touch(slug, variant):
            open(os.path.join(d, releases.asset_name(slug, variant)), "wb").close()

        assert releases.release_wallpapers(d, two) == ({}, releases.CLASSIC)
        touch("aaa", "dark")
        raises(lambda: releases.release_wallpapers(d, two), "wallpaper-aaa-light.webp")
        touch("aaa", "light")
        images, defaults = releases.release_wallpapers(d, two)
        assert defaults == {"dark": "aaa-de-seara", "light": "aaa-de-zi"} and images["aaa-de-zi"][1] == "Aaa de Zi"
        touch("bbb", "dark")
        touch("bbb", "light")
        images, defaults = releases.release_wallpapers(d, two)
        assert defaults["dark"] == "bbb-de-seara" and set(images) == {"aaa-de-seara", "aaa-de-zi",
                                                                     "bbb-de-seara", "bbb-de-zi"}


for test in (crop, size_check, geometry, selection):
    test()
    print("ok", test.__name__)
