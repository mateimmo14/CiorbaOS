#!/usr/bin/env python3
# SPDX-License-Identifier: PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: 2026 mateimmo14
"""Kitchen sound theme "Ciorba": every sound is synthesised here, from code.

Usage: sounds.py <base-dir>      writes <base-dir>/index.theme and <base-dir>/stereo/*.wav

Stdlib only (math, random, struct, wave, os, sys). Output is deterministic: each event
has its own fixed integer seed, so two runs give byte-identical files.
Format: 16-bit PCM, mono, 44100 Hz. Every event starts and ends at silence.
"""
import math
import os
import random
import struct
import sys
import wave

RATE = 44100
TAU = math.tau

INDEX_THEME = ("[Sound Theme]\nName=Ciorba\nInherits=Yaru,freedesktop\nDirectories=stereo\n\n"
               "[stereo]\nOutputProfile=stereo\n")

# --------------------------------------------------------------- helpers ----

def _n(seconds):
    return int(round(seconds * RATE))


def _env(t, attack, rate):
    """Quick linear attack, then exponential decay."""
    return min(1.0, t / attack) * math.exp(-rate * t)


def _mix(dst, src, start=0.0):
    """Add src into dst starting at `start` seconds; dst grows when needed."""
    offset = _n(start)
    end = offset + len(src)
    if end > len(dst):
        dst.extend([0.0] * (end - len(dst)))
    for i, value in enumerate(src):
        dst[offset + i] += value
    return dst


def _onepole(samples, cutoff_at):
    """One-pole low-pass; cutoff_at(t_seconds) gives the cutoff in Hz."""
    y = 0.0
    out = []
    for i, x in enumerate(samples):
        a = 1.0 - math.exp(-TAU * cutoff_at(i / RATE) / RATE)
        y += a * (x - y)
        out.append(y)
    return out


def _noise(rng, seconds):
    return [rng.uniform(-1.0, 1.0) for _ in range(_n(seconds))]


def _blip(f0, sweep, seconds, rate, gain=1.0, sweep_time=0.03):
    """Sine bubble: pitch rises quickly from f0 to f0*sweep, then decays."""
    out = []
    phase = 0.0
    for i in range(_n(seconds)):
        t = i / RATE
        freq = f0 * (1.0 + (sweep - 1.0) * min(1.0, t / sweep_time))
        phase += TAU * freq / RATE
        out.append(gain * math.sin(phase) * _env(t, 0.002, rate))
    return out


