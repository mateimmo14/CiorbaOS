// SPDX-License-Identifier: PolyForm-Strict-1.0.0
// SPDX-FileCopyrightText: 2026 mateimmo14
// Ciorba temperature: the computer is a pot of soup, and this decides how hot it is.
// Pure functions only (no gi imports) so they can be unit-tested with plain node.

export const MESSAGES = {
    burnt: ['Ciorba s-a prins de fundul oalei.'],
    hot: [
        'Ciorba e prea fierbinte, răcește-o acum!',
        'Dă focul mai mic, se prinde ciorba de fund!',
    ],
    cold: [
        'Ciorba a devenit gheață, bravo boss.',
        'Ciorba s-a răcit. Cineva a uitat de ea?',
    ],
    perfect: [
        'Ciorba este perfectă.',
        'Ciorba e exact cum trebuie: nici fierbinte, nici rece.',
    ],
};

// Plain-language subtitle (Romanian, no jokes), so the joke never hides what is actually going on.
export const MEANING = {
    burnt: 'Procesorul este foarte solicitat. Închide aplicațiile care consumă multe resurse.',
    hot: 'Procesor foarte încărcat sau încins: închide aplicațiile grele și lasă ventilatoarele să prindă din urmă.',
    cold: 'Repaus: nimic nu folosește procesorul.',
    perfect: 'Încărcare confortabilă.',
};

// Thresholds (percent CPU, degrees C). Enter/leave values differ (hysteresis)
// so the label does not flicker around a boundary.
const HOT_ENTER_CPU = 85, HOT_LEAVE_CPU = 70, HOT_ENTER_T = 85, HOT_LEAVE_T = 78;
const COLD_ENTER_CPU = 8, COLD_LEAVE_CPU = 15, COLD_ENTER_T = 50, COLD_LEAVE_T = 55;

/** "cpu  user nice system idle iowait irq softirq steal ..." -> {idle, total} */
export function parseCpuStat(text) {
    const line = text.split('\n').find(l => l.startsWith('cpu '));
    if (!line)
        return null;
    const f = line.trim().split(/\s+/).slice(1).map(Number);
    if (f.length < 4 || f.some(Number.isNaN))
        return null;
    const idle = f[3] + (f[4] || 0);            // idle + iowait
    const total = f.slice(0, 8).reduce((a, b) => a + b, 0);
    return {idle, total};
}

export function cpuPercent(prev, cur) {
    if (!prev || !cur)
        return null;
    const dt = cur.total - prev.total;
    if (dt <= 0)
        return null;
    const busy = 1 - (cur.idle - prev.idle) / dt;
    return Math.max(0, Math.min(100, busy * 100));
}

export function isIntelCpu(text) {
    return /^vendor_id[ \t]*:[ \t]*GenuineIntel[ \t]*$/m.test(text);
}

/** Classify the smoothed CPU load and hottest sensor (null if none). */
export function classify(prev, cpu, tempC, intel = false) {
    if (cpu > (intel ? 70 : 90))
        return 'burnt';
    const t = tempC ?? 0;
    if (prev === 'hot' || prev === 'burnt')
        return (cpu < HOT_LEAVE_CPU && t < HOT_LEAVE_T) ? classify('perfect', cpu, tempC) : 'hot';
    if (cpu >= HOT_ENTER_CPU || t >= HOT_ENTER_T)
        return 'hot';
    if (prev === 'cold')
        return (cpu >= COLD_LEAVE_CPU || t >= COLD_LEAVE_T) ? 'perfect' : 'cold';
    if (cpu < COLD_ENTER_CPU && t < COLD_ENTER_T)
        return 'cold';
    return 'perfect';
}

export function pickMessage(state, rnd = Math.random) {
    const list = MESSAGES[state];
    return list[Math.floor(rnd() * list.length)];
}
