// SPDX-License-Identifier: PolyForm-Strict-1.0.0
// SPDX-FileCopyrightText: 2026 mateimmo14
// Run: node tests/break-logic.test.mjs   ("Pauza de ciorbă": active-time counting, break reset, Romanian plural)
import * as B from '../overlay/usr/share/gnome-shell/extensions/bors-shell@ciorba.os/break-logic.js';
import assert from 'assert';

const MIN = 60 * 1000;

// Romanian plural, same rule as update_count_title in ciorba-store
assert.strictEqual(B.minutesPhrase(1), '1 minut');
assert.strictEqual(B.minutesPhrase(2), '2 minute');
assert.strictEqual(B.minutesPhrase(19), '19 minute');
assert.strictEqual(B.minutesPhrase(20), '20 de minute');
assert.strictEqual(B.minutesPhrase(50), '50 de minute');
assert.strictEqual(B.minutesPhrase(100), '100 de minute');
assert.strictEqual(B.minutesPhrase(101), '101 minute');
assert.strictEqual(B.minutesPhrase(112), '112 minute');
assert.strictEqual(B.minutesPhrase(120), '120 de minute');
assert.deepStrictEqual(B.breakText(50), {
    title: 'Pauza de ciorbă',
    body: 'Lucrezi de 50 de minute. Ridică-te, bea apă, întinde-te cinci minute.',
});
assert.ok(B.breakText(15).body.startsWith('Lucrezi de 15 minute.'));

assert.strictEqual(B.clampBreakMinutes(5), 10);
assert.strictEqual(B.clampBreakMinutes(500), 180);
assert.strictEqual(B.clampBreakMinutes(50), 50);
assert.strictEqual(B.clampBreakMinutes(NaN), 50);
assert.strictEqual(B.clampBreakMinutes(undefined), 50);

// drive the logic like extension.js does: one tick every 30 s
function run(ticks, idle, breakMinutes, state = {workedMs: 0}) {
    const reminders = [];
    for (let i = 0; i < ticks; i++) {
        const r = B.breakTick(state, {idleMs: typeof idle === 'function' ? idle(i) : idle, elapsedMs: B.TICK_MS, breakMinutes});
        state = r.state;
        if (r.remind)
            reminders.push({tick: i, minutes: r.minutes});
    }
    return {state, reminders};
}

// 10 minutes of steady activity, reminder every 10 minutes (= 20 ticks)
let r = run(61, 1000, 10);
assert.deepStrictEqual(r.reminders.map(x => x.tick), [19, 39, 59]);
assert.strictEqual(r.reminders[0].minutes, 10);
// idle time is not counted: 20 ticks idle for 3 min (between 2 and 5 min) change nothing
r = run(20, 3 * MIN, 10);
assert.strictEqual(r.state.workedMs, 0);
assert.deepStrictEqual(r.reminders, []);
r = run(30, 3 * MIN, 10, {workedMs: 9 * MIN});
assert.strictEqual(r.state.workedMs, 9 * MIN, 'a short pause neither counts nor resets');
assert.deepStrictEqual(r.reminders, []);
// a gap of 5 minutes or more is a break: the counter starts over
r = B.breakTick({workedMs: 9 * MIN}, {idleMs: 5 * MIN, elapsedMs: B.TICK_MS, breakMinutes: 10});
assert.deepStrictEqual(r, {state: {workedMs: 0}, remind: false, minutes: 0});
r = B.breakTick({workedMs: 9 * MIN}, {idleMs: 5 * MIN - 1, elapsedMs: B.TICK_MS, breakMinutes: 10});
assert.strictEqual(r.state.workedMs, 9 * MIN);
// activity, a break, activity again: no reminder because the break reset it
r = run(30, i => (i === 15 ? 6 * MIN : 1000), 10);
assert.deepStrictEqual(r.reminders, []);
// active-after-idle: a tick with idle 1 s counts again
r = B.breakTick({workedMs: 0}, {idleMs: 1000, elapsedMs: B.TICK_MS, breakMinutes: 50});
assert.strictEqual(r.state.workedMs, B.TICK_MS);
// suspend: a huge elapsed time counts as at most two ticks
r = B.breakTick({workedMs: 0}, {idleMs: 0, elapsedMs: 3 * 3600 * 1000, breakMinutes: 50});
assert.strictEqual(r.state.workedMs, 2 * B.TICK_MS);
// garbage input changes nothing
for (const bad of [{idleMs: NaN, elapsedMs: 30000}, {idleMs: -1, elapsedMs: 30000}, {idleMs: 0, elapsedMs: 0}, {idleMs: 0, elapsedMs: NaN}]) {
    r = B.breakTick({workedMs: 7 * MIN}, {...bad, breakMinutes: 10});
    assert.deepStrictEqual(r, {state: {workedMs: 7 * MIN}, remind: false, minutes: 0});
}
// the interval is clamped (a broken setting of 0 must not remind on every tick)
r = B.breakTick({workedMs: 0}, {idleMs: 0, elapsedMs: B.TICK_MS, breakMinutes: 0});
assert.strictEqual(r.remind, false);
// reminder resets, an ignored one comes back only after another full interval
r = run(21, 0, 10);
assert.deepStrictEqual(r.reminders.map(x => x.tick), [19]);
assert.strictEqual(r.state.workedMs, B.TICK_MS);

console.log('break-logic: ok');

const at = (h, m, d = 19) => B.lunchDay(new Date(2026, 11, d, h, m));
assert.strictEqual(at(13, 29), null);
assert.ok(at(13, 30));
assert.strictEqual(at(14, 29), at(13, 30));
assert.strictEqual(at(14, 30), null);
assert.notStrictEqual(at(13, 30, 20), at(13, 30));
