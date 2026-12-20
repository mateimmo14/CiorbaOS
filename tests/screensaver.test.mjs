// SPDX-License-Identifier: PolyForm-Strict-1.0.0
import assert from 'node:assert/strict';
import {
    IDLE_TIMEOUT_MS,
    MANUAL_START_DELAY_MS,
    BACKDROP_PATH,
    videoPath,
    playerArgs,
    coverStyle,
    shouldStartIdle,
    shouldArmUserActive,
    canStartManual,
    shouldUseStaticInVm,
    isSoftwareRendererText,
    userScreensaverDir,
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
assert.ok(MANUAL_START_DELAY_MS > 0);

assert.equal(shouldUseStaticInVm({isVm: true, softwareRenderer: true, userOverride: false}), true);
assert.equal(shouldUseStaticInVm({isVm: true, softwareRenderer: true, userOverride: true}), false);
assert.equal(shouldUseStaticInVm({isVm: true, softwareRenderer: false, userOverride: false}), false);
assert.equal(shouldUseStaticInVm({isVm: false, softwareRenderer: true, userOverride: false}), false);
assert.equal(shouldUseStaticInVm({isVm: false, softwareRenderer: false, userOverride: false}), false);
assert.equal(shouldUseStaticInVm(), false);

for (const swText of [
    'llvmpipe (LLVM 17.0.6, 256 bits)',
    'LLVMPipe',
    'softpipe',
    'Mesa DRI swrast',
    'Google SwiftShader',
    'VirtualBox Graphics Adapter',
    'VirtualBox software',
    'Software Rasterizer',
]) {
    assert.equal(isSoftwareRendererText(swText), true, swText);
}

for (const hwText of [
    'Mesa Intel(R) UHD Graphics 620',
    'AMD Radeon RX 6800',
    'NVIDIA GeForce RTX 3080',
    'virgl',
    '',
    null,
    undefined,
]) {
    assert.equal(isSoftwareRendererText(hwText), false, String(hwText));
}

assert.equal(userScreensaverDir('/home/matei'), '/home/matei/.local/share/ciorba/screensavers');
assert.equal(userScreensaverDir('/home/matei/'), '/home/matei/.local/share/ciorba/screensavers');
assert.equal(userScreensaverDir(''), '');
assert.equal(userScreensaverDir(null), '');

