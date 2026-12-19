// SPDX-License-Identifier: PolyForm-Strict-1.0.0
// SPDX-FileCopyrightText: 2026 mateimmo14
// The live parts of the Ciorba Shell look (GNOME Shell 46). Decisions and CSS text: shell-look-logic.js.
//
//   * AccentStyle: writes the runtime accent stylesheet (+ the accent switch/checkbox pictures) to
//     $XDG_RUNTIME_DIR/ciorba/ and loads it into the shell theme; rewrites it when bors accent-color or the colour
//     scheme changes; unloads and deletes it on disable.
//   * AnimationSpeed: St slow-down-factor = 0.8 / bors animation-speed; the old value is handed back on destroy.
//   * AppGridAnimator: when the app grid appears, the icons of the visible page rise and fade in one after the
//     other (<= ~380 ms in total), and an icon grows a little under the pointer. Only the icon's inner BaseIcon is
//     animated, never the button itself (the shell animates the buttons for drag and drop), so input is never
//     blocked and nothing fights the shell's own easing. Skipped when animations are off.
// Every private shell object is reached through optional chaining: if GNOME moves it, the feature quietly stays off.

import Clutter from 'gi://Clutter';
import Gio from 'gi://Gio';
import GLib from 'gi://GLib';
import Pango from 'gi://Pango';
import St from 'gi://St';

import * as Main from 'resource:///org/gnome/shell/ui/main.js';

import * as L from './shell-look-logic.js';

const IFACE = 'org.gnome.desktop.interface';

function lookOf(colorScheme) {
    return colorScheme === 'prefer-dark' ? 'dark' : 'light';
}

function writeFile(path, text) {
    GLib.file_set_contents(path, new TextEncoder().encode(text));
}

function removeFile(path) {
    try {
        Gio.File.new_for_path(path).delete(null);
    } catch (_e) {
        // already gone
    }
}

// ---- accent ------------------------------------------------------------------------------------------
export class AccentStyle {
    constructor(settings) {
        this._settings = settings;           // bors settings, may be null (then tomato)
        this._interface = new Gio.Settings({schema_id: IFACE});
        this._serial = 0;
        this._loaded = null;                 // {file, paths}
        this._timer = 0;
        let base = GLib.get_user_runtime_dir();
        if (!base || !GLib.file_test(base, GLib.FileTest.IS_DIR))
            base = GLib.get_user_cache_dir();
        this._dir = GLib.build_filenamev([base, 'ciorba']);
        this._ids = [[this._interface, this._interface.connect('changed::color-scheme', () => this._schedule())]];
        if (settings)
            this._ids.push([settings, settings.connect('changed::accent-color', () => this._schedule())]);
        this._apply();
    }

    _schedule() {
        if (this._timer)
            GLib.source_remove(this._timer);
        this._timer = GLib.timeout_add(GLib.PRIORITY_DEFAULT, 120, () => {
            this._timer = 0;
            this._apply();
            return GLib.SOURCE_REMOVE;
        });
    }

    _apply() {
        try {
            const accent = L.normalize(this._settings?.get_string('accent-color'));
            const look = lookOf(this._interface.get_string('color-scheme'));
            GLib.mkdir_with_parents(this._dir, 0o700);
            // a fresh name each time: St caches stylesheets by file, and a half-written file is never read
            const n = ++this._serial;
            const toggle = GLib.build_filenamev([this._dir, `shell-toggle-${n}.svg`]);
            const checkbox = GLib.build_filenamev([this._dir, `shell-checkbox-${n}.svg`]);
            const css = GLib.build_filenamev([this._dir, `shell-accent-${n}.css`]);
            writeFile(toggle, L.toggleOnSvg(accent, look));
            writeFile(checkbox, L.checkboxSvg(accent, look));
            writeFile(css, L.accentCss(accent, look, {
                toggle: GLib.filename_to_uri(toggle, null),
                checkbox: GLib.filename_to_uri(checkbox, null),
            }));
            const file = Gio.File.new_for_path(css);
            const theme = St.ThemeContext.get_for_stage(global.stage).get_theme();
            this._unload();
            theme.load_stylesheet(file);
            this._loaded = {file, paths: [css, toggle, checkbox]};
        } catch (e) {
            logError(e, 'bors-shell: could not apply the accent colour to the shell');
        }
    }

    _unload() {
        if (!this._loaded)
            return;
        try {
            St.ThemeContext.get_for_stage(global.stage).get_theme().unload_stylesheet(this._loaded.file);
        } catch (e) {
            logError(e, 'bors-shell: could not unload the accent stylesheet');
        }
        for (const path of this._loaded.paths)
            removeFile(path);
        this._loaded = null;
    }

    destroy() {
        if (this._timer) {
            GLib.source_remove(this._timer);
            this._timer = 0;
        }
        for (const [obj, id] of this._ids)
            obj.disconnect(id);
        this._ids = [];
        this._unload();
        this._interface = null;
        this._settings = null;
    }
}

