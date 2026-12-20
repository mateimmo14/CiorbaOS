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
} from './video-logic.js';

const CLOCK_CARD_STYLE = 'background-color: rgba(27, 16, 12, 0.72); border: 1px solid rgba(255, 244, 222, 0.14); border-radius: 12px; padding: 20px 30px;';
const CLOCK_TEXT_STYLE = 'color: #fff4de; font-size: 48px; font-weight: 600;';
const HINT_TEXT_STYLE = 'color: rgba(255, 244, 222, 0.82); font-size: 14px; margin-top: 8px;';
const DISMISS_HINT = 'Mișcă mouse-ul sau apasă o tastă pentru a reveni';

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

    show({manual = false} = {}) {
        this.hide();
        this.running = true;
        const file = videoPath(this.settings.get_string('screensaver-video'));
        const play = St.Settings.get().enable_animations &&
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
