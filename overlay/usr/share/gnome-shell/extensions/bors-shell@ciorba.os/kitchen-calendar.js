// SPDX-License-Identifier: GPL-2.0-or-later
// SPDX-FileCopyrightText: 2026 mateimmo14
// Calendarul bucătăriei: a small section in the clock's calendar popup. Rules: calendar-logic.js.
import Shell from 'gi://Shell';
import St from 'gi://St';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import * as Logic from './calendar-logic.js';

const KEY = 'kitchen-calendar-enabled';
const RECIPE_APP = 'os.ciorba.CiorbaZilei.desktop';
const MONTHS = ['ianuarie', 'februarie', 'martie', 'aprilie', 'mai', 'iunie', 'iulie',
    'august', 'septembrie', 'octombrie', 'noiembrie', 'decembrie'];

let warned = false;

function warnOnce(message) {
    if (!warned)
        console.warn(`bors-shell: kitchen calendar: ${message}`);
    warned = true;
}

function wrappingLabel(styleClass) {
    const label = new St.Label({style_class: styleClass, x_expand: true});
    label.clutter_text.line_wrap = true;
    return label;
}

export class KitchenCalendar {
    constructor(settings) {
        this._settings = settings;
        this._section = null;
        this._signals = [];
        this._settingsId = 0;
        if (!settings?.settings_schema.has_key(KEY)) {
            warnOnce(`missing settings key ${KEY}`);
            return;
        }
        this._settingsId = settings.connect(`changed::${KEY}`, () => this._sync());
        this._sync();
    }

    _sync() {
        if (!this._settings.get_boolean(KEY))
            this._remove();
        else if (!this._section)
            this._add();
    }

    _add() {
        // Private members of GNOME Shell 46 js/ui/dateMenu.js and calendar.js.
        const dateMenu = Main.panel.statusArea.dateMenu;
        const calendar = dateMenu?._calendar;
        const displays = dateMenu?._weatherItem?.get_parent();
        if (!(calendar?._selectedDate instanceof Date) || !dateMenu.menu || !displays) {
            warnOnce('the clock menu does not have the expected layout');
            return;
        }

        this._section = new St.BoxLayout({vertical: true, x_expand: true, style_class: 'ciorba-calendar'});
        this._section.add_child(new St.Label({style_class: 'ciorba-calendar-title', text: 'Calendarul bucătăriei'}));
        this._holiday = wrappingLabel('ciorba-calendar-holiday');
        this._nameDay = wrappingLabel('ciorba-calendar-nameday');
        this._fastingLabel = wrappingLabel('ciorba-calendar-fasting-label');
        this._fasting = new St.Button({
            style_class: 'button ciorba-calendar-fasting',
            child: this._fastingLabel,
            x_expand: true,
            can_focus: true,
        });
        this._fasting.connect('clicked', () => this._openRecipe());
        this._next = wrappingLabel('ciorba-calendar-next');
        for (const child of [this._holiday, this._nameDay, this._fasting, this._next])
            this._section.add_child(child);

        const events = dateMenu._eventsItem;
        if (events?.get_parent() === displays)
            displays.insert_child_above(this._section, events);
        else
            displays.add_child(this._section);
        this._section.connect('destroy', () => {
            this._section = null;
        });

        // setDate() emits nothing when the day is unchanged, so also refresh on opening.
        // Our handler runs after the Shell's own, which has already selected today.
        this._signals = [
            [calendar, calendar.connect('selected-date-changed', () => this._update(calendar))],
            [dateMenu.menu, dateMenu.menu.connect('open-state-changed', (_menu, open) => {
                if (open)
                    this._update(calendar);
            })],
        ];
        this._update(calendar);
    }

    _update(calendar) {
        const selected = calendar._selectedDate;
        if (!this._section || !(selected instanceof Date))
            return;
        const date = [selected.getFullYear(), selected.getMonth() + 1, selected.getDate()];
        const now = new Date();
        this._section.visible = Logic.supported(date[0]) && Logic.supported(now.getFullYear() + 1);
        if (!this._section.visible)
            return;

        const holiday = Logic.holidayName(...date);
        this._holiday.text = holiday ? `Zi liberă: ${holiday}` : '';
        this._holiday.visible = Boolean(holiday);

        const nameDay = Logic.nameDay(...date);
        this._nameDay.text = nameDay ? `Onomastică: ${nameDay}` : '';
        this._nameDay.visible = Boolean(nameDay);

        const {kind, reason} = Logic.fasting(...date);
        this._fasting.visible = kind !== 'none';
        if (kind === 'post')
            this._fastingLabel.text = `Zi de post (ortodox): ${reason}`;
        else if (kind === 'branza')
            this._fastingLabel.text = `${reason} (ortodox): fără carne, cu lactate`;

        const next = Logic.nextHoliday(now.getFullYear(), now.getMonth() + 1, now.getDate());
        this._next.text = `Următoarea zi liberă: ${next.name} (${next.day} ${MONTHS[next.month - 1]}), ` +
            `peste ${Logic.daysText(next.inDays)}`;
    }

    _openRecipe() {
        const app = Shell.AppSystem.get_default().lookup_app(RECIPE_APP);
        if (!app)
            return;
        Main.overview.hide();
        Main.panel.closeCalendar();
        app.activate();
    }

    _remove() {
        for (const [object, id] of this._signals)
            object.disconnect(id);
        this._signals = [];
        this._section?.destroy();
        this._section = null;
    }

    destroy() {
        if (this._settingsId)
            this._settings.disconnect(this._settingsId);
        this._settingsId = 0;
        this._remove();
    }
}
