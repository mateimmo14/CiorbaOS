// SPDX-License-Identifier: GPL-2.0-or-later
// SPDX-FileCopyrightText: 2026 mateimmo14

export const CAFFEINE_DURATIONS = [
    {minutes: 0, label: 'Continuu'},
    {minutes: 30, label: '30 minute'},
    {minutes: 60, label: '1 oră'},
    {minutes: 120, label: '2 ore'},
];

export const AWAKE_INHIBIT_FLAGS = 4 | 8; // GNOME SessionManager suspend and idle flags

export function awakeInhibitorLabels(inhibitors, appName) {
    const labels = new Set();
    for (const {appId, reason, flags} of inhibitors) {
        if (!(flags & AWAKE_INHIBIT_FLAGS))
            continue;
        const name = appId === 'bors-shell@ciorba.os'
            ? 'Bors Desktop'
            : appName(appId) || appId || 'Aplicație necunoscută';
        const detail = reason.replace(/\s+/gu, ' ').trim();
        labels.add(detail ? `${name} — ${detail}` : name);
    }
    return [...labels].sort((a, b) => a.localeCompare(b, 'ro'));
}

export function caffeineUntil(minutes, nowSec) {
    if (!Number.isFinite(minutes) || minutes <= 0)
        return 0;
    return Math.floor(nowSec + minutes * 60);
}

export function isCaffeineExpired(untilSec, nowSec) {
    if (!Number.isFinite(untilSec) || untilSec <= 0)
        return false;
    return nowSec >= untilSec;
}

export function caffeineRemainingRo(untilSec, nowSec) {
    if (!Number.isFinite(untilSec) || untilSec <= 0)
        return 'Continuu';
    if (isCaffeineExpired(untilSec, nowSec))
        return 'Expirat';

    const totalMin = Math.max(1, Math.ceil((untilSec - nowSec) / 60));
    if (totalMin < 60)
        return `${totalMin} min`;

    const hours = Math.floor(totalMin / 60);
    const mins = totalMin % 60;
    if (mins === 0)
        return `${hours} h`;
    return `${hours} h ${mins} min`;
}
