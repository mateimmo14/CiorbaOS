// SPDX-License-Identifier: GPL-2.0-or-later
// SPDX-FileCopyrightText: 2026 mateimmo14
import Clutter from 'gi://Clutter';
import Gio from 'gi://Gio';
import GLib from 'gi://GLib';
import St from 'gi://St';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';

import {
    IDLE_TIMEOUT_MS,
    MANUAL_START_DELAY_MS,
    MANUAL_MODAL_RETRY_MS,
    MANUAL_MODAL_MAX_TRIES,
    videoPath,
    playerArgs,
    coverStyle,
    shouldStartIdle,
    shouldArmUserActive,
    canStartManual,
    shouldUseStaticInVm,
    isSoftwareRendererText,
    userScreensaverDir,
} from './video-logic.js';

const CLOCK_CARD_STYLE = 'background-color: rgba(27, 16, 12, 0.72); border: 1px solid rgba(255, 244, 222, 0.14); border-radius: 12px; padding: 20px 30px;';
const CLOCK_TEXT_STYLE = 'color: #fff4de; font-size: 48px; font-weight: 600;';
const HINT_TEXT_STYLE = 'color: rgba(255, 244, 222, 0.82); font-size: 14px; margin-top: 8px;';
const DISMISS_HINT = 'Mișcă mouse-ul sau apasă o tastă pentru a reveni';

const VM_DMI_PATTERN = /qemu|kvm|virtualbox|vbox|vmware|bochs|xen|hyper-v|virtual machine|parallels|utm|bhyve|innotek|standard pc/i;
const SOFTWARE_DRM_DRIVERS = new Set([
    'bochs-drm',
    'cirrus',
    'qxl',
    'simple-framebuffer',
    'simpledrm',
    'vboxvideo',
]);

let _vmCached = null;
let _vmProbeStarted = false;
let _swCached = null;
let _swProbeStarted = false;

function readTextFile(path) {
    try {
        if (!GLib.file_test(path, GLib.FileTest.IS_REGULAR))
            return '';
        const [ok, bytes] = GLib.file_get_contents(path);
        if (!ok || !bytes)
            return '';
        return new TextDecoder().decode(bytes);
    } catch (_e) {
        return '';
    }
}

function detectVmQuick() {
    for (const path of ['/sys/class/dmi/id/product_name', '/sys/class/dmi/id/sys_vendor', '/sys/class/dmi/id/board_name']) {
        const text = readTextFile(path).trim();
        if (text && VM_DMI_PATTERN.test(text))
            return true;
    }
    if (readTextFile('/sys/hypervisor/type').trim())
        return true;
    const cpuinfo = readTextFile('/proc/cpuinfo');
    if (cpuinfo && /\bhypervisor\b/i.test(cpuinfo))
        return true;
    return false;
}

function probeVmAsync() {
    if (_vmProbeStarted)
        return;
    _vmProbeStarted = true;
    try {
        const bin = GLib.find_program_in_path('systemd-detect-virt');
        if (!bin)
            return;
        const proc = Gio.Subprocess.new(
            [bin, '--vm'],
            Gio.SubprocessFlags.STDOUT_PIPE | Gio.SubprocessFlags.STDERR_SILENCE);
        proc.communicate_utf8_async(null, null, (sub, res) => {
            try {
                const [, stdout] = sub.communicate_utf8_finish(res);
                const out = (stdout ?? '').trim().toLowerCase();
                const ok = sub.get_if_exited() && sub.get_exit_status() === 0;
                _vmCached = Boolean(ok && out && out !== 'none');
            } catch (_e) {
                // keep synchronous sysfs/procfs fallback
            }
        });
    } catch (_e) {
        // ignore probe failure
    }
}

