// SPDX-License-Identifier: PolyForm-Strict-1.0.0
const {sin, cos, PI} = Math;
const cream = [1, .95, .82];
const gold = [.98, .73, .28];
const tomato = [.94, .32, .14];
const herb = [.46, .74, .36];

function circle(cr, x, y, radius, color, alpha = 1) {
    cr.setSourceRGBA(...color, alpha);
    cr.arc(x, y, radius, 0, 2 * PI);
    cr.fill();
}

function steam(cr, t) {
    cr.translate(480 + 190 * sin(t / 7), 295 + 55 * cos(t / 5));
    cr.setSourceRGB(...tomato);
    cr.arc(0, 0, 105, 0, PI);
    cr.fill();
    cr.setLineWidth(7);
    cr.setSourceRGB(...cream);
    cr.moveTo(-110, 0);
    cr.lineTo(110, 0);
    cr.stroke();
    for (const x of [-45, 0, 45]) {
        const bend = 32 * sin(t + x);
        cr.moveTo(x, -24);
        cr.curveTo(x + bend, -54, x - bend, -83, x, -115);
        cr.stroke();
    }
}

function bubbles(cr, t) {
    for (let i = 0; i < 50; i++) {
        const y = 580 - (i * 97 + t * (15 + i % 23)) % 620;
        const x = i * 139 % 960 + 18 * sin(i + t);
        const r = 6 + i % 26;
        circle(cr, x, y, r, i % 2 ? gold : tomato, .28);
        circle(cr, x - r * .35, y - r * .4, r * .15, cream, .76);
    }
}

function embroidery(cr, t) {
    for (let row = -1; row < 8; row++) {
        for (let col = -1; col < 14; col++) {
            cr.save();
            cr.translate(col * 80 + (row % 2 ? 80 - t * 9 % 80 : t * 9 % 80), row * 80 + 30);
            cr.rotate(PI / 4);
            cr.setSourceRGB(...[tomato, cream, herb][(row + 3) % 3]);
            cr.setLineWidth(5);
            cr.rectangle(-17, -17, 34, 34);
            cr.stroke();
            cr.rectangle(-5, -5, 10, 10);
            cr.fill();
            cr.restore();
        }
    }
}

function tarragon(cr, t) {
    for (let i = 0; i < 36; i++) {
        cr.save();
        cr.translate(i * 173 % 960 + 50 * sin(t / 2 + i), (i * 109 + t * 24) % 660 - 60);
        cr.rotate(i + .6 * sin(t + i));
        cr.setSourceRGB(...(i % 3 ? herb : gold));
        cr.moveTo(-38, 0);
        cr.curveTo(-9, -18, 12, -11, 38, 0);
        cr.curveTo(10, 12, -12, 14, -38, 0);
        cr.fill();
        cr.restore();
    }
}

function mountains(cr, t) {
    for (let i = 0; i < 80; i++)
        circle(cr, i * 311 % 960, i * 137 % 320, 1.6, cream, .6 + .4 * sin(t + i));
    circle(cr, 185 + 19 * t, 155 - 65 * sin(t / 10), 53, gold);
    for (let i = 0; i < 4; i++) {
        cr.setSourceRGB(.12 + i * .025, .32 - i * .06, .31 - i * .06);
        cr.moveTo(0, 540);
        for (let x = 0; x <= 960; x += 8) {
            const phase = x / 100 + t * .04 * (i + 1) + i * 2;
            cr.lineTo(x, 290 + i * 60 + 48 * sin(phase) + 15 * cos(phase * 2.7));
        }
        cr.lineTo(960, 540);
        cr.fill();
    }
}

const scenes = [steam, bubbles, embroidery, tarragon, mountains];

export function drawScene(cr, width, height, seconds) {
    cr.save();
    cr.scale(width / 960, height / 540);
    cr.setSourceRGB(.105, .062, .046);
    cr.paint();
    const index = Math.floor(seconds / 30) % scenes.length;
    scenes[index](cr, seconds % 30);
    cr.restore();
}
