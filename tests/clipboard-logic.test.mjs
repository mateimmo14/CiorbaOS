// SPDX-License-Identifier: PolyForm-Strict-1.0.0
// SPDX-FileCopyrightText: 2026 mateimmo14

import assert from 'node:assert/strict';
import {
    MAX_ITEMS,
    addEntry,
    formatPreview,
    isSensitiveApp,
} from '../overlay/usr/share/gnome-shell/extensions/bors-shell@ciorba.os/clipboard-logic.js';

assert.equal(MAX_ITEMS, 25);

// addEntry ignores empty, whitespace-only, and non-string entries without mutating input
const orig = ['alpha', 'beta'];
assert.deepEqual(addEntry(orig, ''), ['alpha', 'beta']);
assert.deepEqual(addEntry(orig, '   \t\n '), ['alpha', 'beta']);
assert.deepEqual(addEntry(orig, null), ['alpha', 'beta']);
assert.deepEqual(addEntry(orig, undefined), ['alpha', 'beta']);
assert.deepEqual(addEntry(orig, 123), ['alpha', 'beta']);
assert.notEqual(addEntry(orig, ''), orig);

// preserves exact payload whitespace when non-empty
const padded = '  pătrunjel\n  ';
assert.deepEqual(addEntry(orig, padded), [padded, 'alpha', 'beta']);
assert.deepEqual(orig, ['alpha', 'beta']);

// deduplicates by moving identical entry to index 0
assert.deepEqual(addEntry(['a', 'b', 'c'], 'b'), ['b', 'a', 'c']);
assert.deepEqual(addEntry(['a', 'b', 'c'], 'a'), ['a', 'b', 'c']);

// caps length at max (default MAX_ITEMS and custom max)
assert.deepEqual(addEntry(['a', 'b', 'c'], 'd', 3), ['d', 'a', 'b']);
let list = [];
for (let i = 1; i <= 30; i++)
    list = addEntry(list, `item-${i}`);
assert.equal(list.length, 25);
assert.equal(list[0], 'item-30');
assert.equal(list[24], 'item-6');

// formatPreview collapses whitespace and truncates with ellipsis
assert.equal(formatPreview('  ciorbă\n\tde   burtă  '), 'ciorbă de burtă');
assert.equal(formatPreview('a'.repeat(48)), 'a'.repeat(48));
const truncated = formatPreview('a'.repeat(60), 48);
assert.equal(truncated.length, 48);
assert.ok(truncated.endsWith('…'));
assert.equal(formatPreview('abcdef', 4), 'abc…');
assert.equal(formatPreview('', 10), '');
assert.equal(formatPreview(null, 10), '');

// isSensitiveApp checks case-insensitive substrings
for (const wm of [
    'KeePassXC',
    'org.keepassxc.KeePassXC',
    'Bitwarden',
    '1Password',
    'org.gnome.seahorse.Application',
    'gnome-keyring-prompt',
    'Enpass',
    'Authy Desktop',
    'polkit-gnome-authentication-agent-1',
])
    assert.equal(isSensitiveApp(wm), true, `expected sensitive: ${wm}`);

for (const wm of ['org.gnome.Nautilus', 'firefox', 'kitty', '', null, undefined])
    assert.equal(isSensitiveApp(wm), false, `expected non-sensitive: ${wm}`);

console.log('clipboard-logic: ok');
