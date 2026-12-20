// SPDX-License-Identifier: PolyForm-Strict-1.0.0
// SPDX-FileCopyrightText: 2026 mateimmo14

import assert from 'node:assert/strict';
import {
    TILING_PRESETS,
    tileRect,
} from '../overlay/usr/share/gnome-shell/extensions/bors-shell@ciorba.os/tiling-logic.js';

const expectedIds = [
    'left-half',
    'right-half',
    'top-half',
    'bottom-half',
    'quarter-tl',
    'quarter-tr',
    'quarter-bl',
    'quarter-br',
    'third-left',
    'third-center',
    'third-right',
];
assert.deepEqual(TILING_PRESETS.map(p => p.id), expectedIds);
for (const preset of TILING_PRESETS) {
    assert.equal(typeof preset.label, 'string');
    assert.ok(preset.label.length > 0);
    assert.equal(/[şţŞŢ]/.test(preset.label), false, `cedilla found in ${preset.label}`);
}

const area = {x: 10, y: 32, width: 1920, height: 1048};
assert.deepEqual(tileRect(area, 'left-half'), {x: 10, y: 32, width: 960, height: 1048});
assert.deepEqual(tileRect(area, 'right-half'), {x: 970, y: 32, width: 960, height: 1048});
assert.deepEqual(tileRect(area, 'top-half'), {x: 10, y: 32, width: 1920, height: 524});
assert.deepEqual(tileRect(area, 'bottom-half'), {x: 10, y: 556, width: 1920, height: 524});
assert.deepEqual(tileRect(area, 'quarter-tl'), {x: 10, y: 32, width: 960, height: 524});
assert.deepEqual(tileRect(area, 'quarter-tr'), {x: 970, y: 32, width: 960, height: 524});
assert.deepEqual(tileRect(area, 'quarter-bl'), {x: 10, y: 556, width: 960, height: 524});
assert.deepEqual(tileRect(area, 'quarter-br'), {x: 970, y: 556, width: 960, height: 524});
assert.deepEqual(tileRect(area, 'third-left'), {x: 10, y: 32, width: 640, height: 1048});
assert.deepEqual(tileRect(area, 'third-center'), {x: 650, y: 32, width: 640, height: 1048});
assert.deepEqual(tileRect(area, 'third-right'), {x: 1290, y: 32, width: 640, height: 1048});

// Odd dimensions still produce integers that tile seamlessly without gaps
const odd = {x: 0, y: 0, width: 1365, height: 767};
const lh = tileRect(odd, 'left-half');
const rh = tileRect(odd, 'right-half');
assert.equal(lh.width + rh.width, odd.width);
assert.equal(lh.x + lh.width, rh.x);

const th = tileRect(odd, 'top-half');
const bh = tileRect(odd, 'bottom-half');
assert.equal(th.height + bh.height, odd.height);
assert.equal(th.y + th.height, bh.y);

const oddThird = {x: 0, y: 0, width: 100, height: 100};
const t1 = tileRect(oddThird, 'third-left');
const t2 = tileRect(oddThird, 'third-center');
const t3 = tileRect(oddThird, 'third-right');
assert.equal(t1.width + t2.width + t3.width, 100);
assert.equal(t1.x + t1.width, t2.x);
assert.equal(t2.x + t2.width, t3.x);

for (const id of expectedIds) {
    const r = tileRect(odd, id);
    assert.ok(Number.isInteger(r.x) && Number.isInteger(r.y) && Number.isInteger(r.width) && Number.isInteger(r.height));
}

assert.equal(tileRect(area, 'unknown'), null);
assert.equal(tileRect(null, 'left-half'), null);

console.log('tiling-logic: ok');
