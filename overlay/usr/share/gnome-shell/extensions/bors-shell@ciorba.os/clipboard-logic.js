// SPDX-License-Identifier: GPL-2.0-or-later
// SPDX-FileCopyrightText: 2026 mateimmo14

export const MAX_ITEMS = 25;

const SENSITIVE_APPS = [
    'keepassxc',
    'bitwarden',
    '1password',
    'seahorse',
    'gnome-keyring',
    'enpass',
    'authy',
    'polkit',
];

export function addEntry(items, text, max = MAX_ITEMS) {
    const list = Array.isArray(items) ? items : [];
    const cap = Number.isFinite(max) ? Math.max(0, Math.floor(max)) : MAX_ITEMS;
    if (typeof text !== 'string' || text.trim().length === 0)
        return list.slice(0, cap);

    const deduped = list.filter(entry => entry !== text);
    return [text, ...deduped].slice(0, cap);
}

export function formatPreview(text, maxLen = 48) {
    if (typeof text !== 'string')
        return '';
    const collapsed = text.replace(/\s+/g, ' ').trim();
    if (maxLen <= 0)
        return '';
    if (collapsed.length <= maxLen)
        return collapsed;
    if (maxLen === 1)
        return '…';
    return `${collapsed.slice(0, maxLen - 1)}…`;
}

export function isSensitiveApp(wmClass) {
    if (typeof wmClass !== 'string' || wmClass.length === 0)
        return false;
    const lower = wmClass.toLowerCase();
    return SENSITIVE_APPS.some(app => lower.includes(app));
}