def _finish(samples, peak):
    """Fade both ends from silence, remove the DC offset, then scale so the peak equals `peak`."""
    n = len(samples)
    fade_in = min(_n(0.004), n // 2)
    fade_out = min(_n(0.02), n // 2)
    for i in range(fade_in):
        samples[i] *= i / fade_in
    for i in range(fade_out):
        samples[n - 1 - i] *= i / fade_out
    # Remove the mean with a smooth sin^2 bump instead of a flat offset: the bump is zero
    # at both ends (so the ends stay at silence) and its sum is set to cancel the mean exactly.
    mean = sum(samples) / n
    window = [math.sin(math.pi * (i + 0.5) / n) ** 2 for i in range(n)]
    scale = mean * n / sum(window)
    samples = [x - scale * w for x, w in zip(samples, window)]
    top = max(abs(x) for x in samples)
    if top == 0:
        raise ValueError("silent event")
    gain = peak / top
    return [x * gain for x in samples]


def _pcm(samples):
    return [max(-32767, min(32767, int(round(x * 32767)))) for x in samples]


def write_wav(path, samples):
    frames = _pcm(samples)
    with wave.open(path, "wb") as stream:
        stream.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
        stream.writeframes(struct.pack("<%dh" % len(frames), *frames))

# ---------------------------------------------------------------- sounds ----

CLINK_PARTIALS = ((1.0, 1.0, 34.0), (2.32, 0.6, 55.0), (4.25, 0.35, 85.0), (6.63, 0.18, 130.0))


def _tap(rng, freq, seconds, gain):
    """One metal lid tap: inharmonic partials with fast decay and a tiny click."""
    out = []
    for i in range(_n(seconds)):
        t = i / RATE
        value = 0.0
        for ratio, amp, rate in CLINK_PARTIALS:
            value += amp * math.sin(TAU * freq * ratio * t) * math.exp(-rate * t)
        if t < 0.004:
            value += 0.35 * rng.uniform(-1.0, 1.0) * math.exp(-t * 1200.0)
        out.append(gain * value)
    return out


def _clink(rng, pitch, taps):
    """taps: (start_seconds, pitch_multiplier, gain) for each lid tap."""
    out = []
    for start, multiplier, gain in taps:
        _mix(out, _tap(rng, pitch * multiplier, 0.3, gain), start)
    return out


def make_message(rng):
    # Gentle lid clink: two quick taps, the second a little higher and quieter.
    return _finish(_clink(rng, 1250.0, [(0.0, 1.0, 0.6), (0.09, 1.04, 0.42)]), 0.4)


def make_timer(rng):
    # Pot coming to the boil: 6-9 bubbles with varied pitch and spacing, then a soft lid.
    out = []
    count = rng.randint(6, 9)
    start = 0.05
    last_start = start
    for _ in range(count):
        f0 = rng.uniform(260.0, 420.0)
        sweep = rng.uniform(1.6, 2.2)
        seconds = rng.uniform(0.06, 0.08)
        rate = rng.uniform(70.0, 110.0)
        gain = rng.uniform(0.6, 1.0)
        _mix(out, _blip(f0, sweep, seconds, rate, gain), start)
        last_start = start
        start += rng.uniform(0.12, 0.16)
    _mix(out, _clink(rng, 1100.0, [(last_start + 0.2, 1.0, 0.45)]), 0.0)
    return _finish(out, 0.42)


def make_login(rng):
    # Warm three-note ceramic chime (523, 659, 784 Hz), staggered as before.
    seconds = 1.15
    out = [0.0] * _n(seconds)
    for j, hz in enumerate((523, 659, 784)):
        offset = _n(j * 0.135)
        for i in range(len(out) - offset):
            t = i / RATE
            phase = TAU * hz * t
            out[offset + i] += (min(1.0, t * 500.0) * math.exp(-10.0 * t)
                                * (math.sin(phase) + 0.27 * math.sin(2.71 * phase)))
    return _finish(out, 0.42)


def _tick(rng):
    # Igniter spark: a short noise snap plus a bright 2.4 kHz ping.
    out = []
    for i in range(_n(0.03)):
        t = i / RATE
        out.append(0.6 * rng.uniform(-1.0, 1.0) * math.exp(-900.0 * t)
                   + 0.5 * math.sin(TAU * 2400.0 * t) * math.exp(-450.0 * t))
    return out


def _whoosh(rng, seconds, cutoff_of_u, gain):
    """Filtered noise with a sine-shaped envelope; cutoff_of_u(u) runs 0..1 over the sound."""
    noise = _noise(rng, seconds)
    shaped = _onepole(noise, lambda t: cutoff_of_u(t / seconds))
    out = []
    for i, value in enumerate(shaped):
        u = (i / RATE) / seconds
        out.append(gain * (math.sin(math.pi * u) ** 1.5) * value)
    return out


def make_plug(rng):
    # Gas burner ignition: three igniter ticks, then a soft rising-and-falling whoosh.
    out = [0.0] * _n(0.75)
    for start in (0.0, 0.08, 0.16):
        _mix(out, _tick(rng), start)
    _mix(out, _whoosh(rng, 0.48, lambda u: 500.0 + 1700.0 * math.sin(math.pi * u), 2.5), 0.25)
    return _finish(out, 0.45)


def make_unplug(rng):
    # Short soft falling whoosh.
    return _finish(_whoosh(rng, 0.5, lambda u: 3000.0 - 2650.0 * u, 2.5), 0.4)


def _knock(rng, pitch, seconds):
    """Wooden knock: a low body tone with a short filtered click on top."""
    click = _onepole(_noise(rng, seconds), lambda t: 1800.0)
    out = []
    for i in range(_n(seconds)):
        t = i / RATE
        body = (math.sin(TAU * pitch * t) * math.exp(-45.0 * t)
                + 0.35 * math.sin(TAU * pitch * 2.1 * t) * math.exp(-70.0 * t))
        out.append(body + 0.6 * click[i] * math.exp(-500.0 * t))
    return out


def make_error(rng):
    # Wooden spoon, double knock, low and dull (clearly unlike the metal clink).
    out = [0.0] * _n(0.4)
    _mix(out, _knock(rng, 150.0, 0.25), 0.0)
    _mix(out, _knock(rng, 128.0, 0.22), 0.17)
    return _finish(out, 0.45)


def make_warning(rng):
    # A single wooden knock.
    return _finish(_knock(rng, 210.0, 0.22), 0.42)


def make_volume(rng):
    # One tiny, quiet bubble.
    return _finish(_blip(700.0, 1.4, 0.10, 90.0), 0.2)


def make_chop(rng):
    # Knife chop on a board: a sharp high-passed snap and a short low thock.
    seconds = 0.2
    noise = _noise(rng, seconds)
    highs = [x - y for x, y in zip(noise, _onepole(noise, lambda t: 2500.0))]
    out = []
    for i in range(_n(seconds)):
        t = i / RATE
        thock = math.sin(TAU * 110.0 * t) * math.exp(-55.0 * t)
        out.append(0.8 * highs[i] * math.exp(-900.0 * t) + 0.9 * thock)
    return _finish(out, 0.45)


# (integer seed, synthesiser). Seeds are fixed so the output never changes between runs.
EVENTS = {
    "message": (101, make_message),
    "ciorba-timer": (102, make_timer),
    "desktop-login": (103, make_login),
    "power-plug": (104, make_plug),
    "power-unplug": (105, make_unplug),
    "dialog-error": (106, make_error),
    "dialog-warning": (107, make_warning),
    "audio-volume-change": (108, make_volume),
    "screen-capture": (109, make_chop),
    "camera-shutter": (109, make_chop),  # same chop, same seed: identical file on purpose
}


def write_theme(base):
    """Write <base>/index.theme and <base>/stereo/<event>.wav for every event."""
    os.makedirs(os.path.join(base, "stereo"), exist_ok=True)
    with open(os.path.join(base, "index.theme"), "w", encoding="utf-8") as stream:
        stream.write(INDEX_THEME)
    for event, (seed, make) in EVENTS.items():
        write_wav(os.path.join(base, "stereo", event + ".wav"), make(random.Random(seed)))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: sounds.py <base-dir>")
    write_theme(sys.argv[1])
