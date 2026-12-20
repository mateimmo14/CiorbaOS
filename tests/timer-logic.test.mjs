// SPDX-License-Identifier: PolyForm-Strict-1.0.0
// SPDX-FileCopyrightText: 2026 mateimmo14

import assert from 'node:assert/strict';
import {
    POMODORO_BREAK_MIN,
    POMODORO_WORK_MIN,
    countdown,
    createTimerState,
    nextPomodoroPhase,
    parseCustomMinutes,
    pauseTimer,
    resumeTimer,
} from '../overlay/usr/share/gnome-shell/extensions/bors-shell@ciorba.os/timer-logic.js';

const start = 1_000_000;
const end = start + 5 * 60 * 1_000_000;
assert.deepEqual(countdown(end, start), {seconds: 300, label: '5:00'});
assert.deepEqual(countdown(end, start + 100_000), {seconds: 300, label: '5:00'});
assert.deepEqual(countdown(end, end - 9_975_000), {seconds: 10, label: '0:10'});
assert.deepEqual(countdown(end, end - 1), {seconds: 1, label: '0:01'});
assert.deepEqual(countdown(end, end), {seconds: 0, label: '0:00'});
assert.deepEqual(countdown(end, end + 50_000_000), {seconds: 0, label: '0:00'});

assert.equal(POMODORO_WORK_MIN, 25);
assert.equal(POMODORO_BREAK_MIN, 5);

const state = createTimerState(10, start);
assert.deepEqual(state, {
    mode: 'timer',
    phase: 'work',
    durationSec: 600,
    deadline: start + 600 * 1_000_000,
    pausedRemainingSec: null,
    paused: false,
});

const paused = pauseTimer(state, start + 150 * 1_000_000);
assert.deepEqual(paused, {
    mode: 'timer',
    phase: 'work',
    durationSec: 600,
    deadline: null,
    pausedRemainingSec: 450,
    paused: true,
});
assert.deepEqual(pauseTimer(paused, start + 300 * 1_000_000), paused);

const expiredPaused = pauseTimer(state, state.deadline + 10_000_000);
assert.equal(expiredPaused.pausedRemainingSec, 0);

const resumeNow = start + 500 * 1_000_000;
const resumed = resumeTimer(paused, resumeNow);
assert.deepEqual(resumed, {
    mode: 'timer',
    phase: 'work',
    durationSec: 600,
    deadline: resumeNow + 450 * 1_000_000,
    pausedRemainingSec: null,
    paused: false,
});

assert.equal(parseCustomMinutes('1'), 1);
assert.equal(parseCustomMinutes('45'), 45);
assert.equal(parseCustomMinutes(' 180 '), 180);
for (const bad of ['0', '-5', '181', '12.5', '15min', '', '   ', null, undefined, 25])
    assert.equal(parseCustomMinutes(bad), null, `expected null for ${String(bad)}`);

const workState = createTimerState(POMODORO_WORK_MIN, start, {mode: 'pomodoro', phase: 'work'});
const breakState = nextPomodoroPhase(workState, start + 1_000_000);
assert.deepEqual(breakState, {
    mode: 'pomodoro',
    phase: 'break',
    durationSec: 5 * 60,
    deadline: start + 1_000_000 + 5 * 60 * 1_000_000,
    pausedRemainingSec: null,
    paused: false,
});
const nextWorkState = nextPomodoroPhase(breakState, start + 2_000_000);
assert.deepEqual(nextWorkState, {
    mode: 'pomodoro',
    phase: 'work',
    durationSec: 25 * 60,
    deadline: start + 2_000_000 + 25 * 60 * 1_000_000,
    pausedRemainingSec: null,
    paused: false,
});

console.log('timer-logic: ok');