function checkRendererEnv() {
    const alwaysSw = (GLib.getenv('LIBGL_ALWAYS_SOFTWARE') ?? '').trim().toLowerCase();
    if (alwaysSw === '1' || alwaysSw === 'true' || alwaysSw === 'yes')
        return true;
    const glRenderer = (GLib.getenv('GL_RENDERER') ?? '').trim();
    if (glRenderer)
        return isSoftwareRendererText(glRenderer);
    const galliumDriver = (GLib.getenv('GALLIUM_DRIVER') ?? '').trim();
    if (galliumDriver && isSoftwareRendererText(galliumDriver))
        return true;
    return null;
}

function detectSoftwareRendererQuick() {
    const envResult = checkRendererEnv();
    if (envResult !== null)
        return envResult;
    if (!GLib.file_test('/dev/dri', GLib.FileTest.IS_DIR))
        return true;
    let hasCard = false;
    let hasRenderNode = false;
    try {
        const enumerator = Gio.File.new_for_path('/dev/dri').enumerate_children(
            'standard::name',
            Gio.FileQueryInfoFlags.NONE,
            null);
        let info;
        while ((info = enumerator.next_file(null)) !== null) {
            const name = info.get_name();
            if (/^card\d+$/.test(name))
                hasCard = true;
            else if (/^renderD\d+$/.test(name))
                hasRenderNode = true;
        }
        enumerator.close(null);
    } catch (_e) {
        return true;
    }
    if (!hasCard || !hasRenderNode)
        return true;
    try {
        const drmEnum = Gio.File.new_for_path('/sys/class/drm').enumerate_children(
            'standard::name',
            Gio.FileQueryInfoFlags.NONE,
            null);
        let info;
        while ((info = drmEnum.next_file(null)) !== null) {
            const name = info.get_name();
            if (!/^card\d+$/.test(name))
                continue;
            const driverLink = `/sys/class/drm/${name}/device/driver`;
            if (GLib.file_test(driverLink, GLib.FileTest.IS_SYMLINK)) {
                const target = GLib.file_read_link(driverLink);
                const driverName = GLib.path_get_basename(target);
                if (SOFTWARE_DRM_DRIVERS.has(driverName)) {
                    drmEnum.close(null);
                    return true;
                }
            }
        }
        drmEnum.close(null);
    } catch (_e) {
        // ignore sysfs drm inspection failure
    }
    return false;
}

function probeRendererAsync() {
    if (_swProbeStarted)
        return;
    _swProbeStarted = true;
    try {
        const bin = GLib.find_program_in_path('glxinfo');
        if (!bin)
            return;
        const proc = Gio.Subprocess.new(
            [bin, '-B'],
            Gio.SubprocessFlags.STDOUT_PIPE | Gio.SubprocessFlags.STDERR_SILENCE);
        proc.communicate_utf8_async(null, null, (sub, res) => {
            try {
                const [, stdout] = sub.communicate_utf8_finish(res);
                if (!sub.get_if_exited() || sub.get_exit_status() !== 0)
                    return;
                const lines = (stdout ?? '').split('\n');
                const rendererLine = lines.find(line => /OpenGL renderer string:/i.test(line)) ?? stdout ?? '';
                if (rendererLine.trim())
                    _swCached = isSoftwareRendererText(rendererLine);
            } catch (_e) {
                // keep /dev/dri and env fallback
            }
        });
    } catch (_e) {
        // ignore probe failure
    }
}

export class Screensaver {
    constructor(settings, options = {}) {
        this.settings = settings;
        this._isInhibited = typeof options?.isInhibited === 'function' ? options.isInhibited : null;
        this.monitor = global.backend.get_core_idle_monitor();
        this.running = false;
        this.watch = 0;
        this.active = 0;
        this.manualStart = 0;
        this.armTimer = 0;
        this.clockTimer = 0;
        this.player = null;
        this.playerPid = 0;
        this.windowCreatedId = 0;
        this.promoteIdle = 0;
        this.covers = [];
        this.clockLabels = [];
        probeVmAsync();
        probeRendererAsync();
        this.changed = settings.connect('changed::screensaver-enabled', () => this.configure());
        this.monitors = Main.layoutManager.connect('monitors-changed', () => this.hide());
        this.configure();
    }

    setInhibitCheck(fn) {
        this._isInhibited = typeof fn === 'function' ? fn : null;
    }

