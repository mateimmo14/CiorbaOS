// SPDX-License-Identifier: GPL-2.0-or-later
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
//   * "soup events" (disk nearly full, battery nearly empty), the opt-in break reminder "Pauza de ciorbă" and an
//     opt-in automatic day/night look; all three are switched in the Bors menu and stored in the
//     org.gnome.shell.extensions.bors schema (soup-logic.js, break-logic.js, theme-logic.js hold the decisions),
//   * keeps the look consistent: gtk-theme follows color-scheme (so GNOME Settings > Appearance works) and the
//     Ubuntu dock changes colour with the look (look-logic.js),
//   * makes shell animations ~20% faster (St slow-down-factor 0.8 / bors animation-speed; windows,
//     overview and menus are all eased in shell JS, so they follow it) and brings the app grid to life
//     (staggered rise-and-fade of the icons, a small hover lift; shell-look.js),
//   * ships stylesheet-dark.css / stylesheet-light.css (+ ciorba-shell.css), which gnome-shell loads by colour
//     scheme: the Ciorba Shell look (broth or sour-cream top bar, warm overview, cream folder "bowls", ...), and
//     a runtime stylesheet that paints the shell in the accent colour picked in Bun venit / Gusturi.
// It deliberately touches nothing else, so a bug here can never lock you out.

import Clutter from 'gi://Clutter';
import GObject from 'gi://GObject';
import Gio from 'gi://Gio';
import GLib from 'gi://GLib';
import Meta from 'gi://Meta';
import Pango from 'gi://Pango';
import Shell from 'gi://Shell';
import St from 'gi://St';

import {Extension} from 'resource:///org/gnome/shell/extensions/extension.js';
import * as BoxPointer from 'resource:///org/gnome/shell/ui/boxpointer.js';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import * as MessageTray from 'resource:///org/gnome/shell/ui/messageTray.js';
import * as PanelMenu from 'resource:///org/gnome/shell/ui/panelMenu.js';
import * as PopupMenu from 'resource:///org/gnome/shell/ui/popupMenu.js';
import * as SystemActions from 'resource:///org/gnome/shell/misc/systemActions.js';

import * as Gauge from './gauge-logic.js';
import * as Updates from './update-logic.js';
import * as Soup from './soup-logic.js';
import * as Break from './break-logic.js';
import * as Theme from './theme-logic.js';
import * as Look from './look-logic.js';
import * as ShellLook from './shell-look.js';
import {Screensaver} from './screensaver.js';
import {TarhonDesktop} from './tarhon-desktop.js';
import {ClipboardManager} from './clipboard.js';
import {CaffeineController, listAwakeInhibitors} from './caffeine.js';
import {NotificationMute} from './notification-mute.js';
import {KitchenCalendar} from './kitchen-calendar.js';
import {LabelReader} from './ocr.js';
import {FocusModeController} from './focus-mode.js';
import {AppVolumeMixer} from './app-volume.js';
import {PowerProfileHelper, PROFILE_LABELS} from './power-profile.js';
import {CAFFEINE_DURATIONS} from './caffeine-logic.js';
import {TILING_PRESETS, tileRect} from './tiling-logic.js';
import {
    POMODORO_BREAK_MIN,
    POMODORO_WORK_MIN,
    countdown,
    createTimerState,
    nextPomodoroPhase,
    parseCustomMinutes,
    pauseTimer,
    resumeTimer,
} from './timer-logic.js';
import {PRESETS, openPreset} from './workspace-presets.js';
import {addScreenshotSearchKeywords} from './search-logic.js';
import {pollInterval} from './layout-logic.js';
import {PollTimer} from './poll-timer.js';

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
    'Un tab în plus e ca o lingură în plus: mai încape, dar oala dă pe dinafară.',
    'Actualizează cât e ciorba caldă.',
    'Parola bună e ca sarea: nu o spui nimănui, nu o refolosești.',
    'Cine se grăbește strică ciorba. Cine face commit des, o salvează.',
    'Primul gust e al terminalului, al doilea al interfeței grafice.',
    'O pauză de ciorbă nu a stricat niciodată un proiect.',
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

// Menu section with the switches for the settings schema (see settings keys in schemas/).
// Labels that mention hours/minutes follow the settings, so the menu never lies.
function pad2(n) {
    return String(n).padStart(2, '0');
}

function hasSchemaKey(settings, key) {
    try {
        return Boolean(settings?.settings_schema?.has_key(key));
    } catch (_e) {
        return false;
    }
}

function getBoolSetting(settings, key, fallback = false) {
    try {
        if (hasSchemaKey(settings, key))
            return settings.get_boolean(key);
    } catch (_e) {
        // fall through
    }
    return fallback;
}

function getStringSetting(settings, key, fallback = '') {
    try {
        if (hasSchemaKey(settings, key))
            return settings.get_string(key);
    } catch (_e) {
        // fall through
    }
    return fallback;
}

