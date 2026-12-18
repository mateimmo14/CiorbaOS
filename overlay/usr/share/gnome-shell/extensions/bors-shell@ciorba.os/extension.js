// SPDX-License-Identifier: PolyForm-Strict-1.0.0
// SPDX-FileCopyrightText: 2026 mateimmo14
// Bors Desktop - the CiorbaOS shell extension (GNOME Shell 46, ES modules).
//
// What it does:
//   * adds a "Bors" menu to the left of the top bar (launch Ciorba Store, Welcome,
//     Settings; lock the screen; get a spoonful of wisdom),
//   * shows the "ciorba temperature" in the top bar: CPU load and temperature decide
//     whether the soup is too hot, frozen or perfect (see gauge-logic.js),
//   * tells the user once a day (in Romanian) that updates are waiting, with a button that opens
//     Ciorba Store (count from /var/lib/ciorba/updates-count, see update-logic.js),
//   * makes shell animations ~20% faster (St slow-down-factor 0.8; windows,
//     overview and menus are all eased in shell JS, so they follow it),
//   * ships stylesheet.css, which gnome-shell loads automatically and which gives
//     the shell its warm broth-and-tomato look.
// It deliberately touches nothing else, so a bug here can never lock you out.

import Clutter from 'gi://Clutter';
import GObject from 'gi://GObject';
import Gio from 'gi://Gio';
import GLib from 'gi://GLib';
import St from 'gi://St';

import {Extension} from 'resource:///org/gnome/shell/extensions/extension.js';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import * as MessageTray from 'resource:///org/gnome/shell/ui/messageTray.js';
import * as PanelMenu from 'resource:///org/gnome/shell/ui/panelMenu.js';
import * as PopupMenu from 'resource:///org/gnome/shell/ui/popupMenu.js';

import * as Gauge from './gauge-logic.js';
import * as Updates from './update-logic.js';

// "Linguri de înțelepciune" (spoonfuls of wisdom), shown by the menu.
const WISDOM = [
    'Ciorba bună nu se grăbește.',
    'Un pic de smântână face orice bug mai suportabil.',
    'Dacă merge, nu o atinge. Dacă nu merge, pune mai multă ciorbă.',
    'Backup-ul e ca ciorba de a doua zi: mai bun decât crezi.',
    'Un reboot e un borș proaspăt.',
    'Sudo e ca ardeiul iute: puțin, și cu grijă.',
    'Nu există dependență circulară pe care o oală bună să n-o rezolve.',
    'Ce e în terminal rămâne în terminal.',
    'Lămâie la final, commit la început.',
];

function launchDesktopApp(id) {
    const app = Gio.DesktopAppInfo.new(id);
    if (app) {
        // The shell's own launch context: proper startup notification, the new window gets focus.
        let context = null;
        try {
            context = global.create_app_launch_context(global.get_current_time(), -1);
        } catch (_e) {
            context = null;
        }
        app.launch([], context);
    } else {
        Main.notify('Bors Desktop', `Nu găsesc ${id} în cămară (aplicația nu este instalată).`);
    }
}

const BorsButton = GObject.registerClass(
class BorsButton extends PanelMenu.Button {
    _init(extension) {
        super._init(0.0, 'Meniul Bors');

        const gicon = Gio.icon_new_for_string(`${extension.path}/icons/bors-symbolic.svg`);
        this.add_child(new St.Icon({gicon, style_class: 'system-status-icon bors-icon'}));

        const title = new PopupMenu.PopupMenuItem('Bors Desktop · CiorbaOS', {reactive: false});
        title.add_style_class_name('bors-title');
        this.menu.addMenuItem(title);
        this.menu.addMenuItem(new PopupMenu.PopupSeparatorMenuItem());

        const entries = [
            ['Ciorba Store', 'os.ciorba.Store.desktop'],
            ['Bun venit', 'os.ciorba.Welcome.desktop'],
            ['Condimente (Setări)', 'org.gnome.Settings.desktop'],
            ['Oala (Terminal)', 'kitty.desktop'],
        ];
        for (const [label, id] of entries) {
            const item = new PopupMenu.PopupMenuItem(label);
            item.connect('activate', () => launchDesktopApp(id));
            this.menu.addMenuItem(item);
        }

        this.menu.addMenuItem(new PopupMenu.PopupSeparatorMenuItem());

        const wisdom = new PopupMenu.PopupMenuItem('O lingură de înțelepciune');
        wisdom.connect('activate', () => {
            const quote = WISDOM[Math.floor(Math.random() * WISDOM.length)];
            Main.notify('Bors spune:', quote);
        });
        this.menu.addMenuItem(wisdom);

        const lock = new PopupMenu.PopupMenuItem('Blochează ecranul');
        lock.connect('activate', () => {
            try {
                GLib.spawn_command_line_async('loginctl lock-session');
            } catch (e) {
                logError(e, 'bors-shell: could not lock the session');
            }
        });
        this.menu.addMenuItem(lock);
    }
});


