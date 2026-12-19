// SPDX-License-Identifier: PolyForm-Strict-1.0.0
// SPDX-FileCopyrightText: 2026 mateimmo14
// Run: node tests/gauge-logic.test.mjs   (pure logic of the "ciorba temperature" panel gauge)
import {parseCpuStat, cpuPercent, classify, isIntelCpu, pickMessage, MESSAGES} from '../overlay/usr/share/gnome-shell/extensions/bors-shell@ciorba.os/gauge-logic.js';
import fs from 'fs';
import assert from 'assert';
const a = parseCpuStat('cpu  100 0 100 800 0 0 0 0 0 0\ncpu0 1 1 1 1');
const b = parseCpuStat('cpu  200 0 200 1000 0 0 0 0 0 0\n');
assert.deepStrictEqual(a, {idle: 800, total: 1000});
assert(Math.abs(cpuPercent(a, b) - 50) < 0.01);
assert.strictEqual(cpuPercent(a, a), null);                 // no time passed
assert.strictEqual(parseCpuStat('garbage'), null);
// real /proc/stat parses
assert(parseCpuStat(fs.readFileSync('/proc/stat', 'utf8')).total > 0);
// classification + hysteresis
assert.strictEqual(classify('perfect', 3, null), 'cold');
assert.strictEqual(classify('perfect', 3, 70), 'perfect');   // idle but warm chassis is not "ice"
assert.strictEqual(classify('cold', 12, null), 'cold');      // stays cold until 15
assert.strictEqual(classify('cold', 16, null), 'perfect');
assert.strictEqual(classify('perfect', 40, 60), 'perfect');
assert.strictEqual(classify('perfect', 90, null), 'hot');
assert.strictEqual(classify('perfect', 90.1, null), 'burnt');
assert.strictEqual(classify('burnt', 90, null), 'hot');
assert.strictEqual(classify('perfect', 70, null, true), 'perfect');
assert.strictEqual(classify('perfect', 70.1, null, true), 'burnt');
assert.strictEqual(classify('perfect', 100, null, true), 'burnt');
assert(isIntelCpu('processor : 0\nvendor_id\t: GenuineIntel\n'));
assert(!isIntelCpu('processor : 0\nvendor_id : AuthenticAMD\n'));
assert(!isIntelCpu('CPU implementer : 0x41\nCPU part : 0xd03\n'));
assert(!isIntelCpu('model name : GenuineIntel\n'));
assert.strictEqual(classify('perfect', 10, 88), 'hot');      // temperature alone can heat it
assert.strictEqual(classify('hot', 75, 60), 'hot');          // hysteresis: not below 70 yet
assert.strictEqual(classify('hot', 50, 60), 'perfect');
assert.strictEqual(classify('hot', 2, 40), 'cold');          // cooled down all the way
// messages: the three the user asked for are the first of each list, exact text
assert.strictEqual(MESSAGES.hot[0], 'Ciorba e prea fierbinte, răcește-o acum!');
assert.strictEqual(MESSAGES.cold[0], 'Ciorba a devenit gheață, bravo boss.');
assert.strictEqual(MESSAGES.perfect[0], 'Ciorba este perfectă.');
assert.strictEqual(pickMessage('hot', () => 0), MESSAGES.hot[0]);
assert.strictEqual(pickMessage('cold', () => 0.999), MESSAGES.cold[1]);
console.log('gauge-logic: all assertions passed');
