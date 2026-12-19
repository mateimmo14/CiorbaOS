// SPDX-License-Identifier: PolyForm-Strict-1.0.0
// SPDX-FileCopyrightText: 2026 mateimmo14

import assert from 'node:assert/strict';
import {countdown} from '../overlay/usr/share/gnome-shell/extensions/bors-shell@ciorba.os/timer-logic.js';

const start = 1_000_000;
const end = start + 5 * 60 * 1_000_000;
assert.deepEqual(countdown(end, start), {seconds: 300, label: '5:00'});
assert.deepEqual(countdown(end, start + 100_000), {seconds: 300, label: '5:00'});
assert.deepEqual(countdown(end, end - 9_975_000), {seconds: 10, label: '0:10'});
assert.deepEqual(countdown(end, end - 1), {seconds: 1, label: '0:01'});
assert.deepEqual(countdown(end, end), {seconds: 0, label: '0:00'});
assert.deepEqual(countdown(end, end + 50_000_000), {seconds: 0, label: '0:00'});
console.log('timer-logic: ok');
