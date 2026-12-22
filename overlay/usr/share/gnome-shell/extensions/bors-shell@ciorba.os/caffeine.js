// SPDX-License-Identifier: GPL-2.0-or-later
// SPDX-FileCopyrightText: 2026 mateimmo14
import Gio from 'gi://Gio';
import GLib from 'gi://GLib';

import {AWAKE_INHIBIT_FLAGS, awakeInhibitorLabels, caffeineUntil, isCaffeineExpired, caffeineRemainingRo} from './caffeine-logic.js';

const SESSION_BUS_NAME = 'org.gnome.SessionManager';
const SESSION_OBJ_PATH = '/org/gnome/SessionManager';
const SESSION_IFACE = 'org.gnome.SessionManager';
const POLL_EXPIRY_SECONDS = 15;

function callSession(path, iface, method, replyType, cancellable) {
    return new Promise((resolve, reject) => {
        Gio.DBus.session.call(
            SESSION_BUS_NAME, path, iface, method, null, new GLib.VariantType(replyType),
            Gio.DBusCallFlags.NONE, 1500, cancellable,
            (bus, result) => {
                try {
                    const [value] = bus.call_finish(result).deepUnpack();
                    resolve(value);
                } catch (e) {
                    reject(e);
                }
            }
        );
    });
}

export async function listAwakeInhibitors(cancellable) {
    const paths = await callSession(SESSION_OBJ_PATH, SESSION_IFACE, 'GetInhibitors', '(ao)', cancellable);
    const inhibitors = await Promise.allSettled(paths.map(async path => {
        const call = (method, type) => callSession(path, `${SESSION_IFACE}.Inhibitor`, method, type, cancellable);
        const flags = await call('GetFlags', '(u)');
        if (!(flags & AWAKE_INHIBIT_FLAGS))
            return [];
        const [appId, reason] = await Promise.all([call('GetAppId', '(s)'), call('GetReason', '(s)')]);
        return [{appId, reason, flags}];
    }));
    // An app can release its inhibitor between listing and inspecting it.
    const active = inhibitors.flatMap(result => result.status === 'fulfilled' ? result.value : []);
    return awakeInhibitorLabels(active, appId => {
        const desktopId = appId.endsWith('.desktop') ? appId : `${appId}.desktop`;
        return appId && Gio.DesktopAppInfo.new(desktopId)?.get_display_name();
    });
}

export class CaffeineController {
    constructor(settings, onChange = null) {
        this._settings = settings;
        this._onChange = onChange;
        this._destroyed = false;
        this._active = false;
        this._untilSec = 0;
        this._cookie = null;
        this._inhibitPending = false;
        this._generation = 0;
        this._pollTimer = 0;
        this._signals = [];

        if (this._settings) {
            for (const key of ['caffeine-enabled', 'caffeine-until']) {
                if (this._hasKey(key)) {
                    this._signals.push(this._settings.connect(`changed::${key}`, () => {
                        this._syncFromSettings();
                    }));
                }
            }
        }

        this._syncFromSettings();
    }

    _hasKey(key) {
        try {
            return Boolean(this._settings?.settings_schema?.has_key(key));
        } catch (_e) {
            return false;
        }
    }

    _nowSec() {
        return Math.floor(GLib.get_real_time() / GLib.USEC_PER_SEC);
    }

    _readEnabled() {
        try {
            if (this._hasKey('caffeine-enabled'))
                return this._settings.get_boolean('caffeine-enabled');
        } catch (_e) {
            // fall through
        }
        return this._active;
    }

    _writeEnabled(value) {
        try {
            if (this._hasKey('caffeine-enabled') && this._settings.get_boolean('caffeine-enabled') !== value)
                this._settings.set_boolean('caffeine-enabled', value);
        } catch (_e) {
            // ignore
        }
    }

    _readUntil() {
        try {
            if (this._hasKey('caffeine-until'))
                return Number(this._settings.get_value('caffeine-until').unpack()) || 0;
        } catch (_e) {
            // fall through
        }
        return this._untilSec;
    }

    _writeUntil(untilSec) {
        const val = Number.isFinite(untilSec) ? Math.max(0, Math.floor(untilSec)) : 0;
        this._untilSec = val;
        try {
            if (this._hasKey('caffeine-until')) {
                const type = this._settings.get_value('caffeine-until').get_type_string();
                const current = Number(this._settings.get_value('caffeine-until').unpack()) || 0;
                if (current !== val)
                    this._settings.set_value('caffeine-until', new GLib.Variant(type, val));
            }
        } catch (_e) {
            // ignore
        }
    }

    isActive() {
        return Boolean(this._active);
    }

