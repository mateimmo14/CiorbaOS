// SPDX-License-Identifier: PolyForm-Strict-1.0.0
// SPDX-FileCopyrightText: 2026 mateimmo14

import assert from 'node:assert/strict';
import {
    chooseLanguages,
    cleanText,
    preview,
    selectionTooSmall,
} from '../overlay/usr/share/gnome-shell/extensions/bors-shell@ciorba.os/ocr-logic.js';

const header = 'List of available languages in "/usr/share/tesseract-ocr/5/tessdata/" (3):\n';
assert.equal(chooseLanguages(`${header}eng\nosd\nron\n`), 'ron+eng');
assert.equal(chooseLanguages(`${header}eng\nosd\n`), 'eng');
assert.equal(chooseLanguages(`${header}ron\r\n`), 'ron');
assert.equal(chooseLanguages(`${header}osd\nfra\n`), null);
assert.equal(chooseLanguages(''), null);
assert.equal(chooseLanguages(undefined), null);

assert.equal(cleanText('unu  \ndoi\t\n\f'), 'unu\ndoi');
assert.equal(cleanText('a\n\nb'), 'a\n\nb');
assert.equal(cleanText('a\n\n\nb'), 'a\n\n\nb');
assert.equal(cleanText('a\n \n\t\n\nb'), 'a\n\nb');
assert.equal(cleanText('\n\n  indentat\nrând\n\n'), '  indentat\nrând');
assert.equal(cleanText('şi ţară, Şoseaua Ţării'), 'și țară, Șoseaua Țării');
assert.equal(cleanText(' \n\f'), '');
assert.equal(cleanText(undefined), '');

assert.equal(preview('  unu\n\ndoi\ttrei '), 'unu doi trei');
assert.equal(preview('a'.repeat(80)), 'a'.repeat(80));
assert.equal(preview('a'.repeat(81)), `${'a'.repeat(79)}…`);
assert.equal(preview('🍲'.repeat(100)), `${'🍲'.repeat(79)}…`);

assert.equal(selectionTooSmall(1, 1), true);
assert.equal(selectionTooSmall(7, 100), true);
assert.equal(selectionTooSmall(100, 7), true);
assert.equal(selectionTooSmall(8, 8), false);
assert.equal(selectionTooSmall(undefined, 20), true);
console.log('ocr-logic: ok');
