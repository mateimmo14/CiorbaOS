// SPDX-License-Identifier: PolyForm-Strict-1.0.0
// SPDX-FileCopyrightText: 2026 mateimmo14

import assert from 'node:assert/strict';
import {openPreset, PRESETS} from '../overlay/usr/share/gnome-shell/extensions/bors-shell@ciorba.os/workspace-presets.js';

function fixture() {
    const launches = [];
    const switches = [];
    const errors = [];
    const workspaces = [0, 1].map(index => ({
        windows: [],
        index: () => index,
        list_windows() { return this.windows; },
        activate(time) { switches.push({index, time}); },
    }));
    const preset = PRESETS[0];
    const applications = new Map(preset.apps.map(([id]) => [id, {
        windows: [],
        get_windows() { return this.windows; },
        can_open_new_window: () => true,
        open_new_window(index) { launches.push({id, index}); },
    }]));
    const manager = {
        n_workspaces: workspaces.length,
        get_active_workspace: () => workspaces[0],
        get_workspace_by_index: i => workspaces[i],
    };
    const addWindow = (index, appId, sticky = false) => {
        const ws = workspaces[index];
        const window = {get_workspace: () => ws, is_on_all_workspaces: () => sticky};
        ws.windows.push(window);
        applications.get(appId)?.windows.push(window);
    };
    const open = () => openPreset(preset, manager, id => applications.get(id), 42,
        (error, name) => errors.push({error, name}));
    return {preset, applications, launches, switches, errors, addWindow, open};
}

const terminal = 'kitty.desktop';
const editor = 'org.gnome.TextEditor.desktop';
const f = fixture();
f.addWindow(0);
f.addWindow(1, null, true);
assert.deepEqual(f.open(), []);
assert.deepEqual(f.switches, [{index: 1, time: 42}]);
assert.deepEqual(f.launches, f.preset.apps.map(([id]) => ({id, index: 1})));

const reopen = fixture();
for (const [id] of reopen.preset.apps)
    reopen.addWindow(1, id);
assert.deepEqual(reopen.open(), []);
assert.deepEqual(reopen.switches, [{index: 1, time: 42}]);
assert.deepEqual(reopen.launches, []);

const full = fixture();
full.addWindow(0, terminal);
full.addWindow(1, editor);
full.applications.get(editor).can_open_new_window = () => false;
assert.deepEqual(full.open(), ['Lingura']);
assert.deepEqual(full.switches, []);
assert.deepEqual(full.launches, [{id: 'org.gnome.Nautilus.desktop', index: 0}]);

const failures = fixture();
failures.applications.delete(editor);
failures.applications.get(terminal).open_new_window = () => { throw Error('launcher failed'); };
assert.deepEqual(failures.open(), ['Lingura', 'Oala']);
assert.equal(failures.launches.length, 1);
assert.equal(failures.errors[0].name, 'Oala');

const empty = fixture();
empty.applications.clear();
assert.deepEqual(empty.open(), empty.preset.apps.map(([, name]) => name));
assert.deepEqual(empty.switches, []);
assert.deepEqual(empty.launches, []);
console.log('workspace-presets: ok');