// ---- animation speed ---------------------------------------------------------------------------------
export class AnimationSpeed {
    constructor(settings) {
        this._settings = settings;
        this._st = St.Settings.get();
        this._old = this._st.slow_down_factor;     // e.g. GNOME_SHELL_SLOWDOWN_FACTOR; handed back on destroy
        this._id = 0;
        if (settings && settings.settings_schema?.has_key('animation-speed'))
            this._id = settings.connect('changed::animation-speed', () => this._apply());
        this._apply();
    }

    _apply() {
        let speed = 1.0;
        try {
            if (this._id)
                speed = this._settings.get_double('animation-speed');
        } catch (_e) {
            speed = 1.0;
        }
        this._st.slow_down_factor = L.slowDownFactor(speed);
    }

    destroy() {
        if (this._id) {
            this._settings.disconnect(this._id);
            this._id = 0;
        }
        if (this._old !== undefined)
            this._st.slow_down_factor = this._old;
        this._settings = null;
    }
}

// Keep the hit target still. Shell's ease() applies the speed setting to both
// duration and delay. Retarget an in-flight scale from its current value.
function iconScale(button, hoverScale) {
    if (button.pressed)
        return 0.96;
    return button.hover || button.has_key_focus() ? hoverScale : 1;
}

function animateIcon(button, icon, hoverScale) {
    const scale = iconScale(button, hoverScale);
    icon.set_pivot_point(0.5, 0.5);
    icon.ease({
        scale_x: scale,
        scale_y: scale,
        duration: button.pressed ? 95 : scale > 1 ? 205 : 165,
        mode: button.pressed ? Clutter.AnimationMode.EASE_OUT_QUAD : Clutter.AnimationMode.EASE_OUT_CUBIC,
    });
}

function resetScale(icon) {
    icon.remove_transition('scale-x');
    icon.remove_transition('scale-y');
    icon.set_scale(1, 1);
}

// Ubuntu Dock rebuilds its actors for monitor/layout changes. Watch the
// dock and its icon list so rebuilt icons pick up the same hover/focus motion.
export class DockAnimator {
    constructor() {
        this._icons = new Map();
        this._boxes = new Set();
        this._st = St.Settings.get();
        this._st.connectObject('notify::enable-animations', () => {
            if (!this._st.enable_animations) {
                for (const icon of this._icons.values())
                    resetScale(icon);
            }
        }, this);
        Main.uiGroup.connectObject('child-added', (_group, dock) => this._watchDock(dock), this);
        for (const dock of Main.uiGroup.get_children())
            this._watchDock(dock);
    }

    _watchDock(dock) {
        const dash = dock.name === 'dashtodockContainer' ? dock.dash : null;
        const box = dash?._box;
        if (!box || this._boxes.has(box))
            return;
        this._boxes.add(box);
        box.connectObject(
            'child-added', (_box, item) => this._watchIcon(item),
            'destroy', () => this._boxes.delete(box), this);
        for (const item of box.get_children())
            this._watchIcon(item);
        this._watchIcon(dash._showAppsIcon);
    }

    _watchIcon(item) {
        const button = item?.child;
        const icon = item?.icon ?? button?.icon;
        if (!(button instanceof St.Button) || !icon || this._icons.has(button))
            return;
        this._icons.set(button, icon);
        const update = () => {
            if (this._st.enable_animations)
                animateIcon(button, icon, 1.095);
        };
        button.connectObject(
            'notify::hover', update,
            'notify::pressed', update,
            'key-focus-in', update,
            'key-focus-out', update,
            'destroy', () => this._icons.delete(button), this);
    }

    destroy() {
        Main.uiGroup.disconnectObject(this);
        this._st.disconnectObject(this);
        for (const box of this._boxes)
            box.disconnectObject(this);
        for (const [button, icon] of this._icons) {
            button.disconnectObject(this);
            resetScale(icon);
        }
        this._boxes.clear();
        this._icons.clear();
    }
}

// ---- app grid ----------------------------------------------------------------------------------------
export class AppGridAnimator {
    constructor(settings) {
        this._settings = settings;
        this._animated = new Set();          // BaseIcons we touched (reset on hide / destroy)
        this._captions = new Map();
        this._hover = new Set();
        this._ids = [];
        this._appDisplay = Main.overview?._overview?._controls?._appDisplay ?? null;
        if (!this._appDisplay?._grid) {
            log('bors-shell: app grid not found, its animations stay off');
            this._appDisplay = null;
            return;
        }
        this._ids.push([this._appDisplay, this._appDisplay.connect('notify::visible', () => {
            if (this._appDisplay.visible)
                this._onGridShown();
            else
                this._resetAll();
        })]);
        const motionChanged = () => {
            if (!this._enabled())
                this._resetAll();
            else if (this._appDisplay.visible)
                this._hookHover();
        };
        const st = St.Settings.get();
        this._ids.push([st, st.connect('notify::enable-animations', motionChanged)]);
        if (settings?.settings_schema?.has_key('app-grid-animations'))
            this._ids.push([settings, settings.connect('changed::app-grid-animations', motionChanged)]);
        this._ids.push([Main.overview, Main.overview.connect('hidden', () => this._resetAll())]);
    }