// ---- Ciorba temperature ---------------------------------------------------------------
const GAUGE_INTERVAL_S = 5;
const HOT_NOTIFY_COOLDOWN_US = 10 * 60 * 1000 * 1000;   // at most one "too hot" popup per 10 min
const WARMUP_US = 3 * 60 * 1000 * 1000;                  // login/boot is always busy: no popups for 3 min
const STATE_LABEL = {hot: 'Fierbinte', cold: 'Rece', perfect: 'Perfectă'};

function readText(path) {
    try {
        const [ok, bytes] = GLib.file_get_contents(path);
        return ok ? new TextDecoder().decode(bytes) : null;
    } catch (_e) {
        return null;
    }
}

// Hottest thermal zone in degrees C, or null (VMs usually have none).
function readTemperature() {
    let max = null;
    for (let i = 0; i < 16; i++) {
        const raw = readText(`/sys/class/thermal/thermal_zone${i}/temp`);
        if (raw === null)
            continue;
        const c = parseInt(raw.trim(), 10) / 1000;
        if (Number.isFinite(c) && c > 0 && c < 150 && (max === null || c > max))
            max = c;
    }
    return max;
}

const CiorbaGauge = GObject.registerClass(
class CiorbaGauge extends PanelMenu.Button {
    _init() {
        super._init(0.0, 'Temperatura ciorbei');
        this._label = new St.Label({text: 'Ciorbă …', y_align: Clutter.ActorAlign.CENTER, style_class: 'bors-gauge'});
        this.add_child(this._label);

        this._headline = new PopupMenu.PopupMenuItem('Se încălzește ciorba…', {reactive: false});
        this._headline.add_style_class_name('bors-title');
        this._meaning = new PopupMenu.PopupMenuItem('Se măsoară…', {reactive: false});
        this._details = new PopupMenu.PopupMenuItem('', {reactive: false});
        this.menu.addMenuItem(this._headline);
        this.menu.addMenuItem(this._meaning);
        this.menu.addMenuItem(this._details);

        this._prevStat = null;
        this._samples = [];
        this._state = 'perfect';
        this._lastHotNotify = -Infinity;
        this._startedAt = GLib.get_monotonic_time();
        this._tick();
        this._timer = GLib.timeout_add_seconds(GLib.PRIORITY_DEFAULT, GAUGE_INTERVAL_S, () => {
            this._tick();
            return GLib.SOURCE_CONTINUE;
        });
        // Stop the timer whenever the actor goes away, not only when disable() calls destroy() on it.
        this.connect('destroy', () => {
            if (this._timer) {
                GLib.source_remove(this._timer);
                this._timer = 0;
            }
        });
    }

    _tick() {
        const stat = Gauge.parseCpuStat(readText('/proc/stat') ?? '');
        const pct = Gauge.cpuPercent(this._prevStat, stat);
        this._prevStat = stat;
        if (pct === null)
            return;                                   // first sample only primes the counters
        this._samples.push(pct);
        if (this._samples.length > 3)
            this._samples.shift();
        const cpu = this._samples.reduce((a, b) => a + b, 0) / this._samples.length;
        const temp = readTemperature();

        const next = Gauge.classify(this._state, cpu, temp);
        const changed = next !== this._state || !this._message;
        this._state = next;
        if (changed) {
            this._message = Gauge.pickMessage(next);  // new wording only when the state changes
            for (const k of Object.keys(STATE_LABEL))
                this._label.remove_style_class_name(`bors-gauge-${k}`);
            this._label.add_style_class_name(`bors-gauge-${next}`);
            this._headline.label.text = this._message;
            this._meaning.label.text = Gauge.MEANING[next];
            if (next === 'hot' && GLib.get_monotonic_time() - this._startedAt > WARMUP_US
                && GLib.get_monotonic_time() - this._lastHotNotify > HOT_NOTIFY_COOLDOWN_US) {
                this._lastHotNotify = GLib.get_monotonic_time();
                Main.notify('Ciorba', `${this._message}\n${Gauge.MEANING.hot}`);
            }
        }
        this._label.text = `Ciorbă ${STATE_LABEL[next]} · ${Math.round(cpu)}%`;
        this._details.label.text = `Procesor ${Math.round(cpu)}%` + (temp === null ? '' : ` · ${Math.round(temp)}°C`);
    }

});

