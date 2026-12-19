// SPDX-License-Identifier: PolyForm-Strict-1.0.0
// SPDX-FileCopyrightText: 2026 mateimmo14
// Run: node tests/shell-look-logic.test.mjs   (accent colour math, runtime CSS, stagger timings, speed)
import * as L from '../overlay/usr/share/gnome-shell/extensions/bors-shell@ciorba.os/shell-look-logic.js';
import assert from 'assert';

assert.strictEqual(L.normalize('#e2552b'), '#E2552B');
assert.strictEqual(L.normalize('red'), L.TOMATO);
assert.strictEqual(L.textOn('#E2552B'), '#FFFFFF');      // white on tomato (style guide)
assert.strictEqual(L.textOn('#F2C14E'), L.BROTH);        // lemon needs dark text
assert.ok(L.luminance(L.accentFor('light', '#F2C14E')) <= 0.45);
assert.strictEqual(L.accentFor('dark', '#F2C14E'), '#F2C14E');
for (const look of ['light', 'dark']) {
    for (const accent of ['#E2552B', '#F2C14E', '#5B9A3C', '#A8366E', '#000000', '#FFFFFF']) {
        const palette = L.accentPalette(accent, look);
        for (const tone of [palette.tonal, palette.tonalHover, palette.tonalActive])
            assert.ok(L.contrast(tone, palette.tonalText) >= 4.5, `${look} ${accent}: ${tone}`);
    }
}
const css = L.accentCss('#5B9A3C', 'dark', {toggle: 'file:///t.svg', checkbox: 'file:///c.svg'});
for (const line of css.split('\n').filter(l => l.endsWith('{') && !l.startsWith('/*')))
    assert.ok(line.startsWith('#uiGroup '), line);         // every rule wins by specificity
assert.ok(css.includes('#5B9A3C') && css.includes('file:///t.svg'));
assert.ok(css.includes(`background-color: ${L.accentPalette('#5B9A3C').tonal}`));
const dock = '#uiGroup #dashtodockContainer #dash .dash-item-container ';
assert.ok(css.includes(dock + '.show-apps:checked .overview-icon'));
assert.ok(css.includes(dock + '.app-well-app.focused .overview-icon'));
assert.ok(css.includes(dock + '.overview-tile:focus .overview-icon'));
assert.match(css, /\.show-apps \{\n  background-color: transparent;/);
assert.ok(L.toggleOnSvg('#5B9A3C').includes('#5B9A3C'));
assert.deepStrictEqual(L.staggerDelays(0), []);
assert.deepStrictEqual(L.staggerDelays(1), [0]);
const d = L.staggerDelays(40);
assert.strictEqual(d.length, 40);
assert.ok(d.at(-1) <= L.GRID_ANIM.maxSpread && d.every((v, i) => i === 0 || v >= d[i - 1]));
assert.deepStrictEqual(L.waveOrder([{x: 10, y: 0}, {x: 0, y: 50}, {x: 0, y: 0}]), [2, 0, 1]);
assert.strictEqual(L.slowDownFactor(1), 0.8);
assert.strictEqual(L.slowDownFactor(2), 0.4);
assert.strictEqual(L.slowDownFactor(99), 0.4);
assert.strictEqual(L.slowDownFactor(NaN), 0.8);
console.log('shell-look-logic: ok');
