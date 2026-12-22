#!/usr/bin/env python3
# SPDX-License-Identifier: PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: 2026 mateimmo14
"""Hand-drawn (from code) app icons for the default CiorbaOS apps.

Every icon is a 512x512 SVG: a soft rounded tile with a vertical gradient and a glyph in
sour-cream white with one accent colour. Same corner radius, same lighting, same stroke
weights everywhere, so the dock and the overview look like one family.

generate.py writes these into the `Ciorba` icon theme under the *real icon names* of
the apps (org.gnome.Nautilus, kitty, ...), so no .desktop file has to be edited.

  python3 artwork/appicons.py sheet OUT.png   # contact sheet to eyeball the set
"""
import math
import os
import subprocess
import sys

CREAM = "#FFF4DE"
CREAM_2 = "#E6CFA3"
TOMATO = "#E2552B"
PAPRIKA = "#B8321E"
BROTH = "#2B1810"
BROTH_2 = "#4A2418"
PARSLEY = "#5B9A3C"
LEMON = "#F2C14E"
CARROT = "#F08A24"
WOOD = "#9A5A32"


def tile(top, bottom, body, uid):
    """Rounded tile: drop shadow, gradient, thin top highlight."""
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="512" height="512" viewBox="0 0 512 512">'
        '<defs>'
        f'<linearGradient id="{uid}g" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{top}"/>'
        f'<stop offset="1" stop-color="{bottom}"/></linearGradient>'
        f'<linearGradient id="{uid}h" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity=".38"/>'
        '<stop offset=".5" stop-color="#fff" stop-opacity="0"/></linearGradient>'
        f'<filter id="{uid}s" x="-20%" y="-20%" width="140%" height="150%"><feGaussianBlur stdDeviation="9"/></filter>'
        '</defs>'
        f'<rect x="34" y="46" width="444" height="444" rx="110" fill="#000" opacity=".28" filter="url(#{uid}s)"/>'
        f'<rect x="32" y="28" width="448" height="448" rx="110" fill="url(#{uid}g)"/>'
        f'<rect x="33.500" y="29.500" width="445" height="445" rx="108.500" fill="none" stroke="url(#{uid}h)" stroke-width="3"/>'
        f'{body}</svg>'
    )


def _gear(cx, cy, r_out, r_in, teeth, hole):
    """Gear outline (trapezoid teeth) plus a round hole, for fill-rule=evenodd."""
    pts = []
    pitch = 2 * math.pi / teeth
    for k in range(teeth):
        a = k * pitch - math.pi / 2
        for r, da in ((r_in, -0.36 * pitch), (r_out, -0.2 * pitch), (r_out, 0.2 * pitch), (r_in, 0.36 * pitch)):
            pts.append(f"{cx + r * math.cos(a + da):.1f},{cy + r * math.sin(a + da):.1f}")
    ring = "M" + " L".join(pts) + "Z"
    hole_path = f"M{cx - hole},{cy} a{hole},{hole} 0 1 0 {2 * hole},0 a{hole},{hole} 0 1 0 {-2 * hole},0Z"
    return ring + hole_path


def _rod_beads(y, xs, fills):
    out = [f'<path d="M122 {y} H390" stroke="{CREAM}" stroke-width="8" stroke-linecap="round"/>']
    for x, f in zip(xs, fills):
        out.append(f'<circle cx="{x}" cy="{y}" r="25" fill="{f}" stroke="#00000033" stroke-width="3"/>')
    return "".join(out)


# --------------------------------------------------------------------- glyphs --
def files():
    return tile("#F2724A", "#B8321E", (
        f'<path d="M104 372V164a26 26 0 0 1 26-26h74l38 36h110a26 26 0 0 1 26 26v176a26 26 0 0 1-26 26H130a26 26 0 0 1-26-26Z" fill="{CREAM_2}"/>'
        f'<rect x="96" y="214" width="320" height="170" rx="28" fill="{CREAM}"/>'
        f'<rect x="96" y="214" width="320" height="30" rx="15" fill="#fff" opacity=".55"/>'
        f'<circle cx="256" cy="304" r="22" fill="{TOMATO}"/>'
        f'<path d="M256 282c6-12 20-14 28-8-4 12-18 16-28 8Z" fill="{PARSLEY}"/>'), "fi")


def terminal():
    return tile("#5B3022", "#2B1810", (
        f'<path d="M226 150c-14-16 14-28 0-46M286 150c-14-16 14-28 0-46" fill="none" stroke="{CREAM}" stroke-width="12" stroke-linecap="round" opacity=".6"/>'
        f'<path d="M136 244H376V318a76 76 0 0 1-76 76H212a76 76 0 0 1-76-76Z" fill="{CREAM}"/>'
        f'<rect x="96" y="262" width="46" height="26" rx="13" fill="{CREAM_2}"/><rect x="370" y="262" width="46" height="26" rx="13" fill="{CREAM_2}"/>'
        f'<path d="M124 244C124 184 388 184 388 244Z" fill="{TOMATO}"/>'
        f'<circle cx="256" cy="190" r="15" fill="{CREAM}"/>'
        f'<path d="M198 292l36 26-36 26" fill="none" stroke="{BROTH}" stroke-width="16" stroke-linecap="round" stroke-linejoin="round"/>'
        f'<path d="M252 350h56" stroke="{TOMATO}" stroke-width="16" stroke-linecap="round"/>'), "te")


def text_editor():
    return tile("#F7BE4C", "#D9801C", (
        f'<rect x="124" y="98" width="220" height="300" rx="26" fill="{CREAM}"/>'
        f'<path d="M158 168H310M158 218H310M158 268H262" stroke="{CREAM_2}" stroke-width="16" stroke-linecap="round"/>'
        f'<path d="M408 418L296 306" stroke="{WOOD}" stroke-width="30" stroke-linecap="round"/>'
        f'<ellipse cx="282" cy="292" rx="52" ry="34" transform="rotate(45 282 292)" fill="#B9703F"/>'
        f'<ellipse cx="274" cy="284" rx="34" ry="20" transform="rotate(45 274 284)" fill="#fff" opacity=".18"/>'), "ed")


def settings():
    return tile("#7DBB57", "#3F7A2A", (
        f'<path d="{_gear(256, 256, 150, 114, 10, 50)}" fill="{CREAM}" fill-rule="evenodd"/>'
        f'<circle cx="256" cy="256" r="30" fill="{TOMATO}"/>'), "se")


