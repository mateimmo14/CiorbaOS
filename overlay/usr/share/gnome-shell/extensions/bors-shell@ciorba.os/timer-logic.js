// SPDX-License-Identifier: GPL-2.0-or-later
// SPDX-FileCopyrightText: 2026 mateimmo14

// GLib monotonic timestamps are in microseconds. Derive the remaining time
// from the deadline so a delayed callback never makes the timer run longer.
export function countdown(deadline, now) {
    const seconds = Math.max(0, Math.ceil((deadline - now) / 1_000_000));
    const label = `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, '0')}`;
    return {seconds, label};
}

export const POMODORO_WORK_MIN = 25;
export const POMODORO_BREAK_MIN = 5;

export function createTimerState(minutes, now, options = {}) {
    const durationSec = minutes * 60;
    return {
        mode: options.mode || 'timer',
        phase: options.phase || 'work',
        durationSec,
        deadline: now + durationSec * 1_000_000,
        pausedRemainingSec: null,
        paused: false,
    };
}

export function pauseTimer(state, now) {
    const remaining = state.paused
        ? Math.max(0, state.pausedRemainingSec ?? 0)
        : (state.deadline != null ? countdown(state.deadline, now).seconds : 0);
    return {
        ...state,
        pausedRemainingSec: remaining,
        deadline: null,
        paused: true,
    };
}

export function resumeTimer(state, now) {
    const remaining = state.paused
        ? Math.max(0, state.pausedRemainingSec ?? 0)
        : (state.deadline != null ? countdown(state.deadline, now).seconds : 0);
    return {
        ...state,
        deadline: now + remaining * 1_000_000,
        paused: false,
        pausedRemainingSec: null,
    };
}

export function parseCustomMinutes(text) {
    if (typeof text !== 'string')
        return null;
    const trimmed = text.trim();
    if (!/^\d+$/.test(trimmed))
        return null;
    const value = Number(trimmed);
    if (!Number.isInteger(value) || value < 1 || value > 180)
        return null;
    return value;
}

export function nextPomodoroPhase(state, now) {
    const phase = state?.phase === 'work' ? 'break' : 'work';
    const minutes = phase === 'work' ? POMODORO_WORK_MIN : POMODORO_BREAK_MIN;
    return createTimerState(minutes, now, {
        mode: state?.mode || 'pomodoro',
        phase,
    });
}

