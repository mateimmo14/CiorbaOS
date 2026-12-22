// SPDX-License-Identifier: GPL-2.0-or-later
// SPDX-FileCopyrightText: 2026 mateimmo14

const MUTE_SECONDS = 60 * 60;

export function isNotificationMuted(deadlines, appId, now) {
    const deadline = deadlines.get(appId);
    return Number.isSafeInteger(deadline) && deadline > now;
}

export function activeNotificationMutes(deadlines, now) {
    return new Map([...deadlines].filter(([appId]) => appId && isNotificationMuted(deadlines, appId, now)));
}

export function toggleNotificationMute(deadlines, appId, now) {
    if (isNotificationMuted(deadlines, appId, now)) {
        deadlines.delete(appId);
        return false;
    }
    deadlines.set(appId, now + MUTE_SECONDS);
    return true;
}