def system_monitor():
    return tile("#D8492F", "#8E2415", (
        f'<rect x="100" y="108" width="312" height="312" rx="40" fill="{CREAM}"/>'
        f'<rect x="100" y="108" width="312" height="70" rx="40" fill="{CREAM_2}"/><rect x="100" y="140" width="312" height="38" fill="{CREAM_2}"/>'
        f'<circle cx="160" cy="143" r="16" fill="{TOMATO}"/><circle cx="208" cy="143" r="16" fill="{LEMON}"/><circle cx="256" cy="143" r="16" fill="{PARSLEY}"/>'
        f'<rect x="140" y="204" width="232" height="176" rx="24" fill="{BROTH}"/>'
        f'<path d="M160 340l44-52 36 30 40-70 32 36 20-28" fill="none" stroke="{LEMON}" stroke-width="14" stroke-linecap="round" stroke-linejoin="round"/>'
        f'<path d="M150 226a8 8 0 0 1 8-8h196a8 8 0 0 1 8 8v4H150Z" fill="#fff" opacity=".12"/>'), "sm")


def browser():
    return tile("#5A9BE6", "#2A5DA8", (
        f'<circle cx="256" cy="256" r="140" fill="{CREAM}"/>'
        f'<g fill="none" stroke="#2A5DA8" stroke-width="14" stroke-linecap="round">'
        f'<ellipse cx="256" cy="256" rx="60" ry="140"/><path d="M116 256H396"/>'
        f'<path d="M136 192Q256 226 376 192M136 320Q256 286 376 320"/></g>'
        f'<circle cx="256" cy="256" r="140" fill="none" stroke="#fff" stroke-opacity=".5" stroke-width="6"/>'
        f'<circle cx="352" cy="170" r="22" fill="{TOMATO}" stroke="{CREAM}" stroke-width="8"/>'), "br")


def calculator():
    return tile("#F7A042", "#CF6A14", (
        f'<rect x="102" y="112" width="308" height="288" rx="34" fill="none" stroke="{CREAM}" stroke-width="22"/>'
        + _rod_beads(180, (160, 204, 248, 352), (CREAM, CREAM, CREAM, TOMATO))
        + _rod_beads(256, (160, 300, 344, 388), (TOMATO, CREAM, CREAM, CREAM))
        + _rod_beads(332, (160, 204, 296, 340), (CREAM, CREAM, TOMATO, TOMATO))), "ca")


def doc_viewer():
    return tile("#A8603A", "#5E2E18", (
        f'<path d="M256 152C222 122 164 120 108 140V382C164 362 222 366 256 398Z" fill="{CREAM}"/>'
        f'<path d="M256 152C290 122 348 120 404 140V382C348 362 290 366 256 398Z" fill="{CREAM_2}"/>'
        f'<path d="M144 190q54-12 86 8M144 236q54-12 86 8M144 282q54-12 86 8" fill="none" stroke="#C9AE7B" stroke-width="12" stroke-linecap="round"/>'
        f'<path d="M282 198q32-20 86-8M282 244q32-20 86-8M282 290q32-20 86-8" fill="none" stroke="#B89A66" stroke-width="12" stroke-linecap="round"/>'
        f'<path d="M318 128h40v104l-20-18-20 18Z" fill="{TOMATO}"/>'), "dv")


def image_viewer():
    return tile("#55BBAD", "#2A7C76", (
        f'<rect x="96" y="116" width="320" height="280" rx="30" fill="{CREAM}"/>'
        f'<clipPath id="ivc"><rect x="126" y="146" width="260" height="220" rx="14"/></clipPath>'
        f'<g clip-path="url(#ivc)"><rect x="126" y="146" width="260" height="220" fill="#9CCBEF"/>'
        f'<circle cx="332" cy="200" r="26" fill="{LEMON}"/>'
        f'<path d="M110 380L206 250L262 322L312 262L400 380Z" fill="{PARSLEY}"/>'
        f'<path d="M206 250L232 285L206 276L184 285Z" fill="#fff" opacity=".7"/></g>'), "iv")


def disks():
    return tile("#82C8EC", "#3F8FC0", (
        f'<rect x="146" y="90" width="220" height="332" rx="34" fill="{CREAM}"/>'
        f'<path d="M146 214H366" stroke="#A9C7D8" stroke-width="10"/>'
        f'<rect x="322" y="132" width="14" height="52" rx="7" fill="#8AA9BC"/><rect x="322" y="240" width="14" height="86" rx="7" fill="#8AA9BC"/>'
        f'<circle cx="194" cy="140" r="17" fill="{TOMATO}"/><rect x="178" y="258" width="46" height="30" rx="6" fill="{LEMON}" transform="rotate(-6 200 272)"/>'
        f'<rect x="168" y="420" width="30" height="16" rx="6" fill="#2F6F98"/><rect x="314" y="420" width="30" height="16" rx="6" fill="#2F6F98"/>'
        f'<rect x="146" y="90" width="220" height="40" rx="20" fill="#fff" opacity=".4"/>'), "di")


def archive():
    return tile("#EBB83E", "#BB8014", (
        f'<rect x="164" y="98" width="184" height="52" rx="16" fill="{PAPRIKA}"/>'
        f'<rect x="164" y="98" width="184" height="18" rx="9" fill="#fff" opacity=".22"/>'
        f'<path d="M178 150H334V178c40 20 48 46 48 78V352a50 50 0 0 1-50 50H180a50 50 0 0 1-50-50V256c0-32 8-58 48-78Z" fill="{CREAM}"/>'
        f'<rect x="150" y="232" width="212" height="112" rx="16" fill="{TOMATO}"/>'
        f'<path d="M256 232V344" stroke="{CREAM}" stroke-width="10" stroke-dasharray="14 12"/>'
        f'<rect x="236" y="276" width="40" height="26" rx="8" fill="{CREAM}"/>'
        f'<path d="M158 196c-16 16-20 32-20 60" fill="none" stroke="#fff" stroke-width="12" stroke-linecap="round" opacity=".65"/>'), "ar")


def video():
    return tile("#A862B2", "#66307C", (
        f'<path d="M256 168L196 106M256 168L318 106" stroke="{CREAM}" stroke-width="14" stroke-linecap="round"/>'
        f'<rect x="88" y="166" width="336" height="222" rx="38" fill="{CREAM}"/>'
        f'<rect x="118" y="196" width="276" height="162" rx="22" fill="{BROTH}"/>'
        f'<path d="M232 226V328L318 277Z" fill="{TOMATO}" stroke="{CREAM}" stroke-width="12" stroke-linejoin="round"/>'
        f'<rect x="152" y="388" width="34" height="18" rx="6" fill="{CREAM_2}"/><rect x="326" y="388" width="34" height="18" rx="6" fill="{CREAM_2}"/>'
        f'<path d="M126 206q60-12 130-12" fill="none" stroke="#fff" stroke-opacity=".12" stroke-width="12" stroke-linecap="round"/>'), "tv")


