// SPDX-License-Identifier: PolyForm-Strict-1.0.0
// SPDX-FileCopyrightText: 2026 mateimmo14
// Run: node tests/theme-logic.test.mjs   (automatic day/night look: which period, when to write)
import * as T from '../overlay/usr/share/gnome-shell/extensions/bors-shell@ciorba.os/theme-logic.js';
import assert from 'assert';

// normal day 7..19
assert.strictEqual(T.periodFor(6, 7, 19), 'night');
assert.strictEqual(T.periodFor(7, 7, 19), 'day');
assert.strictEqual(T.periodFor(12, 7, 19), 'day');
assert.strictEqual(T.periodFor(18, 7, 19), 'day');
assert.strictEqual(T.periodFor(19, 7, 19), 'night');
assert.strictEqual(T.periodFor(0, 7, 19), 'night');
assert.strictEqual(T.periodFor(23, 7, 19), 'night');
// wrapped: day from 19 to 7 (night shift)
assert.strictEqual(T.periodFor(19, 19, 7), 'day');
assert.strictEqual(T.periodFor(23, 19, 7), 'day');
assert.strictEqual(T.periodFor(0, 19, 7), 'day');
assert.strictEqual(T.periodFor(6, 19, 7), 'day');
assert.strictEqual(T.periodFor(7, 19, 7), 'night');
assert.strictEqual(T.periodFor(12, 19, 7), 'night');
// day starting at midnight
assert.strictEqual(T.periodFor(0, 0, 12), 'day');
assert.strictEqual(T.periodFor(12, 0, 12), 'night');
// equal hours: always day
for (let h = 0; h < 24; h++)
    assert.strictEqual(T.periodFor(h, 8, 8), 'day');

// the exact values Bun venit writes
assert.deepStrictEqual(T.lookFor('day'), {scheme: 'prefer-light', theme: 'Ciorba'});
assert.deepStrictEqual(T.lookFor('night'), {scheme: 'prefer-dark', theme: 'Ciorba-dark'});

// first check (lastPeriod null): write what differs, only that
assert.deepStrictEqual(T.themeStep(null, 'night', {scheme: 'prefer-light', theme: 'Ciorba'}).writes,
    {'color-scheme': 'prefer-dark', 'gtk-theme': 'Ciorba-dark'});
assert.deepStrictEqual(T.themeStep(null, 'night', {scheme: 'prefer-dark', theme: 'Ciorba'}).writes,
    {'gtk-theme': 'Ciorba-dark'});
assert.deepStrictEqual(T.themeStep(null, 'night', {scheme: 'prefer-dark', theme: 'Ciorba-dark'}).writes, {});
assert.deepStrictEqual(T.themeStep(null, 'day', {scheme: 'default', theme: 'Yaru'}).writes,
    {'color-scheme': 'prefer-light', 'gtk-theme': 'Ciorba'});
// same period as last time: never write, even if the user changed the look by hand
assert.deepStrictEqual(T.themeStep('night', 'night', {scheme: 'prefer-light', theme: 'Ciorba'}), {period: 'night', writes: {}});
// the period flips: apply once
const flip = T.themeStep('night', 'day', {scheme: 'prefer-dark', theme: 'Ciorba-dark'});
assert.strictEqual(flip.period, 'day');
assert.deepStrictEqual(flip.writes, {'color-scheme': 'prefer-light', 'gtk-theme': 'Ciorba'});
// simulate a whole day with a manual override at 10:00: it survives until 19:00
let last = null, cur = {scheme: 'prefer-dark', theme: 'Ciorba-dark'}, writes = 0;
for (let h = 6; h < 24; h++) {
    if (h === 10)
        cur = {scheme: 'prefer-dark', theme: 'Ciorba-dark'};    // user picks dark again at 10:00
    const step = T.themeStep(last, T.periodFor(h, 7, 19), cur);
    last = step.period;
    if (Object.keys(step.writes).length) {
        writes++;
        cur = {scheme: step.writes['color-scheme'] ?? cur.scheme, theme: step.writes['gtk-theme'] ?? cur.theme};
    }
}
assert.strictEqual(writes, 1, 'only the 07:00 flip wrote; the manual dark pick at 10:00 was left alone, and at 19:00 nothing differed');
assert.deepStrictEqual(cur, {scheme: 'prefer-dark', theme: 'Ciorba-dark'});

for (let h = 6; h <= 10; h++)
    assert.strictEqual(T.fourStagePeriod(h), 'dimineata');
for (let h = 11; h <= 16; h++)
    assert.strictEqual(T.fourStagePeriod(h), 'pranz');
for (let h = 17; h <= 20; h++)
    assert.strictEqual(T.fourStagePeriod(h), 'seara');
for (const h of [21, 22, 23, 0, 1, 2, 3, 4, 5])
    assert.strictEqual(T.fourStagePeriod(h), 'noapte');

assert.strictEqual(T.schemeForStage('dimineata'), 'default');
assert.strictEqual(T.schemeForStage('pranz'), 'default');
assert.strictEqual(T.schemeForStage('seara'), 'prefer-dark');
assert.strictEqual(T.schemeForStage('noapte'), 'prefer-dark');

console.log('theme-logic: ok');

