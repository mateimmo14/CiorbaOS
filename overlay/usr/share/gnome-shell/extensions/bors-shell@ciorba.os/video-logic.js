// SPDX-License-Identifier: GPL-2.0-or-later
// SPDX-FileCopyrightText: 2026 mateimmo14
export const IDLE_TIMEOUT_MS = 120000;
export const MANUAL_START_DELAY_MS = 250;
export const MANUAL_MODAL_RETRY_MS = 100;
export const MANUAL_MODAL_MAX_TRIES = 15;
export const MANUAL_ACTIVE_GRACE_MS = 1000;
export const IDLE_ACTIVE_GRACE_MS = 400;
export const BACKDROP_PATH = '/usr/share/backgrounds/ciorba/ciorba-de-seara.jpg';

export function videoPath(choice) {
    const name = choice === 'carpati' ? 'carpati' : 'maramures';
    return `/usr/share/ciorba-screensavers/${name}.mp4`;
}

export function playerArgs(file) {
    return ['mpv', '--no-config', '--no-audio', '--no-osc', '--no-osd-bar',
        '--no-input-default-bindings', '--no-stop-screensaver', '--no-border',
        '--ontop', '--panscan=1.0', '--msg-level=all=error',
        '--cursor-autohide=always', '--fullscreen', '--loop-file=inf', '--', file];
}

export function coverStyle(backdropPath = BACKDROP_PATH) {
    return `background-color: #1b100c; background-image: url("file://${backdropPath}"); background-size: cover; background-position: center;`;
}

export function shouldStartIdle({inhibited, watchActive, idleMs, isLocked, modalCount, running, anyFullscreen}) {
    return !inhibited && Boolean(watchActive) && idleMs >= IDLE_TIMEOUT_MS &&
        !isLocked && !modalCount && !running && !anyFullscreen;
}

export function shouldArmUserActive(manual) {
    return manual ? MANUAL_ACTIVE_GRACE_MS : IDLE_ACTIVE_GRACE_MS;
}

export function canStartManual({isLocked, modalCount, running}) {
    return !isLocked && !modalCount && !running;
}

export function shouldUseStaticInVm({isVm = false, softwareRenderer = false, userOverride = false} = {}) {
    return Boolean(isVm && softwareRenderer && !userOverride);
}

export function isSoftwareRendererText(text) {
    if (!text || typeof text !== 'string')
        return false;
    return /llvmpipe|softpipe|swrast|swiftshader|virtualbox|software/i.test(text);
}

export function userScreensaverDir(homeDir) {
    if (!homeDir || typeof homeDir !== 'string')
        return '';
    const base = homeDir.replace(/\/+$/, '');
    return `${base}/.local/share/ciorba/screensavers`;
}