const BorsButton = GObject.registerClass(
class BorsButton extends PanelMenu.Button {
    _init(extension, settings, board, timerState, startScreensaver, {caffeine = null, powerProfile = null, readLabel = null} = {}) {
        super._init(0.0, 'Meniul Bors');
        this._settings = settings;
        this._board = board;
        this._caffeine = caffeine;
        this._powerProfile = powerProfile;
        this._readLabel = readLabel;
        this._settingsIds = [];
        this._menuOpenId = 0;

        const gicon = Gio.icon_new_for_string(`${extension.path}/icons/bors-symbolic.svg`);
        const indicator = new St.BoxLayout({style_class: 'panel-status-menu-box'});
        indicator.add_child(new St.Icon({gicon, style_class: 'system-status-icon bors-icon'}));
        this._timerLabel = new St.Label({visible: false, y_align: Clutter.ActorAlign.CENTER});
        indicator.add_child(this._timerLabel);
        this.add_child(indicator);

        const title = new PopupMenu.PopupMenuItem('Bors Desktop · CiorbaOS', {reactive: false});
        title.add_style_class_name('bors-title');
        this.menu.addMenuItem(title);
        this.menu.addMenuItem(new PopupMenu.PopupSeparatorMenuItem());

        const entries = [
            ['Ciorba Store', 'os.ciorba.Store.desktop'],
            ['Bun venit', 'os.ciorba.Welcome.desktop'],
            ['Gusturi (aspect și setări rapide)', 'os.ciorba.Gusturi.desktop'],
            ['Condimente', 'org.gnome.Settings.desktop'],
            ['Oala (Terminal)', 'kitty.desktop'],
        ];
        for (const [label, id] of entries) {
            const item = new PopupMenu.PopupMenuItem(label);
            item.connect('activate', () => launchDesktopApp(id));
            this.menu.addMenuItem(item);
        }

        this.menu.addMenuItem(new PopupMenu.PopupSeparatorMenuItem());
        this._addWorkspacePresets();
        this._addTilingPresets();
        this._addScreenshotMenu();
        if (settings)
            this._addHabitSwitches(settings);
        this._addFocusSwitch(settings);
        this._addCaffeineMenu();
        this._addPowerMenu();

        this._timerSource = 0;
        this._timerState = timerState;
        this._addTimer();
        if (this._timerState.active) {
            if (this._timerState.active.paused)
                this._showPausedTimer();
            else
                this._runTimer();
        }

        this._bindMenuVisibility([
            ['show-workspaces-menu', this._workspacesMenu],
            ['tiling-presets-enabled', this._tilingMenu],
            ['show-screenshot-menu', this._screenshotMenu],
            ['show-caffeine-menu', this._caffeineMenu],
            ['show-timer-menu', this._timerMenu],
        ]);

        this._menuOpenId = this.menu.connect('open-state-changed', (_menu, open) => {
            if (open) {
                this.refreshCaffeine();
                this.refreshPowerProfiles();
            }
        });

        const wisdom = new PopupMenu.PopupMenuItem('O lingură de înțelepciune');
        wisdom.connect('activate', () => {
            const quote = WISDOM[Math.floor(Math.random() * WISDOM.length)];
            Main.notify('Bors spune:', quote);
        });
        this.menu.addMenuItem(wisdom);

        if (settings) {
            this.menu.addAction('Pornește economizorul de ecran', () => {
                this.menu.close(BoxPointer.PopupAnimation.NONE);
                startScreensaver();
            });
        }

        const lock = new PopupMenu.PopupMenuItem('Blochează ecranul');
        lock.connect('activate', () => {
            try {
                GLib.spawn_command_line_async('loginctl lock-session');
            } catch (e) {
                logError(e, 'bors-shell: could not lock the session');
            }
        });
        this.menu.addMenuItem(lock);
        this.connect('destroy', () => {
            this._inhibitorQuery?.cancel();
            this._inhibitorQuery = null;
            if (this._timerSource) {
                GLib.source_remove(this._timerSource);
                this._timerSource = 0;
            }
            if (this._menuOpenId) {
                this.menu.disconnect(this._menuOpenId);
                this._menuOpenId = 0;
            }
            for (const id of this._settingsIds)
                this._settings?.disconnect(id);
            this._settingsIds = [];
            this._caffeine = null;
            this._powerProfile = null;
            this._board = null;
        });
    }

    _bindMenuVisibility(pairs) {
        for (const [key, item] of pairs) {
            if (!item)
                continue;
            item.visible = getBoolSetting(this._settings, key, true);
            if (this._settings && hasSchemaKey(this._settings, key)) {
                this._settingsIds.push(this._settings.connect(`changed::${key}`, () => {
                    item.visible = getBoolSetting(this._settings, key, true);
                }));
            }
        }
    }

    _addWorkspacePresets() {
        const submenu = new PopupMenu.PopupSubMenuMenuItem('Mese de lucru', true);
        submenu.icon.icon_name = 'view-grid-symbolic';
        this.menu.addMenuItem(submenu);
        this._workspacesMenu = submenu;
        for (const preset of PRESETS) {
            const names = preset.apps.map(([, name]) => name).join(', ');
            submenu.menu.addAction(`${preset.name} · ${names}`, () => {
                const apps = Shell.AppSystem.get_default();
                const skipped = openPreset(preset, global.workspace_manager, id => apps.lookup_app(id),
                    global.get_current_time(), (error, name) => logError(error, `bors-shell: could not open ${name}`));
                if (skipped.length < preset.apps.length)
                    Main.overview.hide();
                if (skipped.length)
                    Main.notify('Mese de lucru', `Aplicații care nu au putut fi deschise aici: ${skipped.join(', ')}.`);
            });
        }
    }

    _addTilingPresets() {
        const submenu = new PopupMenu.PopupSubMenuMenuItem('Împarte la masă', true);
        submenu.icon.icon_name = 'view-dual-symbolic';
        this.menu.addMenuItem(submenu);
        this._tilingMenu = submenu;
        for (const preset of TILING_PRESETS) {
            submenu.menu.addAction(preset.label, () => {
                this.menu.close(BoxPointer.PopupAnimation.NONE);
                try {
                    const win = global.display?.focus_window ?? global.display?.get_focus_window?.();
                    if (!win) {
                        Main.notify('Împarte la masă', 'Nicio fereastră activă de aranjat.');
                        return;
                    }
                    const area = Main.layoutManager.getWorkAreaForMonitor(win.get_monitor());
                    const r = tileRect(area, preset.id);
                    if (!r)
                        return;
                    win.unmaximize(Meta.MaximizeFlags.BOTH);
                    win.move_resize_frame(false, r.x, r.y, r.width, r.height);
                } catch (e) {
                    logError(e, `bors-shell: tiling preset ${preset.id} failed`);
                }
            });
        }
    }

    _addScreenshotMenu() {
        const submenu = new PopupMenu.PopupSubMenuMenuItem('Poză la oală', true);
        submenu.icon.icon_name = 'camera-photo-symbolic';
        this.menu.addMenuItem(submenu);
        this._screenshotMenu = submenu;

        submenu.menu.addAction('Captură zonă', () => {
            this.menu.close(BoxPointer.PopupAnimation.NONE);
            try {
                Main.screenshotUI?.open?.();
            } catch (e) {
                logError(e, 'bors-shell: screenshot UI failed');
            }
        });

        submenu.menu.addAction('Captură ecran', () => {
            this.menu.close(BoxPointer.PopupAnimation.NONE);
            try {
                const pictures = GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_PICTURES) || GLib.get_home_dir();
                const dir = GLib.build_filenamev([pictures, 'Screenshots']);
                GLib.mkdir_with_parents(dir, 0o755);
                const stamp = GLib.DateTime.new_now_local().format('%Y-%m-%d_%H-%M-%S');
                const file = GLib.build_filenamev([dir, `CiorbaOS-${stamp}.png`]);
                Gio.DBus.session.call(
                    'org.gnome.Shell.Screenshot',
                    '/org/gnome/Shell/Screenshot',
                    'org.gnome.Shell.Screenshot',
                    'Screenshot',
                    new GLib.Variant('(bbs)', [false, true, file]),
                    new GLib.VariantType('(bs)'),
                    Gio.DBusCallFlags.NONE,
                    3000,
                    null,
                    (bus, res) => {
                        try {
                            const [ok, saved] = bus.call_finish(res).deepUnpack();
                            if (ok)
                                Main.notify('Poză la oală', `Captură salvată în ${saved || file}.`);
                            else
                                Main.screenshotUI?.open?.();
                        } catch (_e) {
                            try {
                                Main.screenshotUI?.open?.();
                            } catch (_err) {
                                // ignore
                            }
                        }
                    }
                );
            } catch (_e) {
                try {
                    Main.screenshotUI?.open?.();
                } catch (_err) {
                    // ignore
                }
            }
        });

        submenu.menu.addAction('Citește eticheta (copiază textul)', () => {
            this.menu.close(BoxPointer.PopupAnimation.NONE);
            this._readLabel?.();
        });

        submenu.menu.addAction('Înregistrare ecran', () => {
            this.menu.close(BoxPointer.PopupAnimation.NONE);
            try {
                const ui = Main.screenshotUI;
                if (!ui)
                    return;
                ui.open?.();
                if (typeof ui.setScreencastMode === 'function')
                    ui.setScreencastMode(true);
                else if (ui._castButton && 'checked' in ui._castButton)
                    ui._castButton.checked = true;
            } catch (e) {
                logError(e, 'bors-shell: screencast UI failed');
            }
        });
    }

    _addFocusSwitch(settings) {
        const initial = getBoolSetting(settings, 'focus-mode-enabled', false);
        this._focusSwitch = new PopupMenu.PopupSwitchMenuItem('Nu mă deranja, mănânc', initial);
        this._focusSwitch.connect('toggled', (_item, state) => {
            if (settings && hasSchemaKey(settings, 'focus-mode-enabled')) {
                if (settings.get_boolean('focus-mode-enabled') !== state)
                    settings.set_boolean('focus-mode-enabled', state);
            }
        });
        if (settings && hasSchemaKey(settings, 'focus-mode-enabled')) {
            this._settingsIds.push(settings.connect('changed::focus-mode-enabled', () => {
                const val = settings.get_boolean('focus-mode-enabled');
                if (this._focusSwitch.state !== val)
                    this._focusSwitch.setToggleState(val);
            }));
        }
        this.menu.addMenuItem(this._focusSwitch);
    }

    _addCaffeineMenu() {
        const submenu = new PopupMenu.PopupSubMenuMenuItem('Foc continuu', true);
        submenu.icon.icon_name = 'caffeine-cup-full-symbolic';
        this.menu.addMenuItem(submenu);
        this._caffeineMenu = submenu;

        this._caffeineStatusItem = new PopupMenu.PopupMenuItem('Stare: oprit', {reactive: false});
        submenu.menu.addMenuItem(this._caffeineStatusItem);
        submenu.menu.addMenuItem(new PopupMenu.PopupSeparatorMenuItem());

        for (const {minutes, label} of CAFFEINE_DURATIONS) {
            submenu.menu.addAction(label, () => {
                this._caffeine?.setDuration(minutes);
                this.refreshCaffeine();
            });
        }

        this._caffeineStopItem = submenu.menu.addAction('Oprește focul continuu', () => {
            this._stopCaffeine();
        });
        submenu.menu.addMenuItem(new PopupMenu.PopupSeparatorMenuItem('Cine a lăsat focul aprins?'));
        const inhibitors = new PopupMenu.PopupMenuSection();
        submenu.menu.addMenuItem(inhibitors);
        submenu.menu.connect('open-state-changed', (_menu, open) => {
            this._inhibitorQuery?.cancel();
            if (open)
                this._showAwakeInhibitors(inhibitors);
        });
        this.refreshCaffeine();
    }

    async _showAwakeInhibitors(section) {
        const cancellable = new Gio.Cancellable();
        this._inhibitorQuery = cancellable;
        const show = labels => {
            section.removeAll();
            for (const label of labels) {
                const item = new PopupMenu.PopupMenuItem(label, {reactive: false});
                item.label.set_style('max-width: 22em;');
                item.label.clutter_text.line_wrap = true;
                item.label.clutter_text.ellipsize = Pango.EllipsizeMode.NONE;
                section.addMenuItem(item);
            }
        };
        show(['Se verifică aplicațiile…']);
        try {
            const labels = await listAwakeInhibitors(cancellable);
            if (!cancellable.is_cancelled())
                show(labels.length ? labels : ['Nicio aplicație nu împiedică repausul sau blocarea automată.']);
        } catch (_e) {
            if (!cancellable.is_cancelled())
                show(['Lista aplicațiilor nu este disponibilă.']);
        }
    }

    _stopCaffeine() {
        if (this._settings && hasSchemaKey(this._settings, 'caffeine-until')) {
            try {
                const type = this._settings.get_value('caffeine-until').get_type_string();
                this._settings.set_value('caffeine-until', new GLib.Variant(type, 0));
            } catch (_e) {
                // ignore
            }
        }
        if (this._settings && hasSchemaKey(this._settings, 'caffeine-enabled')) {
            if (this._settings.get_boolean('caffeine-enabled'))
                this._settings.set_boolean('caffeine-enabled', false);
        } else {
            this._caffeine?._applyState?.(false, 0);
        }
        this.refreshCaffeine();
    }

    refreshCaffeine() {
        if (!this._caffeineMenu)
            return;
        const active = Boolean(this._caffeine?.isActive());
        const remaining = active ? (this._caffeine?.remainingLabel() || 'Continuu') : '';
        this._caffeineMenu.label.text = active ? `Foc continuu · ${remaining}` : 'Foc continuu';
        if (this._caffeineStatusItem)
            this._caffeineStatusItem.label.text = active ? `Activ · ${remaining}` : 'Stare: oprit';
        this._caffeineStopItem?.setSensitive(active);
    }

    _addPowerMenu() {
        const submenu = new PopupMenu.PopupSubMenuMenuItem('Energie', true);
        submenu.icon.icon_name = 'power-profile-balanced-symbolic';
        submenu.visible = false;
        this.menu.addMenuItem(submenu);
        this._powerMenu = submenu;
        this.refreshPowerProfiles();
    }

    refreshPowerProfiles() {
        if (!this._powerMenu)
            return;
        if (!this._powerProfile) {
            this._powerMenu.visible = false;
            return;
        }
        const profiles = this._powerProfile.listProfiles();
        const active = this._powerProfile.getProfile();
        this._powerMenu.menu.removeAll();
        if (!profiles.length) {
            this._powerMenu.visible = false;
            return;
        }
        this._powerMenu.visible = true;
        const activeLabel = PROFILE_LABELS[active] ?? active;
        this._powerMenu.label.text = activeLabel ? `Energie · ${activeLabel}` : 'Energie';
        for (const name of profiles) {
            const label = PROFILE_LABELS[name] ?? name;
            const item = new PopupMenu.PopupMenuItem(label);
            item.setOrnament(name === active ? PopupMenu.Ornament.DOT : PopupMenu.Ornament.NONE);
            item.connect('activate', () => {
                this._powerProfile?.setProfile(name);
            });
            this._powerMenu.menu.addMenuItem(item);
        }
    }

    _addTimer() {
        this._timerMenu = new PopupMenu.PopupSubMenuMenuItem('La foc mic · Cronometru', true);
        this._timerMenu.icon.icon_name = 'alarm-symbolic';
        this.menu.addMenuItem(this._timerMenu);
        this._timerPresets = [5, 15, 25].map(minutes =>
            this._timerMenu.menu.addAction(`Pornește · ${Break.minutesPhrase(minutes)}`, () => {
                this._startTimer(minutes);
            }));
        this._pomodoroItem = this._timerMenu.menu.addAction(
            `Pomodoro (${POMODORO_WORK_MIN}/${POMODORO_BREAK_MIN} min)`,
            () => this._startPomodoro()
        );

        this._customTimerItem = new PopupMenu.PopupBaseMenuItem({activate: false});
        const customBox = new St.BoxLayout({x_expand: true, style: 'spacing: 8px;'});
        customBox.add_child(new St.Label({
            text: 'Minute personalizate:',
            y_align: Clutter.ActorAlign.CENTER,
        }));
        this._customEntry = new St.Entry({
            hint_text: '1–180',
            can_focus: true,
            x_expand: true,
            style: 'min-width: 72px;',
        });
        this._customEntry.clutter_text.connect('activate', () => {
            const minutes = parseCustomMinutes(this._customEntry.get_text());
            if (minutes !== null) {
                this._customEntry.set_text('');
                this._startTimer(minutes);
                this.menu.close(BoxPointer.PopupAnimation.NONE);
            } else {
                Main.notify('La foc mic', 'Introdu un număr întreg între 1 și 180 de minute.');
            }
        });
        customBox.add_child(this._customEntry);
        this._customTimerItem.add_child(customBox);
        this._timerMenu.menu.addMenuItem(this._customTimerItem);

        this._timerPause = this._timerMenu.menu.addAction('Pauză', () => this._togglePauseTimer());
        this._timerPause.setSensitive(false);
        this._timerPause.visible = false;

        this._timerCancel = this._timerMenu.menu.addAction('Oprește cronometrul', () => this._stopTimer());
        this._timerCancel.setSensitive(false);
    }

    startTimer(minutes) {
        this._startTimer(minutes);
    }

    _startTimer(minutes, options = {}) {
        if (this._timerState.active)
            return;
        this._timerState.active = createTimerState(minutes, GLib.get_monotonic_time(), options);
        this._runTimer();
    }

    _startPomodoro() {
        if (this._timerState.active)
            return;
        this._timerState.active = createTimerState(POMODORO_WORK_MIN, GLib.get_monotonic_time(), {
            mode: 'pomodoro',
            phase: 'work',
        });
        this._runTimer();
    }

    _togglePauseTimer() {
        const state = this._timerState.active;
        if (!state)
            return;
        const now = GLib.get_monotonic_time();
        if (state.paused) {
            this._timerState.active = resumeTimer(state, now);
            this._runTimer();
        } else {
            if (this._timerSource) {
                GLib.source_remove(this._timerSource);
                this._timerSource = 0;
            }
            this._timerState.active = pauseTimer(state, now);
            this._showPausedTimer();
        }
    }

    _setTimerControls({active, paused}) {
        this._timerPresets.forEach(item => item.setSensitive(!active));
        this._pomodoroItem?.setSensitive(!active);
        this._customTimerItem?.setSensitive(!active);
        if (this._customEntry)
            this._customEntry.reactive = !active;
        if (this._timerPause) {
            this._timerPause.visible = active;
            this._timerPause.setSensitive(active);
            this._timerPause.label.text = paused ? 'Continuă' : 'Pauză';
        }
        this._timerCancel?.setSensitive(active);
    }

    _showPausedTimer() {
        const state = this._timerState.active;
        if (!state)
            return;
        const sec = Math.max(0, state.pausedRemainingSec ?? 0);
        const label = countdown(sec * 1_000_000, 0).label;
        const prefix = state.mode === 'pomodoro'
            ? (state.phase === 'break' ? 'Pauză Pomodoro' : 'Pomodoro')
            : 'La foc mic';
        this._timerLabel.text = label;
        this._timerLabel.show();
        this._timerMenu.label.text = `${prefix} · ${label} (în pauză)`;
        this._setTimerControls({active: true, paused: true});
    }

    _runTimer() {
        if (this._timerSource) {
            GLib.source_remove(this._timerSource);
            this._timerSource = 0;
        }
        const tick = () => {
            const state = this._timerState.active;
            if (!state || state.paused || state.deadline == null) {
                this._timerSource = 0;
                return GLib.SOURCE_REMOVE;
            }
            const now = GLib.get_monotonic_time();
            const remaining = countdown(state.deadline, now);
            if (remaining.seconds > 0) {
                this._displayTimer(remaining.label, state);
                return GLib.SOURCE_CONTINUE;
            }
            this._timerSource = 0;
            if (state.mode === 'pomodoro') {
                const next = nextPomodoroPhase(state, now);
                this._timerState.active = next;
                if (next.phase === 'break') {
                    this._board?.post('timer', 'Pomodoro', 'alarm-symbolic',
                        'Pauză de 5 minute!', `Sesiunea de ${Break.minutesPhrase(POMODORO_WORK_MIN)} s-a încheiat.`, 'ciorba-timer');
                } else {
                    this._board?.post('timer', 'Pomodoro', 'alarm-symbolic',
                        'Înapoi la oală!', `Pauza de ${Break.minutesPhrase(POMODORO_BREAK_MIN)} s-a încheiat. Începem ${Break.minutesPhrase(POMODORO_WORK_MIN)}.`, 'ciorba-timer');
                }
                this._runTimer();
                return GLib.SOURCE_REMOVE;
            }
            const minutes = Math.max(1, Math.round((state.durationSec ?? 0) / 60));
            this._stopTimer();
            this._board?.post('timer', 'La foc mic', 'alarm-symbolic',
                'Ciorba e gata, șefu’!', `Cronometrul de ${Break.minutesPhrase(minutes)} s-a încheiat.`, 'ciorba-timer');
            return GLib.SOURCE_REMOVE;
        };
        if (tick() === GLib.SOURCE_REMOVE)
            return;
        this._timerSource = GLib.timeout_add(GLib.PRIORITY_DEFAULT, 1000, tick);
        this._setTimerControls({active: true, paused: false});
    }

    _displayTimer(label, state) {
        const prefix = state?.mode === 'pomodoro'
            ? (state.phase === 'break' ? 'Pauză Pomodoro' : 'Pomodoro')
            : 'La foc mic';
        const menuText = `${prefix} · ${label}`;
        if (this._timerLabel.text !== label || !this._timerLabel.visible || this._timerMenu.label.text !== menuText) {
            this._timerLabel.text = label;
            this._timerLabel.show();
            this._timerMenu.label.text = menuText;
        }
    }

    _stopTimer() {
        this._timerState.active = null;
        if (this._timerSource) {
            GLib.source_remove(this._timerSource);
            this._timerSource = 0;
        }
        this._timerLabel.hide();
        this._timerMenu.label.text = 'La foc mic · Cronometru';
        this._setTimerControls({active: false, paused: false});
    }

    _addHabitSwitches(settings) {
        const heading = new PopupMenu.PopupMenuItem('Obiceiuri de bucătar', {reactive: false});
        heading.add_style_class_name('bors-title');
        this.menu.addMenuItem(heading);

        // [settings key, function that builds the label]
        const switches = [
            ['soup-events-enabled', () => 'Avertismente: disc plin, baterie slabă'],
            ['break-reminder-enabled', () => `Pauza de ciorbă, la ${Break.minutesPhrase(Break.clampBreakMinutes(settings.get_uint('break-minutes')))}`],
            ['auto-theme-enabled', () => {
                if (getStringSetting(settings, 'theme-schedule-mode', 'day-night') === 'four-stage')
                    return 'Aspect automat (4 etape)';
                return `Zi și noapte automat (${pad2(settings.get_uint('day-starts-hour'))}:00–${pad2(settings.get_uint('night-starts-hour'))}:00)`;
            }],
        ];
        for (const [key, labelFor] of switches) {
            const item = new PopupMenu.PopupSwitchMenuItem(labelFor(), settings.get_boolean(key));
            item.connect('toggled', (_item, state) => {
                if (settings.get_boolean(key) !== state)
                    settings.set_boolean(key, state);
            });
            this._settingsIds.push(settings.connect(`changed::${key}`, () => {
                if (item.state !== settings.get_boolean(key))
                    item.setToggleState(settings.get_boolean(key));
            }));
            // the labels show the interval/hours, so refresh them when those change
            for (const k of ['break-minutes', 'day-starts-hour', 'night-starts-hour', 'theme-schedule-mode']) {
                if (hasSchemaKey(settings, k)) {
                    this._settingsIds.push(settings.connect(`changed::${k}`, () => {
                        item.label.text = labelFor();
                    }));
                }
            }
            this.menu.addMenuItem(item);
        }
        this.menu.addMenuItem(new PopupMenu.PopupSeparatorMenuItem());
    }
});


