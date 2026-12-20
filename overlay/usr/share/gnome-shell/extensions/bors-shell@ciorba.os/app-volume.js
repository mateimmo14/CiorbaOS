// SPDX-License-Identifier: GPL-2.0-or-later
// SPDX-FileCopyrightText: 2026 mateimmo14
import Clutter from 'gi://Clutter';
import GObject from 'gi://GObject';
import St from 'gi://St';

import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import * as PopupMenu from 'resource:///org/gnome/shell/ui/popupMenu.js';
import * as QuickSettings from 'resource:///org/gnome/shell/ui/quickSettings.js';
import {Slider} from 'resource:///org/gnome/shell/ui/slider.js';
import * as Volume from 'resource:///org/gnome/shell/ui/status/volume.js';

function streamCountPhrase(n) {
    if (n === 0)
        return 'Nicio aplicație';
    if (n === 1)
        return '1 aplicație';
    const de = (n % 100 === 0 || n % 100 >= 20) ? ' de' : '';
    return `${n}${de} aplicații`;
}

const AppVolumeToggle = GObject.registerClass(
class AppVolumeToggle extends QuickSettings.QuickMenuToggle {
    _init() {
        super._init({
            title: 'Volum pe oale',
            subtitle: 'Nicio aplicație',
            iconName: 'audio-speakers-symbolic',
            toggleMode: false,
        });
        this.menu.setHeader('audio-speakers-symbolic', 'Volum pe oale', 'Aplicații active');
    }
});

export class AppVolumeMixer {
    constructor() {
        this._destroyed = false;
        this._control = null;
        this._controlSignals = [];
        this._streamBindings = [];
        this._indicator = null;
        this._toggle = null;

        try {
            const quickSettings = Main.panel.statusArea?.quickSettings;
            const control = Volume.getMixerControl?.();
            if (!quickSettings?.addExternalIndicator || !control || !QuickSettings?.QuickMenuToggle)
                return;

            this._control = control;
            this._toggle = new AppVolumeToggle();
            this._indicator = new QuickSettings.SystemIndicator();
            this._indicator.quickSettingsItems.push(this._toggle);
            quickSettings.addExternalIndicator(this._indicator);

            for (const signal of ['stream-added', 'stream-removed', 'state-changed']) {
                this._controlSignals.push(
                    this._control.connect(signal, () => this._rebuildStreams())
                );
            }
            this._rebuildStreams();
        } catch (e) {
            logError(e, 'bors-shell: app volume mixer unavailable');
            this.destroy();
        }
    }

    _clearStreamBindings() {
        for (const [obj, id] of this._streamBindings) {
            try {
                obj.disconnect(id);
            } catch (_e) {
                // ignore
            }
        }
        this._streamBindings = [];
    }

    _rebuildStreams() {
        if (this._destroyed || !this._control || !this._toggle)
            return;
        try {
            this._clearStreamBindings();
            this._toggle.menu.removeAll();

            const streams = (this._control.get_sink_inputs?.() ?? []).filter(stream => {
                if (!stream)
                    return false;
                if (stream.is_event_stream)
                    return false;
                return true;
            });

            this._toggle.subtitle = streamCountPhrase(streams.length);

            if (streams.length === 0) {
                this._toggle.menu.addMenuItem(
                    new PopupMenu.PopupMenuItem('Nicio aplicație nu redă sunet', {reactive: false})
                );
                return;
            }

            const maxVol = Math.max(1, this._control.get_vol_max_norm?.() ?? 65536);

            for (const stream of streams) {
                const name = stream.get_name?.() || stream.name ||
                    stream.get_description?.() || stream.description || 'Aplicație';
                const item = new PopupMenu.PopupBaseMenuItem({activate: false});
                const box = new St.BoxLayout({vertical: true, x_expand: true});

                const header = new St.BoxLayout({x_expand: true});
                const iconProps = {
                    style_class: 'popup-menu-icon',
                    y_align: Clutter.ActorAlign.CENTER,
                };
                const gicon = stream.get_gicon?.();
                if (gicon)
                    iconProps.gicon = gicon;
                else
                    iconProps.icon_name = stream.get_icon_name?.() || 'audio-x-generic-symbolic';
                header.add_child(new St.Icon(iconProps));
                header.add_child(new St.Label({
                    text: name,
                    x_expand: true,
                    y_align: Clutter.ActorAlign.CENTER,
                }));

                const initial = Math.min(1, Math.max(0, (stream.volume ?? 0) / maxVol));
                const slider = new Slider(initial);
                let syncing = false;

                slider.connect('notify::value', () => {
                    if (syncing || this._destroyed)
                        return;
                    try {
                        const nextVol = Math.round(Math.min(1, Math.max(0, slider.value)) * maxVol);
                        stream.volume = nextVol;
                        stream.push_volume?.();
                        if (stream.is_muted && nextVol > 0)
                            stream.change_is_muted?.(false);
                    } catch (_e) {
                        // ignore transient stream errors
                    }
                });

                this._streamBindings.push([
                    stream,
                    stream.connect('notify::volume', () => {
                        syncing = true;
                        slider.value = Math.min(1, Math.max(0, (stream.volume ?? 0) / maxVol));
                        syncing = false;
                    }),
                ]);

                box.add_child(header);
                box.add_child(slider);
                item.add_child(box);
                this._toggle.menu.addMenuItem(item);
            }
        } catch (e) {
            logError(e, 'bors-shell: failed to rebuild app volume streams');
        }
    }

    destroy() {
        this._destroyed = true;
        this._clearStreamBindings();
        if (this._control) {
            for (const id of this._controlSignals) {
                try {
                    this._control.disconnect(id);
                } catch (_e) {
                    // ignore
                }
            }
        }
        this._controlSignals = [];
        this._control = null;

        if (this._indicator) {
            for (const item of this._indicator.quickSettingsItems ?? []) {
                try {
                    item.destroy();
                } catch (_e) {
                    // ignore
                }
            }
            try {
                this._indicator.destroy();
            } catch (_e) {
                // ignore
            }
            this._indicator = null;
        }
        this._toggle = null;
    }
}
