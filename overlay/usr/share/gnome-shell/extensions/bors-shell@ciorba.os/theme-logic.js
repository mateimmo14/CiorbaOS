// SPDX-License-Identifier: GPL-2.0-or-later
// SPDX-FileCopyrightText: 2026 mateimmo14
// Pure logic of the automatic day/night look. No GNOME Shell imports: tests/theme-logic.test.mjs.
// The values are exactly what Bun venit (ciorba-welcome, LOOKS / _look_toggled) writes for its look picker.

export const DAY_LOOK = {scheme: 'prefer-light', theme: 'Ciorba'};
export const NIGHT_LOOK = {scheme: 'prefer-dark', theme: 'Ciorba-dark'};

// hour 0-23. The day runs from dayStart to nightStart; it may wrap past midnight (day 19, night 7 means
// the "day" look is on from 19:00 to 07:00). Equal hours make no sense: always day.
export function periodFor(hour, dayStart, nightStart) {
    if (dayStart === nightStart)
        return 'day';
    const day = dayStart < nightStart
        ? (hour >= dayStart && hour < nightStart)
        : (hour >= dayStart || hour < nightStart);
    return day ? 'day' : 'night';
}

export function lookFor(period) {
    return period === 'day' ? DAY_LOOK : NIGHT_LOOK;
}

// lastPeriod: the period we last applied (null = first check after enable / after the settings changed).
// current: {scheme, theme} as set right now.
// -> {period, writes}: writes only holds keys whose value differs. Nothing is written while the period stays
// the same, so a manual change (e.g. from Bun venit) lasts until the next sunrise/sunset.
export function themeStep(lastPeriod, period, current) {
    if (lastPeriod === period)
        return {period, writes: {}};
    const look = lookFor(period);
    const writes = {};
    if (current?.scheme !== look.scheme)
        writes['color-scheme'] = look.scheme;
    if (current?.theme !== look.theme)
        writes['gtk-theme'] = look.theme;
    return {period, writes};
}

export function fourStagePeriod(hour) {
    const h = ((Math.floor(hour) % 24) + 24) % 24;
    if (h >= 6 && h <= 10)
        return 'dimineata';
    if (h >= 11 && h <= 16)
        return 'pranz';
    if (h >= 17 && h <= 20)
        return 'seara';
    return 'noapte';
}

export function schemeForStage(stage) {
    return stage === 'dimineata' || stage === 'pranz' ? 'default' : 'prefer-dark';
}

