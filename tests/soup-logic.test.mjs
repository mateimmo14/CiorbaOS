// SPDX-License-Identifier: PolyForm-Strict-1.0.0
// SPDX-FileCopyrightText: 2026 mateimmo14
// Run: node tests/soup-logic.test.mjs   (disk / battery "soup events": thresholds, hysteresis, cooldown)
import * as S from '../overlay/usr/share/gnome-shell/extensions/bors-shell@ciorba.os/soup-logic.js';
import assert from 'assert';

const MIN = 60 * 1000, HOUR = 60 * MIN;
const NOW = 1_766_000_000_000;
const late = 10 * MIN;      // well past the warm-up

// ---- disk ----
assert.strictEqual(S.diskUsedPercent(100, 10), 90);
assert.strictEqual(S.diskUsedPercent(1000, 1000), 0);
assert.strictEqual(S.diskUsedPercent(1000, 0), 100);
for (const [a, b] of [[0, 0], [-1, 5], [100, -1], [100, 101], [NaN, 1], [1, NaN], [null, 1]])
    assert.strictEqual(S.diskUsedPercent(a, b), null, `diskUsedPercent(${a}, ${b})`);

const disk = (o) => S.diskDecision({wasHigh: false, usedPct: 95, lastMs: null, nowMs: NOW, sinceStartMs: late, ...o});
assert.deepStrictEqual(disk({usedPct: 89}), {high: false, notify: false});
assert.deepStrictEqual(disk({usedPct: 90}), {high: true, notify: true});
assert.deepStrictEqual(disk({usedPct: 100}), {high: true, notify: true});
assert.deepStrictEqual(disk({usedPct: null}), {high: false, notify: false});
// warm-up: no popup during the first 3 minutes, but the state is still tracked
assert.deepStrictEqual(disk({sinceStartMs: 2 * MIN}), {high: true, notify: false});
assert.deepStrictEqual(disk({sinceStartMs: 3 * MIN}), {high: true, notify: true});
// cooldown 6 h
assert.strictEqual(disk({lastMs: NOW - 5 * HOUR}).notify, false);
assert.strictEqual(disk({lastMs: NOW - 6 * HOUR}).notify, true);
assert.strictEqual(disk({lastMs: NOW + HOUR}).notify, true, 'a time in the future counts as never');
// hysteresis: once full, 86% still counts as full; below 85% it is over
assert.strictEqual(disk({wasHigh: true, usedPct: 86}).high, true);
assert.strictEqual(disk({wasHigh: true, usedPct: 85}).high, true);
assert.strictEqual(disk({wasHigh: true, usedPct: 84}).high, false);
assert.strictEqual(disk({wasHigh: false, usedPct: 86}).high, false);

// ---- battery ----
assert.strictEqual(S.parseBattery(false, 10, 2), null, 'no battery');
assert.strictEqual(S.parseBattery(true, NaN, 2), null);
assert.strictEqual(S.parseBattery(true, 120, 2), null);
assert.deepStrictEqual(S.parseBattery(true, 14.6, 2), {percent: 15, discharging: true});
assert.deepStrictEqual(S.parseBattery(true, 10, 1), {percent: 10, discharging: false});
assert.deepStrictEqual(S.parseBattery(true, 0, 3), {percent: 0, discharging: true});
assert.deepStrictEqual(S.parseBattery(true, 100, 4), {percent: 100, discharging: false});

const bat = (b, o) => S.batteryDecision({wasLow: false, battery: b, lastMs: null, nowMs: NOW, sinceStartMs: late, ...o});
const dis = (p) => ({percent: p, discharging: true});
assert.deepStrictEqual(bat(dis(16)), {low: false, notify: false});
assert.deepStrictEqual(bat(dis(15)), {low: true, notify: true});
assert.deepStrictEqual(bat(dis(3)), {low: true, notify: true});
assert.deepStrictEqual(bat({percent: 5, discharging: false}), {low: false, notify: false}, 'charging');
assert.deepStrictEqual(bat(null), {low: false, notify: false}, 'no battery (desktop PC)');
assert.strictEqual(bat(dis(10), {sinceStartMs: MIN}).notify, false, 'warm-up');
assert.strictEqual(bat(dis(10), {sinceStartMs: MIN}).low, true);
// cooldown 15 min
assert.strictEqual(bat(dis(10), {lastMs: NOW - 14 * MIN}).notify, false);
assert.strictEqual(bat(dis(10), {lastMs: NOW - 15 * MIN}).notify, true);
// hysteresis: 18% right after being low is still low, 21% is not
assert.strictEqual(bat(dis(18), {wasLow: true}).low, true);
assert.strictEqual(bat(dis(20), {wasLow: true}).low, true);
assert.strictEqual(bat(dis(21), {wasLow: true}).low, false);
assert.strictEqual(bat({percent: 18, discharging: false}, {wasLow: true}).low, false, 'plugged in ends it');

