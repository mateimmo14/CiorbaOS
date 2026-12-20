// SPDX-License-Identifier: PolyForm-Strict-1.0.0
import assert from 'node:assert/strict';
import {drawScene} from '../overlay/usr/share/gnome-shell/extensions/bors-shell@ciorba.os/scenes.js';

function frame(seconds) {
    const commands = [];
    const context = new Proxy({}, {
        get: (_, method) => (...args) => {
            assert.ok(args.every(Number.isFinite));
            commands.push([method, ...args]);
        },
    });
    drawScene(context, 960, 540, seconds);
    assert.equal(commands.filter(([op]) => op === 'save').length,
        commands.filter(([op]) => op === 'restore').length);
    return commands;
}

const scenes = [0, 30, 60, 90, 120].map(frame);
assert.equal(new Set(scenes.map(commands => JSON.stringify(commands))).size, 5);
assert.deepEqual(frame(150), scenes[0]);
scenes.forEach((commands, i) => assert.notDeepEqual(frame(i * 30 + 1), commands));
