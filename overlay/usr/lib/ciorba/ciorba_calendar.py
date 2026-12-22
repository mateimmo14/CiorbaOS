# SPDX-License-Identifier: PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: 2026 mateimmo14
"""Orthodox fasting days, for Ciorba zilei. Stdlib only, valid for 1900-2099.

Same rules as calendar-logic.js in the Bors extension (sources are listed there);
tests/calendar-test.py compares the two day by day.
"""
from datetime import date, timedelta


def easter(year):
    """Orthodox Easter as a civil (Gregorian) date."""
    d = (19 * (year % 19) + 15) % 30
    e = (2 * (year % 4) + 4 * (year % 7) - d + 34) % 7
    month, day = divmod(d + e + 114, 31)
    return date(year, month, day + 1) + timedelta(days=13)


def fasting(day):
    """Return (kind, reason); kind is 'none', 'post' or 'branza'."""
    year = day.year
    sunday = easter(year)
    offset = (day - sunday).days
    month_day = (day.month, day.day)

    if month_day == (1, 5):
        return "post", "Ajunul Bobotezei"
    if month_day == (8, 29):
        return "post", "Tăierea capului Sfântului Ioan Botezătorul"
    if month_day == (9, 14):
        return "post", "Înălțarea Sfintei Cruci"
    if -48 <= offset <= -1:
        return "post", "Postul Mare"
    if -55 <= offset <= -49:
        return "branza", "Săptămâna brânzei"

    apostles = max(sunday + timedelta(days=50), min(sunday + timedelta(days=57), date(year, 6, 22)))
    if apostles <= day <= date(year, 6, 28):
        return "post", "Postul Sfinților Apostoli Petru și Pavel"
    if day.month == 8 and day.day <= 14:
        return "post", "Postul Adormirii Maicii Domnului"
    if date(year, 11, 15) <= day <= date(year, 12, 24):
        return "post", "Postul Nașterii Domnului"

    weekday = day.weekday()
    if weekday not in (2, 4):
        return "none", ""
    free = (
        (day.month == 12 and day.day >= 25)
        or (day.month == 1 and day.day <= 6)
        or -69 <= offset <= -64   # the week of the Publican and the Pharisee
        or 0 <= offset <= 6       # Bright Week
        or 50 <= offset <= 56     # the week after Pentecost
    )
    if free:
        return "none", ""
    return "post", "zi de miercuri" if weekday == 2 else "zi de vineri"