def tweaks():
    def row(y, x0, x1, knob_x, fill):
        return (f'<path d="M{x0} {y}H{x1}" stroke="{CREAM}" stroke-width="16" stroke-linecap="round" opacity=".5"/>'
                f'<path d="M{x0} {y}H{knob_x}" stroke="{CREAM}" stroke-width="16" stroke-linecap="round"/>'
                f'<circle cx="{knob_x}" cy="{y}" r="32" fill="{fill}" stroke="{CREAM}" stroke-width="12"/>')
    return tile("#7488A3", "#3F4D64", (
        row(170, 118, 394, 190, TOMATO) + row(256, 118, 394, 322, LEMON) + row(342, 118, 394, 246, PARSLEY)), "tw")


def logs():
    rows = "".join(
        f'<rect x="196" y="{y}" width="34" height="14" rx="7" fill="{TOMATO}"/>'
        f'<rect x="242" y="{y}" width="{w}" height="14" rx="7" fill="#CDB78C"/>'
        for y, w in ((158, 96), (206, 74), (254, 100), (302, 60), (350, 88)))
    rings = "".join(f'<rect x="124" y="{y}" width="56" height="16" rx="8" fill="{PAPRIKA}"/>' for y in (136, 196, 256, 316, 376))
    return tile("#D0954F", "#9C6624", (
        f'<rect x="150" y="100" width="244" height="316" rx="28" fill="{CREAM}"/>'
        f'<rect x="150" y="100" width="54" height="316" rx="28" fill="{CREAM_2}"/><rect x="176" y="100" width="28" height="316" fill="{CREAM_2}"/>'
        + rows + rings), "lo")


def backups():
    """Murături: a pickle jar (pickled preserves = backups) with a "restore" clock-arrow on the label."""
    cx, cy, r = 256, 330, 56
    # counter-clockwise "restore" arrow: a polyline arc (no SVG arc-flag ambiguity) with a triangular head
    start, sweep, rad = -45.0, 275.0, 30
    pts = []
    for i in range(0, 56):
        a = math.radians(start - sweep * i / 55)
        pts.append(f"{cx + rad * math.cos(a):.1f},{cy + rad * math.sin(a):.1f}")
    arc = "M" + " L".join(pts)
    ae = math.radians(start - sweep)
    ex, ey = cx + rad * math.cos(ae), cy + rad * math.sin(ae)
    tx, ty = math.sin(ae), -math.cos(ae)          # direction of travel at the end of the arc
    nx, ny = -ty, tx
    head = (f"M{ex + tx * 17:.1f},{ey + ty * 17:.1f} L{ex + nx * 14:.1f},{ey + ny * 14:.1f} "
            f"L{ex - nx * 14:.1f},{ey - ny * 14:.1f}Z")
    return tile("#9AB23C", "#51701B", (
        f'<rect x="164" y="98" width="184" height="52" rx="16" fill="{TOMATO}"/>'
        f'<rect x="164" y="98" width="184" height="18" rx="9" fill="#fff" opacity=".25"/>'
        f'<path d="M178 150H334V178c40 20 48 46 48 78V352a50 50 0 0 1-50 50H180a50 50 0 0 1-50-50V256c0-32 8-58 48-78Z" fill="{CREAM}"/>'
        # the brine, with two gherkins floating in it
        f'<path d="M152 214H360c14 12 22 28 22 42V352a50 50 0 0 1-50 50H180a50 50 0 0 1-50-50V256c0-14 8-30 22-42Z" fill="#CFE6A8" opacity=".85"/>'
        f'<g stroke="#3E7229" stroke-width="5"><rect x="150" y="196" width="104" height="40" rx="20" fill="{PARSLEY}" transform="rotate(-12 202 216)"/>'
        f'<rect x="260" y="212" width="98" height="38" rx="19" fill="#6FAE48" transform="rotate(10 309 231)"/></g>'
        f'<g fill="#3E7229" opacity=".7"><circle cx="180" cy="208" r="4"/><circle cx="214" cy="214" r="4"/><circle cx="292" cy="228" r="4"/><circle cx="326" cy="236" r="4"/></g>'
        # label with the restore arrow
        f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{TOMATO}" stroke="{CREAM}" stroke-width="8"/>'
        f'<path d="{arc}" fill="none" stroke="{CREAM}" stroke-width="9" stroke-linecap="round" stroke-linejoin="round"/>'
        f'<path d="{head}" fill="{CREAM}" stroke="{CREAM}" stroke-width="4" stroke-linejoin="round"/>'
        f'<path d="M{cx} {cy - 15}V{cy}L{cx + 11} {cy + 7}" fill="none" stroke="{CREAM}" stroke-width="8" stroke-linecap="round" stroke-linejoin="round"/>'
        f'<path d="M158 262c-14 16-18 34-18 56" fill="none" stroke="#fff" stroke-width="12" stroke-linecap="round" opacity=".6"/>'), "bk")


def drivers():
    pins = "".join(f'<rect x="{x}" y="96" width="22" height="48" rx="8" fill="{CREAM_2}"/><rect x="{x}" y="368" width="22" height="48" rx="8" fill="{CREAM_2}"/>'
                   f'<rect x="96" y="{x}" width="48" height="22" rx="8" fill="{CREAM_2}"/><rect x="368" y="{x}" width="48" height="22" rx="8" fill="{CREAM_2}"/>'
                   for x in (166, 245, 324))
    return tile("#6E7FA6", "#394B72", (
        pins +
        f'<rect x="136" y="136" width="240" height="240" rx="34" fill="{CREAM}"/>'
        f'<rect x="184" y="184" width="144" height="144" rx="20" fill="#394B72"/>'
        f'<path d="M222 292V222l34 34 34-34v70" fill="none" stroke="{CREAM}" stroke-width="16" stroke-linecap="round" stroke-linejoin="round"/>'
        f'<circle cx="352" cy="160" r="9" fill="{TOMATO}"/>'), "dr")


