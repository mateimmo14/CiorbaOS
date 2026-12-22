// SPDX-License-Identifier: GPL-2.0-or-later
// SPDX-FileCopyrightText: 2026 mateimmo14
import Clutter from 'gi://Clutter';
import Gio from 'gi://Gio';
import GLib from 'gi://GLib';
import Meta from 'gi://Meta';
import Shell from 'gi://Shell';
import Soup from 'gi://Soup?version=3.0';
import St from 'gi://St';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import * as PanelMenu from 'resource:///org/gnome/shell/ui/panelMenu.js';
import {pollInterval} from './layout-logic.js';
import {PollTimer} from './poll-timer.js';

const cities = {
    bucuresti: ['București', 44.43, 26.10],
    cluj: ['Cluj-Napoca', 46.77, 23.59],
    iasi: ['Iași', 47.16, 27.59],
    timisoara: ['Timișoara', 45.76, 21.23],
    baia: ['Baia Mare', 47.66, 23.58],
    brasov: ['Brașov', 45.66, 25.60],
};

function condition(code) {
    if (code === 0)
        return 'Senin';
    if (code <= 3)
        return 'Noros';
    if (code <= 48)
        return 'Ceață';
    if (code >= 95)
        return 'Furtună';
    if ((code >= 71 && code <= 77) || code >= 85)
        return 'Ninsoare';
    return 'Ploaie';
}

export class TarhonDesktop {
    constructor(settings) {
        this.settings = settings;
        this.suppressed = false;
        this.clockTimer = new PollTimer(() => this.updateClock());
        this.weatherTimer = new PollTimer(() => this.updateWeather());
        this.http = new Soup.Session({timeout: 12});
        this.panel = new PanelMenu.Button(0.5, 'Vremea');
        this.panelLabel = new St.Label({text: '☁', y_align: Clutter.ActorAlign.CENTER});
        this.panel.add_child(this.panelLabel);
        this.weatherItem = this.panel.menu.addAction('Se încarcă vremea…', () => this.updateWeather());
        this.panel.menu.addAction('Alege orașul în Gusturi', () => Gio.Subprocess.new(['/usr/bin/ciorba-gusturi', '--page=obiceiuri'], Gio.SubprocessFlags.NONE));
        Main.panel.addToStatusArea('ciorba-weather', this.panel);

        this.widgets = new St.BoxLayout({vertical: true, style_class: 'tarhon-widgets', width: 240});
        Main.layoutManager.addChrome(this.widgets);
        this.signals = [
            [global.display, global.display.connect('restacked', () => this.updateVisibility())],
            [global.workspace_manager, global.workspace_manager.connect('active-workspace-changed', () => this.updateVisibility())],
            [Main.overview, Main.overview.connect('showing', () => this.widgets.hide())],
            [Main.overview, Main.overview.connect('hidden', () => this.updateVisibility())],
            [Main.layoutManager, Main.layoutManager.connect('monitors-changed', () => this.position())],
            [settings, settings.connect('changed', (_settings, key) => {
                if (key.startsWith('widget-'))
                    this.rebuild();
                if (key.startsWith('weather-') || key === 'widget-weather')
                    this.updateWeather();
                if (key.startsWith('widget-') || key === 'weather-panel' || key === 'lite-mode-enabled')
                    this.syncTimers();
            })],
        ];
        Main.wm.addKeybinding('bors-search', settings, Meta.KeyBindingFlags.NONE,
            Shell.ActionMode.NORMAL | Shell.ActionMode.OVERVIEW, () => {
                Main.overview.show();
                Main.overview.searchEntry.grab_key_focus();
            });
        this.rebuild();
        this.updateWeather();
        this.syncTimers();
    }

    // Nothing wakes up for a clock or a forecast that nobody shows.
    syncTimers() {
        const lite = this.settings.settings_schema.has_key('lite-mode-enabled')
            && this.settings.get_boolean('lite-mode-enabled');
        const weather = this.settings.get_boolean('weather-panel') || this.settings.get_boolean('widget-weather');
        this.clockTimer.set(this.settings.get_boolean('widget-clock') ? 30 : 0);
        this.weatherTimer.set(weather ? pollInterval('weather', lite) : 0);
    }

    launch(id) {
        Shell.AppSystem.get_default().lookup_app(id)?.activate();
    }

    setSuppressed(suppressed) {
        this.suppressed = Boolean(suppressed);
        this.updateVisibility();
    }

