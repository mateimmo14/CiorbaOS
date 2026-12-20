// SPDX-License-Identifier: PolyForm-Strict-1.0.0
export function videoPath(choice) {
    const name = choice === 'carpati' ? 'carpati' : 'maramures';
    return `/usr/share/ciorba-screensavers/${name}.mp4`;
}

export function playerArgs(file) {
    return ['mpv', '--no-config', '--no-audio', '--no-osc', '--no-osd-bar',
        '--no-input-default-bindings', '--no-stop-screensaver', '--no-border',
        '--cursor-autohide=always', '--fullscreen', '--loop-file=inf', '--', file];
}