// ---- texts ----
assert.deepStrictEqual(S.diskText(93), {
    title: 'Cămara e plină',
    body: 'Mai ai puțin spațiu liber pe disc (93% ocupat). Șterge fișiere sau mută-le pe un disc extern.',
});
assert.deepStrictEqual(S.batteryText(12), {
    title: 'Focul se stinge',
    body: 'Bateria e aproape goală (12%). Conectează încărcătorul.',
});
for (const t of [S.diskText(90), S.batteryText(5)])
    assert.ok(!/[şţŞŢ]/.test(t.title + t.body), 'comma-below diacritics only');

// ---- remembered state ----
assert.deepStrictEqual(S.parseState('{"disk": 5, "battery": 7}'), {disk: 5, battery: 7, ram: null});
assert.deepStrictEqual(S.parseState('{"disk": 5}'), {disk: 5, battery: null, ram: null});
for (const bad of ['', 'nope', 'null', '[]', '{"disk": "x", "battery": -1}', null, undefined, 3])
    assert.deepStrictEqual(S.parseState(bad), {disk: null, battery: null, ram: null}, `parseState(${JSON.stringify(bad)})`);
assert.deepStrictEqual(S.parseState(S.serializeState({disk: 11, battery: null})), {disk: 11, battery: null, ram: null});

// ---- memory ----
const mem = (total, avail) => `MemTotal:       ${total} kB\nMemFree:        1 kB\nMemAvailable:   ${avail} kB\nBuffers:        1 kB\n`;
assert.strictEqual(S.ramUsedPercent(mem(1000, 100)), 90);
assert.strictEqual(S.ramUsedPercent(mem(1000, 1000)), 0);
assert.strictEqual(S.ramUsedPercent(mem(1000, 0)), 100);
for (const bad of ['', 'garbage', null, undefined, 5, mem(0, 0), mem(100, 200), 'MemTotal: 100 kB\n'])
    assert.strictEqual(S.ramUsedPercent(bad), null, `ramUsedPercent(${JSON.stringify(bad)})`);
const ram = (o) => S.ramDecision({wasHigh: false, usedPct: 95, lastMs: null, nowMs: NOW, sinceStartMs: late, ...o});
assert.deepStrictEqual(ram({usedPct: 91}), {high: false, notify: false});
assert.deepStrictEqual(ram({usedPct: 92}), {high: true, notify: true});
assert.deepStrictEqual(ram({usedPct: null}), {high: false, notify: false});
assert.deepStrictEqual(ram({sinceStartMs: MIN}), {high: true, notify: false}, 'warm-up');
assert.strictEqual(ram({lastMs: NOW - HOUR}).notify, false, 'cooldown 2 h');
assert.strictEqual(ram({lastMs: NOW - 2 * HOUR}).notify, true);
assert.strictEqual(ram({wasHigh: true, usedPct: 86}).high, true, 'hysteresis');
assert.strictEqual(ram({wasHigh: true, usedPct: 84}).high, false);
assert.ok(S.ramText(93).body.includes('93%'));
// state round trip keeps the new key and tolerates old files without it
assert.deepStrictEqual(S.parseState(S.serializeState({disk: 1, battery: 2, ram: 3})), {disk: 1, battery: 2, ram: 3});
assert.deepStrictEqual(S.parseState('{"disk": 5}'), {disk: 5, battery: null, ram: null});
console.log('soup-logic: ok');
