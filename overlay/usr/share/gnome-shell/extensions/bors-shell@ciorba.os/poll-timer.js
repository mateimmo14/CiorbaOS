// SPDX-License-Identifier: GPL-2.0-or-later
// SPDX-FileCopyrightText: 2026 mateimmo14
// A repeating timer whose interval can change while it runs (intervals: pollInterval in layout-logic.js).
import GLib from 'gi://GLib';

export class PollTimer {
    constructor(callback) {
        this._callback = callback;
        this._id = 0;
        this._seconds = 0;
    }

    // 0 stops the timer. Asking for the current interval again does not restart the countdown.
    set(seconds) {
        if (seconds === this._seconds)
            return;
        this.stop();
        if (!seconds)
            return;
        this._seconds = seconds;
        this._id = GLib.timeout_add_seconds(GLib.PRIORITY_DEFAULT, seconds, () => {
            try {
                this._callback();
            } catch (e) {
                logError(e, 'bors-shell: periodic check failed');
            }
            return GLib.SOURCE_CONTINUE;
        });
    }

    stop() {
        if (this._id)
            GLib.source_remove(this._id);
        this._id = 0;
        this._seconds = 0;
    }
}