    configure() {
        this.hide();
        if (this.watch)
            this.monitor.remove_watch(this.watch);
        this.watch = 0;
        if (this.settings.get_boolean('screensaver-enabled'))
            this.watch = this.monitor.add_idle_watch(IDLE_TIMEOUT_MS, () => this.checkIdle());
    }

    checkIdle() {
        try {
            if (this._isInhibited?.())
                return;
        } catch (_e) {
            // ignore inhibit check failure
        }
        // GNOME SessionManager's idle inhibitor covers video playback and presentations.
        Gio.DBus.session.call('org.gnome.SessionManager', '/org/gnome/SessionManager',
            'org.gnome.SessionManager', 'IsInhibited', new GLib.Variant('(u)', [8]),
            null, Gio.DBusCallFlags.NONE, 1500, null, (bus, result) => {
                try {
                    const [inhibited] = bus.call_finish(result).deepUnpack();
                    let extraInhibited = false;
                    try {
                        extraInhibited = Boolean(this._isInhibited?.());
                    } catch (_e) {
                        extraInhibited = false;
                    }
                    const ready = shouldStartIdle({
                        inhibited: Boolean(inhibited) || extraInhibited,
                        watchActive: Boolean(this.watch),
                        idleMs: this.monitor.get_idletime(),
                        isLocked: Main.sessionMode.isLocked,
                        modalCount: Main.modalCount,
                        running: this.running,
                        anyFullscreen: Main.layoutManager.monitors.some(monitor => monitor.inFullscreen),
                    });
                    if (!ready)
                        return;
                    this.show({manual: false});
                } catch (error) {
                    this.hide();
                    logError(error, 'Bors screensaver');
                }
            });
    }

    startManually() {
        // Wait for the menu popup to close so modalCount clears before starting.
        this.cancelManualStart();
        let tries = 0;
        const attempt = () => {
            this.manualStart = 0;
            if (Main.sessionMode.isLocked || this.running)
                return GLib.SOURCE_REMOVE;
            if (Main.modalCount > 0) {
                if (++tries <= MANUAL_MODAL_MAX_TRIES)
                    this.manualStart = GLib.timeout_add(GLib.PRIORITY_DEFAULT, MANUAL_MODAL_RETRY_MS, attempt);
                return GLib.SOURCE_REMOVE;
            }
            if (canStartManual({
                isLocked: Main.sessionMode.isLocked,
                modalCount: Main.modalCount,
                running: this.running,
            })) {
                try {
                    this.show({manual: true});
                } catch (error) {
                    this.hide();
                    logError(error, 'Bors screensaver');
                }
            }
            return GLib.SOURCE_REMOVE;
        };
        this.manualStart = GLib.timeout_add(GLib.PRIORITY_DEFAULT, MANUAL_START_DELAY_MS, attempt);
    }

    cancelManualStart() {
        if (this.manualStart)
            GLib.Source.remove(this.manualStart);
        this.manualStart = 0;
    }

    _updateClocks() {
        const text = GLib.DateTime.new_now_local().format('%H:%M');
        for (const label of this.clockLabels)
            label.set_text(text);
    }

    _isVm() {
        return _vmCached !== null ? _vmCached : detectVmQuick();
    }

    _isSoftwareRenderer() {
        const envResult = checkRendererEnv();
        if (envResult !== null)
            return envResult;
        return _swCached !== null ? _swCached : detectSoftwareRendererQuick();
    }

    _getBoolSetting(key, fallback = false) {
        try {
            if (this.settings?.settings_schema && !this.settings.settings_schema.has_key(key))
                return fallback;
            return this.settings.get_boolean(key);
        } catch (_e) {
            return fallback;
        }
    }

    _isValidVideoFile(path) {
        if (!path || !GLib.file_test(path, GLib.FileTest.IS_REGULAR))
            return false;
        try {
            const info = Gio.File.new_for_path(path).query_info(
                'standard::size',
                Gio.FileQueryInfoFlags.NONE,
                null);
            return info.get_size() > 0;
        } catch (_e) {
            return false;
        }
    }

