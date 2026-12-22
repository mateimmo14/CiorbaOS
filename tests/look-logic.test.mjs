// SPDX-License-Identifier: PolyForm-Strict-1.0.0
// SPDX-FileCopyrightText: 2026 mateimmo14
// Run: node tests/look-logic.test.mjs   (gtk-theme follows color-scheme, Yaru revert, dock colours)
import * as L from '../overlay/usr/share/gnome-shell/extensions/bors-shell@ciorba.os/look-logic.js';
import assert from 'assert';

const step = (colorScheme, gtkTheme, iconTheme = 'Ciorba') => L.lookStep({colorScheme, gtkTheme, iconTheme});

// look of a colour scheme: only prefer-dark is dark
assert.strictEqual(L.lookOf('prefer-dark'), 'dark');
assert.strictEqual(L.lookOf('prefer-light'), 'light');
assert.strictEqual(L.lookOf('default'), 'light');
assert.strictEqual(L.lookOf(undefined), 'light');

// everything agrees: nothing to write
assert.deepStrictEqual(step('prefer-dark', 'Ciorba-dark'), {look: 'dark', writes: {}, yaruRevert: false});
assert.deepStrictEqual(step('prefer-light', 'Ciorba'), {look: 'light', writes: {}, yaruRevert: false});
assert.deepStrictEqual(step('default', 'Ciorba'), {look: 'light', writes: {}, yaruRevert: false});

// Settings > Appearance flipped only color-scheme
assert.deepStrictEqual(step('prefer-dark', 'Ciorba').writes, {'gtk-theme': 'Ciorba-dark'});
assert.deepStrictEqual(step('prefer-light', 'Ciorba-dark').writes, {'gtk-theme': 'Ciorba'});
assert.deepStrictEqual(step('default', 'Ciorba-dark').writes, {'gtk-theme': 'Ciorba'});
assert.strictEqual(step('prefer-dark', 'Ciorba').yaruRevert, false);

// the Ubuntu accent row wrote Yaru themes: revert and flag it
let s = step('prefer-dark', 'Yaru-blue-dark', 'Yaru-blue');
assert.deepStrictEqual(s.writes, {'gtk-theme': 'Ciorba-dark', 'icon-theme': 'Ciorba'});
assert.strictEqual(s.yaruRevert, true);
s = step('prefer-light', 'Yaru-purple', 'Yaru-purple');
assert.deepStrictEqual(s.writes, {'gtk-theme': 'Ciorba', 'icon-theme': 'Ciorba'});
assert.strictEqual(s.yaruRevert, true);
s = step('default', 'Yaru-dark', 'Yaru');                 // scheme wins over the theme's own variant
assert.deepStrictEqual(s.writes, {'gtk-theme': 'Ciorba', 'icon-theme': 'Ciorba'});
s = step('prefer-dark', 'Yaru', 'Ciorba');                // only the gtk theme was Yaru
assert.deepStrictEqual(s.writes, {'gtk-theme': 'Ciorba-dark'});
assert.strictEqual(s.yaruRevert, true);

// a deliberate other theme is left alone (themes and icons independently)
assert.deepStrictEqual(step('prefer-dark', 'Adwaita', 'Adwaita'), {look: 'dark', writes: {}, yaruRevert: false});
assert.deepStrictEqual(step('prefer-dark', 'Adwaita', 'Yaru-red').writes, {'icon-theme': 'Ciorba'});
assert.deepStrictEqual(step('prefer-light', 'Ciorba-dark', 'Papirus').writes, {'gtk-theme': 'Ciorba'});
// unknown / missing values never throw
assert.deepStrictEqual(L.lookStep({}).writes, {});
assert.deepStrictEqual(L.lookStep(undefined).writes, {});

// no feedback loop: applying the writes gives a state that needs nothing more
for (const scheme of ['default', 'prefer-dark', 'prefer-light']) {
    for (const gtk of ['Ciorba', 'Ciorba-dark', 'Yaru-red', 'Yaru-dark', 'Adwaita']) {
        for (const icon of ['Ciorba', 'Yaru-red', 'Adwaita']) {
            const first = step(scheme, gtk, icon);
            const next = L.lookStep({colorScheme: scheme, gtkTheme: first.writes['gtk-theme'] ?? gtk,
                iconTheme: first.writes['icon-theme'] ?? icon});
            assert.deepStrictEqual(next.writes, {}, `${scheme}/${gtk}/${icon} did not settle`);
            assert.strictEqual(next.yaruRevert, false);
        }
    }
}

