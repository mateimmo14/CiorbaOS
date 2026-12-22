// SPDX-License-Identifier: PolyForm-Strict-1.0.0
// SPDX-FileCopyrightText: 2026 mateimmo14

import assert from 'node:assert/strict';
import {addScreenshotSearchKeywords} from '../overlay/usr/share/gnome-shell/extensions/bors-shell@ciorba.os/search-logic.js';

const original = ['screenshot', 'captură', 'de', 'ecran', 'înregistrare'];
const action = {keywords: [...original]};
const remove = addScreenshotSearchKeywords(action);

for (const query of ['captură de ecran', 'captura de ecran', 'înregistrare ecran', 'inregistrare ecran', 'screenshot']) {
    // Same prefix check used by GNOME Shell's system action search.
    assert(query.split(' ').every(term => action.keywords.some(keyword => keyword.startsWith(term))), query);
}
assert.equal(action.keywords.filter(keyword => keyword === 'captură').length, 1);
action.keywords.push('snip');
remove();
assert.deepEqual(action.keywords, [...original, 'snip']);
assert.equal(addScreenshotSearchKeywords(undefined), null);
console.log('Screenshot search keywords passed');