def gusturi():
    """Gusturi (quick settings): a salt shaker ("pune sare după gust") with a few falling grains and a heart."""
    holes = "".join(f'<circle cx="{x}" cy="{y}" r="7" fill="{BROTH}" opacity=".5"/>'
                    for x, y in ((226, 138), (256, 138), (286, 138), (241, 160), (271, 160)))
    heart = ("M256 384C218 356 218 318 244 318C252 318 256 324 256 329C256 324 260 318 268 318C294 318 294 356 256 384Z")
    shaker = (
        f'<g transform="translate(2 -24) scale(1.1) translate(-32 -4) rotate(22 256 300)">'
        f'<path d="M196 196H316L350 372a28 28 0 0 1-28 32H190a28 28 0 0 1-28-32Z" fill="{CREAM}"/>'
        f'<path d="M178 292H334L350 372a28 28 0 0 1-28 32H190a28 28 0 0 1-28-32Z" fill="{CREAM_2}"/>'
        f'<rect x="182" y="170" width="148" height="30" rx="15" fill="{CREAM}"/>'
        f'<path d="M198 176V150a58 38 0 0 1 116 0V176Z" fill="{CREAM_2}"/>'
        f'<path d="M198 176V150a58 38 0 0 1 116 0V176Z" fill="#fff" opacity=".18"/>'
        + holes +
        f'<path d="{heart}" fill="{TOMATO}"/>'
        f'<path d="M188 222L178 330" stroke="#fff" stroke-width="12" stroke-linecap="round" opacity=".6"/>'
        f'</g>')
    grains = "".join(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{CREAM}"/>'
                     for x, y, r in ((392, 128, 9), (424, 172, 8), (404, 220, 10), (436, 256, 7), (414, 306, 9), (380, 176, 6), (444, 214, 6)))
    return tile("#EC8DA8", "#A93A66", shaker + grains, "gu")


def games():
    return tile("#6FB04C", "#336B22", (
        f'<path d="M150 170H362a68 68 0 0 1 66 54l24 100a46 46 0 0 1-80 40l-30-44H170l-30 44a46 46 0 0 1-80-40l24-100a68 68 0 0 1 66-54Z" fill="{CREAM}"/>'
        f'<path d="M180 214V282M146 248H214" stroke="{BROTH}" stroke-width="22" stroke-linecap="round"/>'
        f'<circle cx="322" cy="222" r="18" fill="{TOMATO}"/><circle cx="372" cy="262" r="18" fill="{LEMON}"/>'
        f'<circle cx="272" cy="262" r="18" fill="#4D8FD8"/><circle cx="322" cy="302" r="18" fill="{PARSLEY}"/>'), "ga")


def everything():
    return tile("#E86A3E", "#A82A18", (
        f'<path d="M96 262H416c0 84-60 138-160 138S96 346 96 262Z" fill="{CREAM}"/>'
        f'<path d="M96 262H416" stroke="{CREAM_2}" stroke-width="10"/>'
        f'<path d="M176 226c-18-26 18-40 0-70M256 226c-18-26 18-40 0-70M336 226c-18-26 18-40 0-70" fill="none" stroke="{CREAM}" stroke-width="14" stroke-linecap="round" opacity=".75"/>'
        f'<circle cx="190" cy="318" r="14" fill="{TOMATO}"/><circle cx="256" cy="346" r="14" fill="{PARSLEY}"/><circle cx="322" cy="318" r="14" fill="{LEMON}"/>'), "ev")


def screenshot():
    """Poză la oală (XFCE screenshooter): a camera pointed at a pot, the lens is the pot's lid."""
    return tile("#E2734A", "#A8381C", (
        f'<rect x="184" y="132" width="144" height="60" rx="18" fill="{CREAM_2}"/>'
        f'<rect x="96" y="168" width="320" height="222" rx="42" fill="{CREAM}"/>'
        f'<circle cx="256" cy="278" r="84" fill="{BROTH}" stroke="{CREAM_2}" stroke-width="14"/>'
        f'<circle cx="256" cy="278" r="50" fill="{TOMATO}"/>'
        f'<circle cx="238" cy="260" r="14" fill="#fff" opacity=".45"/>'
        f'<circle cx="370" cy="214" r="13" fill="{LEMON}"/>'), "ss")


def tray():
    """Tava (XFCE clipman, clipboard history): a serving platter under a cloche, the copies stay warm."""
    return tile("#F2B54A", "#C47B1A", (
        f'<ellipse cx="256" cy="330" rx="184" ry="42" fill="{CREAM_2}"/>'
        f'<path d="M154 314a102 102 0 0 1 204 0Z" fill="{CREAM}"/>'
        f'<path d="M180 290a80 80 0 0 1 60-58" fill="none" stroke="#fff" stroke-width="12" stroke-linecap="round" opacity=".6"/>'
        f'<circle cx="256" cy="200" r="18" fill="{TOMATO}"/>'
        f'<ellipse cx="256" cy="338" rx="184" ry="30" fill="{CREAM}"/>'
        f'<ellipse cx="256" cy="338" rx="150" ry="20" fill="none" stroke="{CREAM_2}" stroke-width="8"/>'), "tg")


def volume():
    """Volum (pavucontrol, multimedia-volume-control): a loudspeaker with two sound waves, like a pot that sings."""
    return tile("#8AB8F0", "#2F5FAE", (
        f'<path d="M118 206H184L282 130V382L184 306H118Z" fill="{CREAM}" stroke="{CREAM}" stroke-width="24" stroke-linejoin="round"/>'
        f'<path d="M322 204q34 52 0 104" fill="none" stroke="{LEMON}" stroke-width="24" stroke-linecap="round"/>'
        f'<path d="M370 170q62 86 0 172" fill="none" stroke="{CREAM}" stroke-width="20" stroke-linecap="round" opacity=".9"/>'), "vo")


def bluetooth():
    """Bluetooth (blueman): the rune in cream, with a tomato dot where the pairing happens."""
    return tile("#5C9DE8", "#1F4E8C", (
        f'<path d="M190 178L322 306L256 372V140L322 206L190 334" fill="none" stroke="{CREAM}" stroke-width="34" stroke-linecap="round" stroke-linejoin="round"/>'
        f'<circle cx="256" cy="256" r="18" fill="{TOMATO}" stroke="{CREAM}" stroke-width="6"/>'), "bt")


