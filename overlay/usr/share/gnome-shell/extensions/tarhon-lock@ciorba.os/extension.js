// SPDX-License-Identifier: GPL-2.0-or-later
// SPDX-FileCopyrightText: 2026 mateimmo14
import Clutter from 'gi://Clutter';
import GLib from 'gi://GLib';
import St from 'gi://St';

import {Extension} from 'resource:///org/gnome/shell/extensions/extension.js';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';

function readLockStatusText() {
    try {
        const runtimeDir = GLib.get_user_runtime_dir();
        if (!runtimeDir)
            return '';
        const path = GLib.build_filenamev([runtimeDir, 'ciorba', 'lock-status.json']);
        if (!GLib.file_test(path, GLib.FileTest.IS_REGULAR))
            return '';
        const [ok, bytes] = GLib.file_get_contents(path);
        if (!ok)
            return '';
        const data = JSON.parse(new TextDecoder().decode(bytes));
        if (!data || typeof data !== 'object')
            return '';

        const parts = [];
        if (typeof data.weather === 'string' && data.weather.trim().length > 0)
            parts.push(data.weather.trim());

        let radio = '';
        if (typeof data.radio === 'string') {
            radio = data.radio.trim();
        } else if (data.radio && typeof data.radio === 'object' && data.radio.playing !== false) {
            const fields = [
                data.radio.station || data.radio.name || data.radio.label,
                data.radio.title || data.radio.track,
            ].filter(v => typeof v === 'string' && v.trim().length > 0).map(v => v.trim());
            radio = fields.join(' · ');
        }
        if (radio.length > 0)
            parts.push(`♪ ${radio}`);

        return parts.join('   ·   ');
    } catch (_e) {
        return '';
    }
}

export default class TarhonLock extends Extension {
    enable() {
        this._pill = null;
        this._pillDestroyId = 0;
        this._signals = [];
        this._retryTimer = 0;

        try {
            if (Main.screenShield?.connect) {
                this._signals.push([
                    Main.screenShield,
                    Main.screenShield.connect('lock-screen-shown', () => this._syncPill()),
                ]);
                this._signals.push([
                    Main.screenShield,
                    Main.screenShield.connect('active-changed', () => this._syncPill()),
                ]);
            }
        } catch (_e) {
            // ignore
        }
        try {
            if (Main.sessionMode?.connect) {
                this._signals.push([
                    Main.sessionMode,
                    Main.sessionMode.connect('updated', () => this._syncPill()),
                ]);
            }
        } catch (_e) {
            // ignore
        }

        this._syncPill();
    }

    _syncPill() {
        this._clearRetry();
        try {
            const dialog = Main.screenShield?._dialog;
            if (!dialog) {
                this._removePill();
                if (Main.sessionMode?.isLocked)
                    this._scheduleRetry();
                return;
            }
            const container = dialog._clock ?? dialog._promptBox ?? null;
            if (!container) {
                this._removePill();
                return;
            }
            const text = readLockStatusText();
            if (!text) {
                this._removePill();
                return;
            }
            this._removePill();
            const pill = new St.BoxLayout({
                style_class: 'tarhon-lock-pill',
                x_align: Clutter.ActorAlign.CENTER,
            });
            const label = new St.Label({
                text,
                style_class: 'tarhon-lock-pill-text',
                y_align: Clutter.ActorAlign.CENTER,
            });
            pill.add_child(label);
            this._pillDestroyId = pill.connect('destroy', () => {
                if (this._pill === pill) {
                    this._pill = null;
                    this._pillDestroyId = 0;
                }
            });
            container.add_child(pill);
            this._pill = pill;
        } catch (_e) {
            this._removePill();
        }
    }

    _scheduleRetry() {
        let tries = 0;
        this._retryTimer = GLib.timeout_add(GLib.PRIORITY_DEFAULT, 150, () => {
            if (++tries > 10 || Main.screenShield?._dialog || !Main.sessionMode?.isLocked) {
                this._retryTimer = 0;
                if (Main.screenShield?._dialog)
                    this._syncPill();
                return GLib.SOURCE_REMOVE;
            }
            return GLib.SOURCE_CONTINUE;
        });
    }

    _clearRetry() {
        if (this._retryTimer) {
            GLib.Source.remove(this._retryTimer);
            this._retryTimer = 0;
        }
    }

    _removePill() {
        const pill = this._pill;
        this._pill = null;
        if (!pill)
            return;
        if (this._pillDestroyId) {
            try {
                pill.disconnect(this._pillDestroyId);
            } catch (_e) {
                // ignore
            }
            this._pillDestroyId = 0;
        }
        try {
            pill.destroy();
        } catch (_e) {
            // ignore
        }
    }

    disable() {
        this._clearRetry();
        this._removePill();
        for (const [obj, id] of this._signals ?? []) {
            try {
                obj.disconnect(id);
            } catch (_e) {
                // ignore
            }
        }
        this._signals = [];
    }
}
