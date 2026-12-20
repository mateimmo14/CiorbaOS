// SPDX-License-Identifier: PolyForm-Strict-1.0.0
import Gio from 'gi://Gio';
import GLib from 'gi://GLib';
import St from 'gi://St';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import {drawScene} from './scenes.js';

export class Screensaver {
    constructor(settings) {
        this.settings = settings;
        this.monitor = global.backend.get_core_idle_monitor();
        this.areas = [];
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
                        Main.sessionMode.isLocked || Main.modalCount || this.areas.length ||
                        Main.layoutManager.monitors.some(monitor => monitor.inFullscreen))
                        return;
                    this.show();
                } catch (error) {
                    this.hide();
                    logError(error, 'Bors screensaver');
                }
            });
    }

    show() {
        const start = GLib.get_monotonic_time();
        this.active = this.monitor.add_user_active_watch(() => {
            this.active = 0;
            this.hide();
        });
        this.elapsed = 0;
        for (const {x, y, width, height} of Main.layoutManager.monitors) {
            const area = new St.DrawingArea({x, y, width, height, reactive: true});
            this.areas.push(area);
            area.connect('repaint', actor => {
                const cr = actor.get_context();
                try {
                    drawScene(cr, ...actor.get_surface_size(), this.elapsed);
                } finally {
                    cr.$dispose();
                }
            });
            Main.layoutManager.addTopChrome(area, {affectsInputRegion: true});
        }
        const animate = St.Settings.get().enable_animations;
        this.timer = GLib.timeout_add(GLib.PRIORITY_DEFAULT, animate ? 80 : 30000, () => {
            const seconds = (GLib.get_monotonic_time() - start) / 1e6;
            this.elapsed = animate ? seconds : Math.floor(seconds / 30) * 30;
            for (const area of this.areas)
                area.queue_repaint();
            return GLib.SOURCE_CONTINUE;
        });
    }

    hide() {
        if (this.timer)
            GLib.Source.remove(this.timer);
        if (this.active)
            this.monitor.remove_watch(this.active);
        this.timer = this.active = 0;
        for (const area of this.areas)
            area.destroy();
        this.areas = [];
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
