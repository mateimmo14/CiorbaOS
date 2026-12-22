// SPDX-License-Identifier: GPL-2.0-or-later
// SPDX-FileCopyrightText: 2026 mateimmo14
// Pure logic that keeps the CiorbaOS look consistent. No GNOME Shell imports: tests/look-logic.test.mjs.
//
// Three jobs:
//  1. gtk-theme / icon-theme must agree with color-scheme. GNOME Settings > Appearance only flips
//     color-scheme (and its Ubuntu accent row writes Yaru-<colour> themes), while our look is picked by the
//     gtk-theme name ('Ciorba' light, 'Ciorba-dark' dark; icons always 'Ciorba').
//  2. the Ubuntu dock (dash-to-dock) follows the look: broth dock on the dark look, sour-cream dock on the
//     light one, running-app dots in the accent colour.
//  3. the desktop icon labels (Ubuntu's DING extension) are dark on the light look, white on the dark one.

export const LIGHT_THEME = 'Ciorba';
export const DARK_THEME = 'Ciorba-dark';
export const ICON_THEME = 'Ciorba';

export const DEFAULT_ACCENT = '#E2552B';           // tomato, same default as Bun venit / Gusturi

// Themes we may rewrite: ours and Ubuntu's (the Settings accent row writes Yaru-*). Anything else
// (Adwaita, a user's own pick) is left alone.
function isOurs(name) {
    return typeof name === 'string' && (name.startsWith('Ciorba') || name.startsWith('Yaru'));
}

function isYaru(name) {
    return typeof name === 'string' && name.startsWith('Yaru');
}

// 'dark' only for color-scheme prefer-dark; 'default' and 'prefer-light' are the light look.
export function lookOf(colorScheme) {
    return colorScheme === 'prefer-dark' ? 'dark' : 'light';
}

// current: {colorScheme, gtkTheme, iconTheme}  ->  {look, writes, yaruRevert}
// writes: org.gnome.desktop.interface keys (strings) that must change, empty when everything agrees.
// yaruRevert: a Yaru* theme was thrown out (the user used the Ubuntu accent row), tell them once.
export function lookStep(current) {
    const look = lookOf(current?.colorScheme);
    const wantTheme = look === 'dark' ? DARK_THEME : LIGHT_THEME;
    const writes = {};
    let yaruRevert = false;
    const gtk = current?.gtkTheme;
    const icons = current?.iconTheme;
    if (isOurs(gtk) && gtk !== wantTheme) {
        writes['gtk-theme'] = wantTheme;
        if (isYaru(gtk))
            yaruRevert = true;
    }
    if (isOurs(icons) && icons !== ICON_THEME) {
        writes['icon-theme'] = ICON_THEME;
        if (isYaru(icons))
            yaruRevert = true;
    }
    return {look, writes, yaruRevert};
}

export const YARU_NOTICE = {
    title: 'Culorile Ubuntu nu se potrivesc cu CiorbaOS',
    body: 'Culoarea de accent se alege din Gusturi (Aspect › Culoare). Am pus la loc aspectul Ciorba.',
};

// '#rrggbb' (any case) -> '#RRGGBB'; anything else -> the default tomato.
export function normalizeAccent(value) {
    return typeof value === 'string' && /^#[0-9a-fA-F]{6}$/.test(value) ? value.toUpperCase() : DEFAULT_ACCENT;
}

// ---- dock ---------------------------------------------------------------------------------------
export const DOCK_SCHEMA = 'org.gnome.shell.extensions.dash-to-dock';

const DOCK_BACKGROUND = {
    dark: '#2B1810',    // Broth
    light: '#FFF4DE',   // Smântână
};
export const DOCK_OPACITY = 0.85;

// Every key below exists in the Ubuntu dock schema (gnome-shell-extension-ubuntu-dock 90ubuntu3), types:
// transparency-mode enum (nick), background-opacity d, custom-background-color b, background-color s,
// custom-theme-customize-running-dots b, custom-theme-running-dots-color s, ...-border-color s.
// apply-custom-theme is deliberately NOT touched: it would switch off the Yaru dock styling.
// Running-app dots must stay visible: a light accent (Lămâie #F2C14E) on the cream light dock would vanish, so on
// the light look an accent that is too bright is darkened (mixed with Broth) until its relative luminance is <= 0.35.
export function dotsColor(look, accent) {
    const hex = normalizeAccent(accent);
    if (look !== 'light')
        return hex;
    const lin = c => {
        const v = c / 255;
        return v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4;
    };
    let rgb = [1, 3, 5].map(i => parseInt(hex.slice(i, i + 2), 16));
    const lum = ([r, g, b]) => 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b);
    const broth = [0x2B, 0x18, 0x10];
    for (let i = 0; i < 12 && lum(rgb) > 0.35; i++)
        rgb = rgb.map((c, k) => Math.round(c * 0.8 + broth[k] * 0.2));
    return '#' + rgb.map(c => c.toString(16).padStart(2, '0')).join('').toUpperCase();
}

export function dockTable(look, accent) {
    const color = dotsColor(look, accent);
    return {
        'transparency-mode': 'FIXED',
        'background-opacity': DOCK_OPACITY,
        'custom-background-color': true,
        'background-color': DOCK_BACKGROUND[look] ?? DOCK_BACKGROUND.light,
        'custom-theme-customize-running-dots': true,
        'custom-theme-running-dots-color': color,
        'custom-theme-running-dots-border-color': color,
    };
}

export const DOCK_KEYS = Object.keys(dockTable('dark', DEFAULT_ACCENT));

function sameValue(a, b) {
    if (typeof a === 'number' && typeof b === 'number')
        return Math.abs(a - b) < 0.005;
    if (typeof a === 'string' && typeof b === 'string')
        return a.toLowerCase() === b.toLowerCase();       // hex colours: case does not matter
    return a === b;
}

// current: {key: value} for the dock keys that exist in the installed schema (a missing key is skipped, so a
// dock schema that lacks one never makes us write to it; an empty object = no dock = nothing to do).
// -> {key: value} of the keys whose value differs.
export function dockWrites(look, accent, current) {
    const writes = {};
    for (const [key, value] of Object.entries(dockTable(look, accent))) {
        if (!current || !(key in current))
            continue;
        if (!sameValue(current[key], value))
            writes[key] = value;
    }
    return writes;
}

// ---- desktop icons -----------------------------------------------------------------------------
// noble's gnome-shell-extension-desktop-icons-ng: 'dark-text-in-labels' (b) switches the label from white with a
// black shadow to black with a white shadow, live.
export const DESKTOP_ICONS_SCHEMA = 'org.gnome.shell.extensions.ding';
export const DESKTOP_ICONS_KEY = 'dark-text-in-labels';

export function darkLabels(look) {
    return look === 'light';
}