# ------------------------------------------------- the drawer and the spice rack --
def help_book():
    """Bunica (Help/yelp): grandma's cookbook, she knows the answer to everything."""
    return tile("#C25670", "#6E1F36", (
        f'<rect x="140" y="104" width="248" height="316" rx="22" fill="{CREAM_2}"/>'
        f'<path d="M380 128V392" stroke="#C9AE7B" stroke-width="4"/>'
        f'<rect x="124" y="92" width="244" height="316" rx="26" fill="{CREAM}"/>'
        f'<rect x="124" y="92" width="44" height="316" rx="22" fill="{CREAM_2}"/><rect x="146" y="92" width="22" height="316" fill="{CREAM_2}"/>'
        f'<path d="M318 84h36v96l-18-16-18 16Z" fill="{PARSLEY}"/>'
        f'<path d="M222 222a46 46 0 1 1 68 40c-15 9-22 18-22 36v10" fill="none" stroke="{TOMATO}" stroke-width="28" stroke-linecap="round" stroke-linejoin="round"/>'
        f'<circle cx="268" cy="358" r="17" fill="{TOMATO}"/>'), "hb")


def extensions():
    """Ingrediente (Extensions): a puzzle piece with a carrot slice, extra ingredients for the shell."""
    piece = ("M132 172H208a44 44 0 1 1 88 0H372V248a44 44 0 1 1 0 88V412H132Z")
    spokes = "".join(
        f'<path d="M252 292L{252 + 30 * math.cos(math.radians(a)):.1f} {292 + 30 * math.sin(math.radians(a)):.1f}" '
        f'stroke="#FFC27A" stroke-width="5" stroke-linecap="round"/>' for a in range(0, 360, 60))
    return tile("#B7CF52", "#5E831A", (
        f'<path d="{piece}" fill="{CREAM}"/>'
        f'<circle cx="252" cy="292" r="56" fill="{CARROT}" stroke="#C8661A" stroke-width="6"/>'
        f'<circle cx="252" cy="292" r="36" fill="none" stroke="#FFC27A" stroke-width="5"/>'
        + spokes +
        f'<circle cx="252" cy="292" r="8" fill="#FFC27A"/>'), "ex")


def market():
    """Piața (Software & Updates): a market stall, where the ingredients (software sources) come from."""
    xs = [104 + i * 61 for i in range(5)]
    stripes = "".join(
        f'<path d="M{x} 118H{x + 61}V186a30.5 30.5 0 0 1-61 0Z" fill="{TOMATO if i % 2 == 0 else CREAM}"/>'
        for i, x in enumerate(xs))
    produce = (f'<circle cx="172" cy="290" r="26" fill="{TOMATO}"/><path d="M172 266c4-10 16-12 22-6-6 8-14 10-22 6Z" fill="{PARSLEY}"/>'
               f'<ellipse cx="246" cy="292" rx="30" ry="24" fill="{LEMON}"/>'
               f'<circle cx="318" cy="288" r="28" fill="{PARSLEY}"/><circle cx="306" cy="280" r="9" fill="#fff" opacity=".3"/>')
    return tile("#4F86C6", "#24497F", (
        f'<rect x="96" y="100" width="320" height="26" rx="13" fill="{CREAM_2}"/>'
        f'<rect x="120" y="200" width="18" height="210" rx="9" fill="{CREAM_2}"/><rect x="374" y="200" width="18" height="210" rx="9" fill="{CREAM_2}"/>'
        + stripes + produce +
        f'<rect x="104" y="310" width="304" height="96" rx="20" fill="{CREAM}"/>'
        f'<path d="M136 342H376M136 374H376" stroke="{CREAM_2}" stroke-width="10" stroke-linecap="round"/>'), "mk")


def language():
    """Limba (Language Support): "limbă" is both tongue and language: a speech bubble with an Ă."""
    return tile("#7C82E2", "#3B3D9C", (
        f'<path d="M168 330L144 410L246 340Z" fill="{CREAM}"/>'
        f'<rect x="100" y="104" width="312" height="244" rx="64" fill="{CREAM}"/>'
        f'<path d="M198 310L256 182L314 310M220 264H292" fill="none" stroke="{BROTH}" stroke-width="26" stroke-linecap="round" stroke-linejoin="round"/>'
        f'<path d="M226 136q30 34 60 0" fill="none" stroke="{TOMATO}" stroke-width="20" stroke-linecap="round"/>'), "la")


def network_tap():
    """Robinetul (Advanced Network Configuration): a kitchen tap, the network flows like water."""
    return tile("#5CC1D6", "#1F7A94", (
        f'<rect x="88" y="138" width="40" height="88" rx="14" fill="{CREAM_2}"/>'
        f'<path d="M118 154H300a72 72 0 0 1 72 72V256H316V232a16 16 0 0 0-16-16H118Z" fill="{CREAM}"/>'
        f'<rect x="206" y="100" width="36" height="60" rx="10" fill="{CREAM_2}"/>'
        f'<rect x="158" y="84" width="132" height="30" rx="15" fill="{TOMATO}"/>'
        f'<path d="M128 164H292" stroke="#fff" stroke-width="10" stroke-linecap="round" opacity=".5"/>'
        f'<path d="M344 266c-12 16-18 25-18 32a18 18 0 0 0 36 0c0-7-6-16-18-32Z" fill="{CREAM}"/>'
        f'<g stroke="{CREAM}" stroke-width="12" stroke-linecap="round"><path d="M344 330L290 396M344 330L398 396M290 396H398"/></g>'
        f'<circle cx="344" cy="330" r="17" fill="{TOMATO}" stroke="{CREAM}" stroke-width="7"/>'
        f'<circle cx="290" cy="396" r="21" fill="{CREAM}"/><circle cx="398" cy="396" r="21" fill="{CREAM}"/>'), "nt")


def alphabet_soup():
    """Supă cu litere (Characters): alphabet soup, letter-shaped pasta floating in tomato broth."""
    noodle = f'fill="none" stroke="{LEMON}" stroke-width="11" stroke-linecap="round" stroke-linejoin="round"'
    return tile("#D07A3E", "#82381A", (
        f'<path d="M176 196c-18-26 18-40 0-70M256 196c-18-26 18-40 0-70M336 196c-18-26 18-40 0-70" fill="none" stroke="{CREAM}" stroke-width="14" stroke-linecap="round" opacity=".75"/>'
        f'<path d="M88 248H424c0 92-66 152-168 152S88 340 88 248Z" fill="{CREAM}"/>'
        f'<ellipse cx="256" cy="250" rx="168" ry="34" fill="{TOMATO}"/>'
        f'<ellipse cx="256" cy="250" rx="168" ry="34" fill="none" stroke="{CREAM_2}" stroke-width="8"/>'
        f'<path d="M170 262L184 232L198 262M176 252H192" {noodle}/>'
        f'<circle cx="250" cy="246" r="13" {noodle}/>'
        f'<path d="M328 236c-6-6-24-4-22 6s22 6 22 16-16 12-24 6M316 274l-3 8" {noodle}/>'
        f'<path d="M120 300c10 30 34 56 70 70" fill="none" stroke="#fff" stroke-width="12" stroke-linecap="round" opacity=".55"/>'), "as")


