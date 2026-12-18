// SPDX-License-Identifier: PolyForm-Strict-1.0.0
// SPDX-FileCopyrightText: 2026 mateimmo14
// Pure logic of the "soup events" (disk nearly full, battery nearly empty, memory nearly full). No GNOME Shell imports, so it is
// unit-tested with plain node: tests/soup-logic.test.mjs. extension.js only reads the disk/battery and shows
// the notification.

export const DISK_THRESHOLD = 90;            // % used: warn from here
export const DISK_CLEAR = 85;                // % used: once warned, stay "full" until it drops below this
export const DISK_COOLDOWN_MS = 6 * 60 * 60 * 1000;
export const BATTERY_THRESHOLD = 15;         // %: warn at or below
export const BATTERY_CLEAR = 20;             // %: once warned, stay "low" until it rises above this
export const BATTERY_COOLDOWN_MS = 15 * 60 * 1000;
export const RAM_THRESHOLD = 92;             // % of memory in use (MemTotal - MemAvailable): warn from here
export const RAM_CLEAR = 85;                 // %: once warned, stay "full" until it drops below this
export const RAM_COOLDOWN_MS = 2 * 60 * 60 * 1000;
export const WARMUP_MS = 3 * 60 * 1000;      // login/boot is busy and noisy: no popups for the first 3 min

// UPower Device.State values
export const UPOWER_CHARGING = 1;
export const UPOWER_DISCHARGING = 2;
export const UPOWER_EMPTY = 3;

// size/free in bytes -> whole percent used (0..100), or null when the numbers make no sense.
export function diskUsedPercent(size, free) {
    if (!Number.isFinite(size) || !Number.isFinite(free) || size <= 0 || free < 0 || free > size)
        return null;
    return Math.round(((size - free) / size) * 100);
}

// A last-notified time in the future (clock changed) counts as "never".
export function cooledDown(lastMs, nowMs, cooldownMs) {
    if (lastMs === null || lastMs === undefined || !Number.isFinite(lastMs) || lastMs > nowMs)
        return true;
    return nowMs - lastMs >= cooldownMs;
}

// wasHigh: result of the previous check (hysteresis). Returns whether the disk counts as "full" now.
export function diskIsFull(wasHigh, usedPct) {
    if (usedPct === null || usedPct === undefined || !Number.isFinite(usedPct))
        return false;
    return wasHigh ? usedPct >= DISK_CLEAR : usedPct >= DISK_THRESHOLD;
}

// -> {high, notify}. sinceStartMs: time since the extension was enabled.
export function diskDecision({wasHigh, usedPct, lastMs, nowMs, sinceStartMs}) {
    const high = diskIsFull(wasHigh, usedPct);
    const notify = high && sinceStartMs >= WARMUP_MS && cooledDown(lastMs, nowMs, DISK_COOLDOWN_MS);
    return {high, notify};
}

// UPower display-device properties -> {percent, discharging} or null (no battery / garbage).
export function parseBattery(isPresent, percentage, state) {
    if (!isPresent || !Number.isFinite(percentage) || percentage < 0 || percentage > 100)
        return null;
    return {
        percent: Math.round(percentage),
        discharging: state === UPOWER_DISCHARGING || state === UPOWER_EMPTY,
    };
}

export function batteryIsLow(wasLow, battery) {
    if (!battery || !battery.discharging)
        return false;                         // no battery, charging or full: never "low"
    return wasLow ? battery.percent <= BATTERY_CLEAR : battery.percent <= BATTERY_THRESHOLD;
}

export function batteryDecision({wasLow, battery, lastMs, nowMs, sinceStartMs}) {
    const low = batteryIsLow(wasLow, battery);
    const notify = low && sinceStartMs >= WARMUP_MS && cooledDown(lastMs, nowMs, BATTERY_COOLDOWN_MS);
    return {low, notify};
}

// /proc/meminfo text -> whole percent of memory in use, or null. "Available" (not "free") is what the kernel
// can hand out without swapping, so caches do not count as used.
export function ramUsedPercent(meminfo) {
    if (typeof meminfo !== 'string')
        return null;
    const kb = key => {
        const m = meminfo.match(new RegExp(`^${key}:\\s+(\\d+)\\s*kB`, 'm'));
        return m ? Number(m[1]) : NaN;
    };
    const total = kb('MemTotal'), avail = kb('MemAvailable');
    if (!Number.isFinite(total) || !Number.isFinite(avail) || total <= 0 || avail > total)
        return null;
    return Math.round(((total - avail) / total) * 100);
}

export function ramIsFull(wasHigh, usedPct) {
    if (usedPct === null || usedPct === undefined || !Number.isFinite(usedPct))
        return false;
    return wasHigh ? usedPct >= RAM_CLEAR : usedPct >= RAM_THRESHOLD;
}

export function ramDecision({wasHigh, usedPct, lastMs, nowMs, sinceStartMs}) {
    const high = ramIsFull(wasHigh, usedPct);
    const notify = high && sinceStartMs >= WARMUP_MS && cooledDown(lastMs, nowMs, RAM_COOLDOWN_MS);
    return {high, notify};
}

// Headline = the joke, body = the plain line that says what is happening.
export function diskText(usedPct) {
    return {
        title: 'Cămara e plină',
        body: `Mai ai puțin spațiu liber pe disc (${usedPct}% ocupat). Șterge fișiere sau mută-le pe un disc extern.`,
    };
}

export function ramText(usedPct) {
    return {
        title: 'Oala dă pe dinafară',
        body: `Memoria e aproape plină (${usedPct}% folosită). Închide aplicațiile sau filele pe care nu le folosești.`,
    };
}

export function batteryText(percent) {
    return {
        title: 'Focul se stinge',
        body: `Bateria e aproape goală (${percent}%). Conectează încărcătorul.`,
    };
}

// ---- remembered notification times (JSON in the user's state dir, epoch ms) ---------------------
// {"disk": 1766000000000, "battery": 1766000000000, "ram": 1766000000000}; anything else reads as "never notified".
export function parseState(text) {
    const empty = {disk: null, battery: null, ram: null};
    if (typeof text !== 'string')
        return empty;
    let obj;
    try {
        obj = JSON.parse(text);
    } catch (_e) {
        return empty;
    }
    if (obj === null || typeof obj !== 'object')
        return empty;
    const ts = v => (Number.isSafeInteger(v) && v >= 0 ? v : null);
    return {disk: ts(obj.disk), battery: ts(obj.battery), ram: ts(obj.ram)};
}

export function serializeState(state) {
    return JSON.stringify({disk: state.disk ?? null, battery: state.battery ?? null, ram: state.ram ?? null});
}
