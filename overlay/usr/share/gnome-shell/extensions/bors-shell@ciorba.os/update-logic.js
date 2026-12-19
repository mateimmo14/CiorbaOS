// SPDX-License-Identifier: PolyForm-Strict-1.0.0
// SPDX-FileCopyrightText: 2026 mateimmo14
// Pure logic of the "updates are ready" notification (no GNOME Shell imports, so it is unit-tested
// with plain node: tests/update-logic.test.mjs).
//
// The count itself comes from /var/lib/ciorba/updates-count, which the root service
// ciorba-update-check writes (see overlay/usr/lib/ciorba/update-check).

export const NOTIFY_COOLDOWN_MS = 24 * 60 * 60 * 1000;   // tell the user at most once a day

// "12\n" -> 12; anything that is not a plain non-negative integer -> null (never notify on garbage).
export function parseCount(text) {
    if (typeof text !== 'string')
        return null;
    const t = text.trim();
    if (!/^\d{1,6}$/.test(t))
        return null;
    return parseInt(t, 10);
}

// Epoch milliseconds as written by us, or null.
export function parseTimestamp(text) {
    if (typeof text !== 'string')
        return null;
    const t = text.trim();
    if (!/^\d{1,16}$/.test(t))
        return null;
    return parseInt(t, 10);
}

// Romanian plural, same rule as Ciorba Store: 1 actualizare, 2-19 actualizări, 20+ "de actualizări".
// Only the last two digits matter: 100, 120, 200 take "de"; 101 and 112 do not.
export function countPhrase(n) {
    if (n === 1)
        return 'o actualizare';
    const de = (n % 100 === 0 || n % 100 >= 20) ? ' de' : '';
    return `${n}${de} actualizări`;
}

export function notificationText(n) {
    if (n === 1) {
        return {
            title: 'E o actualizare gata de gătit',
            body: 'O actualizare te așteaptă. Deschide Ciorba Store ca să o instalezi.',
        };
    }
    return {
        title: 'Sunt actualizări gata de gătit',
        body: `${countPhrase(n).replace(/^./, c => c.toUpperCase())} te așteaptă. Deschide Ciorba Store ca să le instalezi.`,
    };
}

// count: pending updates (null when the file is missing/garbled), lastNotifiedMs: epoch ms or null,
// nowMs: epoch ms. A "last notified" time in the future (clock changed) counts as never.
export function shouldNotify(count, lastNotifiedMs, nowMs, cooldownMs = NOTIFY_COOLDOWN_MS) {
    if (count === null || count === undefined || !(count > 0))
        return false;
    if (lastNotifiedMs === null || lastNotifiedMs === undefined || lastNotifiedMs > nowMs)
        return true;
    return nowMs - lastNotifiedMs >= cooldownMs;
}
