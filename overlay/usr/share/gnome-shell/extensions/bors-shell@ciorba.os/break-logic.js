// SPDX-License-Identifier: PolyForm-Strict-1.0.0
// SPDX-FileCopyrightText: 2026 mateimmo14
// Pure logic of "Pauza de ciorbă" (break reminder). No GNOME Shell imports: tests/break-logic.test.mjs.
// extension.js ticks every TICK_MS with the idle time of the shell's idle monitor.

export const TICK_MS = 30 * 1000;
export const ACTIVE_IDLE_MS = 2 * 60 * 1000;    // idle for less than this: still working (reading counts)
export const BREAK_IDLE_MS = 5 * 60 * 1000;     // idle for this long or more: that was a break, start over
export const MIN_BREAK_MINUTES = 10;
export const MAX_BREAK_MINUTES = 180;
export const DEFAULT_BREAK_MINUTES = 50;

export function clampBreakMinutes(v) {
    if (!Number.isFinite(v))
        return DEFAULT_BREAK_MINUTES;
    return Math.min(MAX_BREAK_MINUTES, Math.max(MIN_BREAK_MINUTES, Math.round(v)));
}

// Romanian plural, same rule as Ciorba Store (update_count_title): 1 minut, 2-19 minute,
// 20+ "de minute" (also 100, 120, ...; only the last two digits count: 101 and 112 take no "de").
export function minutesPhrase(n) {
    if (n === 1)
        return '1 minut';
    const de = (n % 100 === 0 || n % 100 >= 20) ? ' de' : '';
    return `${n}${de} minute`;
}

export function breakText(minutes) {
    return {
        title: 'Pauza de ciorbă',
        body: `Lucrezi de ${minutesPhrase(minutes)}. Ridică-te, bea apă, întinde-te cinci minute.`,
    };
}

// state: {workedMs}. input: {idleMs, elapsedMs (real time since the last tick), breakMinutes}.
// -> {state, remind, minutes}. After a reminder the counter starts over, so an ignored reminder
// comes back after another full interval, not on every tick.
export function breakTick(state, {idleMs, elapsedMs, breakMinutes}) {
    let worked = state?.workedMs ?? 0;
    if (!Number.isFinite(idleMs) || idleMs < 0 || !Number.isFinite(elapsedMs) || elapsedMs <= 0)
        return {state: {workedMs: worked}, remind: false, minutes: 0};
    if (idleMs >= BREAK_IDLE_MS) {
        worked = 0;                                           // a real break
    } else if (idleMs < ACTIVE_IDLE_MS) {
        worked += Math.min(elapsedMs, 2 * TICK_MS);          // suspend/hiccup: never count a huge gap
    }                                                         // between: a pause, neither counts nor resets
    const limit = clampBreakMinutes(breakMinutes) * 60 * 1000;
    if (worked >= limit)
        return {state: {workedMs: 0}, remind: true, minutes: Math.round(worked / 60000)};
    return {state: {workedMs: worked}, remind: false, minutes: 0};
}

// Local civil time, including logging in or resuming partway through lunch.
export function lunchDay(now) {
    const minutes = now.getHours() * 60 + now.getMinutes();
    return minutes >= 810 && minutes < 870 ? now.toDateString() : null;
}