def fonts():
    """Tăiței (Fonts): letters cut out of rolled dough, like home-made noodles."""
    return tile("#8A5689", "#4A2648", (
        f'<rect x="104" y="108" width="304" height="276" rx="34" fill="{CREAM}" transform="rotate(-4 256 246)"/>'
        f'<path d="M150 318L208 168L266 318M172 266H244" fill="none" stroke="{BROTH_2}" stroke-width="28" stroke-linecap="round" stroke-linejoin="round"/>'
        f'<circle cx="326" cy="282" r="34" fill="none" stroke="{TOMATO}" stroke-width="22"/>'
        f'<path d="M360 240V318" stroke="{TOMATO}" stroke-width="22" stroke-linecap="round"/>'
        f'<g transform="translate(-6 -24) rotate(-14 280 400)"><rect x="150" y="384" width="260" height="38" rx="19" fill="{WOOD}"/>'
        f'<rect x="150" y="384" width="260" height="12" rx="6" fill="#fff" opacity=".2"/>'
        f'<rect x="102" y="394" width="56" height="18" rx="9" fill="#7A4424"/><rect x="402" y="394" width="56" height="18" rx="9" fill="#7A4424"/></g>'), "fo")


def process_thermometer():
    """Termometrul (htop): the oven thermometer, read in the terminal (htop's meter bars on the left)."""
    bars = "".join(
        f'<rect x="98" y="{y}" width="118" height="26" rx="8" fill="none" stroke="{CREAM}" stroke-width="6"/>'
        f'<rect x="106" y="{y + 7}" width="{w}" height="12" rx="4" fill="{c}"/>'
        for y, w, c in ((150, 70, PARSLEY), (196, 96, LEMON), (242, 46, PARSLEY)))
    ticks = "".join(f'<path d="M318 {y}H{350 if i % 2 == 0 else 338}" stroke="{CREAM}" stroke-width="8" stroke-linecap="round"/>'
                    for i, y in enumerate(range(120, 300, 30)))
    return tile("#4E5260", "#22252E", (
        bars +
        f'<path d="M226 126a30 30 0 0 1 60 0V318a62 62 0 1 1-60 0Z" fill="{CREAM}"/>'
        f'<rect x="243" y="190" width="26" height="160" rx="13" fill="{TOMATO}"/>'
        f'<circle cx="256" cy="370" r="40" fill="{TOMATO}"/>'
        f'<circle cx="242" cy="356" r="10" fill="#fff" opacity=".35"/>'
        + ticks +
        f'<path d="M110 330l26 18-26 18" fill="none" stroke="{PARSLEY}" stroke-width="12" stroke-linecap="round" stroke-linejoin="round"/>'
        f'<path d="M150 372h36" stroke="{CREAM}" stroke-width="12" stroke-linecap="round"/>'), "ht")


# ------------------------------------------------------------- our own tools --
def startup():
    """Ce fierbe la pornire: a lidded pot on a small flame, what is cooking when the computer starts."""
    return tile("#4E6E8E", "#22364C", (
        f'<path d="M212 142c-16-18 16-30 0-52M300 142c-16-18 16-30 0-52" fill="none" stroke="{CREAM}" stroke-width="14" stroke-linecap="round" opacity=".7"/>'
        f'<circle cx="256" cy="160" r="18" fill="{CREAM_2}"/><rect x="132" y="170" width="248" height="34" rx="17" fill="{CREAM_2}"/>'
        f'<path d="M146 214H366V288a46 46 0 0 1-46 46H192a46 46 0 0 1-46-46Z" fill="{CREAM}"/>'
        f'<rect x="98" y="228" width="54" height="28" rx="14" fill="{CREAM}"/><rect x="360" y="228" width="54" height="28" rx="14" fill="{CREAM}"/>'
        f'<path d="M256 348c26 28 40 44 40 62a40 34 0 0 1-80 0c0-18 14-34 40-62Z" fill="{CARROT}"/>'
        f'<path d="M256 386c12 13 18 22 18 30a18 16 0 0 1-36 0c0-8 6-17 18-30Z" fill="{LEMON}"/>'
        f'<path d="M140 444H372" stroke="{CREAM}" stroke-width="14" stroke-linecap="round" opacity=".6"/>'), "su")


def updater():
    """Actualizator: a bowl with a big arrow going up, a new helping of the system."""
    return tile("#4FA98A", "#1F6450", (
        f'<path d="M256 80L348 178H290V262H222V178H164Z" fill="{LEMON}" stroke="{LEMON}" stroke-width="16" stroke-linejoin="round"/>'
        f'<path d="M96 290H416c0 72-62 122-160 122S96 362 96 290Z" fill="{CREAM}"/>'
        f'<ellipse cx="256" cy="290" rx="160" ry="26" fill="{TOMATO}" stroke="{CREAM}" stroke-width="10"/>'), "up")


def cookbook():
    """Cartea de bucate: an open recipe book in a green cover, a pot on the left page and the list of
    ingredients on the right (Rețetar, the document viewer, is a plain brown book with lines)."""
    dots = "".join(
        f'<circle cx="290" cy="{y}" r="11" fill="{c}"/><path d="M314 {y}H{x}" stroke="#B89A66" stroke-width="13" stroke-linecap="round"/>'
        for y, x, c in ((188, 376, TOMATO), (236, 356, PARSLEY), (284, 372, CARROT), (332, 344, LEMON)))
    return tile("#F08A4A", "#C0461C", (
        f'<rect x="70" y="120" width="372" height="290" rx="28" fill="#3F6E2A"/>'
        f'<path d="M256 146H104a12 12 0 0 0-12 12V376a12 12 0 0 0 12 12H256Z" fill="{CREAM}"/>'
        f'<path d="M256 146H408a12 12 0 0 1 12 12V376a12 12 0 0 1-12 12H256Z" fill="{CREAM}"/>'
        f'<path d="M256 146V388" stroke="{CREAM_2}" stroke-width="8"/>'
        f'<path d="M150 222c-10-14 10-22 0-38M198 222c-10-14 10-22 0-38" fill="none" stroke="{TOMATO}" stroke-width="11" stroke-linecap="round"/>'
        f'<rect x="114" y="240" width="120" height="20" rx="10" fill="{BROTH_2}"/>'
        f'<path d="M126 266H222V310a26 26 0 0 1-26 26H152a26 26 0 0 1-26-26Z" fill="{TOMATO}"/>'
        + dots +
        f'<path d="M238 388h36v62l-18-15-18 15Z" fill="{LEMON}"/>'), "rb")


