// SPDX-License-Identifier: GPL-2.0-or-later
// SPDX-FileCopyrightText: 2026 mateimmo14
import Gio from 'gi://Gio';

const NOTIFICATIONS_SCHEMA = 'org.gnome.desktop.notifications';

export class FocusModeController {
    constructor(settings, {onChanged, onStartTimer} = {}) {
        this._settings = settings;
        this._onChanged = onChanged ?? null;
        this._onStartTimer = onStartTimer ?? null;
        this._destroyed = false;
        this._active = false;
        this._savedShowBanners = null;
        this._signals = [];

        try {
            this._notifications = new Gio.Settings({schema_id: NOTIFICATIONS_SCHEMA});
        } catch (_e) {
            this._notifications = null;
        }

        if (this._settings && this._hasKey('focus-mode-enabled')) {
            this._signals.push(this._settings.connect('changed::focus-mode-enabled', () => {
                this._apply(this._getBool('focus-mode-enabled', false), {fromToggle: true});
            }));
        }

        this._apply(this._getBool('focus-mode-enabled', false), {fromToggle: false});
    }

    _hasKey(key) {
        try {
            return Boolean(this._settings?.settings_schema?.has_key(key));
        } catch (_e) {
            return false;
        }
    }

    _getBool(key, fallback = false) {
        try {
            if (this._hasKey(key))
                return this._settings.get_boolean(key);
        } catch (_e) {
            // fall through
        }
        return fallback;
    }

    isActive() {
        return Boolean(this._active);
    }

    _apply(active, {fromToggle}) {
        if (this._destroyed)
            return;
        const next = Boolean(active);
        const turnedOn = next && !this._active;
        this._active = next;

        if (this._notifications) {
            try {
                if (next) {
                    if (this._savedShowBanners === null)
                        this._savedShowBanners = this._notifications.get_boolean('show-banners');
                    if (this._notifications.get_boolean('show-banners'))
                        this._notifications.set_boolean('show-banners', false);
                } else {
                    this._restoreShowBanners();
                }
            } catch (e) {
                logError(e, 'bors-shell: focus mode notifications update failed');
            }
        }

        try {
            this._onChanged?.(next);
        } catch (e) {
            logError(e, 'bors-shell: focus mode onChanged failed');
        }

        if (fromToggle && turnedOn && this._getBool('focus-start-timer', false)) {
            try {
                this._onStartTimer?.();
            } catch (e) {
                logError(e, 'bors-shell: focus mode onStartTimer failed');
            }
        }
    }

    _restoreShowBanners() {
        if (this._savedShowBanners === null || !this._notifications)
            return;
        try {
            if (this._notifications.get_boolean('show-banners') !== this._savedShowBanners)
                this._notifications.set_boolean('show-banners', this._savedShowBanners);
        } catch (_e) {
            // ignore
        }
        this._savedShowBanners = null;
    }

    destroy() {
        this._destroyed = true;
        this._restoreShowBanners();
        for (const id of this._signals) {
            try {
                this._settings?.disconnect(id);
            } catch (_e) {
                // ignore
            }
        }
        this._signals = [];
        this._notifications = null;
        this._onChanged = null;
        this._onStartTimer = null;
        this._settings = null;
    }
}
