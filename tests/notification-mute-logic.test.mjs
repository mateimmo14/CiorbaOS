// SPDX-License-Identifier: PolyForm-Strict-1.0.0
// SPDX-FileCopyrightText: 2026 mateimmo14

import assert from 'node:assert/strict';
import {
    activeNotificationMutes,
    isNotificationMuted,
    toggleNotificationMute,
} from '../overlay/usr/share/gnome-shell/extensions/bors-shell@ciorba.os/notification-mute-logic.js';

const deadlines = new Map([
    ['expired', 1000],
    ['invalid', '5000'],
    ['mail', 2400],
]);
assert.deepEqual([...activeNotificationMutes(deadlines, 1000)], [['mail', 2400]]);
assert.equal(toggleNotificationMute(deadlines, 'chat', 1000), true);
assert.equal(deadlines.get('chat'), 4600);
assert.equal(isNotificationMuted(deadlines, 'chat', 4599), true);
assert.equal(isNotificationMuted(deadlines, 'chat', 4600), false);
assert.equal(isNotificationMuted(deadlines, 'other-app', 1001), false);
assert.equal(toggleNotificationMute(deadlines, 'chat', 1002), false);
assert.equal(deadlines.has('chat'), false);
assert.equal(isNotificationMuted(deadlines, 'mail', 1002), true);
assert.equal(toggleNotificationMute(deadlines, 'expired', 1002), true);
assert.equal(deadlines.get('expired'), 4602);
console.log('notification-mute-logic: ok');