def dictionary():
    """DEX rapid: a thick dictionary with a big Ș on the cover."""
    return tile("#46A3A8", "#1B5A66", (
        f'<rect x="132" y="94" width="256" height="324" rx="30" fill="{CREAM_2}"/>'
        f'<path d="M144 388H366" stroke="#B89A66" stroke-width="8" stroke-linecap="round"/>'
        f'<rect x="124" y="86" width="256" height="280" rx="30" fill="{PAPRIKA}"/>'
        f'<rect x="124" y="86" width="44" height="280" rx="22" fill="#000" opacity=".18"/>'
        f'<path d="M314 158C292 130 222 134 222 178C222 222 316 206 316 254C316 300 236 304 212 272" fill="none" stroke="{CREAM}" stroke-width="30" stroke-linecap="round"/>'
        f'<path d="M270 320c10 12 2 26-14 32" fill="none" stroke="{CREAM}" stroke-width="18" stroke-linecap="round"/>'), "dx")


def connect():
    """Ciorba Connect: a phone sending its signal to the pot."""
    return tile("#7C82E2", "#3B3D9C", (
        f'<rect x="126" y="92" width="180" height="328" rx="36" fill="{CREAM}"/>'
        f'<rect x="146" y="132" width="140" height="232" rx="12" fill="{BROTH}"/>'
        f'<path d="M188 112H244" stroke="{CREAM_2}" stroke-width="10" stroke-linecap="round"/><circle cx="216" cy="392" r="14" fill="{CREAM_2}"/>'
        f'<path d="M172 244H260c0 34-18 54-44 54s-44-20-44-54Z" fill="{TOMATO}"/>'
        f'<path d="M216 224c-9-12 9-20 0-34" fill="none" stroke="{CREAM}" stroke-width="10" stroke-linecap="round"/>'
        f'<path d="M336 206q34 50 0 100M376 172q62 84 0 168" fill="none" stroke="{LEMON}" stroke-width="22" stroke-linecap="round"/>'), "cn")


def cleanup():
    """Curățenie: a broom and the sparkle it leaves behind."""
    def spark(x, y, r):
        k = r * .28
        return (f'<path d="M{x} {y - r}L{x + k} {y - k}L{x + r} {y}L{x + k} {y + k}L{x} {y + r}'
                f'L{x - k} {y + k}L{x - r} {y}L{x - k} {y - k}Z" fill="{CREAM}"/>')
    return tile("#5CC1D6", "#1F7A94", (
        f'<g transform="rotate(38 256 256)">'
        f'<rect x="240" y="52" width="32" height="220" rx="16" fill="{WOOD}"/>'
        f'<path d="M212 258H300L350 410a14 14 0 0 1-14 18H176a14 14 0 0 1-14-18Z" fill="{LEMON}"/>'
        f'<path d="M222 320L204 420M256 320V420M290 320L308 420" stroke="#B9801C" stroke-width="10" stroke-linecap="round"/>'
        f'<rect x="204" y="258" width="104" height="44" rx="16" fill="{TOMATO}"/></g>'
        + spark(376, 344, 44) + spark(412, 254, 22) + spark(132, 156, 30)), "cu")


def pipette():
    """Pipetă și Convertor: a dropper letting one drop of colour fall."""
    return tile("#8A6FC0", "#46306E", (
        f'<g transform="rotate(45 256 256)">'
        f'<rect x="212" y="52" width="88" height="112" rx="44" fill="{TOMATO}"/>'
        f'<rect x="184" y="150" width="144" height="40" rx="20" fill="{CREAM_2}"/>'
        f'<path d="M222 190H290V340L266 398H246L222 340Z" fill="{CREAM}"/>'
        f'<path d="M234 270H278V336L260 382H252L234 336Z" fill="{LEMON}"/></g>'
        f'<path d="M122 346c22 30 32 46 32 60a32 30 0 0 1-64 0c0-14 10-30 32-60Z" fill="{LEMON}" stroke="{CREAM}" stroke-width="8"/>'), "pp")


def soup_of_the_day():
    """Ciorba zilei: a calendar page with today's bowl on it."""
    return tile("#F7BE4C", "#D9801C", (
        f'<rect x="108" y="110" width="296" height="304" rx="34" fill="{CREAM}"/>'
        f'<path d="M108 196V144a34 34 0 0 1 34-34H370a34 34 0 0 1 34 34v52Z" fill="{TOMATO}"/>'
        f'<rect x="162" y="82" width="28" height="62" rx="14" fill="{CREAM_2}"/><rect x="322" y="82" width="28" height="62" rx="14" fill="{CREAM_2}"/>'
        f'<path d="M216 272c-12-16 12-24 0-42M256 272c-12-16 12-24 0-42M296 272c-12-16 12-24 0-42" fill="none" stroke="{PAPRIKA}" stroke-width="12" stroke-linecap="round"/>'
        f'<path d="M160 292H352c0 54-38 88-96 88s-96-34-96-88Z" fill="{PAPRIKA}"/>'
        f'<circle cx="222" cy="322" r="11" fill="{LEMON}"/><circle cx="266" cy="340" r="11" fill="{PARSLEY}"/><circle cx="300" cy="316" r="11" fill="{CREAM}"/>'), "cz")


