// SPDX-License-Identifier: GPL-2.0-or-later
// SPDX-FileCopyrightText: 2026 mateimmo14

export const LAYOUTS = {
    clasic: {
        id: 'clasic',
        label: 'Bors Clasic',
        dockPosition: 'BOTTOM',
        extendHeight: false,
        dockFixed: true,
        intellihide: false,
        iconSize: 48,
        showAppsAtTop: false,
    },
    traditional: {
        id: 'traditional',
        label: 'Masă tradițională',
        dockPosition: 'BOTTOM',
        extendHeight: true,
        dockFixed: true,
        intellihide: false,
        iconSize: 40,
        showAppsAtTop: true,
    },
    compact: {
        id: 'compact',
        label: 'Compact',
        dockPosition: 'LEFT',
        extendHeight: true,
        dockFixed: true,
        intellihide: false,
        iconSize: 36,
        showAppsAtTop: false,
    },
};

export function layoutFor(id) {
    return Object.hasOwn(LAYOUTS, id) ? LAYOUTS[id] : LAYOUTS.clasic;
}

export function liteModeOverrides() {
    return {
        interface: {'enable-animations': false},
        bors: {
            'app-grid-animations': false,
            'screensaver-enabled': false,
            'boiling-animation': false,
            'widget-clock': false,
            'widget-weather': false,
            'widget-recipe': false,
            'widget-radio': false,
        },
    };
}

// Seconds between two checks of each background poll: [normal, Mod ușor].
// gaugeHidden: the CPU gauge is off in the top bar, only its "too hot" notification still needs samples.
const POLL_INTERVALS = {
    gauge: [5, 15],
    gaugeHidden: [30, 60],
    soup: [60, 120],
    break: [30, 60],                 // at most 2 * Break.TICK_MS, or working time would be undercounted
    weather: [15 * 60, 60 * 60],
};

export function pollInterval(kind, lite) {
    if (!Object.hasOwn(POLL_INTERVALS, kind))
        throw new Error(`unknown poll: ${kind}`);
    return POLL_INTERVALS[kind][lite ? 1 : 0];
}

function isPlainObject(value) {
    return value !== null && typeof value === 'object' && !Array.isArray(value);
}

export function restoreLiteMode(backupJson) {
    if (typeof backupJson !== 'string' || backupJson.trim().length === 0)
        return null;
    let parsed;
    try {
        parsed = JSON.parse(backupJson);
    } catch {
        return null;
    }
    if (!isPlainObject(parsed))
        return null;

    const iface = isPlainObject(parsed.interface) ? {...parsed.interface} : {};
    const bors = isPlainObject(parsed.bors) ? {...parsed.bors} : {};
    if (Object.keys(iface).length === 0 && Object.keys(bors).length === 0)
        return null;

    return {interface: iface, bors};
}
