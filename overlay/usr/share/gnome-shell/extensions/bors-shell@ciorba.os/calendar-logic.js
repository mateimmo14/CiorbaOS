// SPDX-License-Identifier: GPL-2.0-or-later
// SPDX-FileCopyrightText: 2026 mateimmo14
// Romanian holidays, name days and Orthodox fasting days. Pure: civil (year, month 1-12, day)
// in, UTC day numbers inside, so time zones cannot shift a date. Valid for 1900-2099.
// The fasting part is mirrored in usr/lib/ciorba/ciorba_calendar.py (tests/calendar-test.py).
//
// Sources:
//   Legal holidays, Codul muncii art. 139 (as amended by Legea 52/2023):
//     https://www.rubinian.com/codul-muncii-titlul-3-capitolul-2-sectiunea-3-articolul-139
//   One-day fasts and weeks without Wednesday/Friday fasting:
//     https://www.crestinortodox.ro/liturgica/post/posturi-o-singura-70780.html
//     https://calendarulortodox.ro/posturi
//   Apostles' Fast lasts at least 7 days (BOR Synod 5721/2015), starting on Pentecost
//   Monday at the earliest (2024: 24-28 June):
//     https://theodosie.ro/2019/06/23/durata-postului-sfintilor-apostoli/
//     https://alba24.ro/postul-sfintilor-petru-si-pavel-2024-zilele-cu-dezlegare-la-ulei-si-vin-traditii-si-obiceiuri-de-sanpetru-1036098.html
//   St George moves to Easter Monday when 23 April is in Holy Week or on Easter:
//     https://radiorenasterea.ro/de-ce-nu-il-sarbatorim-anul-acesta-in-23-aprilie-pe-sf-m-mc-gheorghe/
//   Name days:
//     https://alba24.ro/zilele-sfintilor-in-2022-in-ce-zi-a-saptamanii-pica-onomastica-ta-in-noul-an-cand-se-sarbatoresc-ioan-petru-pavel-sau-andrei-891435.html
//     https://stirileprotv.ro/divers/cine-a-fost-sfanta-ecaterina-si-ce-nume-se-sarbatoresc-in-aceasta-zi.html

const DAY_MS = 86400000;

export const dayNumber = (year, month, day) => Date.UTC(year, month - 1, day) / DAY_MS;

export function fromDayNumber(number) {
    const date = new Date(number * DAY_MS);
    return {year: date.getUTCFullYear(), month: date.getUTCMonth() + 1, day: date.getUTCDate()};
}

export const supported = year => year >= 1900 && year <= 2099;

// Julian computus; the Julian date is 13 days behind the civil one throughout 1900-2099.
export function easterDay(year) {
    const d = (19 * (year % 19) + 15) % 30;
    const e = (2 * (year % 4) + 4 * (year % 7) - d + 34) % 7;
    const month = Math.floor((d + e + 114) / 31);
    const day = (d + e + 114) % 31 + 1;
    return dayNumber(year, month, day) + 13;
}

const FIXED_HOLIDAYS = [
    [1, 1, 'Anul Nou'],
    [1, 2, 'A doua zi de Anul Nou'],
    [1, 6, 'Boboteaza'],
    [1, 7, 'Soborul Sfântului Ioan Botezătorul'],
    [1, 24, 'Ziua Unirii Principatelor Române'],
    [5, 1, 'Ziua Muncii'],
    [6, 1, 'Ziua Copilului'],
    [8, 15, 'Adormirea Maicii Domnului'],
    [11, 30, 'Sfântul Andrei'],
    [12, 1, 'Ziua Națională a României'],
    [12, 25, 'Crăciunul'],
    [12, 26, 'A doua zi de Crăciun'],
];

// Offsets from Easter Sunday.
const MOVEABLE_HOLIDAYS = [
    [-2, 'Vinerea Mare'],
    [0, 'Paștele'],
    [1, 'A doua zi de Paște'],
    [49, 'Rusaliile'],
    [50, 'A doua zi de Rusalii'],
];

export function publicHolidays(year) {
    const easter = easterDay(year);
    return [
        ...FIXED_HOLIDAYS.map(([month, day, name]) => ({number: dayNumber(year, month, day), name})),
        ...MOVEABLE_HOLIDAYS.map(([offset, name]) => ({number: easter + offset, name})),
    ].sort((a, b) => a.number - b.number);
}

