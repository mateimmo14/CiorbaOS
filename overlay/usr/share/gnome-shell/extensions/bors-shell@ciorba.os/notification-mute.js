// SPDX-License-Identifier: GPL-2.0-or-later
// SPDX-FileCopyrightText: 2026 mateimmo14

import Clutter from 'gi://Clutter';
import GLib from 'gi://GLib';
import St from 'gi://St';

import {InjectionManager} from 'resource:///org/gnome/shell/extensions/extension.js';
import * as Calendar from 'resource:///org/gnome/shell/ui/calendar.js';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import * as MessageTray from 'resource:///org/gnome/shell/ui/messageTray.js';

import {activeNotificationMutes, isNotificationMuted, toggleNotificationMute} from './notification-mute-logic.js';

const SETTINGS_KEY = 'notification-muted-apps';

function nowSeconds() {
    return Math.floor(GLib.get_real_time() / GLib.USEC_PER_SEC);
}

function appIdFor(notification) {
    const policy = notification?.source?.policy;
    return policy instanceof MessageTray.NotificationApplicationPolicy ? policy.id : null;
}

export class NotificationMute {
    constructor(settings) {
        this._settings = settings?.settings_schema.has_key(SETTINGS_KEY) ? settings : null;
        const saved = this._settings?.get_value(SETTINGS_KEY).deepUnpack() ?? {};
        this._deadlines = new Map(Object.entries(saved));
        this._notifications = new Map();
        this._actionApps = new WeakMap();
        this._buttons = new Map();
        this._expiry = 0;
        this._injections = new InjectionManager();
        try {
            this._install();
            for (const source of Main.messageTray.getSources()) {
                for (const notification of source.notifications)
                    this._addAction(notification);
            }
            this._updateDeadlines();
        } catch (e) {
            this.destroy();
            throw e;
        }
    }

    _install() {
        const mute = this;
        this._injections.overrideMethod(MessageTray.Source.prototype, 'addNotification', original => function (notification) {
            mute._addAction(notification);
            return original.call(this, notification);
        });
        this._injections.overrideMethod(Calendar.NotificationMessage.prototype, '_addAction', original => function (action) {
            const appId = mute._actionApps.get(action);
            if (appId)
                mute._addButton(this, action, appId);
            else
                original.call(this, action);
        });
        // Inspect the queue itself so this applies to existing sources and queued banners.
        // The source still adds the notification to GNOME's history as usual.
        this._injections.overrideMethod(MessageTray.MessageTray.prototype, '_updateState', original => function () {
            if (mute._deadlines.size > 0 && !this._updatingState) {
                const now = nowSeconds();
                const queue = this._notificationQueue.filter(notification =>
                    !isNotificationMuted(mute._deadlines, appIdFor(notification), now));
                if (queue.length !== this._notificationQueue.length) {
                    this._notificationQueue = queue;
                    this.emit('queue-changed');
                }
            }
            return original.call(this);
        });
        this._injections.overrideMethod(MessageTray.Notification.prototype, 'playSound', original => function () {
            if (!isNotificationMuted(mute._deadlines, appIdFor(this), nowSeconds()))
                return original.call(this);
        });
    }

    _addAction(notification) {
        const appId = appIdFor(notification);
        if (!appId)
            return;

        let entry = this._notifications.get(notification);
        if (!entry) {
            const action = new MessageTray.Action('Fără ceapă', () => this._toggle(appId, notification.source.title));
            const destroyId = notification.connect('destroy', () => this._notifications.delete(notification));
            entry = {action, destroyId};
            this._notifications.set(notification, entry);
            this._actionApps.set(action, appId);
        }
        // The freedesktop daemon can replace a notification's own actions in place.
        if (!notification.actions.includes(entry.action)) {
            notification.actions.push(entry.action);
            notification.emit('action-added', entry.action);
        }
    }

    _addButton(message, action, appId) {
        // Keep all of the app's action slots available. The Shell already removes
        // actors in this map when the corresponding action is removed.
        const button = new St.Button({
            style_class: 'message-close-button',
            y_align: Clutter.ActorAlign.CENTER,
            can_focus: true,
        });
        message._header.insert_child_below(button, message._header.closeButton);
        message._actions.set(action, button);
        this._buttons.set(button, appId);
        button.connect('destroy', () => this._buttons.delete(button));
        button.connect('clicked', () => action.activate());
        this._syncButton(button, appId, nowSeconds());
    }

    _syncButton(button, appId, now) {
        const muted = isNotificationMuted(this._deadlines, appId, now);
        button.label = muted ? 'Reia alertele' : 'Fără ceapă';
        button.accessible_name = muted
            ? 'Pornește notificările aplicației'
            : 'Fără ceapă: oprește notificările aplicației timp de o oră';
    }

    _toggle(appId, title) {
        const muted = toggleNotificationMute(this._deadlines, appId, nowSeconds());
        this._saveDeadlines();
        this._updateDeadlines();
        if (muted && appIdFor(Main.messageTray._notification) === appId)
            Main.messageTray._expireNotification();
        Main.messageTray._updateState();
        Main.notify('Fără ceapă', muted
            ? `${title}: bannerele și sunetele sunt oprite timp de o oră.`
            : `${title}: notificările sunt pornite din nou.`);
    }

    _saveDeadlines() {
        this._settings?.set_value(SETTINGS_KEY, new GLib.Variant('a{sx}', Object.fromEntries(this._deadlines)));
    }

    _updateDeadlines() {
        if (this._expiry) {
            GLib.Source.remove(this._expiry);
            this._expiry = 0;
        }
        const now = nowSeconds();
        const active = activeNotificationMutes(this._deadlines, now);
        if (active.size !== this._deadlines.size) {
            this._deadlines = active;
            this._saveDeadlines();
        }
        for (const [button, appId] of this._buttons)
            this._syncButton(button, appId, now);
        if (active.size > 0) {
            const wait = Math.max(1, Math.min(60, Math.min(...active.values()) - now));
            this._expiry = GLib.timeout_add_seconds(GLib.PRIORITY_DEFAULT, wait, () => {
                this._expiry = 0;
                this._updateDeadlines();
                return GLib.SOURCE_REMOVE;
            });
        }
    }

    destroy() {
        if (this._expiry)
            GLib.Source.remove(this._expiry);
        this._injections.clear();
        for (const [notification, {action, destroyId}] of this._notifications) {
            notification.disconnect(destroyId);
            const index = notification.actions.indexOf(action);
            if (index >= 0) {
                notification.actions.splice(index, 1);
                notification.emit('action-removed', action);
            }
        }
        this._notifications.clear();
        this._buttons.clear();
    }
}
