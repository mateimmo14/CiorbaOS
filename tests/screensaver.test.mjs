// SPDX-License-Identifier: PolyForm-Strict-1.0.0
import assert from 'node:assert/strict';
import {videoPath, playerArgs} from '../overlay/usr/share/gnome-shell/extensions/bors-shell@ciorba.os/video-logic.js';

assert.equal(videoPath(''), videoPath('maramures'));
for (const name of ['maramures', 'carpati']) {
    const file = videoPath(name);
    assert.ok(file.endsWith('/' + name + '.mp4'));
    const args = playerArgs(file);
    assert.ok(args.includes('--no-audio'));
    assert.ok(args.includes('--no-stop-screensaver'));
    assert.ok(args.includes('--loop-file=inf'));
}