export function holidayName(year, month, day) {
    const number = dayNumber(year, month, day);
    const names = publicHolidays(year).filter(h => h.number === number).map(h => h.name);
    return names.length ? names.join(' · ') : null;
}

// The first legal holiday strictly after the given day.
export function nextHoliday(year, month, day) {
    const number = dayNumber(year, month, day);
    const next = [...publicHolidays(year), ...publicHolidays(year + 1)].find(h => h.number > number);
    const date = fromDayNumber(next.number);
    return {...date, name: holidayName(date.year, date.month, date.day), inDays: next.number - number};
}

export function daysText(count) {
    if (count === 1)
        return '1 zi';
    const rest = count % 100;
    return count === 0 || (rest >= 1 && rest <= 19) ? `${count} zile` : `${count} de zile`;
}

const NAME_DAYS = [
    [1, 1, 'Sf. Vasile'],
    [1, 7, 'Sf. Ion'],
    [5, 21, 'Sf. Constantin și Elena'],
    [6, 29, 'Sf. Petru și Pavel'],
    [7, 20, 'Sf. Ilie'],
    [8, 15, 'Sf. Maria'],
    [8, 30, 'Sf. Alexandru'],
    [9, 8, 'Sf. Maria Mică'],
    [9, 9, 'Sf. Ana'],
    [10, 14, 'Sf. Parascheva'],
    [10, 26, 'Sf. Dumitru'],
    [11, 8, 'Sf. Mihail și Gavriil'],
    [11, 25, 'Sf. Ecaterina'],
    [11, 30, 'Sf. Andrei'],
    [12, 6, 'Sf. Nicolae'],
    [12, 17, 'Sf. Daniel'],
    [12, 27, 'Sf. Ștefan'],
];

export function nameDay(year, month, day) {
    const number = dayNumber(year, month, day);
    const easter = easterDay(year);
    const names = NAME_DAYS.filter(([m, d]) => m === month && d === day).map(entry => entry[2]);
    let george = dayNumber(year, 4, 23);
    if (easter - george >= 0 && easter - george <= 6)
        george = easter + 1;
    if (number === george)
        names.push('Sf. Gheorghe');
    if (number === easter - 7)
        names.push('Florii');
    return names.length ? names.join(' · ') : null;
}

// Returns {kind: 'none' | 'post' | 'branza', reason}.
export function fasting(year, month, day) {
    const number = dayNumber(year, month, day);
    const offset = number - easterDay(year);
    const between = (from, to) => number >= from && number <= to;
    const post = reason => ({kind: 'post', reason});
    const none = {kind: 'none', reason: ''};

    if (month === 1 && day === 5)
        return post('Ajunul Bobotezei');
    if (month === 8 && day === 29)
        return post('Tăierea capului Sfântului Ioan Botezătorul');
    if (month === 9 && day === 14)
        return post('Înălțarea Sfintei Cruci');
    if (offset >= -48 && offset <= -1)
        return post('Postul Mare');
    if (offset >= -55 && offset <= -49)
        return {kind: 'branza', reason: 'Săptămâna brânzei'};

    const easter = number - offset;
    const apostles = Math.max(easter + 50, Math.min(easter + 57, dayNumber(year, 6, 22)));
    if (between(apostles, dayNumber(year, 6, 28)))
        return post('Postul Sfinților Apostoli Petru și Pavel');
    if (month === 8 && day <= 14)
        return post('Postul Adormirii Maicii Domnului');
    if (between(dayNumber(year, 11, 15), dayNumber(year, 12, 24)))
        return post('Postul Nașterii Domnului');

    const weekday = new Date(number * DAY_MS).getUTCDay();
    if (weekday !== 3 && weekday !== 5)
        return none;
    const free = (month === 12 && day >= 25) || (month === 1 && day <= 6) ||
        (offset >= -69 && offset <= -64) ||     // the week of the Publican and the Pharisee
        (offset >= 0 && offset <= 6) ||         // Bright Week
        (offset >= 50 && offset <= 56);         // the week after Pentecost
    return free ? none : post(weekday === 3 ? 'zi de miercuri' : 'zi de vineri');
}
