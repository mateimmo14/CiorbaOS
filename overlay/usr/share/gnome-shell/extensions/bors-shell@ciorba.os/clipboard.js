// SPDX-License-Identifier: GPL-2.0-or-later
// SPDX-FileCopyrightText: 2026 mateimmo14
import Clutter from 'gi://Clutter';
import Meta from 'gi://Meta';
import Shell from 'gi://Shell';
import St from 'gi://St';

import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import * as PanelMenu from 'resource:///org/gnome/shell/ui/panelMenu.js';
import * as PopupMenu from 'resource:///org/gnome/shell/ui/popupMenu.js';

import {addEntry, formatPreview, isSensitiveApp} from './clipboard-logic.js';

const KEYBINDING_NAME = 'bors-clipboard';

export class ClipboardManager {
    constructor(settings) {
        this._settings = settings;
        this._destroyed = false;
        this._paused = false;
        this._entries = [];
        this._lastText = '';
        this._signals = [];
        this._keybindingAdded = false;
        this._selectionId = 0;

        this._clipboard = St.Clipboard.get_default();
        this._button = new PanelMenu.Button(0.5, 'Tava (istoric clipboard)');
        this._button.accessible_name = 'Tava (istoric clipboard)';
        this._button.add_child(new St.Icon({
            icon_name: 'edit-paste-symbolic',
            style_class: 'system-status-icon',
        }));

        this._pauseItem = new PopupMenu.PopupSwitchMenuItem('Pauză istoric', false);
        this._pauseItem.connect('toggled', (_item, state) => {
            this._paused = Boolean(state);
        });
        this._button.menu.addMenuItem(this._pauseItem);
        this._button.menu.addMenuItem(new PopupMenu.PopupSeparatorMenuItem());

        this._entriesSection = new PopupMenu.PopupMenuSection();
        this._button.menu.addMenuItem(this._entriesSection);

        this._button.menu.addMenuItem(new PopupMenu.PopupSeparatorMenuItem());
        this._button.menu.addAction('Golește istoricul', () => this.clear());

        this._menuSignalId = this._button.menu.connect('open-state-changed', (_menu, open) => {
            if (!open)
                this._updateVisibility();
        });

        Main.panel.addToStatusArea('ciorba-clipboard', this._button, 0, 'right');

        if (this._settings) {
            for (const key of ['clipboard-history-enabled', 'show-clipboard-panel']) {
                if (this._hasKey(key)) {
                    this._signals.push(this._settings.connect(`changed::${key}`, () => {
                        this._updateVisibility();
                        if (!this._isEnabled())
                            this._lastText = '';
                    }));
                }
            }
            if (this._hasKey(KEYBINDING_NAME)) {
                try {
                    Main.wm.addKeybinding(
                        KEYBINDING_NAME,
                        this._settings,
                        Meta.KeyBindingFlags.NONE,
                        Shell.ActionMode.NORMAL | Shell.ActionMode.OVERVIEW,
                        () => this._openFromShortcut()
                    );
                    this._keybindingAdded = true;
                } catch (e) {
                    logError(e, 'bors-shell: could not register clipboard keybinding');
                }
            }
        }

        this._rebuildMenu();
        this._updateVisibility();
        // Mutter announces every new clipboard owner, so there is nothing to poll.
        this._selection = global.display.get_selection();
        this._selectionId = this._selection.connect('owner-changed', (_selection, type) => {
            if (type === Meta.SelectionType.SELECTION_CLIPBOARD)
                this._readClipboard();
        });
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

    _isEnabled() {
        return this._getBool('clipboard-history-enabled', true);
    }

    _updateVisibility() {
        if (!this._button)
            return;
        const enabled = this._isEnabled();
        const showPanel = this._getBool('show-clipboard-panel', true);
        this._button.visible = enabled && showPanel;
    }

    _openFromShortcut() {
        if (!this._button || !this._isEnabled())
            return;
        if (!this._button.visible)
            this._button.visible = true;
        this._button.menu.toggle();
    }

    _focusedWmClass() {
        try {
            const win = global.display?.get_focus_window?.() ?? global.display?.focus_window;
            return win?.get_wm_class?.() ?? '';
        } catch (_e) {
            return '';
        }
    }

    _readClipboard() {
        if (this._destroyed || this._paused || !this._isEnabled())
            return;
        const sensitive = isSensitiveApp(this._focusedWmClass());
        try {
            this._clipboard.get_text(St.ClipboardType.CLIPBOARD, (_clipboard, text) => {
                if (this._destroyed || this._paused || !this._isEnabled())
                    return;
                if (typeof text !== 'string' || text.trim().length === 0)
                    return;
                if (text === this._lastText)
                    return;
                this._lastText = text;
                // Not recorded. Remembered as last seen: if the password manager quits, Mutter takes over
                // the clipboard and announces the same text again, with another window focused.
                if (sensitive || isSensitiveApp(this._focusedWmClass()))
                    return;
                this._entries = addEntry(this._entries, text);
                this._rebuildMenu();
            });
        } catch (e) {
            logError(e, 'bors-shell: clipboard read failed');
        }
    }

    _rebuildMenu() {
        if (!this._entriesSection)
            return;
        this._entriesSection.removeAll();
        if (this._entries.length === 0) {
            const emptyItem = new PopupMenu.PopupMenuItem('Istoricul este gol', {reactive: false});
            this._entriesSection.addMenuItem(emptyItem);
            return;
        }
        for (const entry of this._entries) {
            const label = formatPreview(entry);
            const item = new PopupMenu.PopupMenuItem(label || '(text)');
            item.label.y_align = Clutter.ActorAlign.CENTER;
            item.connect('activate', () => {
                this._lastText = entry;
                try {
                    this._clipboard.set_text(St.ClipboardType.CLIPBOARD, entry);
                } catch (e) {
                    logError(e, 'bors-shell: clipboard copy failed');
                }
            });
            this._entriesSection.addMenuItem(item);
        }
    }

    clear() {
        this._entries = [];
        this._lastText = '';
        this._rebuildMenu();
    }

    destroy() {
        this._destroyed = true;
        if (this._selectionId) {
            this._selection.disconnect(this._selectionId);
            this._selectionId = 0;
        }
        this._selection = null;
        if (this._keybindingAdded) {
            try {
                Main.wm.removeKeybinding(KEYBINDING_NAME);
            } catch (_e) {
                // ignore
            }
            this._keybindingAdded = false;
        }
        for (const id of this._signals) {
            try {
                this._settings?.disconnect(id);
            } catch (_e) {
                // ignore
            }
        }
        this._signals = [];
        if (this._button) {
            if (this._menuSignalId) {
                try {
                    this._button.menu.disconnect(this._menuSignalId);
                } catch (_e) {
                    // ignore
                }
                this._menuSignalId = 0;
            }
            this._button.destroy();
            this._button = null;
        }
        this._entriesSection = null;
        this._pauseItem = null;
        this._clipboard = null;
        this._settings = null;
    }
}