    rebuild() {
        this.widgets.destroy_all_children();
        this.clock = null;
        this.weatherWidget = null;
        if (this.settings.get_boolean('widget-clock')) {
            this.clock = new St.Label({style_class: 'tarhon-widget'});
            this.widgets.add_child(this.clock);
        }
        if (this.settings.get_boolean('widget-weather')) {
            this.weatherWidget = new St.Label({style_class: 'tarhon-widget', text: this.weatherText ?? 'Vremea'});
            this.widgets.add_child(this.weatherWidget);
        }
        for (const [key, title, id] of [
            ['widget-recipe', 'Ciorba zilei', 'os.ciorba.CiorbaZilei.desktop'],
            ['widget-radio', 'Radio Ciorba', 'os.ciorba.Radio.desktop'],
        ]) {
            if (this.settings.get_boolean(key)) {
                const button = new St.Button({label: title, style_class: 'tarhon-widget tarhon-widget-button'});
                button.connect('clicked', () => this.launch(id));
                this.widgets.add_child(button);
            }
        }
        this.updateClock();
        this.position();
        this.updateVisibility();
    }

    updateClock() {
        if (this.clock)
            this.clock.text = GLib.DateTime.new_now_local().format('%H:%M\n%A, %e %B');
    }

    position() {
        const monitor = Main.layoutManager.primaryMonitor;
        if (!monitor)
            return;
        const area = Main.layoutManager.getWorkAreaForMonitor(monitor.index);
        this.widgets.set_position(area.x + Math.max(12, area.width - 264), area.y + 24);
    }

    updateVisibility() {
        const busy = global.workspace_manager.get_active_workspace().list_windows().some(window =>
            window.get_window_type() === Meta.WindowType.NORMAL && window.showing_on_its_workspace());
        this.widgets.visible = !this.suppressed && this.widgets.get_n_children() > 0 && !busy && !Main.overview.visible;
    }

    setWeather(short, description) {
        this.weatherText = description;
        this.panelLabel.text = short;
        this.weatherItem.label.text = description;
        if (this.weatherWidget)
            this.weatherWidget.text = description;
    }

    _writeLockStatusWeather(weatherText) {
        try {
            const runtimeDir = GLib.get_user_runtime_dir();
            if (!runtimeDir)
                return;
            const dir = GLib.build_filenamev([runtimeDir, 'ciorba']);
            GLib.mkdir_with_parents(dir, 0o700);
            const path = GLib.build_filenamev([dir, 'lock-status.json']);
            let data = {};
            try {
                const [ok, bytes] = GLib.file_get_contents(path);
                if (ok) {
                    const parsed = JSON.parse(new TextDecoder().decode(bytes));
                    if (parsed && typeof parsed === 'object' && !Array.isArray(parsed))
                        data = parsed;
                }
            } catch (_e) {
                data = {};
            }
            data.weather = typeof weatherText === 'string' ? weatherText : '';
            GLib.file_set_contents(path, new TextEncoder().encode(JSON.stringify(data)));
        } catch (_e) {
            // ignore lock-status write errors
        }
    }

    updateWeather() {
        const enabled = this.settings.get_boolean('weather-panel');
        this.panel.visible = enabled;
        this.request?.cancel();
        if (!enabled && !this.settings.get_boolean('widget-weather')) {
            this._writeLockStatusWeather('');
            return;
        }
        const [city, lat, lon] = cities[this.settings.get_string('weather-city')] ?? cities.bucuresti;
        const url = 'https://api.open-meteo.com/v1/forecast?' +
            'latitude=' + lat + '&longitude=' + lon + '&current=temperature_2m,weather_code';
        const message = Soup.Message.new('GET', url);
        const request = new Gio.Cancellable();
        this.request = request;
        this.setWeather('☁', city + ' · Se actualizează…');
        this.http.send_and_read_async(message, GLib.PRIORITY_DEFAULT, request, (session, result) => {
            try {
                const bytes = session.send_and_read_finish(result);
                if (request.is_cancelled())
                    return;
                const current = JSON.parse(new TextDecoder().decode(bytes.get_data())).current;
                if (message.status_code !== 200 || !Number.isFinite(current?.temperature_2m))
                    throw new Error('Invalid forecast');
                const temp = Math.round(current.temperature_2m) + ' °C';
                const description = city + ' · ' + temp + ' · ' + condition(current.weather_code);
                this.setWeather(temp, description);
                this._writeLockStatusWeather(description);
            } catch (_) {
                if (!request.is_cancelled())
                    this.setWeather('☁', city + ' · Vreme indisponibilă');
            }
        });
    }

    destroy() {
        this.request?.cancel();
        this.clockTimer.stop();
        this.weatherTimer.stop();
        Main.wm.removeKeybinding('bors-search');
        for (const [object, id] of this.signals)
            object.disconnect(id);
        this.widgets.destroy();
        this.panel.destroy();
    }
}
