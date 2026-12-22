// SPDX-License-Identifier: GPL-2.0-or-later
// SPDX-FileCopyrightText: 2026 mateimmo14
// "Citește eticheta": the decisions of the OCR feature, without any Shell code.

const PREFERRED_LANGUAGES = ['ron', 'eng'];

const CEDILLA_TO_COMMA = {'ş': 'ș', 'ţ': 'ț', 'Ş': 'Ș', 'Ţ': 'Ț'};

// The -l argument for tesseract, from the output of `tesseract --list-langs`. null: no usable language data.
export function chooseLanguages(listing) {
    const installed = new Set(String(listing ?? '').split('\n').map(line => line.trim()));
    return PREFERRED_LANGUAGES.filter(lang => installed.has(lang)).join('+') || null;
}

export function cleanText(raw) {
    return String(raw ?? '')
        .replace(/\f/g, '')
        .replace(/[şţŞŢ]/g, c => CEDILLA_TO_COMMA[c])
        .split('\n')
        .map(line => line.trimEnd())
        .join('\n')
        .replace(/\n{4,}/g, '\n\n')     // 3 or more blank lines become one
        .replace(/^\n+|\n+$/g, '');
}

// One line for the notification. Counts code points, so surrogate pairs stay whole.
export function preview(text, max = 80) {
    const chars = Array.from(String(text ?? '').replace(/\s+/g, ' ').trim());
    if (chars.length <= max)
        return chars.join('');
    return `${chars.slice(0, max - 1).join('').trimEnd()}…`;
}

export function selectionTooSmall(width, height, min = 8) {
    return !(width >= min && height >= min);
}