    setDuration(minutes) {
        if (this._destroyed)
            return;
        const until = caffeineUntil(minutes, this._nowSec());
        this._writeUntil(until);
        this._writeEnabled(true);
        this._applyState(true, until);
    }

    remainingLabel() {
        if (!this.isActive())
            return '';
        return caffeineRemainingRo(this._untilSec, this._nowSec());
    }

    _syncFromSettings() {
        if (this._destroyed)
            return;
        const enabled = this._readEnabled();
        const until = this._readUntil();
        if (enabled && until > 0 && isCaffeineExpired(until, this._nowSec())) {
            this._writeUntil(0);
            this._writeEnabled(false);
            this._applyState(false, 0);
            return;
        }
        this._applyState(enabled, enabled ? until : 0);
    }

    _applyState(active, untilSec) {
        const prevActive = this._active;
        const prevUntil = this._untilSec;
        this._active = Boolean(active);
        this._untilSec = this._active ? Math.max(0, Math.floor(untilSec || 0)) : 0;

        if (this._active) {
            this._inhibit();
            this._ensurePollTimer();
        } else {
            this._stopPollTimer();
            this._uninhibit();
            if (this._readUntil() !== 0)
                this._writeUntil(0);
        }

        if (prevActive !== this._active || prevUntil !== this._untilSec) {
            try {
                this._onChange?.(this._active);
            } catch (e) {
                logError(e, 'bors-shell: caffeine onChange failed');
            }
        }
    }

    _ensurePollTimer() {
        if (this._untilSec <= 0) {
            this._stopPollTimer();
            return;
        }
        if (this._pollTimer)
            return;
        this._pollTimer = GLib.timeout_add_seconds(GLib.PRIORITY_DEFAULT, POLL_EXPIRY_SECONDS, () => {
            if (this._destroyed || !this._active || this._untilSec <= 0) {
                this._pollTimer = 0;
                return GLib.SOURCE_REMOVE;
            }
            if (isCaffeineExpired(this._untilSec, this._nowSec())) {
                this._pollTimer = 0;
                this._writeUntil(0);
                this._writeEnabled(false);
                this._applyState(false, 0);
                return GLib.SOURCE_REMOVE;
            }
            return GLib.SOURCE_CONTINUE;
        });
    }

    _stopPollTimer() {
        if (this._pollTimer) {
            GLib.Source.remove(this._pollTimer);
            this._pollTimer = 0;
        }
    }

    _inhibit() {
        if (this._destroyed || !this._active || this._cookie !== null || this._inhibitPending)
            return;
        this._inhibitPending = true;
        const gen = this._generation;
        try {
            Gio.DBus.session.call(
                SESSION_BUS_NAME,
                SESSION_OBJ_PATH,
                SESSION_IFACE,
                'Inhibit',
                new GLib.Variant('(susu)', ['bors-shell@ciorba.os', 0, 'Foc continuu activ', AWAKE_INHIBIT_FLAGS]),
                new GLib.VariantType('(u)'),
                Gio.DBusCallFlags.NONE,
                1500,
                null,
                (bus, result) => {
                    this._inhibitPending = false;
                    let cookie = null;
                    try {
                        [cookie] = bus.call_finish(result).deepUnpack();
                    } catch (_e) {
                        // Safe fallback: SessionManager unavailable; active state still inhibits screensaver.
                        return;
                    }
                    if (this._destroyed || !this._active || gen !== this._generation) {
                        this._callUninhibit(cookie);
                        return;
                    }
                    this._cookie = cookie;
                }
            );
        } catch (_e) {
            this._inhibitPending = false;
        }
    }

    _callUninhibit(cookie) {
        if (cookie === null || cookie === undefined)
            return;
        try {
            Gio.DBus.session.call(
                SESSION_BUS_NAME,
                SESSION_OBJ_PATH,
                SESSION_IFACE,
                'Uninhibit',
                new GLib.Variant('(u)', [cookie]),
                null,
                Gio.DBusCallFlags.NONE,
                1500,
                null,
                (bus, result) => {
                    try {
                        bus.call_finish(result);
                    } catch (_e) {
                        // ignore
                    }
                }
            );
        } catch (_e) {
            // ignore
        }
    }

    _uninhibit() {
        this._generation++;
        const cookie = this._cookie;
        this._cookie = null;
        this._callUninhibit(cookie);
    }

    destroy() {
        this._destroyed = true;
        this._active = false;
        this._stopPollTimer();
        for (const id of this._signals) {
            try {
                this._settings?.disconnect(id);
            } catch (_e) {
                // ignore
            }
        }
        this._signals = [];
        this._uninhibit();
        this._onChange = null;
        this._settings = null;
    }
}
