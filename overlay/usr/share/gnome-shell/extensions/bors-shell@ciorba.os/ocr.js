// SPDX-License-Identifier: GPL-2.0-or-later
// SPDX-FileCopyrightText: 2026 mateimmo14
// "Citește eticheta": select an area of the screen and get its text in the clipboard. Offline (Tesseract);
// the picture stays in memory and the recognised text is never logged.

import Gio from 'gi://Gio';
import GLib from 'gi://GLib';
import Shell from 'gi://Shell';
import St from 'gi://St';

import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import {SelectArea} from 'resource:///org/gnome/shell/ui/screenshot.js';

import {chooseLanguages, cleanText, preview, selectionTooSmall} from './ocr-logic.js';

Gio._promisify(Shell.Screenshot.prototype, 'screenshot_area');
Gio._promisify(Gio.Subprocess.prototype, 'communicate_async');

const TITLE = 'Citește eticheta';
const START_DELAY_MS = 200;     // lets the menu that started us close first
const OCR_TIMEOUT_S = 20;
// Automatic layout first; it can find nothing in a single short line, so then read it as one block.
const PAGE_MODES = ['3', '6'];

export class LabelReader {
    constructor() {
        this._cancellable = new Gio.Cancellable();
        this._running = false;
        this._destroyed = false;
        this._selector = null;
        this._process = null;
        this._startId = 0;
        this._timeoutId = 0;
        this._timedOut = false;
    }

    read() {
        if (this._running || this._destroyed)
            return;
        this._running = true;
        this._run()
            .catch(e => {
                if (this._destroyed)
                    return;
                console.warn(`${TITLE}: ${e.message}`);
                Main.notify(TITLE, 'Textul nu a putut fi citit. Încearcă o zonă mai mare.');
            })
            .finally(() => {
                this._running = false;
            });
    }

    async _run() {
        const tesseract = GLib.find_program_in_path('tesseract');
        if (!tesseract) {
            Main.notify(TITLE, 'Instalează pachetul tesseract-ocr din Ciorba Store.');
            return;
        }

        const area = await this._selectArea();
        if (this._destroyed || !area || selectionTooSmall(area.width, area.height))
            return;

        const png = await this._capture(area);
        if (this._destroyed)
            return;

        const text = await this._recognise(tesseract, png);
        if (this._destroyed)
            return;

        if (text === null) {
            Main.notify(TITLE, 'Lipsesc datele de limbă. Instalează pachetele tesseract-ocr-ron și tesseract-ocr-eng.');
        } else if (!text) {
            Main.notify(TITLE, 'Nu am găsit text în zona aleasă.');
        } else {
            St.Clipboard.get_default().set_text(St.ClipboardType.CLIPBOARD, text);
            Main.notify(TITLE, `Textul a fost copiat.\n${preview(text)}`);
        }
    }

    // Stage coordinates of the selection, or null when the user cancelled with Esc.
    async _selectArea() {
        await new Promise(resolve => {
            this._startId = GLib.timeout_add(GLib.PRIORITY_DEFAULT, START_DELAY_MS, () => {
                this._startId = 0;
                resolve();
                return GLib.SOURCE_REMOVE;
            });
        });

        const selector = new SelectArea();
        // SelectArea only sets the end point on motion, so a plain click would select from (0, 0).
        selector.connect('button-press-event', (_actor, event) => {
            const [x, y] = event.get_coords();
            selector._lastX = Math.floor(x);
            selector._lastY = Math.floor(y);
            return false;
        });

        this._selector = selector;
        try {
            // It removes itself, and is fully transparent by the time this returns.
            return await selector.selectAsync();
        } finally {
            this._selector = null;
        }
    }

    // PNG bytes of the area. Stage coordinates need no scaling here; the picture has the screen's real pixels.
    async _capture({x, y, width, height}) {
        const stream = Gio.MemoryOutputStream.new_resizable();
        await new Shell.Screenshot().screenshot_area(x, y, width, height, stream);
        stream.close(null);
        const png = stream.steal_as_bytes();
        if (png.get_size() === 0)
            throw new Error('empty screenshot');
        return png;
    }

    // Cleaned text ('' if there is none), or null without Romanian and English language data.
    async _recognise(tesseract, png) {
        this._timedOut = false;
        this._timeoutId = GLib.timeout_add_seconds(GLib.PRIORITY_DEFAULT, OCR_TIMEOUT_S, () => {
            this._timeoutId = 0;
            this._timedOut = true;
            this._process?.force_exit();
            return GLib.SOURCE_REMOVE;
        });

        try {
            // STDERR_MERGE: older Tesseract versions print the list on stderr.
            const languages = chooseLanguages(await this._spawn(
                [tesseract, '--list-langs'], null, Gio.SubprocessFlags.STDERR_MERGE));
            if (!languages)
                return null;

            for (const mode of PAGE_MODES) {
                const text = cleanText(await this._spawn(
                    [tesseract, 'stdin', 'stdout', '-l', languages, '--psm', mode],
                    png, Gio.SubprocessFlags.STDERR_SILENCE));
                if (text)
                    return text;
            }
            return '';
        } finally {
            this._removeTimeout();
        }
    }

    // Runs a command and returns its standard output.
    async _spawn(argv, input, flags) {
        if (this._destroyed || this._timedOut)
            throw new Error('stopped');

        const stdin = input ? Gio.SubprocessFlags.STDIN_PIPE : Gio.SubprocessFlags.NONE;
        const process = Gio.Subprocess.new(argv, stdin | Gio.SubprocessFlags.STDOUT_PIPE | flags);
        this._process = process;
        try {
            const [stdout] = await process.communicate_async(input, this._cancellable);
            if (this._timedOut)
                throw new Error('tesseract timed out');
            if (!process.get_successful())
                throw new Error('tesseract failed');
            const data = stdout?.get_data();
            return data ? new TextDecoder().decode(data) : '';
        } finally {
            this._process = null;
        }
    }

    _removeTimeout() {
        if (this._timeoutId)
            GLib.source_remove(this._timeoutId);
        this._timeoutId = 0;
    }

    destroy() {
        this._destroyed = true;
        if (this._startId)
            GLib.source_remove(this._startId);
        this._startId = 0;
        this._removeTimeout();
        // SelectArea has no cancel method; dropping its grab is what Esc does.
        this._selector?._grabHelper.ungrab();
        this._selector = null;
        this._cancellable.cancel();
        this._process?.force_exit();
        this._process = null;
    }
}