    _resolveVideoPath(choice) {
        const raw = typeof choice === 'string' ? choice.trim() : '';
        const userDir = userScreensaverDir(GLib.get_home_dir());
        if (userDir && GLib.file_test(userDir, GLib.FileTest.IS_DIR)) {
            const safeName = raw && !raw.includes('/') && !raw.includes('\\') && !raw.includes('..') && raw !== '.';
            if (safeName) {
                const fileName = raw.toLowerCase().endsWith('.mp4') ? raw : `${raw}.mp4`;
                const candidate = GLib.build_filenamev([userDir, fileName]);
                if (this._isValidVideoFile(candidate))
                    return candidate;
            }
            if (raw && raw !== 'maramures' && raw !== 'carpati') {
                try {
                    const enumerator = Gio.File.new_for_path(userDir).enumerate_children(
                        'standard::name,standard::type,standard::size',
                        Gio.FileQueryInfoFlags.NONE,
                        null);
                    const files = [];
                    let info;
                    while ((info = enumerator.next_file(null)) !== null) {
                        const name = info.get_name();
                        if (info.get_file_type() === Gio.FileType.REGULAR &&
                            info.get_size() > 0 &&
                            name.toLowerCase().endsWith('.mp4')) {
                            files.push(name);
                        }
                    }
                    enumerator.close(null);
                    files.sort();
                    if (files.length > 0)
                        return GLib.build_filenamev([userDir, files[0]]);
                } catch (_e) {
                    // ignore unreadable user screensaver directory
                }
            }
        }
        return videoPath(raw);
    }

    show({manual = false} = {}) {
        this.hide();
        this.running = true;
        const file = this._resolveVideoPath(this.settings.get_string('screensaver-video'));
        const staticInVm = shouldUseStaticInVm({
            isVm: this._isVm(),
            softwareRenderer: this._isSoftwareRenderer(),
            userOverride: this._getBoolSetting('vm-screensaver-override', false),
        });
        const play = !staticInVm && St.Settings.get().enable_animations &&
            GLib.file_test(file, GLib.FileTest.IS_REGULAR) && Boolean(GLib.find_program_in_path('mpv'));
        const backdropStyle = coverStyle();
        const primary = Main.layoutManager.primaryMonitor;
        // Show an immediate backdrop on every monitor so startup is visible and fallback is graceful.
        for (const monitor of Main.layoutManager.monitors) {
            const {x, y, width, height} = monitor;
            const cover = new St.Widget({
                x,
                y,
                width,
                height,
                reactive: true,
                layout_manager: new Clutter.BinLayout(),
                style: backdropStyle,
            });
            if (!play || monitor === primary) {
                const card = new St.BoxLayout({
                    vertical: true,
                    x_align: Clutter.ActorAlign.CENTER,
                    y_align: Clutter.ActorAlign.CENTER,
                    style: CLOCK_CARD_STYLE,
                });
                const clock = new St.Label({
                    text: GLib.DateTime.new_now_local().format('%H:%M'),
                    x_align: Clutter.ActorAlign.CENTER,
                    style: CLOCK_TEXT_STYLE,
                });
                const hint = new St.Label({
                    text: DISMISS_HINT,
                    x_align: Clutter.ActorAlign.CENTER,
                    style: HINT_TEXT_STYLE,
                });
                card.add_child(clock);
                card.add_child(hint);
                cover.add_child(card);
                this.clockLabels.push(clock);
            }
            cover.connect('button-press-event', () => {
                this.hide();
                return Clutter.EVENT_STOP;
            });
            cover.connect('key-press-event', () => {
                this.hide();
                return Clutter.EVENT_STOP;
            });
            this.covers.push(cover);
            Main.layoutManager.addTopChrome(cover, {affectsInputRegion: true, trackFullscreen: true});
        }
        if (this.clockLabels.length) {
            this.clockTimer = GLib.timeout_add_seconds(GLib.PRIORITY_DEFAULT, 15, () => {
                this._updateClocks();
                return GLib.SOURCE_CONTINUE;
            });
        }
        const delayMs = shouldArmUserActive(manual);
        this.armTimer = GLib.timeout_add(GLib.PRIORITY_DEFAULT, delayMs, () => {
            this.armTimer = 0;
            if (this.running && !this.active) {
                this.active = this.monitor.add_user_active_watch(() => {
                    this.active = 0;
                    this.hide();
                });
            }
            return GLib.SOURCE_REMOVE;
        });
        if (play)
            this._launchPlayer(file);
    }

