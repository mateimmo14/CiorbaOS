// SPDX-License-Identifier: PolyForm-Strict-1.0.0
// SPDX-FileCopyrightText: 2026 mateimmo14
// Pure logic of the Ciorba shell look: colour math, the runtime accent stylesheet, the accent toggle/checkbox
// pictures and the app-grid animation timings. No GNOME Shell imports: tests/shell-look-logic.test.mjs.
//
// Why a runtime stylesheet: the accent colour (bors key accent-color, written by Bun venit / Gusturi) can be any
// #rrggbb, and St CSS has no variables. The extension writes accentCss() to a file and loads it with
// St.Theme.load_stylesheet(). St gives the FIRST loaded custom stylesheet the win on equal specificity (custom
// stylesheets are prepended; checked in a real gnome-shell 46), and the extension's own stylesheet is reloaded on
// every colour-scheme change, so load order is not stable. Every accent rule is therefore prefixed with #uiGroup
// (the actor that holds the whole shell UI: panel, popups, overview, OSDs, dialogs), which beats both Yaru and
// stylesheet*.css by specificity, whatever the order.

export const BROTH = '#2B1810';
export const BROTH_2 = '#4A2418';
export const CREAM = '#FFF4DE';
export const TOMATO = '#E2552B';
export const WHITE = '#FFFFFF';