// the notification text (owner's wording)
assert.strictEqual(L.YARU_NOTICE.title, 'Culorile Ubuntu nu se potrivesc cu CiorbaOS');
assert.strictEqual(L.YARU_NOTICE.body,
    'Culoarea de accent se alege din Gusturi (Aspect › Culoare). Am pus la loc aspectul Ciorba.');

// accent validation
assert.strictEqual(L.normalizeAccent('#e2552b'), '#E2552B');
assert.strictEqual(L.normalizeAccent('#5B9A3C'), '#5B9A3C');
for (const bad of ['', 'red', '#fff', '#12345g', '#1234567', 'E2552B', null, undefined, 42])
    assert.strictEqual(L.normalizeAccent(bad), L.DEFAULT_ACCENT);
assert.strictEqual(L.DEFAULT_ACCENT, '#E2552B');

// dock table: palette per look, accent for the running dots, never apply-custom-theme
const dark = L.dockTable('dark', '#5B9A3C');
const light = L.dockTable('light', '#5B9A3C');
assert.strictEqual(dark['background-color'], '#2B1810');
assert.strictEqual(light['background-color'], '#FFF4DE');
assert.strictEqual(dark['transparency-mode'], 'FIXED');
assert.strictEqual(dark['background-opacity'], 0.85);
assert.strictEqual(dark['custom-background-color'], true);
assert.strictEqual(dark['custom-theme-running-dots-color'], '#5B9A3C');
assert.strictEqual(L.dockTable('dark', 'nonsense')['custom-theme-running-dots-color'], '#E2552B');
assert.ok(!('apply-custom-theme' in dark));
assert.deepStrictEqual(L.DOCK_KEYS, Object.keys(light));

// dock writes: only what differs, only keys the schema has
const same = L.dockTable('dark', '#E2552B');
assert.deepStrictEqual(L.dockWrites('dark', '#E2552B', same), {});
assert.deepStrictEqual(L.dockWrites('dark', '#e2552b', {...same, 'custom-theme-running-dots-color': '#e2552b'}), {});
assert.deepStrictEqual(L.dockWrites('dark', undefined, {...same, 'background-opacity': 0.851}), {});
assert.deepStrictEqual(L.dockWrites('light', '#E2552B', same), {'background-color': '#FFF4DE'});
assert.deepStrictEqual(L.dockWrites('dark', '#5B9A3C', same), {
    'custom-theme-running-dots-color': '#5B9A3C',
    'custom-theme-running-dots-border-color': '#5B9A3C',
});
// stock Ubuntu dock values: everything gets written
const stock = {'transparency-mode': 'DEFAULT', 'background-opacity': 0.8, 'custom-background-color': false,
    'background-color': '#ffffff', 'custom-theme-customize-running-dots': false,
    'custom-theme-running-dots-color': '#ffffff', 'custom-theme-running-dots-border-color': '#ffffff'};
assert.deepStrictEqual(L.dockWrites('dark', '#E2552B', stock), {...L.dockTable('dark', '#E2552B'), 'background-opacity': 0.85});
// missing keys / no dock: nothing written
assert.deepStrictEqual(L.dockWrites('dark', '#E2552B', {}), {});
assert.deepStrictEqual(L.dockWrites('dark', '#E2552B', null), {});
assert.deepStrictEqual(L.dockWrites('dark', '#E2552B', {'background-color': '#ffffff'}), {'background-color': '#2B1810'});

// light accents stay visible on the cream dock
assert.strictEqual(L.dotsColor('dark', '#F2C14E'), '#F2C14E', 'dark dock keeps the accent as is');
assert.strictEqual(L.dotsColor('light', '#E2552B'), '#E2552B', 'tomato is dark enough');
assert.notStrictEqual(L.dotsColor('light', '#F2C14E'), '#F2C14E', 'lemon is darkened on the light dock');
assert.match(L.dotsColor('light', '#F2C14E'), /^#[0-9A-F]{6}$/);
assert.strictEqual(L.dotsColor('light', 'junk'), '#E2552B');
assert.strictEqual(L.dockTable('light', '#F2C14E')['custom-theme-running-dots-color'], L.dotsColor('light', '#F2C14E'));
// desktop icon labels: dark only on the light look, white again on the dark one
assert.strictEqual(L.DESKTOP_ICONS_SCHEMA, 'org.gnome.shell.extensions.ding');
assert.strictEqual(L.DESKTOP_ICONS_KEY, 'dark-text-in-labels');
assert.strictEqual(L.darkLabels(L.lookOf('prefer-light')), true);
assert.strictEqual(L.darkLabels(L.lookOf('default')), true);
assert.strictEqual(L.darkLabels(L.lookOf('prefer-dark')), false);
console.log('look-logic: ok');