// ---- "updates are ready" notification --------------------------------------------------
// /var/lib/ciorba/updates-count is written by the root service ciorba-update-check (every 6 h, and after
// every apt run). We only READ it: a handful of bytes, so a plain synchronous read every 30 minutes
// cannot stall the shell (the gauge above already reads /proc every 5 s the same way).
const UPDATES_FILE = '/var/lib/ciorba/updates-count';
const UPDATES_FIRST_CHECK_S = 2 * 60;        // ~2 min after login (the desktop is busy before that)
const UPDATES_CHECK_INTERVAL_S = 30 * 60;

class UpdateNotifier {
    constructor() {
        this._stateFile = GLib.build_filenamev([GLib.get_user_state_dir(), 'ciorba', 'update-notified']);
        this._source = null;
        this._timer = 0;
        this._schedule(UPDATES_FIRST_CHECK_S);
    }

    _schedule(seconds) {
        this._timer = GLib.timeout_add_seconds(GLib.PRIORITY_DEFAULT, seconds, () => {
            this._timer = 0;
            try {
                this._check();
            } catch (e) {
                logError(e, 'bors-shell: update check failed');
            }
            this._schedule(UPDATES_CHECK_INTERVAL_S);
            return GLib.SOURCE_REMOVE;
        });
    }

    _check() {
        const count = Updates.parseCount(readText(UPDATES_FILE) ?? '');
        const last = Updates.parseTimestamp(readText(this._stateFile) ?? '');
        const now = Math.floor(GLib.get_real_time() / 1000);   // epoch ms, survives logout/reboot
        if (!Updates.shouldNotify(count, last, now))
            return;
        this._notify(count);
        try {
            GLib.mkdir_with_parents(GLib.path_get_dirname(this._stateFile), 0o755);
            GLib.file_set_contents(this._stateFile, String(now));
        } catch (e) {
            logError(e, 'bors-shell: could not remember the update notification time');
        }
    }

    _notify(count) {
        const {title, body} = Updates.notificationText(count);
        this._source?.destroy();                      // an unread one from yesterday is replaced
        const source = new MessageTray.Source({title: 'Actualizări', iconName: 'software-update-available-symbolic'});
        source.connect('destroy', () => {
            if (this._source === source)
                this._source = null;
        });
        this._source = source;
        Main.messageTray.add(source);
        const notification = new MessageTray.Notification({source, title, body});
        notification.addAction('Deschide Ciorba Store', () => launchDesktopApp('os.ciorba.Store.desktop'));
        notification.connect('activated', () => launchDesktopApp('os.ciorba.Store.desktop'));
        source.addNotification(notification);
    }

    destroy() {
        if (this._timer) {
            GLib.source_remove(this._timer);
            this._timer = 0;
        }
        this._source?.destroy();
        this._source = null;
    }
}

// 1.0 = GNOME default, below 1.0 = faster. Anything near 0 feels broken, so stay mild.
const SLOW_DOWN_FACTOR = 0.8;

export default class BorsShellExtension extends Extension {
    enable() {
        // Remember what was set (e.g. by GNOME_SHELL_SLOWDOWN_FACTOR) and hand it back on disable.
        try {
            const settings = St.Settings.get();
            this._oldSlowDown = settings.slow_down_factor;
            settings.slow_down_factor = SLOW_DOWN_FACTOR;
        } catch (e) {
            logError(e, 'bors-shell: could not tune animation speed');
        }
        this._button = new BorsButton(this);
        Main.panel.addToStatusArea('bors-menu', this._button, 0, 'left');
        // GNOME opens the Activities overview right after login. We want the desktop instead.
        if (Main.layoutManager._startingUp) {
            this._startupId = Main.layoutManager.connect('startup-complete', () => {
                if (Main.overview.visible)
                    Main.overview.hide();
            });
        }
        this._gauge = new CiorbaGauge();
        Main.panel.addToStatusArea('ciorba-gauge', this._gauge, 0, 'right');
        this._updates = new UpdateNotifier();
    }

    disable() {
        try {
            if (this._oldSlowDown !== undefined)
                St.Settings.get().slow_down_factor = this._oldSlowDown;
        } catch (e) {
            logError(e, 'bors-shell: could not restore animation speed');
        }
        this._oldSlowDown = undefined;
        if (this._startupId) {
            Main.layoutManager.disconnect(this._startupId);
            this._startupId = 0;
        }
        this._updates?.destroy();
        this._updates = null;
        this._gauge?.destroy();
        this._gauge = null;
        this._button?.destroy();
        this._button = null;
    }
}
