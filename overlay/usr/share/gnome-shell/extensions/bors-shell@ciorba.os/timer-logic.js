// SPDX-License-Identifier: PolyForm-Strict-1.0.0
// SPDX-FileCopyrightText: 2026 mateimmo14

// GLib monotonic timestamps are in microseconds. Derive the remaining time
// from the deadline so a delayed callback never makes the timer run longer.
export function countdown(deadline, now) {
    const seconds = Math.max(0, Math.ceil((deadline - now) / 1_000_000));
    const label = `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, '0')}`;
    return {seconds, label};
}
