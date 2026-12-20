// SPDX-License-Identifier: GPL-2.0-or-later
// SPDX-FileCopyrightText: 2026 mateimmo14
import Gio from 'gi://Gio';
import GLib from 'gi://GLib';

const PPD_BUS = 'net.hadess.PowerProfiles';
const PPD_PATH = '/net/hadess/PowerProfiles';
const PPD_IFACE = 'net.hadess.PowerProfiles';
const PROPS_IFACE = 'org.freedesktop.DBus.Properties';

export const PROFILE_LABELS = {
    'power-saver': 'Economic',
    'balanced': 'Echilibrat',
    'performance': 'La foc mare',
};

export class PowerProfileHelper {
    constructor(onChange = null) {
        this._onChange = onChange;
        this._destroyed = false;
        this._profile = null;
        this._profiles = [];
        this._signalId = 0;

        try {
            this._signalId = Gio.DBus.system.signal_subscribe(
                PPD_BUS,
                PROPS_IFACE,
                'PropertiesChanged',
                PPD_PATH,
                null,
                Gio.DBusSignalFlags.NONE,
                (_conn, _sender, _path, _iface, _signal, params) => {
                    this._onPropertiesChanged(params);
                }
            );
        } catch (_e) {
            this._signalId = 0;
        }

        this.refresh();
    }

    refresh() {
        if (this._destroyed)
            return;
        try {
            Gio.DBus.system.call(
                PPD_BUS,
                PPD_PATH,
                PROPS_IFACE,
                'GetAll',
                new GLib.Variant('(s)', [PPD_IFACE]),
                new GLib.VariantType('(a{sv})'),
                Gio.DBusCallFlags.NONE,
                1500,
                null,
                (bus, result) => {
                    if (this._destroyed)
                        return;
                    try {
                        const [props] = bus.call_finish(result).deepUnpack();
                        this._applyProps(props);
                    } catch (_e) {
                        this._profile = null;
                        this._profiles = [];
                    }
                }
            );
        } catch (_e) {
            this._profile = null;
            this._profiles = [];
        }
    }

    _onPropertiesChanged(params) {
        if (this._destroyed || !params)
            return;
        try {
            const [iface, changed] = params.deepUnpack();
            if (iface !== PPD_IFACE || !changed)
                return;
            this._applyProps(changed);
        } catch (_e) {
            // ignore
        }
    }

    _applyProps(props) {
        let changed = false;
        if (props.ActiveProfile !== undefined) {
            const next = typeof props.ActiveProfile === 'string'
                ? props.ActiveProfile
                : props.ActiveProfile?.deepUnpack?.();
            if (typeof next === 'string' && next !== this._profile) {
                this._profile = next;
                changed = true;
            }
        }
        if (props.Profiles !== undefined) {
            const raw = Array.isArray(props.Profiles)
                ? props.Profiles
                : props.Profiles?.deepUnpack?.();
            if (Array.isArray(raw)) {
                const list = raw
                    .map(entry => {
                        const p = entry?.Profile;
                        return typeof p === 'string' ? p : p?.deepUnpack?.();
                    })
                    .filter(p => typeof p === 'string' && p.length > 0);
                if (list.join(',') !== this._profiles.join(',')) {
                    this._profiles = list;
                    changed = true;
                }
            }
        }
        if (changed) {
            try {
                this._onChange?.(this._profile, this._profiles);
            } catch (_e) {
                // ignore
            }
        }
    }

    getProfile() {
        return this._profile;
    }

    listProfiles() {
        return [...this._profiles];
    }

    setProfile(name) {
        if (this._destroyed || typeof name !== 'string' || name.length === 0)
            return false;
        try {
            Gio.DBus.system.call(
                PPD_BUS,
                PPD_PATH,
                PROPS_IFACE,
                'Set',
                new GLib.Variant('(ssv)', [PPD_IFACE, 'ActiveProfile', new GLib.Variant('s', name)]),
                null,
                Gio.DBusCallFlags.NONE,
                1500,
                null,
                (bus, result) => {
                    try {
                        bus.call_finish(result);
                        if (!this._destroyed && this._profile !== name) {
                            this._profile = name;
                            this._onChange?.(this._profile, this._profiles);
                        }
                    } catch (_e) {
                        // non-fatal if daemon missing or profile unsupported
                    }
                }
            );
            return true;
        } catch (_e) {
            return false;
        }
    }

    destroy() {
        this._destroyed = true;
        if (this._signalId) {
            try {
                Gio.DBus.system.signal_unsubscribe(this._signalId);
            } catch (_e) {
                // ignore
            }
            this._signalId = 0;
        }
        this._onChange = null;
    }
}