export function parseHex(hex) {
    if (typeof hex !== 'string' || !/^#[0-9a-fA-F]{6}$/.test(hex))
        return null;
    return [1, 3, 5].map(i => parseInt(hex.slice(i, i + 2), 16));
}

export function toHex(rgb) {
    return `#${rgb.map(c => Math.round(Math.min(255, Math.max(0, c))).toString(16).padStart(2, '0')).join('').toUpperCase()}`;
}

// '#rrggbb' -> '#RRGGBB', anything else -> tomato.
export function normalize(hex) {
    return parseHex(hex) ? hex.toUpperCase() : TOMATO;
}

// t = 0 -> a, t = 1 -> b
export function mix(a, b, t) {
    const x = parseHex(normalize(a));
    const y = parseHex(normalize(b));
    return toHex(x.map((c, i) => c + (y[i] - c) * t));
}

export function rgba(hex, alpha) {
    const [r, g, b] = parseHex(normalize(hex));
    return `rgba(${r}, ${g}, ${b}, ${Math.round(alpha * 1000) / 1000})`;
}

// WCAG relative luminance (0 = black, 1 = white).
export function luminance(hex) {
    const lin = c => {
        const v = c / 255;
        return v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4;
    };
    const [r, g, b] = parseHex(normalize(hex)).map(lin);
    return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}

export function contrast(a, b) {
    const [hi, lo] = [luminance(a), luminance(b)].sort((x, y) => y - x);
    return (hi + 0.05) / (lo + 0.05);
}

// Text on an accent-coloured surface. White, as the style guide wants on tomato, unless white would be too faint
// (contrast below 3:1, the WCAG floor for bold UI text): then broth. Lemon #F2C14E gets broth, tomato gets white.
export function textOn(accent) {
    return contrast(normalize(accent), WHITE) >= 3 ? WHITE : BROTH;
}

// The accent as it is drawn on a given look. On the light look a very bright accent (lemon) is darkened towards
// broth until it stands out from the cream surfaces (luminance <= 0.45); on the dark look it is used as picked.
export function accentFor(look, accent) {
    let hex = normalize(accent);
    if (look !== 'light')
        return hex;
    for (let i = 0; i < 12 && luminance(hex) > 0.45; i++)
        hex = mix(hex, BROTH, 0.15);
    return hex;
}

// Every colour the accent stylesheet needs, derived from one accent.
export function accentPalette(accent, look = 'dark') {
    const base = accentFor(look, accent);
    const text = textOn(base);
    const surface = look === 'light' ? CREAM : BROTH;
    return {
        accent: base,
        hover: mix(base, WHITE, 0.12),
        active: mix(base, BROTH, 0.18),
        text,
        tonal: mix(surface, base, 0.24),
        tonalHover: mix(surface, base, 0.32),
        tonalActive: mix(surface, base, 0.37),
        tonalText: look === 'light' ? BROTH : CREAM,
        // a light accent stays visible on the dark broth surfaces and vice versa
        soft: rgba(base, look === 'light' ? 0.16 : 0.22),
        softStrong: rgba(base, look === 'light' ? 0.28 : 0.38),
        ring: look === 'light' ? mix(base, BROTH, 0.1) : mix(base, WHITE, 0.25),
        glow: rgba(base, 0.45),
    };
}

// The "on" switch picture (same geometry as Yaru's toggle-on: 46x26, knob 20 px). Knob in cream.
export function toggleOnSvg(accent, look = 'dark') {
    const p = accentPalette(accent, look);
    return '<svg xmlns="http://www.w3.org/2000/svg" width="46" height="26">'
        + `<rect width="46" height="26" rx="13" ry="13" fill="${p.accent}"/>`
        + '<rect x="23" y="4" width="20" height="20" rx="10" fill="#000" fill-opacity=".2"/>'
        + `<rect x="23" y="3" width="20" height="20" rx="10" fill="${CREAM}"/>`
        + '</svg>';
}

// Checked checkbox (24x24 like Yaru's): accent square, tick in the readable text colour.
export function checkboxSvg(accent, look = 'dark') {
    const p = accentPalette(accent, look);
    return '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24">'
        + `<rect x="1.5" y="1.5" width="21" height="21" rx="4" fill="${p.accent}" stroke="${p.accent}"/>`
        + `<path d="M17.47 6.78l1.57 1.57-8.86 8.86-5.33-5.33 1.57-1.57 3.76 3.76z" fill="${p.text}"/>`
        + '</svg>';
}

// Runtime accent stylesheet. uris: {toggle, checkbox} = file:// URIs of the pictures above (optional).
// Sizes and shapes generally live in stylesheet*.css.
export function accentCss(accent, look = 'dark', uris = {}) {
    const p = accentPalette(accent, look);
    const U = '#uiGroup';
    const sel = list => list.map(s => `${U} ${s}`).join(',\n');
    const rule = (list, body) => `${sel(list)} {\n  ${body.join(';\n  ')};\n}\n`;
    const out = [`/* CiorbaOS accent ${p.accent} (${look}), generated by the Bors extension. Do not edit. */\n`];

    // Keep filled accent controls for primary actions. Quick settings use
    // the softer tonal treatment so a full panel of toggles stays legible.
    const filled = [
        '.button.default',
        '.icon-button.default', '.calendar .calendar-day.calendar-today', '.keyboard-brightness-level .button:checked',
        '.quick-toggle-menu .header .icon.active', '.osd-monitor-label', '.modal-dialog .modal-dialog-linked-button.default',
        '.notification-button.default',
    ];
    out.push(rule(filled, [`background-color: ${p.accent}`, `color: ${p.text}`]));
    out.push(rule(filled.map(s => `${s}:hover`), [`background-color: ${p.hover}`, `color: ${p.text}`]));
    out.push(rule(filled.map(s => `${s}:active`), [`background-color: ${p.active}`, `color: ${p.text}`]));
    const tonal = ['.quick-toggle:checked', '.quick-menu-toggle .quick-toggle-arrow:checked'];
    out.push(rule(tonal, [`background-color: ${p.tonal}`, `color: ${p.tonalText}`]));
    out.push(rule(tonal.map(s => `${s}:hover`), [`background-color: ${p.tonalHover}`]));
    out.push(rule(tonal.map(s => `${s}:active`), [`background-color: ${p.tonalActive}`]));
    out.push(rule(['.quick-toggle:checked .quick-toggle-icon', '.quick-toggle:checked .quick-toggle-title',
        '.quick-toggle:checked .quick-toggle-subtitle', '.quick-menu-toggle .quick-toggle-arrow:checked StIcon'],
    [`color: ${p.tonalText}`]));
    out.push(rule(['.quick-menu-toggle .quick-toggle-arrow:checked'], [`border-color: ${rgba(p.tonalText, 0.25)}`]));

    // keyboard focus rings: Yaru puts them in with !important, so ours need it too
    const focus = [
        '.overview-tile:focus', '.grid-search-result:focus', '.app-folder:focus', '.list-search-result:focus',
        '.search-provider-icon:focus', '.search-entry:focus', '.message:focus', '.events-button:focus',
        '.world-clocks-button:focus', '.weather-button:focus', '.datemenu-today-button:focus', '.calendar:focus',
        '.button:focus', '.icon-button:focus', '.quick-toggle:focus', '.quick-slider .slider-bin:focus',
        '.switcher-list .item-box:focus', '.modal-dialog .modal-dialog-linked-button:focus',
        '.notification-button:focus', '.app-folder-dialog .folder-name-container .folder-name-entry:focus',
        '.popup-menu-item:focus',
    ];
    out.push(rule(focus, [`box-shadow: inset 0 0 0 2px ${p.ring} !important`]));

    // soft accent tints: hovered/selected things on broth or cream surfaces
    out.push(rule(['.popup-menu-item:hover', '.popup-menu-item:focus', '.popup-menu-item.selected',
        '.switcher-list .item-box:selected', '.list-search-result:selected', '.overview-tile:selected'],
    [`background-color: ${p.soft}`]));
    out.push(rule(['.popup-menu-item:active', '.popup-menu-item:checked'], [`background-color: ${p.softStrong}`]));
    out.push(rule(['.overview-tile:hover', '.grid-search-result:hover', '.app-folder:hover',
        '.app-folder-dialog .overview-tile:hover', '.list-search-result:hover', '.search-provider-icon:hover'],
    [`background-color: ${p.soft}`]));
    out.push(rule(['.overview-tile:active', '.grid-search-result:active', '.app-folder:active'],
        [`background-color: ${p.softStrong}`]));
    out.push(rule(['.overview-tile:drop', '.grid-search-result:drop', '.app-folder:drop', '.list-search-result:drop'],
        [`background-color: ${p.soft}`, `box-shadow: inset 0 0 0 2px ${p.accent}`]));

    // Ubuntu Dock puts its icon inside a full-size button. Paint only the
    // icon so the overview-tile tint does not fill the space around it too.
    const dock = '#dashtodockContainer #dash .dash-item-container';
    const buttons = ['.overview-tile', '.app-well-app', '.show-apps'].map(s => `${dock} ${s}`);
    const icons = state => buttons.map(s => `${s}${state} .overview-icon`);
    out.push(rule(buttons, ['background-color: transparent', 'box-shadow: none !important']));
    out.push(rule(icons(''), ['background-color: transparent', 'border-radius: 7px',
        'box-shadow: none !important', 'transition-duration: 180ms']));
    out.push(rule(icons('.focused'), [`background-color: ${p.soft}`]));
    out.push(rule(icons(':hover'), [`background-color: ${p.soft}`]));
    out.push(rule([...icons(':checked'), ...icons(':active')], [`background-color: ${p.softStrong}`]));
    out.push(rule(icons(':focus'), [`box-shadow: inset 0 0 0 2px ${p.ring} !important`]));

    // single accent strokes
    out.push(rule(['.slider', '.quick-slider .slider'], [`-barlevel-active-background-color: ${p.accent}`, `color: ${p.accent}`]));
    out.push(rule(['.osd-window .level'], [`-barlevel-active-background-color: ${p.accent}`]));
    // page dots: the shell only changes their opacity/scale (pageIndicators.js), so all of them get the accent
    out.push(rule(['.page-indicator .page-indicator-icon'], [`background-color: ${p.accent}`]));
    out.push(rule(['.app-grid-running-dot', '#dash .dash-item-container .app-grid-running-dot'], [`background-color: ${p.accent}`]));
    out.push(rule(['.workspace-thumbnail-indicator'], [`border-color: ${p.ring}`]));
    out.push(rule(['.ws-switcher-indicator:active'], [`background-color: ${p.accent}`]));
    out.push(rule(['.tile-preview'], [`background-color: ${rgba(p.accent, 0.35)}`, `border-color: ${p.accent}`]));
    out.push(rule(['StEntry', '.search-entry'], [`selection-background-color: ${p.accent}`, `selected-color: ${p.text}`]));
    out.push(rule(['.message-list-controls .dnd-button:focus'], [`border-color: ${p.ring}`]));
    out.push(rule(['#panel .bors-icon'], [`color: ${look === 'light' ? p.accent : CREAM}`]));
    out.push(rule(['.bors-title'], [`color: ${p.accent}`]));
    out.push(rule(['#panel', '#panel:overview'], [`box-shadow: 0 1px 0 0 ${rgba(p.accent, 0.36)}`]));
    out.push(rule(['.app-folder-dialog'], [`border-color: ${rgba(p.accent, 0.45)}`]));
    if (uris.toggle)
        out.push(rule(['.toggle-switch:checked'], [`background-image: url("${uris.toggle}")`]));
    if (uris.checkbox) {
        out.push(rule(['.check-box:checked StBin', '.check-box:focus:checked StBin'],
            [`background-image: url("${uris.checkbox}")`]));
    }
    return out.join('\n');
}

// ---- app grid animation ------------------------------------------------------------------------------
// Opening the app grid: the icons of the visible page rise and fade in one after the other.
export const GRID_ANIM = {
    duration: 285,      // ms per icon, before the shell's slow-down factor
    step: 12,           // ms between two icons
    maxSpread: 95,      // 380 ms total before the speed setting
    rise: 18,           // px the icon rises
    startScale: 0.90,
    fadeDuration: 165,
    hoverScale: 1.055,
};

// n icons -> start delays in ms. Spread evenly, never longer than maxSpread in total.
export function staggerDelays(n, {step = GRID_ANIM.step, maxSpread = GRID_ANIM.maxSpread} = {}) {
    if (!Number.isInteger(n) || n <= 0)
        return [];
    const s = n > 1 ? Math.min(step, maxSpread / (n - 1)) : 0;
    return Array.from({length: n}, (_v, i) => Math.round(i * s));
}

// Row-major order from the top-left corner, so the wave runs like reading a menu.
// items: [{x, y}] (allocation positions) -> array of indices.
export function waveOrder(items) {
    return items.map((it, i) => ({i, x: it?.x ?? 0, y: it?.y ?? 0}))
        .sort((a, b) => (Math.abs(a.y - b.y) > 4 ? a.y - b.y : a.x - b.x))
        .map(it => it.i);
}

// ---- animation speed --------------------------------------------------------------------------------
// bors key animation-speed: 0.5 (slow) .. 2.0 (fast), 1.0 = the CiorbaOS default.
// St slow-down-factor multiplies every shell animation time: 0.8 is the CiorbaOS default (20 % faster than GNOME),
// so factor = 0.8 / speed. 2.0 -> 0.4 (twice as fast), 0.5 -> 1.6 (twice as slow).
export const BASE_SLOW_DOWN = 0.8;
export const SPEED_MIN = 0.5;
export const SPEED_MAX = 2.0;

export function clampSpeed(speed) {
    if (typeof speed !== 'number' || !Number.isFinite(speed))
        return 1.0;
    return Math.min(SPEED_MAX, Math.max(SPEED_MIN, speed));
}

export function slowDownFactor(speed) {
    return Math.round(BASE_SLOW_DOWN / clampSpeed(speed) * 1000) / 1000;
}