// ---- Ciorba temperature ---------------------------------------------------------------
const HOT_NOTIFY_COOLDOWN_US = 10 * 60 * 1000 * 1000;   // at most one "too hot" popup per 10 min
const WARMUP_US = 3 * 60 * 1000 * 1000;                  // login/boot is always busy: no popups for 3 min
const STATE_LABEL = {burnt: 'arsă', hot: 'Fierbinte', cold: 'Rece', perfect: 'Perfectă'};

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
    _init(settings) {
        super._init(0.0, 'Temperatura ciorbei');
        this._settings = settings;
        this._bubbleTimer = 0;
        this._intel = Gauge.isIntelCpu(readText('/proc/cpuinfo') ?? '');
        this._label = new St.Label({text: 'Ciorbă …', y_align: Clutter.ActorAlign.CENTER, style_class: 'bors-gauge'});
        this.add_child(this._label);

        this._headline = new PopupMenu.PopupMenuItem('Se încălzește ciorba…', {reactive: false});
        this._headline.add_style_class_name('bors-title');
        this._meaning = new PopupMenu.PopupMenuItem('Se măsoară…', {reactive: false});
        this._details = new PopupMenu.PopupMenuItem('', {reactive: false});
        // The plain-language lines are long: let them wrap inside a fixed menu width instead of
        // stretching the menu (the width itself comes from .bors-wrap in stylesheet.css).
        for (const item of [this._headline, this._meaning]) {
            item.label.add_style_class_name('bors-wrap');
            item.label.clutter_text.set({
                line_wrap: true,
                line_wrap_mode: Pango.WrapMode.WORD_CHAR,
                ellipsize: Pango.EllipsizeMode.NONE,
            });
        }
        this.menu.addMenuItem(this._headline);
        this.menu.addMenuItem(this._meaning);
        this.menu.addMenuItem(this._details);
        if (this._intel)
            this.menu.addMenuItem(new PopupMenu.PopupMenuItem('Intelul tău deja a ars ciorba', {reactive: false}));

        this._prevStat = null;
        this._samples = [];
        this._state = 'perfect';
        this._lastHotNotify = -Infinity;
        this._startedAt = GLib.get_monotonic_time();
        this._tick();
        this._timer = new PollTimer(() => this._tick());
        this._liteId = settings?.connect('changed::lite-mode-enabled', () => this._sync()) ?? 0;
        const visibleId = this.connect('notify::visible', () => this._sync());
        this._sync();
        // Stop the timer whenever the actor goes away, not only when disable() calls destroy() on it.
        this.connect('destroy', () => {
            this.disconnect(visibleId);
            this._stopBubbles();
            this._timer.stop();
            if (this._liteId)
                this._settings.disconnect(this._liteId);
            this._liteId = 0;
        });
    }

    _sync() {
        const lite = getBoolSetting(this._settings, 'lite-mode-enabled');
        if (lite || !this.visible) {
            this._stopBubbles();
            if (this._text)
                this._label.text = this._text;
        }
        this._timer.set(pollInterval(this.visible ? 'gauge' : 'gaugeHidden', lite));
    }

    _stopBubbles() {
        if (this._bubbleTimer)
            GLib.source_remove(this._bubbleTimer);
        this._bubbleTimer = 0;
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

        const next = Gauge.classify(this._state, cpu, temp, this._intel);
        const boiling = next === 'hot' || next === 'burnt';
        const changed = next !== this._state || !this._message;
        this._state = next;
        if (changed) {
            this._message = Gauge.pickMessage(next);  // new wording only when the state changes
            for (const k of Object.keys(STATE_LABEL))
                this._label.remove_style_class_name(`bors-gauge-${k}`);
            this._label.add_style_class_name(`bors-gauge-${next}`);
            this._headline.label.text = this._message;
            this._meaning.label.text = Gauge.MEANING[next];
            if (boiling && GLib.get_monotonic_time() - this._startedAt > WARMUP_US
                && GLib.get_monotonic_time() - this._lastHotNotify > HOT_NOTIFY_COOLDOWN_US) {
                this._lastHotNotify = GLib.get_monotonic_time();
                Main.notify('Ciorba', `${this._message}\n${Gauge.MEANING[next]}`);
            }
        }
        const text = `Ciorbă ${STATE_LABEL[next]} · ${Math.round(cpu)}%`;
        this._stopBubbles();
        this._text = text;
        this._label.text = text;
        const enabled = () => this.visible && this._settings?.get_boolean('boiling-animation')
            && !getBoolSetting(this._settings, 'lite-mode-enabled') && St.Settings.get().enable_animations;
        if (boiling && enabled()) {
            const frames = ['· °', '° o', 'o °', '° ·'];
            let frame = 0;
            this._bubbleTimer = GLib.timeout_add(GLib.PRIORITY_DEFAULT, 380, () => {
                if (!enabled()) {
                    this._label.text = text;
                    this._bubbleTimer = 0;
                    return GLib.SOURCE_REMOVE;
                }
                this._label.text = text + '  ' + frames[frame++ % frames.length];
                return GLib.SOURCE_CONTINUE;
            });
        }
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
        const notification = new MessageTray.Notification({source, title, body, sound: new MessageTray.Sound(null, 'message')});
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

// ---- shared: our own notification source ------------------------------------------------
// One MessageTray source per feature; a newer notification of the same feature replaces an unread old one.
class NoticeBoard {
    constructor() {
        this._sources = new Map();
    }

    post(key, sourceTitle, iconName, title, body, sound = 'message') {
        this._sources.get(key)?.destroy();
        const source = new MessageTray.Source({title: sourceTitle, iconName});
        source.connect('destroy', () => {
            if (this._sources.get(key) === source)
                this._sources.delete(key);
        });
        this._sources.set(key, source);
        Main.messageTray.add(source);
        source.addNotification(new MessageTray.Notification({source, title, body, sound: new MessageTray.Sound(null, sound)}));
    }

    destroy() {
        for (const source of [...this._sources.values()])
            source.destroy();
        this._sources.clear();
    }
}

// ---- soup events: disk nearly full, battery nearly empty ---------------------------------------
// Decisions (thresholds, hysteresis, cooldown, warm-up) live in soup-logic.js. Last notification times are
// remembered in $XDG_STATE_HOME/ciorba/soup-events.json, so a re-login does not repeat a popup within its cooldown.
const UPOWER_DISPLAY_DEVICE = '/org/freedesktop/UPower/devices/DisplayDevice';

class SoupEvents {
    constructor(settings, board) {
        this._settings = settings;
        this._board = board;
        this._stateFile = GLib.build_filenamev([GLib.get_user_state_dir(), 'ciorba', 'soup-events.json']);
        this._state = Soup.parseState(readText(this._stateFile) ?? '');
        this._startedAt = GLib.get_monotonic_time();
        this._diskHigh = false;
        this._batteryLow = false;
        this._ramHigh = false;
        this._upower = null;
        this._cancellable = new Gio.Cancellable();
        // UPower's display device = the combined battery state the shell's own power indicator uses.
        // On a desktop PC (no battery) or without UPower this simply stays null.
        Gio.DBusProxy.new_for_bus(Gio.BusType.SYSTEM, Gio.DBusProxyFlags.NONE, null,
            'org.freedesktop.UPower', UPOWER_DISPLAY_DEVICE, 'org.freedesktop.UPower.Device',
            this._cancellable, (_obj, res) => {
                try {
                    this._upower = Gio.DBusProxy.new_for_bus_finish(res);
                } catch (e) {
                    if (!e.matches?.(Gio.IOErrorEnum, Gio.IOErrorEnum.CANCELLED))
                        log(`bors-shell: UPower not available (${e.message})`);
                }
            });
        this._timer = new PollTimer(() => this._tick());
        this._ids = ['soup-events-enabled', 'lite-mode-enabled'].map(key =>
            settings.connect(`changed::${key}`, () => this._sync()));
        this._sync();
    }

    // No wake-ups while the warnings are off.
    _sync() {
        this._timer.set(this._settings.get_boolean('soup-events-enabled')
            ? pollInterval('soup', getBoolSetting(this._settings, 'lite-mode-enabled')) : 0);
    }

    _tick() {
        const sinceStartMs = (GLib.get_monotonic_time() - this._startedAt) / 1000;
        const nowMs = Math.floor(GLib.get_real_time() / 1000);   // epoch ms, survives logout/reboot

        const usedPct = this._readDiskPercent();
        const disk = Soup.diskDecision({
            wasHigh: this._diskHigh, usedPct, lastMs: this._state.disk, nowMs, sinceStartMs,
        });
        this._diskHigh = disk.high;
        if (disk.notify) {
            const {title, body} = Soup.diskText(usedPct);
            this._board.post('disk', 'Cămara', 'drive-harddisk-symbolic', title, body);
            this._remember('disk', nowMs);
        }

        const ramPct = this._readRamPercent();
        const ram = Soup.ramDecision({
            wasHigh: this._ramHigh, usedPct: ramPct, lastMs: this._state.ram, nowMs, sinceStartMs,
        });
        this._ramHigh = ram.high;
        if (ram.notify) {
            const {title, body} = Soup.ramText(ramPct);
            this._board.post('ram', 'Oala', 'computer-symbolic', title, body);
            this._remember('ram', nowMs);
        }

        const battery = this._readBattery();
        const bat = Soup.batteryDecision({
            wasLow: this._batteryLow, battery, lastMs: this._state.battery, nowMs, sinceStartMs,
        });
        this._batteryLow = bat.low;
        if (bat.notify) {
            const {title, body} = Soup.batteryText(battery.percent);
            this._board.post('battery', 'Focul', 'battery-level-10-symbolic', title, body);
            this._remember('battery', nowMs);
        }
    }

    _readDiskPercent() {
        try {
            const info = Gio.File.new_for_path('/').query_filesystem_info('filesystem::size,filesystem::free', null);
            return Soup.diskUsedPercent(
                info.get_attribute_uint64('filesystem::size'), info.get_attribute_uint64('filesystem::free'));
        } catch (_e) {
            return null;
        }
    }

    _readRamPercent() {
        try {
            return Soup.ramUsedPercent(readText('/proc/meminfo') ?? '');
        } catch (_e) {
            return null;
        }
    }

    _readBattery() {
        if (!this._upower)
            return null;
        const get = name => this._upower.get_cached_property(name)?.unpack();
        return Soup.parseBattery(get('IsPresent'), get('Percentage'), get('State'));
    }

    _remember(key, nowMs) {
        this._state[key] = nowMs;
        try {
            GLib.mkdir_with_parents(GLib.path_get_dirname(this._stateFile), 0o755);
            GLib.file_set_contents(this._stateFile, Soup.serializeState(this._state));
        } catch (e) {
            logError(e, 'bors-shell: could not remember the soup event time');
        }
    }

    destroy() {
        this._timer.stop();
        for (const id of this._ids)
            this._settings.disconnect(id);
        this._ids = [];
        this._cancellable.cancel();
        this._upower = null;
    }
}

// ---- "Pauza de ciorbă": opt-in break reminder ----------------------------------------------------
class BreakReminder {
    constructor(settings, board) {
        this._settings = settings;
        this._board = board;
        this._state = {workedMs: 0};
        this._last = GLib.get_monotonic_time();
        this._wasEnabled = false;
        this._idle = global.backend.get_core_idle_monitor();
        this._timer = new PollTimer(() => this._tick());
        this._ids = ['break-reminder-enabled', 'lunch-break-enabled', 'lite-mode-enabled'].map(key =>
            settings.connect(`changed::${key}`, () => this._sync()));
        this._sync();
    }

    // No wake-ups while both reminders are off.
    _sync() {
        const reminder = this._settings.get_boolean('break-reminder-enabled');
        if (!reminder)
            this._wasEnabled = false;                  // switched on again: count from zero
        this._timer.set(reminder || this._settings.get_boolean('lunch-break-enabled')
            ? pollInterval('break', getBoolSetting(this._settings, 'lite-mode-enabled')) : 0);
    }

    _tick() {
        const now = GLib.get_monotonic_time();
        const elapsedMs = (now - this._last) / 1000;
        this._last = now;
        const day = Break.lunchDay(new Date());
        if (day && this._settings.get_boolean('lunch-break-enabled')) {
            this._wasEnabled = false;
            if (day !== this._lastLunch) {
                this._lastLunch = day;
                this._board.post('lunch', 'Guvernul Ciorbei', 'alarm-symbolic',
                    'Pauza obligatorie de ciorbă', 'E timpul pentru ciorbă. Pauza se încheie la 14:30.');
            }
            return;
        }
        const enabled = this._settings.get_boolean('break-reminder-enabled');
        if (!enabled) {
            this._wasEnabled = false;
            return;
        }
        if (!this._wasEnabled) {                       // just switched on: start counting from now
            this._wasEnabled = true;
            this._state = {workedMs: 0};
            return;
        }
        const result = Break.breakTick(this._state, {
            idleMs: this._idle.get_idletime(),
            elapsedMs,
            breakMinutes: this._settings.get_uint('break-minutes'),
        });
        this._state = result.state;
        if (result.remind) {
            const {title, body} = Break.breakText(result.minutes);
            this._board.post('break', 'Pauza de ciorbă', 'alarm-symbolic', title, body);
        }
    }

    destroy() {
        this._timer.stop();
        for (const id of this._ids)
            this._settings.disconnect(id);
        this._ids = [];
        this._idle = null;
    }
}

// ---- one look: gtk-theme follows color-scheme, the dock and desktop labels follow the look -----------
// The single place that writes org.gnome.desktop.interface gtk-theme/icon-theme, the dock colours and the
// desktop icons' label colour. It runs
// at start-up, after every (debounced) change of color-scheme / gtk-theme / icon-theme / accent-color, and when
// AutoTheme has just flipped the look. It only writes values that differ, so its own writes settle on the
// first pass (the changed:: signals they cause find nothing left to do). Decisions: look-logic.js.
const LOOK_DEBOUNCE_MS = 300;
const LOOK_NOTICE_DELAY_S = 4;           // the tray is not ready right at login

class LookKeeper {
    constructor(settings, board) {
        this._settings = settings;           // org.gnome.shell.extensions.bors, may be null (accent = tomato)
        this._board = board;
        this._interface = new Gio.Settings({schema_id: 'org.gnome.desktop.interface'});
        this._dock = this._openDock();
        this._desktopIcons = this._openDesktopIcons();
        this._writing = false;
        this._noticed = false;               // the "Yaru colours" notification: once per session
        this._timer = 0;
        this._noticeTimer = 0;
        this._ids = [];
        for (const key of ['color-scheme', 'gtk-theme', 'icon-theme'])
            this._ids.push([this._interface, this._interface.connect(`changed::${key}`, () => this._schedule())]);
        if (settings)
            this._ids.push([settings, settings.connect('changed::accent-color', () => this._schedule())]);
        this.applyNow();                      // a profile that does not match the look is fixed at login
    }

    // The Ubuntu dock's settings, only if its schema is installed and has the keys we need.
    _openDock() {
        try {
            const schema = Gio.SettingsSchemaSource.get_default()?.lookup(Look.DOCK_SCHEMA, true);
            if (!schema)
                return null;
            const keys = Look.DOCK_KEYS.filter(k => schema.has_key(k));
            if (keys.length === 0)
                return null;
            return {settings: new Gio.Settings({settings_schema: schema}), keys};
        } catch (e) {
            logError(e, 'bors-shell: dock settings not available');
            return null;
        }
    }

    // Desktop Icons NG's settings, only if installed.
    _openDesktopIcons() {
        try {
            const schema = Gio.SettingsSchemaSource.get_default()?.lookup(Look.DESKTOP_ICONS_SCHEMA, true);
            return schema?.has_key(Look.DESKTOP_ICONS_KEY) ? new Gio.Settings({settings_schema: schema}) : null;
        } catch (e) {
            logError(e, 'bors-shell: desktop icon settings not available');
            return null;
        }
    }

    _schedule() {
        if (this._writing || !this._interface)
            return;
        if (this._timer)
            GLib.source_remove(this._timer);
        this._timer = GLib.timeout_add(GLib.PRIORITY_DEFAULT, LOOK_DEBOUNCE_MS, () => {
            this._timer = 0;
            this.applyNow();
            return GLib.SOURCE_REMOVE;
        });
    }

    applyNow() {
        if (!this._interface)
            return;
        if (this._timer) {
            GLib.source_remove(this._timer);
            this._timer = 0;
        }
        try {
            const step = Look.lookStep({
                colorScheme: this._interface.get_string('color-scheme'),
                gtkTheme: this._interface.get_string('gtk-theme'),
                iconTheme: this._interface.get_string('icon-theme'),
            });
            this._writing = true;
            try {
                for (const [key, value] of Object.entries(step.writes))
                    this._interface.set_string(key, value);
                this._applyDock(step.look);
                this._applyDesktopIcons(step.look);
            } finally {
                this._writing = false;
            }
            if (step.yaruRevert)
                this._notifyYaru();
        } catch (e) {
            this._writing = false;
            logError(e, 'bors-shell: could not apply the look');
        }
    }

    _applyDock(look) {
        if (!this._dock)
            return;
        const {settings, keys} = this._dock;
        const current = {};
        for (const key of keys) {
            const want = Look.dockTable(look, Look.DEFAULT_ACCENT)[key];
            if (typeof want === 'boolean')
                current[key] = settings.get_boolean(key);
            else if (typeof want === 'number')
                current[key] = settings.get_double(key);
            else
                current[key] = settings.get_string(key);
        }
        const accent = this._settings?.get_string('accent-color');
        for (const [key, value] of Object.entries(Look.dockWrites(look, accent, current))) {
            if (typeof value === 'boolean')
                settings.set_boolean(key, value);
            else if (typeof value === 'number')
                settings.set_double(key, value);
            else
                settings.set_string(key, value);
        }
    }

    _applyDesktopIcons(look) {
        const want = Look.darkLabels(look);
        if (this._desktopIcons && this._desktopIcons.get_boolean(Look.DESKTOP_ICONS_KEY) !== want)
            this._desktopIcons.set_boolean(Look.DESKTOP_ICONS_KEY, want);
    }

    _notifyYaru() {
        if (this._noticed || !this._board)
            return;
        this._noticed = true;
        this._noticeTimer = GLib.timeout_add_seconds(GLib.PRIORITY_DEFAULT, LOOK_NOTICE_DELAY_S, () => {
            this._noticeTimer = 0;
            try {
                this._board.post('look', 'Aspect', 'preferences-desktop-appearance-symbolic',
                    Look.YARU_NOTICE.title, Look.YARU_NOTICE.body);
            } catch (e) {
                logError(e, 'bors-shell: look notification failed');
            }
            return GLib.SOURCE_REMOVE;
        });
    }

    destroy() {
        for (const id of ['_timer', '_noticeTimer']) {
            if (this[id]) {
                GLib.source_remove(this[id]);
                this[id] = 0;
            }
        }
        for (const [obj, id] of this._ids)
            obj.disconnect(id);
        this._ids = [];
        this._interface = null;
        this._dock = null;
        this._desktopIcons = null;
        this._settings = null;
        this._board = null;
    }
}

// ---- automatic day/night look ---------------------------------------------------------------
// Writes org.gnome.desktop.interface only at the moment the period flips (and once after enable / after the
// settings changed), so a look picked by hand stays until the next flip. Values: see theme-logic.js.
const THEME_INTERVAL_S = 60;

class AutoTheme {
    constructor(settings, look) {
        this._settings = settings;
        this._look = look;                            // LookKeeper: the one place that settles gtk-theme and the dock
        this._lastPeriod = null;
        this._interface = new Gio.Settings({schema_id: 'org.gnome.desktop.interface'});
        this._ids = [];
        this._timer = new PollTimer(() => this._check());
        for (const key of ['auto-theme-enabled', 'day-starts-hour', 'night-starts-hour', 'theme-schedule-mode']) {
            if (hasSchemaKey(settings, key)) {
                this._ids.push(settings.connect(`changed::${key}`, () => {
                    this._lastPeriod = null;                  // settings changed: apply the right look once
                    this._sync();
                }));
            }
        }
        this._sync();
    }

    _sync() {
        this._timer.set(this._settings.get_boolean('auto-theme-enabled') ? THEME_INTERVAL_S : 0);
        this._check();
    }

    _check() {
        try {
            if (!this._settings.get_boolean('auto-theme-enabled')) {
                this._lastPeriod = null;
                return;
            }
            const hour = GLib.DateTime.new_now_local().get_hour();
            const mode = getStringSetting(this._settings, 'theme-schedule-mode', 'day-night');
            let writes = {};
            if (mode === 'four-stage') {
                const stage = Theme.fourStagePeriod(hour);
                if (this._lastPeriod === stage)
                    return;
                this._lastPeriod = stage;
                const targetScheme = Theme.schemeForStage(stage);
                const targetTheme = targetScheme === 'prefer-dark' ? Theme.NIGHT_LOOK.theme : Theme.DAY_LOOK.theme;
                if (this._interface.get_string('color-scheme') !== targetScheme)
                    writes['color-scheme'] = targetScheme;
                if (this._interface.get_string('gtk-theme') !== targetTheme)
                    writes['gtk-theme'] = targetTheme;
            } else {
                const period = Theme.periodFor(hour,
                    this._settings.get_uint('day-starts-hour'), this._settings.get_uint('night-starts-hour'));
                const step = Theme.themeStep(this._lastPeriod, period, {
                    scheme: this._interface.get_string('color-scheme'),
                    theme: this._interface.get_string('gtk-theme'),
                });
                this._lastPeriod = step.period;
                writes = step.writes;
            }
            for (const [key, value] of Object.entries(writes))
                this._interface.set_string(key, value);
            if (Object.keys(writes).length > 0)
                this._look?.applyNow();               // dock colours follow the new look right away
        } catch (e) {
            logError(e, 'bors-shell: automatic day/night look failed');
        }
    }

    destroy() {
        this._timer.stop();
        for (const id of this._ids)
            this._settings.disconnect(id);
        this._ids = [];
        this._interface = null;
        this._look = null;
    }
}

export default class BorsShellExtension extends Extension {
    enable() {
        const screenshotAction = SystemActions.getDefault()._actions?.get('open-screenshot-ui');
        this._removeScreenshotSearchKeywords = addScreenshotSearchKeywords(screenshotAction);

        // Without the compiled schema (build step missing) the three habit features just stay off.
        try {
            this._settings = this.getSettings();
        } catch (e) {
            logError(e, 'bors-shell: settings schema not available');
            this._settings = null;
        }
        try {
            this._notificationMute = new NotificationMute(this._settings);
        } catch (e) {
            logError(e, 'bors-shell: per-app notification mute failed to start');
            this._notificationMute = null;
        }
        // Shell animation speed (0.8 / animation-speed); the previous factor is handed back on disable.
        try {
            this._speed = new ShellLook.AnimationSpeed(this._settings);
        } catch (e) {
            logError(e, 'bors-shell: could not tune animation speed');
            this._speed = null;
        }
        // The accent colour all over the shell (runtime stylesheet) and the living app grid.
        try {
            this._accentStyle = new ShellLook.AccentStyle(this._settings);
        } catch (e) {
            logError(e, 'bors-shell: accent stylesheet failed to start');
            this._accentStyle = null;
        }
        try {
            this._gridAnimator = new ShellLook.AppGridAnimator(this._settings);
        } catch (e) {
            logError(e, 'bors-shell: app grid animations failed to start');
            this._gridAnimator = null;
        }
        try {
            this._dockAnimator = new ShellLook.DockAnimator();
        } catch (e) {
            logError(e, 'bors-shell: dock animations failed to start');
            this._dockAnimator = null;
        }
        try {
            this._caffeine = new CaffeineController(this._settings, () => this._button?.refreshCaffeine());
        } catch (e) {
            logError(e, 'bors-shell: caffeine controller failed to start');
            this._caffeine = null;
        }
        try {
            this._powerProfile = new PowerProfileHelper(() => this._button?.refreshPowerProfiles());
        } catch (e) {
            logError(e, 'bors-shell: power profile helper failed to start');
            this._powerProfile = null;
        }
        this._board = new NoticeBoard();
        try {
            this._labelReader = new LabelReader();
        } catch (e) {
            logError(e, 'bors-shell: label reader failed to start');
            this._labelReader = null;
        }
        // Shell can disable our extension on lock and re-enable the same
        // instance at unlock. Keep the deadline when the panel actor goes away.
        this._timerState ??= {active: null};
        this._button = new BorsButton(this, this._settings, this._board, this._timerState,
            () => this._screensaver?.startManually(), {
                caffeine: this._caffeine,
                powerProfile: this._powerProfile,
                readLabel: () => this._labelReader?.read(),
            });
        Main.panel.addToStatusArea('bors-menu', this._button, 0, 'left');
        // GNOME opens the Activities overview right after login. We want the desktop instead.
        if (Main.layoutManager._startingUp) {
            this._startupId = Main.layoutManager.connect('startup-complete', () => {
                if (Main.overview.visible)
                    Main.overview.hide();
            });
        }
        this._gauge = new CiorbaGauge(this._settings);
        this._gauge.visible = getBoolSetting(this._settings, 'show-cpu-gauge', true);
        this._gaugeVisibleId = 0;
        if (this._settings && hasSchemaKey(this._settings, 'show-cpu-gauge')) {
            this._gaugeVisibleId = this._settings.connect('changed::show-cpu-gauge', () => {
                if (this._gauge)
                    this._gauge.visible = getBoolSetting(this._settings, 'show-cpu-gauge', true);
            });
        }
        Main.panel.addToStatusArea('ciorba-gauge', this._gauge, 0, 'right');
        this._updates = new UpdateNotifier();
        // gtk-theme/icon-theme follow color-scheme and the dock follows the look (works without the bors schema too)
        try {
            this._look = new LookKeeper(this._settings, this._board);
        } catch (e) {
            logError(e, 'bors-shell: look keeper failed to start');
            this._look = null;
        }
        try {
            this._clipboard = new ClipboardManager(this._settings);
        } catch (e) {
            logError(e, 'bors-shell: clipboard manager failed to start');
            this._clipboard = null;
        }
        try {
            this._appVolume = new AppVolumeMixer();
        } catch (e) {
            logError(e, 'bors-shell: app volume mixer failed to start');
            this._appVolume = null;
        }
        if (this._settings) {
            this._soup = new SoupEvents(this._settings, this._board);
            this._break = new BreakReminder(this._settings, this._board);
            this._autoTheme = new AutoTheme(this._settings, this._look);
            try {
                this._screensaver = new Screensaver(this._settings, {
                    isInhibited: () => this._caffeine?.isActive() ?? false,
                });
            } catch (e) {
                logError(e, 'bors-shell: screensaver failed to start');
                this._screensaver = null;
            }
            try {
                this._tarhon = new TarhonDesktop(this._settings);
            } catch (e) {
                logError(e, 'bors-shell: tarhon desktop failed to start');
                this._tarhon = null;
            }
        }
        if (this._settings && hasSchemaKey(this._settings, 'kitchen-calendar-enabled')) {
            try {
                this._kitchenCalendar = new KitchenCalendar(this._settings);
            } catch (e) {
                logError(e, 'bors-shell: kitchen calendar failed to start');
                this._kitchenCalendar = null;
            }
        }
        try {
            this._focusMode = new FocusModeController(this._settings, {
                onChanged: active => this._tarhon?.setSuppressed(active),
                onStartTimer: () => this._button?.startTimer(POMODORO_WORK_MIN),
            });
        } catch (e) {
            logError(e, 'bors-shell: focus mode controller failed to start');
            this._focusMode = null;
        }
        this._labelKeybinding = false;
        if (this._settings && hasSchemaKey(this._settings, 'bors-read-label')) {
            try {
                Main.wm.addKeybinding(
                    'bors-read-label',
                    this._settings,
                    Meta.KeyBindingFlags.IGNORE_AUTOREPEAT,
                    Shell.ActionMode.NORMAL,
                    () => this._labelReader?.read()
                );
                this._labelKeybinding = true;
            } catch (e) {
                logError(e, 'bors-shell: could not register the label reader keybinding');
            }
        }
        this._cheatsheetKeybinding = false;
        if (this._settings && hasSchemaKey(this._settings, 'bors-cheatsheet')) {
            try {
                Main.wm.addKeybinding(
                    'bors-cheatsheet',
                    this._settings,
                    Meta.KeyBindingFlags.NONE,
                    Shell.ActionMode.NORMAL | Shell.ActionMode.OVERVIEW,
                    () => {
                        try {
                            Gio.Subprocess.new(['/usr/bin/ciorba-cheatsheet'], Gio.SubprocessFlags.NONE);
                        } catch (e) {
                            logError(e, 'bors-shell: could not launch ciorba-cheatsheet');
                        }
                    }
                );
                this._cheatsheetKeybinding = true;
            } catch (e) {
                logError(e, 'bors-shell: could not register cheatsheet keybinding');
                this._cheatsheetKeybinding = false;
            }
        }
    }

    disable() {
        this._removeScreenshotSearchKeywords?.();
        this._removeScreenshotSearchKeywords = null;
        if (this._labelKeybinding) {
            try {
                Main.wm.removeKeybinding('bors-read-label');
            } catch (e) {
                logError(e, 'bors-shell: could not remove the label reader keybinding');
            }
            this._labelKeybinding = false;
        }
        if (this._cheatsheetKeybinding) {
            try {
                Main.wm.removeKeybinding('bors-cheatsheet');
            } catch (e) {
                logError(e, 'bors-shell: could not remove cheatsheet keybinding');
            }
            this._cheatsheetKeybinding = false;
        }
        if (this._gaugeVisibleId) {
            try {
                this._settings?.disconnect(this._gaugeVisibleId);
            } catch (_e) {
                // ignore
            }
            this._gaugeVisibleId = 0;
        }
        for (const key of [
            '_labelReader', '_kitchenCalendar', '_focusMode', '_appVolume', '_clipboard', '_powerProfile', '_caffeine', '_notificationMute',
            '_tarhon', '_screensaver', '_gridAnimator', '_dockAnimator', '_accentStyle', '_speed',
        ]) {
            try {
                this[key]?.destroy();
            } catch (e) {
                logError(e, `bors-shell: could not stop ${key}`);
            }
            this[key] = null;
        }
        if (this._startupId) {
            Main.layoutManager.disconnect(this._startupId);
            this._startupId = 0;
        }
        this._autoTheme?.destroy();
        this._autoTheme = null;
        this._break?.destroy();
        this._break = null;
        this._soup?.destroy();
        this._soup = null;
        this._look?.destroy();
        this._look = null;
        this._board?.destroy();
        this._board = null;
        this._settings = null;
        this._updates?.destroy();
        this._updates = null;
        this._gauge?.destroy();
        this._gauge = null;
        this._button?.destroy();
        this._button = null;
    }
}
