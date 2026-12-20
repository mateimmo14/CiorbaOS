// SPDX-License-Identifier: PolyForm-Strict-1.0.0
import assert from 'node:assert/strict';
import {
    IDLE_TIMEOUT_MS,
    BACKDROP_PATH,
    videoPath,
    playerArgs,
    coverStyle,
    shouldStartIdle,
    shouldArmUserActive,
    canStartManual,
} from '../overlay/usr/share/gnome-shell/extensions/bors-shell@ciorba.os/video-logic.js';

assert.equal(videoPath(''), videoPath('maramures'));
for (const name of ['maramures', 'carpati']) {
    const file = videoPath(name);
    assert.ok(file.endsWith('/' + name + '.mp4'));
    const args = playerArgs(file);
    assert.ok(args.includes('--no-audio'));
    assert.ok(args.includes('--no-stop-screensaver'));
    assert.ok(args.includes('--loop-file=inf'));
    assert.ok(args.includes('--ontop'));
    assert.ok(args.includes('--panscan=1.0'));
    assert.ok(args.includes('--msg-level=all=error'));
    assert.ok(args.includes('--fullscreen'));
    assert.equal(args.at(-1), file);
}

const style = coverStyle();
assert.ok(style.includes(`url("file://${BACKDROP_PATH}")`), style);
assert.ok(style.includes('background-size: cover;'));
assert.ok(coverStyle('/tmp/bg.jpg').includes('url("file:///tmp/bg.jpg")'));

const baseIdle = {
    inhibited: false,
    watchActive: true,
    idleMs: IDLE_TIMEOUT_MS,
    isLocked: false,
    modalCount: 0,
    running: false,
    anyFullscreen: false,
};
assert.equal(shouldStartIdle(baseIdle), true);
assert.equal(shouldStartIdle({...baseIdle, inhibited: true}), false);
assert.equal(shouldStartIdle({...baseIdle, watchActive: false}), false);
assert.equal(shouldStartIdle({...baseIdle, idleMs: IDLE_TIMEOUT_MS - 1}), false);
assert.equal(shouldStartIdle({...baseIdle, isLocked: true}), false);
assert.equal(shouldStartIdle({...baseIdle, modalCount: 1}), false);
assert.equal(shouldStartIdle({...baseIdle, running: true}), false);
assert.equal(shouldStartIdle({...baseIdle, anyFullscreen: true}), false);

assert.ok(shouldArmUserActive(true) > shouldArmUserActive(false));
assert.ok(shouldArmUserActive(false) > 0);

assert.equal(canStartManual({isLocked: false, modalCount: 0, running: false}), true);
assert.equal(canStartManual({isLocked: true, modalCount: 0, running: false}), false);
assert.equal(canStartManual({isLocked: false, modalCount: 1, running: false}), false);
assert.equal(canStartManual({isLocked: false, modalCount: 0, running: true}), false);
