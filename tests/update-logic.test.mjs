// SPDX-License-Identifier: PolyForm-Strict-1.0.0
// SPDX-FileCopyrightText: 2026 mateimmo14
// Run: node tests/update-logic.test.mjs   (pure logic of the "updates are ready" notification)
import {parseCount, parseTimestamp, countPhrase, notificationText, shouldNotify, NOTIFY_COOLDOWN_MS}
    from '../overlay/usr/share/gnome-shell/extensions/bors-shell@ciorba.os/update-logic.js';
import assert from 'assert';

// the file written by ciorba-update-check
assert.strictEqual(parseCount('12\n'), 12);
assert.strictEqual(parseCount('0'), 0);
assert.strictEqual(parseCount(' 7 '), 7);
for (const bad of ['', 'abc', '-3', '1.5', '12 updates', '1234567', null, undefined, 5])
    assert.strictEqual(parseCount(bad), null, `parseCount(${JSON.stringify(bad)})`);
assert.strictEqual(parseTimestamp('1766000000000\n'), 1766000000000);
assert.strictEqual(parseTimestamp('x'), null);
assert.strictEqual(parseTimestamp(''), null);

// Romanian plural: 1 / 2-19 / 20+ ("de"), only the last two digits count
assert.strictEqual(countPhrase(1), 'o actualizare');
assert.strictEqual(countPhrase(2), '2 actualizări');
assert.strictEqual(countPhrase(19), '19 actualizări');
assert.strictEqual(countPhrase(20), '20 de actualizări');
assert.strictEqual(countPhrase(99), '99 de actualizări');
assert.strictEqual(countPhrase(100), '100 de actualizări');
assert.strictEqual(countPhrase(101), '101 actualizări');
assert.strictEqual(countPhrase(112), '112 actualizări');
assert.strictEqual(countPhrase(120), '120 de actualizări');

// exact texts the user asked for (plural form) + a plain body
const many = notificationText(5);
assert.strictEqual(many.title, 'Sunt actualizări gata de gătit');
assert.strictEqual(many.body, '5 actualizări te așteaptă. Deschide Ciorba Store ca să le instalezi.');
assert.strictEqual(notificationText(23).body, '23 de actualizări te așteaptă. Deschide Ciorba Store ca să le instalezi.');
const one = notificationText(1);
assert.strictEqual(one.title, 'E o actualizare gata de gătit');
assert.strictEqual(one.body, 'O actualizare te așteaptă. Deschide Ciorba Store ca să o instalezi.');
// correct diacritics: comma-below only, never cedilla
for (const n of [1, 2, 25])
    assert(!/[şţŞŢ]/.test(JSON.stringify(notificationText(n))), 'cedilla diacritics found');

// the decision: nothing to do -> no notification; once per 24 h
const now = 1_800_000_000_000;
assert.strictEqual(shouldNotify(0, null, now), false);
assert.strictEqual(shouldNotify(null, null, now), false);          // missing/garbled file
assert.strictEqual(shouldNotify(3, null, now), true);              // never told yet
assert.strictEqual(shouldNotify(3, now - 60_000, now), false);     // told a minute ago
assert.strictEqual(shouldNotify(3, now - NOTIFY_COOLDOWN_MS + 1, now), false);
assert.strictEqual(shouldNotify(3, now - NOTIFY_COOLDOWN_MS, now), true);
assert.strictEqual(shouldNotify(3, now + 5_000_000, now), true);   // clock went backwards: do not stay silent forever
assert.strictEqual(shouldNotify(0, now - NOTIFY_COOLDOWN_MS * 2, now), false);
console.log('update-logic: all assertions passed');