    _enabled() {
        try {
            if (this._settings?.settings_schema?.has_key('app-grid-animations')
                && !this._settings.get_boolean('app-grid-animations'))
                return false;
            return St.Settings.get().enable_animations;
        } catch (_e) {
            return false;
        }
    }

    _currentItems() {
        const grid = this._appDisplay?._grid;
        if (!grid?.getItemsAtPage)
            return [];
        try {
            return grid.getItemsAtPage(grid.currentPage ?? 0).filter(item => item?.visible && item.icon);
        } catch (_e) {
            return [];
        }
    }

    _allItems() {
        const grid = this._appDisplay?._grid;
        const items = [];
        try {
            for (let p = 0; p < (grid?.nPages ?? 0); p++)
                items.push(...grid.getItemsAtPage(p));
        } catch (_e) {
            // fewer items get the hover lift, nothing worse
        }
        return items.filter(item => item?.icon);
    }

    _describe(items) {
        for (const item of items) {
            if (item.view?._orderedItems)
                this._describe(item.view._orderedItems);
            const info = item.app?.get_app_info();
            const box = item.icon?._box;
            if (!info || !box || this._captions.has(item))
                continue;
            const generic = info.get_locale_string('GenericName');
            const text = generic && generic !== item.app.get_name()
                ? generic : info.get_description() || 'Aplicație';
            const label = new St.Label({
                text, x_align: Clutter.ActorAlign.CENTER,
                style: 'font-size: 0.8em; font-weight: normal;',
                opacity: 200,
            });
            label.clutter_text.set_ellipsize(Pango.EllipsizeMode.END);
            box.add_child(label);
            this._captions.set(item, label);
            label.connect('destroy', () => this._captions.delete(item));
        }
    }

    _onGridShown() {
        try {
            this._describe(this._allItems());
        } catch (e) {
            logError(e, 'bors-shell: app captions unavailable');
        }
        if (!this._enabled())
            return;
        try {
            this._wave();
            this._hookHover();
        } catch (e) {
            logError(e, 'bors-shell: app grid animation failed');
        }
    }

    _wave() {
        const items = this._currentItems();
        const order = L.waveOrder(items.map(item => ({x: item.x, y: item.y})));
        const delays = L.staggerDelays(order.length);
        const A = L.GRID_ANIM;
        order.forEach((index, k) => {
            const item = items[index];
            const icon = item.icon;
            const scale = iconScale(item, A.hoverScale);
            resetScale(icon);
            icon.remove_transition('opacity');
            icon.remove_transition('translation-y');
            icon.set_pivot_point(0.5, 0.5);
            icon.opacity = 0;
            icon.translation_y = A.rise;
            icon.set_scale(A.startScale, A.startScale);
            this._animated.add(icon);
            // Reveal labels early while the last few pixels of travel settle.
            icon.ease({
                opacity: 255,
                delay: delays[k],
                duration: A.fadeDuration,
                mode: Clutter.AnimationMode.EASE_OUT_QUAD,
            });
            icon.ease({
                translation_y: 0,
                scale_x: scale,
                scale_y: scale,
                delay: delays[k],
                duration: A.duration,
                mode: Clutter.AnimationMode.EASE_OUT_QUART,
            });
        });
    }

    _hookHover() {
        for (const item of this._allItems()) {
            if (this._hover.has(item))
                continue;
            const icon = item.icon;
            const update = () => {
                if (!this._appDisplay.visible || !this._enabled())
                    return;
                this._animated.add(icon);
                animateIcon(item, icon, L.GRID_ANIM.hoverScale);
            };
            item.connectObject(
                'notify::hover', update,
                'notify::pressed', update,
                'key-focus-in', update,
                'key-focus-out', update,
                'destroy', () => {
                    this._hover.delete(item);
                    this._animated.delete(icon);
                }, this);
            this._hover.add(item);
        }
    }

    // Overview closed (or extension disabled): every icon back to its normal state, no transition left running.
    _resetAll() {
        for (const icon of this._animated) {
            try {
                icon.remove_transition('opacity');
                icon.remove_transition('translation-y');
                resetScale(icon);
                icon.opacity = 255;
                icon.translation_y = 0;
            } catch (_e) {
                // the icon was destroyed meanwhile
            }
        }
        this._animated.clear();
    }

    destroy() {
        for (const label of this._captions.values())
            label.destroy();
        this._captions.clear();
        for (const [obj, id] of this._ids)
            obj.disconnect(id);
        this._ids = [];
        for (const item of this._hover)
            item.disconnectObject(this);
        this._hover.clear();
        this._resetAll();
        this._appDisplay = null;
        this._settings = null;
    }
}
