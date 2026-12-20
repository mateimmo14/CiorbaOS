// SPDX-License-Identifier: PolyForm-Strict-1.0.0
import Gio from 'gi://Gio';
import GLib from 'gi://GLib';
import St from 'gi://St';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';


import {videoPath, playerArgs} from './video-logic.js';

export class Screensaver {
    constructor(settings) {
        this.settings = settings;
        this.monitor = global.backend.get_core_idle_monitor();
        this.covers = [];
        this.changed = settings.connect('changed::screensaver-enabled', () => this.configure());
        this.monitors = Main.layoutManager.connect('monitors-changed', () => this.hide());
        this.configure();
    }

    configure() {
        this.hide();
        if (this.watch)
            this.monitor.remove_watch(this.watch);
        this.watch = 0;
        if (this.settings.get_boolean('screensaver-enabled'))
            this.watch = this.monitor.add_idle_watch(120000, () => this.checkIdle());
    }

    checkIdle() {
        // GNOME SessionManager's idle inhibitor covers video playback and presentations.
        Gio.DBus.session.call('org.gnome.SessionManager', '/org/gnome/SessionManager',
            'org.gnome.SessionManager', 'IsInhibited', new GLib.Variant('(u)', [8]),
            null, Gio.DBusCallFlags.NONE, 1500, null, (bus, result) => {
                try {
                    const [inhibited] = bus.call_finish(result).deepUnpack();
                    if (inhibited || !this.watch || this.monitor.get_idletime() < 120000 ||
                        Main.sessionMode.isLocked || Main.modalCount || this.active ||
                        Main.layoutManager.monitors.some(monitor => monitor.inFullscreen))
                        return;
                    this.show();
                } catch (error) {
                    this.hide();
                    logError(error, 'Bors screensaver');
                }
            });
    }

    startManually() {
        // Wait until the popup has closed and its activation event is dispatched.
        this.cancelManualStart();
        this.manualStart = GLib.idle_add(GLib.PRIORITY_DEFAULT_IDLE, () => {
            this.manualStart = 0;
            if (!Main.sessionMode.isLocked && !Main.modalCount && !this.active) {
                try {
                    this.show();
                } catch (error) {
                    this.hide();
                    logError(error, 'Bors screensaver');
                }
            }
            return GLib.SOURCE_REMOVE;
        });
    }

    cancelManualStart() {
        if (this.manualStart)
            GLib.Source.remove(this.manualStart);
        this.manualStart = 0;
    }

    show() {
        const file = videoPath(this.settings.get_string('screensaver-video'));
        const play = St.Settings.get().enable_animations &&
            GLib.file_test(file, GLib.FileTest.IS_REGULAR) && GLib.find_program_in_path('mpv');
        this.active = this.monitor.add_user_active_watch(() => {
            this.active = 0;
            this.hide();
        });
        // Keep the other displays dark. A missing download uses the same still backdrop.
        for (const monitor of Main.layoutManager.monitors) {
            if (play && monitor === Main.layoutManager.primaryMonitor)
                continue;
            const {x, y, width, height} = monitor;
            const cover = new St.Widget({x, y, width, height, reactive: true,
                style: 'background-color: #1b100c; background-image: url("/usr/share/backgrounds/ciorba/ciorba-de-seara.jpg"); background-size: cover;'});
            this.covers.push(cover);
            Main.layoutManager.addTopChrome(cover);
        }
        if (play) {
            const player = Gio.Subprocess.new(playerArgs(file), Gio.SubprocessFlags.NONE);
            this.player = player;
            player.wait_async(null, (process, result) => {
                process.wait_finish(result);
                if (this.player === process) {
                    this.player = null;
                    this.hide();
                }
            });
        }
    }

    hide() {
        this.cancelManualStart();
        this.player?.force_exit();
        this.player = null;
        if (this.active)
            this.monitor.remove_watch(this.active);
        this.active = 0;
        for (const cover of this.covers)
            cover.destroy();
        this.covers = [];
    }

    destroy() {
        this.hide();
        if (this.watch)
            this.monitor.remove_watch(this.watch);
        this.watch = 0;
        this.settings.disconnect(this.changed);
        Main.layoutManager.disconnect(this.monitors);
    }
}
