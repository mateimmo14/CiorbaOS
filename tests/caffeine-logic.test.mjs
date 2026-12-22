// SPDX-License-Identifier: PolyForm-Strict-1.0.0
// SPDX-FileCopyrightText: 2026 mateimmo14

import assert from 'node:assert/strict';
import {
    CAFFEINE_DURATIONS,
    awakeInhibitorLabels,
    caffeineRemainingRo,
    caffeineUntil,
    isCaffeineExpired,
} from '../overlay/usr/share/gnome-shell/extensions/bors-shell@ciorba.os/caffeine-logic.js';

assert.deepEqual(CAFFEINE_DURATIONS, [
    {minutes: 0, label: 'Continuu'},
    {minutes: 30, label: '30 minute'},
    {minutes: 60, label: '1 oră'},
    {minutes: 120, label: '2 ore'},
]);

assert.equal(caffeineUntil(0, 1000), 0);
assert.equal(caffeineUntil(-5, 1000), 0);
assert.equal(caffeineUntil(30, 1000.4), 2800);
assert.equal(caffeineUntil(60, 500), 4100);

assert.equal(isCaffeineExpired(0, 999999), false);
assert.equal(isCaffeineExpired(-1, 999999), false);
assert.equal(isCaffeineExpired(2000, 1999), false);
assert.equal(isCaffeineExpired(2000, 2000), true);
assert.equal(isCaffeineExpired(2000, 2500), true);

assert.equal(caffeineRemainingRo(0, 1000), 'Continuu');
assert.equal(caffeineRemainingRo(1000, 1000), 'Expirat');
assert.equal(caffeineRemainingRo(1000, 1200), 'Expirat');
assert.equal(caffeineRemainingRo(1000 + 30, 1000), '1 min');
assert.equal(caffeineRemainingRo(1000 + 45 * 60, 1000), '45 min');
assert.equal(caffeineRemainingRo(1000 + 60 * 60, 1000), '1 h');
assert.equal(caffeineRemainingRo(1000 + 75 * 60, 1000), '1 h 15 min');
assert.equal(caffeineRemainingRo(1000 + 120 * 60, 1000), '2 h');

assert.deepEqual(awakeInhibitorLabels([
    {appId: 'player', reason: '  Redare\nvideo  ', flags: 8},
    {appId: 'player', reason: 'Redare video', flags: 4},
    {appId: 'logout-only', reason: 'Se salvează', flags: 1},
    {appId: 'bors-shell@ciorba.os', reason: 'Foc continuu activ', flags: 12},
    {appId: '', reason: '', flags: 8},
], id => id === 'player' ? 'Televizorul' : null), [
    'Aplicație necunoscută',
    'Bors Desktop — Foc continuu activ',
    'Televizorul — Redare video',
]);
assert.deepEqual(awakeInhibitorLabels([], () => null), []);

console.log('caffeine-logic: ok');