    _disconnectWindowWatch() {
        if (this.windowCreatedId) {
            global.display.disconnect(this.windowCreatedId);
            this.windowCreatedId = 0;
        }
        if (this.promoteIdle) {
            GLib.Source.remove(this.promoteIdle);
            this.promoteIdle = 0;
        }
    }

    _launchPlayer(file) {
        const launcher = new Gio.SubprocessLauncher({flags: Gio.SubprocessFlags.STDERR_PIPE});
        try {
            const context = global.create_app_launch_context(global.get_current_time(), -1);
            const token = context.get_startup_notify_id(null, []);
            if (token) {
                launcher.setenv('XDG_ACTIVATION_TOKEN', token, true);
                launcher.setenv('DESKTOP_STARTUP_ID', token, true);
            }
        } catch (_error) {
            // Activation tokens are best-effort; window-created promotion handles focus below.
        }
        const player = launcher.spawnv(playerArgs(file));
        this.player = player;
        this.playerPid = Number(player.get_identifier()) || 0;
        if (this.playerPid) {
            const promote = window => {
                window.make_fullscreen();
                window.make_above();
                window.activate(global.get_current_time());
            };
            this.windowCreatedId = global.display.connect('window-created', (_display, window) => {
                if (!this.running || this.player !== player || window.get_pid() !== this.playerPid)
                    return;
                promote(window);
                if (this.promoteIdle)
                    GLib.Source.remove(this.promoteIdle);
                this.promoteIdle = GLib.idle_add(GLib.PRIORITY_DEFAULT_IDLE, () => {
                    this.promoteIdle = 0;
                    if (this.running && this.player === player)
                        promote(window);
                    return GLib.SOURCE_REMOVE;
                });
            });
        }
        player.communicate_utf8_async(null, null, (process, result) => {
            let stderr = '';
            try {
                [, , stderr] = process.communicate_utf8_finish(result);
            } catch (error) {
                if (this.player === process) {
                    this.player = null;
                    this.playerPid = 0;
                    this._disconnectWindowWatch();
                    logError(error, 'Bors screensaver mpv');
                }
                return;
            }
            if (this.player !== process)
                return;
            this.player = null;
            this.playerPid = 0;
            this._disconnectWindowWatch();
            const failed = !process.get_if_exited() || process.get_exit_status() !== 0;
            if (failed) {
                const detail = stderr?.trim();
                logError(new Error(detail || 'mpv exited unexpectedly'), 'Bors screensaver');
                return;
            }
            this.hide();
        });
    }

    hide() {
        this.running = false;
        this.cancelManualStart();
        if (this.armTimer) {
            GLib.Source.remove(this.armTimer);
            this.armTimer = 0;
        }
        if (this.clockTimer) {
            GLib.Source.remove(this.clockTimer);
            this.clockTimer = 0;
        }
        this._disconnectWindowWatch();
        const player = this.player;
        this.player = null;
        this.playerPid = 0;
        player?.force_exit();
        if (this.active) {
            this.monitor.remove_watch(this.active);
            this.active = 0;
        }
        for (const cover of this.covers) {
            Main.layoutManager.removeChrome(cover);
            cover.destroy();
        }
        this.covers = [];
        this.clockLabels = [];
    }

    destroy() {
        this.hide();
        if (this.watch)
            this.monitor.remove_watch(this.watch);
        this.watch = 0;
        this._isInhibited = null;
        this.settings.disconnect(this.changed);
        Main.layoutManager.disconnect(this.monitors);
    }
}
