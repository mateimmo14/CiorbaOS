// SPDX-License-Identifier: PolyForm-Strict-1.0.0
// SPDX-FileCopyrightText: 2026 mateimmo14

import assert from 'node:assert/strict';
import {
    LAYOUTS,
    layoutFor,
    liteModeOverrides,
    pollInterval,
    restoreLiteMode,
} from '../overlay/usr/share/gnome-shell/extensions/bors-shell@ciorba.os/layout-logic.js';
import {TICK_MS} from '../overlay/usr/share/gnome-shell/extensions/bors-shell@ciorba.os/break-logic.js';

assert.deepEqual(Object.keys(LAYOUTS), ['clasic', 'traditional', 'compact']);
assert.equal('minimalist' in LAYOUTS, false);

assert.deepEqual(LAYOUTS.clasic, {
    id: 'clasic',
    label: 'Bors Clasic',
    dockPosition: 'BOTTOM',
    extendHeight: false,
    dockFixed: true,
    intellihide: false,
    iconSize: 48,
    showAppsAtTop: false,
});
assert.deepEqual(LAYOUTS.traditional, {
    id: 'traditional',
    label: 'Masă tradițională',
    dockPosition: 'BOTTOM',
    extendHeight: true,
    dockFixed: true,
    intellihide: false,
    iconSize: 40,
    showAppsAtTop: true,
});
assert.deepEqual(LAYOUTS.compact, {
    id: 'compact',
    label: 'Compact',
    dockPosition: 'LEFT',
    extendHeight: true,
    dockFixed: true,
    intellihide: false,
    iconSize: 36,
    showAppsAtTop: false,
});

assert.deepEqual(layoutFor('clasic'), LAYOUTS.clasic);
assert.deepEqual(layoutFor('traditional'), LAYOUTS.traditional);
assert.deepEqual(layoutFor('compact'), LAYOUTS.compact);
assert.deepEqual(layoutFor('unknown'), LAYOUTS.clasic);
assert.deepEqual(layoutFor('minimalist'), LAYOUTS.clasic);
assert.deepEqual(layoutFor('toString'), LAYOUTS.clasic);
assert.deepEqual(layoutFor(null), LAYOUTS.clasic);

assert.deepEqual(liteModeOverrides(), {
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
});

const backup = JSON.stringify({
    interface: {'enable-animations': true},
    bors: {'widget-clock': true, 'screensaver-enabled': true},
});
assert.deepEqual(restoreLiteMode(backup), {
    interface: {'enable-animations': true},
    bors: {'widget-clock': true, 'screensaver-enabled': true},
});
assert.deepEqual(restoreLiteMode(JSON.stringify({interface: {'enable-animations': true}})), {
    interface: {'enable-animations': true},
    bors: {},
});

for (const bad of ['', '   ', 'not-json', '{}', '{"interface":{},"bors":{}}', '[]', 'null', '42', null, undefined])
    assert.equal(restoreLiteMode(bad), null, `expected null for ${String(bad)}`);

for (const [kind, normal, lite] of [
    ['gauge', 5, 15],
    ['gaugeHidden', 30, 60],
    ['soup', 60, 120],
    ['break', 30, 60],
    ['weather', 900, 3600],
]) {
    assert.equal(pollInterval(kind, false), normal, kind);
    assert.equal(pollInterval(kind, true), lite, kind);
}
assert.ok(pollInterval('break', true) * 1000 <= 2 * TICK_MS, 'break ticks must not be clipped');
assert.throws(() => pollInterval('toString', false));

console.log('layout-logic: ok');