# --------------------------------------------------- our own apps (logo + badge) --
def brand_badge(glyph, viewbox, inner):
    g = {
        "store": '<path d="M-30 -8h60l-6 42h-48z" fill="#fff"/><path d="M-16 -8c0-26 32-26 32 0" fill="none" stroke="#fff" stroke-width="9"/>',
        "welcome": '<path d="M-30 -2L-8 22L32 -26" fill="none" stroke="#fff" stroke-width="13" stroke-linecap="round" stroke-linejoin="round"/>',
        "install": ('<path d="M0 -30V14M-22 -8L0 18L22 -8" fill="none" stroke="#fff" stroke-width="13" stroke-linecap="round" stroke-linejoin="round"/>'
                    '<path d="M-30 32H30" stroke="#fff" stroke-width="11" stroke-linecap="round"/>'),
        "about": '<path d="M0 -6V30" stroke="#fff" stroke-width="15" stroke-linecap="round"/><circle cy="-29" r="9" fill="#fff"/>',
    }[glyph]
    colour = {"store": PARSLEY, "welcome": "#3F7FBF", "install": "#2E8B57", "about": "#B8321E"}[glyph]
    return tile("#5B3022", "#2B1810", (
        f'<svg x="86" y="64" width="340" height="340" viewBox="{viewbox}" preserveAspectRatio="xMidYMid meet">{inner}</svg>'
        f'<g transform="translate(394 394)"><circle r="76" fill="{colour}" stroke="{CREAM}" stroke-width="10"/>'
        f'<g transform="scale(.9)">{g}</g></g>'), "b" + glyph[:2])


# icon name in the Ciorba theme -> drawing
APP_ICONS = {
    "org.gnome.Nautilus": files,
    "kitty": terminal,
    "org.gnome.TextEditor": text_editor,
    "org.gnome.Settings": settings,
    "org.gnome.SystemMonitor": system_monitor,
    "org.gnome.Epiphany": browser,
    "org.gnome.Calculator": calculator,
    "org.gnome.Evince": doc_viewer,
    "org.gnome.eog": image_viewer,
    "org.gnome.DiskUtility": disks,
    "org.gnome.FileRoller": archive,
    "org.gnome.Totem": video,
    "org.gnome.tweaks": tweaks,
    "org.gnome.Logs": logs,
    "jockey": drivers,      # "Drivere" (Additional Drivers)
    "org.gnome.DejaDup": backups,   # "Murături" (Déjà Dup backups)
    "os.ciorba.Gusturi": gusturi,   # "Gusturi" (our own quick settings)
    # our other tools (Icon= in overlay/usr/share/applications; "Despre CiorbaOS" is a logo badge, see generate.py)
    "os.ciorba.Startup": startup,
    "os.ciorba.Upgrade": updater,
    "os.ciorba.Cheatsheet": cookbook,
    "os.ciorba.Dex": dictionary,
    "os.ciorba.Connect": connect,
    "os.ciorba.Clean": cleanup,
    "os.ciorba.Pipeta": pipette,
    "os.ciorba.CiorbaZilei": soup_of_the_day,
    # the rest of the grid (names from rename-apps.py; folders in /etc/dconf/db/local.d/10-ciorba-app-folders)
    "org.gnome.Yelp": help_book,            # "Bunica" (Help)
    "org.gnome.Extensions": extensions,     # "Ingrediente" (Extensions)
    "software-properties": market,          # "Piața" (Software & Updates)
    "ciorba-limba": language,               # "Limba" (Language Support; its stock name preferences-desktop-locale is generic)
    "ciorba-robinet": network_tap,          # "Robinetul" (nm-connection-editor; stock name preferences-system-network is generic)
    "org.gnome.Characters": alphabet_soup,  # "Supă cu litere" (Characters)
    "org.gnome.font-viewer": fonts,         # "Tăiței" (Fonts)
    "htop": process_thermometer,            # "Termometrul" (htop)
    # XFCE apps (the Polonic edition). Names are the Icon= values of the noble .desktop files; the
    # ones that reuse a glyph above are aliases, so no drawing is duplicated.
    "org.xfce.thunar": files,                       # Cămara (Thunar)
    "org.xfce.terminal": terminal,                  # Oala (xfce4-terminal)
    "org.xfce.mousepad": text_editor,               # Lingura (Mousepad)
    "org.xfce.ristretto": image_viewer,             # Vitrina (Ristretto)
    "org.xfce.taskmanager": system_monitor,         # Cuptor (xfce4-taskmanager)
    "org.xfce.screenshooter": screenshot,           # Poză la oală (xfce4-screenshooter)
    "org.xfce.settings.manager": settings,          # Condimente (xfce-settings-manager)
    "xfce4-clipman-plugin": tray,                   # Tava (xfce4-clipman)
    "galculator": calculator,                       # Abac (galculator)
    "mpv": video,                                   # Televizorul (mpv, same as Totem)
    "blueman": bluetooth,                           # Bluetooth (blueman-manager)
    "multimedia-volume-control": volume,            # Volum (pavucontrol)
}


# installer preset id -> drawing (rendered as the picture next to the preset in Calamares)
PRESET_ICONS = {
    "minim": everything,      # a plain bowl
    "birou": text_editor,
    "creativ": image_viewer,
    "dezvoltator": terminal,
    "jocuri": games,
    "complet": archive,       # the full jar
}


def write_preset_svgs(dest_dir):
    os.makedirs(dest_dir, exist_ok=True)
    for ident, fn in PRESET_ICONS.items():
        with open(os.path.join(dest_dir, f"preset-{ident}.svg"), "w", encoding="utf-8") as f:
            f.write(fn())


def write_theme_icons(dest_dir):
    os.makedirs(dest_dir, exist_ok=True)
    for name, fn in APP_ICONS.items():
        with open(os.path.join(dest_dir, f"{name}.svg"), "w", encoding="utf-8") as f:
            f.write(fn())


def sheet_svg(size=160):
    """Every APP_ICONS drawing on one dark board, as one SVG string (for eyeballing the set)."""
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        write_theme_icons(d)
        files_ = sorted(os.listdir(d))
        cols = 5
        rows = (len(files_) + cols - 1) // cols
        pad = 24
        W = cols * (size + pad) + pad
        H = rows * (size + pad) + pad
        parts = [f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{W}" height="{H}">'
                 f'<rect width="{W}" height="{H}" fill="#1E1410"/>']
        for i, fn in enumerate(files_):
            x = pad + (i % cols) * (size + pad)
            y = pad + (i // cols) * (size + pad)
            data = open(os.path.join(d, fn), encoding="utf-8").read()
            inner = data[data.index(">") + 1:data.rindex("</svg>")]
            parts.append(f'<svg x="{x}" y="{y}" width="{size}" height="{size}" viewBox="0 0 512 512">{inner}</svg>')
        parts.append("</svg>")
        return "".join(parts)


def contact_sheet(out_png, size=160):
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        sheet = os.path.join(d, "sheet.svg")
        with open(sheet, "w", encoding="utf-8") as f:
            f.write(sheet_svg(size))
        subprocess.run(["rsvg-convert", "-o", out_png, sheet], check=True)


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "sheet":
        contact_sheet(sys.argv[2])
    else:
        sys.exit(__doc__)
