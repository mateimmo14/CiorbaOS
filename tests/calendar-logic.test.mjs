// SPDX-License-Identifier: PolyForm-Strict-1.0.0
import assert from 'node:assert/strict';
import {dayNumber, easterDay, fromDayNumber, publicHolidays, holidayName, nextHoliday, daysText, nameDay, fasting}
    from '../overlay/usr/share/gnome-shell/extensions/bors-shell@ciorba.os/calendar-logic.js';

const iso = n => new Date(n * 86400000).toISOString().slice(0, 10);
for (const date of ['1900-04-22', '2000-04-30', '2008-04-27', '2013-05-05', '2024-05-05', '2025-04-20',
    '2026-04-12', '2027-05-02', '2099-04-12'])
    assert.equal(iso(easterDay(Number(date.slice(0, 4)))), date);
for (let year = 1900; year <= 2099; year++) {
    assert.equal(new Date(easterDay(year) * 86400000).getUTCDay(), 0, `Easter ${year} is a Sunday`);
    const easter = fromDayNumber(easterDay(year));
    assert.ok(easter.month === 4 || easter.month === 5, `Easter ${year} in April or May`);
}

// Legal holidays 2026: June 1 is also Pentecost Monday.
assert.equal(publicHolidays(2026).length, 17);
assert.deepEqual([...new Set(publicHolidays(2026).map(h => iso(h.number).slice(5)))], [
    '01-01', '01-02', '01-06', '01-07', '01-24', '04-10', '04-12', '04-13', '05-01', '05-31', '06-01',
    '08-15', '11-30', '12-01', '12-25', '12-26']);
assert.equal(holidayName(2026, 6, 1), 'Ziua Copilului · A doua zi de Rusalii');
assert.equal(holidayName(2027, 4, 30), 'Vinerea Mare');
assert.equal(holidayName(2027, 6, 21), 'A doua zi de Rusalii');
assert.equal(holidayName(2026, 3, 3), null);

assert.deepEqual(nextHoliday(2026, 12, 22), {year: 2026, month: 12, day: 25, name: 'Crăciunul', inDays: 3});
assert.equal(nextHoliday(2026, 12, 26).inDays, 6);      // into the next year
assert.equal(nextHoliday(2026, 12, 25).name, 'A doua zi de Crăciun');
for (const [count, text] of [[1, '1 zi'], [2, '2 zile'], [19, '19 zile'], [20, '20 de zile'],
    [101, '101 zile'], [120, '120 de zile']])
    assert.equal(daysText(count), text);

assert.equal(nameDay(2026, 4, 5), 'Florii');
assert.equal(nameDay(2024, 4, 23), 'Sf. Gheorghe');     // before Holy Week: stays
assert.equal(nameDay(2027, 4, 23), 'Sf. Gheorghe');
assert.equal(nameDay(2022, 4, 23), null);               // Holy Saturday: moves
assert.equal(nameDay(2022, 4, 25), 'Sf. Gheorghe');
assert.equal(nameDay(2019, 4, 29), 'Sf. Gheorghe');
assert.equal(nameDay(2026, 8, 15), 'Sf. Maria');
assert.equal(nameDay(2026, 3, 3), null);

const kind = (y, m, d) => fasting(y, m, d).kind;
// 2026: Easter 12 April.
for (const [date, expected] of [
    [[2026, 1, 2], 'none'],    // Friday after Christmas
    [[2026, 1, 5], 'post'],
    [[2026, 1, 7], 'post'],    // first ordinary Wednesday of the year
    [[2026, 2, 4], 'none'],    // week of the Publican and the Pharisee
    [[2026, 2, 15], 'none'],   // Meatfare Sunday
    [[2026, 2, 16], 'branza'],
    [[2026, 2, 22], 'branza'],
    [[2026, 2, 23], 'post'],   // Clean Monday
    [[2026, 4, 11], 'post'],
    [[2026, 4, 15], 'none'],   // Bright Wednesday
    [[2026, 4, 22], 'post'],
    [[2026, 6, 3], 'none'],    // week after Pentecost
    [[2026, 6, 8], 'post'],    // Apostles' Fast starts
    [[2026, 6, 29], 'none'],
    [[2026, 8, 1], 'post'],
    [[2026, 8, 14], 'post'],
    [[2026, 8, 29], 'post'],
    [[2026, 9, 14], 'post'],
    [[2026, 11, 14], 'none'],
    [[2026, 11, 15], 'post'],
    [[2026, 12, 24], 'post'],
    [[2026, 12, 25], 'none'],
    [[2026, 12, 30], 'none'],
]) {
    assert.equal(kind(...date), expected, date.join('-'));
}
// Late Easter shortens the Apostles' Fast: never under 7 days unless Pentecost is in the way.
const apostles = year => {
    let count = 0;
    for (let n = dayNumber(year, 6, 1); n <= dayNumber(year, 6, 28); n++) {
        const {year: y, month, day} = fromDayNumber(n);
        if (fasting(y, month, day).reason.startsWith('Postul Sfinților'))
            count++;
    }
    return count;
};
assert.equal(apostles(2021), 7);
assert.equal(apostles(2024), 5);
assert.equal(apostles(2026), 21);

console.log('calendar-logic: all checks passed');
