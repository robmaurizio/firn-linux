#!/usr/bin/env python3
"""Generate the Saal sound theme for Firn: large, deep windchimes.

The .oga files committed under system_files/usr/share/sounds/Saal are the
approved masters. Every sound has its own fixed seed (see reseed), so a sound
re-renders identically unless its own code changes. Masters rendered before
per-sound seeds existed may differ from a fresh render in small random detail.

Palette: soft glass tones (light FM), rounded mallets, airy pads and
bubbly pops, in bright major intervals with a clean, open reverb.
Everything is synthesized from scratch, so the output carries the
repo's own license.

Usage: make_sounds.py OUT_DIR
Writes 48 kHz stereo WAVs; encode to .oga with ffmpeg afterwards.
"""
import sys
from pathlib import Path

import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt, fftconvolve

SR = 48000
rng = np.random.default_rng(1045)  # fixed seed: identical output every build

# D major
D5, E5, Fs5, G5, A5, B5 = 587.33, 659.25, 739.99, 783.99, 880.00, 987.77
Cs5 = 554.37
D6, E6, Fs6, A6 = 1174.66, 1318.51, 1479.98, 1760.00
D4, A4 = 293.66, 440.00


def t_axis(dur):
    return np.arange(int(dur * SR)) / SR


def lowpass(x, hz, order=2):
    return sosfilt(butter(order, hz, "low", fs=SR, output="sos"), x)


def highpass(x, hz, order=2):
    return sosfilt(butter(order, hz, "high", fs=SR, output="sos"), x)


crng = np.random.default_rng(3045)  # chime detuning / clapper noise


def chime(freq, dur=2.0, amp=1.0, decay=1.4, strike=0.5):
    """Large tubular windchime: free-free tube partials (1 : 2.756 : 5.404),
    each mode split into two slightly detuned twins so it gently beats,
    a soft padded-clapper thump, and highs that die well before the body."""
    t = t_axis(dur)
    y = np.zeros_like(t)
    for ratio, a, dmul in ((1.0, 1.0, 1.0), (2.756, 0.30 * strike, 2.4), (5.404, 0.08 * strike, 5.0)):
        f = freq * ratio
        beat = crng.uniform(0.25, 0.6)                 # Hz between the twin modes
        for sgn in (-0.5, 0.5):
            y += 0.5 * a * np.sin(2 * np.pi * (f + sgn * beat) * t + crng.uniform(0, 2 * np.pi)) \
                * np.exp(-t * decay * dmul)
    thump = lowpass(crng.normal(0, 1, len(t)), 700) * np.exp(-t * 90) * 0.12 * strike
    env = np.minimum(t / 0.006, 1.0)
    return amp * lowpass(y * env + thump, 5000)


def glass(freq, dur=1.0, amp=1.0, decay=3.2, sparkle=0.8):
    """Bell voice: now a large windchime, an octave down, ringing longer."""
    return chime(freq / 2, dur * 1.6, amp, decay=decay * 0.55, strike=0.35 + 0.4 * sparkle)


def mallet(freq, dur=0.8, amp=1.0, decay=5.0):
    """Struck voice: a short, damped chime an octave down (mellow, no click)."""
    return chime(freq / 2, dur * 1.4, amp, decay=decay * 0.6, strike=0.3)


def pad(freqs, dur=2.0, amp=1.0, attack=0.5, release=0.9):
    """Warm, slightly detuned chord pad that swells in."""
    t = t_axis(dur)
    y = np.zeros_like(t)
    for f in freqs:
        for det in (-0.004, 0.0, 0.004):
            y += np.sin(2 * np.pi * f * (1 + det) * t + rng.uniform(0, 2 * np.pi))
            y += 0.2 * np.sin(2 * np.pi * 2 * f * (1 + det) * t)
    env = np.minimum(t / attack, 1.0) ** 2
    rel = dur - release
    env *= np.where(t > rel, np.cos(np.clip((t - rel) / release, 0, 1) * np.pi / 2), 1.0)
    return amp * y / (3 * len(freqs)) * env


def air(dur=1.2, amp=1.0, peak_at=0.6):
    """Airy rising breath, like wind across snow."""
    t = t_axis(dur)
    n = highpass(lowpass(rng.normal(0, 1, len(t)), 4500), 900)
    env = np.exp(-((t - peak_at) / (dur * 0.3)) ** 2)
    return amp * n * env * 0.4


def pop(f0, f1, dur=0.35, amp=1.0, glide=0.045):
    """Bubbly pop: quick pitch glide into a clean tone."""
    t = t_axis(dur)
    k = np.clip(t / glide, 0, 1)
    freq = f0 * (f1 / f0) ** (1 - (1 - k) ** 2)
    phase = 2 * np.pi * np.cumsum(freq) / SR
    env = np.minimum(t / 0.003, 1.0) * np.exp(-t * 11)
    return amp * (np.sin(phase) + 0.12 * np.sin(2 * phase)) * env


srng = np.random.default_rng(2045)  # separate seed so the strings don't shift other sounds


def strings(freqs, dur=2.6, amp=1.0, attack=0.7, release=1.2, cutoff=1600):
    """Soft string ensemble: detuned band-limited saws, gentle vibrato, dark filter."""
    t = t_axis(dur)
    y = np.zeros_like(t)
    for f in freqs:
        for det in (-0.006, -0.002, 0.002, 0.006):
            rate = srng.uniform(4.6, 5.6)
            vib = 1 + 0.003 * np.sin(2 * np.pi * rate * t + srng.uniform(0, 2 * np.pi)) \
                * np.clip((t - 0.3) / 0.6, 0, 1)
            phase = 2 * np.pi * f * (1 + det) * np.cumsum(vib) / SR + srng.uniform(0, 2 * np.pi)
            for n in range(1, int(5000 / f)):
                y += np.sin(n * phase) / n
    env = np.minimum(t / attack, 1.0) ** 2
    rel = dur - release
    env *= np.where(t > rel, np.cos(np.clip((t - rel) / release, 0, 1) * np.pi / 2), 1.0)
    y = lowpass(lowpass(y, cutoff), cutoff)
    return amp * y / (np.max(np.abs(y)) + 1e-9) * env


def mix(*xs):
    n = max(len(x) for x in xs)
    out = np.zeros(n)
    for x in xs:
        out[:len(x)] += x
    return out


def place(track, sound, at):
    i = int(at * SR)
    end = min(len(track), i + len(sound))
    track[i:end] += sound[: end - i]


def space(mono, room=0.22, tail=1.3, predelay=0.018, bright=6000):
    """Clean, open stereo reverb with a little pre-delay."""
    pad_len = int((tail + 0.2) * SR)
    x = np.concatenate([mono, np.zeros(pad_len)])
    ir_t = t_axis(tail)
    pd = np.zeros(int(predelay * SR))
    out = []
    peak = np.max(np.abs(x)) + 1e-9
    for _ in range(2):
        ir = np.concatenate([pd, rng.normal(0, 1, len(ir_t)) * np.exp(-ir_t * 4.2 / tail * 1.3)])
        wet = lowpass(fftconvolve(x, ir)[: len(x)], bright)
        wet = highpass(wet, 250)
        wet /= np.max(np.abs(wet)) + 1e-9
        out.append(x + room * peak * wet)
    return np.stack(out, axis=1)


def cap(stereo, seconds, fade):
    """Hard length limit with a long, gentle fade into it."""
    n = min(len(stereo), int(seconds * SR))
    out = stereo[:n].copy()
    f = min(int(fade * SR), n)
    out[-f:] *= (np.cos(np.linspace(0, np.pi / 2, f)) ** 2)[:, None]
    return out


def finish(stereo, peak=0.5):
    level = np.max(np.abs(stereo), axis=1)
    last = np.nonzero(level > 1e-3 * level.max())[0][-1]
    stereo = stereo[: last + int(0.02 * SR)]
    fade = int(0.05 * SR)
    stereo[-fade:] *= np.linspace(1, 0, fade)[:, None]
    stereo -= stereo.mean(axis=0)
    return stereo * (peak / np.max(np.abs(stereo)))


def reseed(n):
    """Give each sound its own fixed random streams, so editing one sound
    never changes the random detail of any other."""
    for g, k in ((rng, 0), (crng, 1), (srng, 2)):
        g.bit_generator.state = np.random.default_rng(1000 * n + k).bit_generator.state


def motif(hits, length, room=0.18, tail=0.9, peak=0.45, pad_chord=None, pad_amp=0.2,
          strings_chord=None, strings_amp=0.3):
    """A short phrase of struck notes. hits: (time, freq, voice, amp, decay)."""
    tr = np.zeros(int((length + 1.5) * SR))
    if pad_chord:
        place(tr, pad(pad_chord, length, pad_amp, attack=0.2, release=length * 0.5), 0.0)
    if strings_chord:
        place(tr, strings(strings_chord, length, strings_amp, attack=0.3, release=length * 0.5), 0.0)
    for at, f, voice, amp, decay in hits:
        if voice in ("glass", "both"):
            place(tr, glass(f, 1.3, amp, decay=decay), at)
        if voice in ("mallet", "both"):
            place(tr, mallet(f, 0.9, amp * (0.6 if voice == "both" else 1.0), decay=decay + 1.5), at)
    return finish(space(tr, room=room, tail=tail), peak)


def build():
    s = {}

    # Login: airy swell, rising glass arpeggio, warm D major pad underneath
    reseed(1)
    tr = np.zeros(int((3.0 + 1.5) * SR))
    place(tr, air(1.3, 0.18, peak_at=0.55), 0.0)
    place(tr, pad([D4, Fs5 / 2, A4],2.6, 0.35, attack=0.6, release=1.2), 0.1)
    for i, f in enumerate((D5, Fs5, A5, D6)):
        place(tr, glass(f, 1.6, 0.55 + 0.1 * i, decay=2.4), 0.35 + i * 0.17)
    place(tr, glass(A6, 1.4, 0.18, decay=2.8, sparkle=0.4), 0.35 + 4 * 0.17)
    place(tr, strings([D4 / 4, D4 / 2, A4 / 2], 2.8, 0.5, attack=0.8, release=1.3), 0.15)  # D2 bass, D3, A3
    place(tr, strings([D4, Fs5 / 2], 2.4, 0.12, attack=0.9, release=1.2, cutoff=2200), 0.35)
    s["desktop-login"] = finish(space(tr, room=0.28, tail=1.6), 0.55)

    # Logout: falling chimes settling home. Plasma waits for this sound before it
    # logs out, and the very end can still be clipped on shutdown, so it is kept
    # under 3 s with its tail faded out early.
    reseed(2)
    tr = np.zeros(int((2.6 + 1.5) * SR))
    place(tr, pad([D4, A4], 1.9, 0.3, attack=0.25, release=1.1), 0.0)
    for i, f in enumerate((A5, Fs5)):
        place(tr, glass(f, 1.3, 0.6, decay=2.8), 0.05 + i * 0.22)
    place(tr, glass(D5, 2.0, 0.62, decay=2.6), 0.05 + 2 * 0.22)  # final note still rings, just shorter
    place(tr, strings([D4 / 4, D4 / 2, A4 / 2], 2.2, 0.48, attack=0.4, release=1.3), 0.0)  # D2 bass, D3, A3
    s["desktop-logout"] = cap(finish(space(tr, room=0.22, tail=1.0), 0.5), 2.8, fade=0.7)

    # Notification: bright, friendly two-note glass, rising a fifth
    reseed(3)
    tr = np.zeros(int((1.2 + 1.5) * SR))
    place(tr, glass(A5, 0.9, 0.7, decay=4.0), 0.0)
    place(tr, glass(E6, 1.0, 0.65, decay=3.6), 0.095)
    place(tr, mallet(A4, 0.4, 0.15), 0.0)
    s["message-new-instant"] = finish(space(tr, room=0.2, tail=1.0), 0.45)

    # Warning: two soft, even mallet taps, attention without alarm
    reseed(4)
    tr = np.zeros(int((1.0 + 1.5) * SR))
    for at in (0.0, 0.16):
        place(tr, mallet(Fs5, 0.6, 0.8, decay=6.0), at)
        place(tr, glass(Fs5, 0.5, 0.25, decay=6.0, sparkle=0.3), at)
    s["dialog-warning"] = finish(space(tr, room=0.18, tail=0.9), 0.4)

    # Error: rounder and lower, a gentle falling third, kind but clear
    reseed(5)
    tr = np.zeros(int((1.2 + 1.5) * SR))
    place(tr, mallet(E5, 0.7, 0.8, decay=5.0), 0.0)
    place(tr, mallet(Cs5, 0.9, 0.85, decay=4.0), 0.15)
    place(tr, glass(Cs5 / 2, 0.8, 0.25, decay=4.0, sparkle=0.2), 0.15)
    s["dialog-error"] = finish(space(tr, room=0.2, tail=1.0), 0.5)

    # Device plugged in: two mellow, warm tones rising a fifth
    def soft(f, dur=0.9, amp=1.0):
        tone = mix(glass(f, dur, 0.6, decay=4.0, sparkle=0.25), mallet(f / 2, dur, 0.4, decay=4.5))
        return lowpass(tone * np.minimum(t_axis(len(tone) / SR)[:len(tone)] / 0.012, 1.0), 3500) * amp

    reseed(6)
    tr = np.zeros(int((1.0 + 1.5) * SR))
    place(tr, soft(D5, amp=0.8), 0.0)
    place(tr, soft(A5, amp=0.7), 0.11)
    s["device-added"] = finish(space(tr, room=0.2, tail=0.9, bright=6000), 0.36)

    # Device removed: the same, settling down
    reseed(7)
    tr = np.zeros(int((1.0 + 1.5) * SR))
    place(tr, soft(A5, amp=0.7), 0.0)
    place(tr, soft(D5, amp=0.8), 0.11)
    s["device-removed"] = finish(space(tr, room=0.2, tail=0.9, bright=6000), 0.36)

    # ---- everyday system sounds (added after the core set; main rng order preserved) ----

    # Volume change: a tiny, dry glass tick
    reseed(8)
    tr = np.zeros(int((0.4 + 1.5) * SR))
    place(tr, glass(D6, 0.3, 1.0, decay=16.0, sparkle=0.3), 0.0)
    s["audio-volume-change"] = finish(space(tr, room=0.06, tail=0.3), 0.4)

    # Screenshot: two quick soft taps, like a quiet shutter, with a glint
    reseed(9)
    tr = np.zeros(int((0.8 + 1.5) * SR))
    for at, f in ((0.0, A5), (0.06, D6)):
        click = highpass(lowpass(rng.normal(0, 1, int(0.03 * SR)), 6000), 1200) * np.exp(-t_axis(0.03) * 160)
        place(tr, click * 0.5, at)
        place(tr, glass(f, 0.5, 0.45, decay=9.0, sparkle=0.5), at)
    s["screen-capture"] = finish(space(tr, room=0.12, tail=0.6), 0.4)

    def warm(f, dur=1.0, amp=1.0):
        tone = mix(mallet(f, dur, 0.7, decay=4.0), glass(f * 2, dur, 0.25, decay=4.5, sparkle=0.2))
        return lowpass(tone * np.minimum(t_axis(len(tone) / SR)[:len(tone)] / 0.01, 1.0), 4000) * amp

    # Power plugged in: warm rising third with a soft swell beneath
    reseed(10)
    tr = np.zeros(int((1.3 + 1.5) * SR))
    place(tr, pad([D4, Fs5 / 2], 0.9, 0.18, attack=0.15, release=0.6), 0.0)
    place(tr, warm(Fs5 / 2, amp=0.8), 0.0)
    place(tr, warm(A4, amp=0.8), 0.12)
    s["power-plug"] = finish(space(tr, room=0.2, tail=0.9, bright=6000), 0.4)

    # Power unplugged: the same third, falling
    reseed(11)
    tr = np.zeros(int((1.3 + 1.5) * SR))
    place(tr, warm(A4, amp=0.8), 0.0)
    place(tr, warm(Fs5 / 2, amp=0.8), 0.12)
    s["power-unplug"] = finish(space(tr, room=0.2, tail=0.9, bright=6000), 0.4)

    # Battery low: three gentle falling mallets, kind but noticeable
    reseed(12)
    tr = np.zeros(int((1.6 + 1.5) * SR))
    for i, f in enumerate((A5, Fs5, D5)):
        place(tr, mallet(f, 0.8, 0.8, decay=5.0), i * 0.16)
        place(tr, glass(f, 0.6, 0.2, decay=6.0, sparkle=0.2), i * 0.16)
    s["battery-low"] = finish(space(tr, room=0.18, tail=0.9), 0.45)

    # Theme demo: what System Settings plays when you preview Saal. A short,
    # unhurried windchime phrase over the pad and strings: up through the
    # D major chord, a step back, and home.
    reseed(13)
    tr = np.zeros(int((3.2 + 1.5) * SR))
    place(tr, pad([D4, Fs5 / 2, A4], 2.8, 0.26, attack=0.5, release=1.4), 0.0)
    place(tr, strings([D4 / 4, D4 / 2, A4 / 2], 3.0, 0.36, attack=0.6, release=1.5), 0.0)
    for at, f, amp in ((0.15, D5, 0.6), (0.45, Fs5, 0.62), (0.75, A5, 0.66), (1.15, Fs5, 0.5), (1.5, D6, 0.6)):
        place(tr, glass(f, 1.6, amp, decay=2.6), at)
    s["theme-demo"] = cap(finish(space(tr, room=0.24, tail=1.2), 0.5), 3.8, fade=0.9)

    # ---- the rest of Ocean's set, so nothing ever falls back to Ocean ----
    G, M, B = "glass", "mallet", "both"

    # alarm-clock-elapsed: a friendly repeating call, three times
    reseed(14)
    s["alarm-clock-elapsed"] = motif(
        [(t0 + dt, f, G, 0.7, 3.2) for t0 in (0.0, 0.7, 1.4) for dt, f in ((0.0, D5), (0.14, A5))],
        2.4, room=0.2)

    # battery-caution: two gentle falling chimes (battery-low has three)
    reseed(15)
    s["battery-caution"] = motif([(0.0, A5, B, 0.8, 5.0), (0.18, Fs5, B, 0.8, 5.0)], 1.4)

    # battery-full: a quick, contented rise
    reseed(16)
    s["battery-full"] = motif([(0.0, D5, G, 0.6, 4.0), (0.11, Fs5, G, 0.6, 4.0), (0.22, A5, G, 0.65, 3.6)], 1.5)

    # bell: a single soft chime (terminal and general bell)
    reseed(17)
    s["bell"] = motif([(0.0, A5, G, 0.8, 6.0)], 0.8, room=0.12, tail=0.6)

    # bell-window-system: the system beep, one slightly brighter chime
    reseed(18)
    s["bell-window-system"] = motif([(0.0, D6, G, 0.8, 5.5)], 0.8, room=0.12, tail=0.6)

    # button-pressed / -modifier: accessibility key feedback, tiny dry ticks
    reseed(19)
    s["button-pressed"] = motif([(0.0, D5, G, 1.0, 16.0)], 0.3, room=0.05, tail=0.3, peak=0.4)
    reseed(20)
    s["button-pressed-modifier"] = motif([(0.0, A4, G, 1.0, 16.0)], 0.3, room=0.05, tail=0.3, peak=0.4)

    # complete-media-burn / -error: disc finished, or failed
    reseed(21)
    s["complete-media-burn"] = motif([(0.0, D5, G, 0.6, 3.5), (0.16, A5, G, 0.62, 3.5), (0.32, D6, G, 0.66, 3.0)],
                                     1.8, pad_chord=[D4, A4])
    reseed(22)
    s["complete-media-error"] = motif([(0.0, E5, M, 0.8, 4.0), (0.16, Cs5, M, 0.85, 3.5)], 1.4)

    # completion-*: results of a finished task
    reseed(23)
    s["completion-success"] = motif([(0.0, D5, G, 0.65, 4.0), (0.13, Fs5, G, 0.7, 3.6)], 1.3)
    reseed(24)
    s["completion-fail"] = motif([(0.0, Fs5, M, 0.8, 4.5), (0.15, D5, M, 0.85, 4.0)], 1.3)
    reseed(25)
    s["completion-partial"] = motif([(0.0, D5, G, 0.65, 4.0), (0.13, E5, G, 0.6, 4.0)], 1.2)
    reseed(26)
    s["completion-rotation"] = motif([(0.0, A5, G, 0.6, 8.0)], 0.6, room=0.1, tail=0.5, peak=0.35)

    # dialog-error-*: heavier versions of dialog-error
    reseed(27)
    s["dialog-error-serious"] = motif([(0.0, E5, M, 0.8, 4.0), (0.15, Cs5, M, 0.85, 3.5), (0.15, A4, G, 0.3, 3.5)],
                                      1.4)
    reseed(28)
    s["dialog-error-critical"] = motif([(0.0, E5, M, 0.8, 4.0), (0.15, Cs5, M, 0.85, 3.5), (0.32, A4, B, 0.9, 3.0)],
                                       1.6, strings_chord=[D4 / 4, A4 / 2], strings_amp=0.25)

    # dialog-information / -question / -warning-auth
    reseed(29)
    s["dialog-information"] = motif([(0.0, Fs5, G, 0.75, 4.0)], 1.0, pad_chord=[D4, A4], pad_amp=0.15)
    reseed(30)
    s["dialog-question"] = motif([(0.0, A5, G, 0.65, 4.5), (0.14, B5, G, 0.65, 4.0)], 1.2)
    reseed(31)
    s["dialog-warning-auth"] = motif([(0.0, Fs5, M, 0.8, 6.0), (0.16, Fs5, M, 0.8, 6.0), (0.36, D6, G, 0.5, 4.0)],
                                     1.4)

    # game-over-*: a slow fall, or a small fanfare
    reseed(32)
    s["game-over-loser"] = motif([(0.0, D5, G, 0.65, 3.0), (0.3, Cs5, G, 0.6, 3.0), (0.6, B5 / 2, G, 0.6, 3.0),
                                  (0.95, A4, G, 0.7, 2.4)], 2.4, strings_chord=[D4 / 2, A4 / 2], strings_amp=0.25)
    reseed(33)
    s["game-over-winner"] = motif([(0.0, D5, G, 0.6, 3.0), (0.14, Fs5, G, 0.62, 3.0), (0.28, A5, G, 0.64, 3.0),
                                   (0.46, D6, G, 0.7, 2.4)], 2.4, pad_chord=[D4, Fs5 / 2, A4],
                                  strings_chord=[D4 / 4, D4 / 2, A4 / 2], strings_amp=0.3)

    # media-insert-request: asking for a disc, a gentle upward ask
    reseed(34)
    s["media-insert-request"] = motif([(0.0, A4, G, 0.7, 4.0), (0.18, D5, G, 0.7, 3.6)], 1.3)

    # message-*: chat and mail
    reseed(35)
    s["message-attention"] = motif([(0.0, A5, G, 0.65, 5.0), (0.12, A5, G, 0.6, 5.0), (0.26, D6, G, 0.7, 4.0)], 1.3)
    reseed(36)
    s["message-contact-in"] = motif([(0.0, Fs5, G, 0.6, 4.5), (0.12, A5, G, 0.62, 4.0)], 1.1)
    reseed(37)
    s["message-contact-out"] = motif([(0.0, A5, G, 0.6, 4.5), (0.12, Fs5, G, 0.62, 4.0)], 1.1)
    reseed(38)
    s["message-highlight"] = motif([(0.0, A5, G, 0.7, 4.0), (0.095, E6, G, 0.65, 3.6), (0.2, A6, G, 0.35, 4.0)], 1.2)
    reseed(39)
    s["message-new-email"] = motif([(0.0, D5, G, 0.6, 4.0), (0.12, A5, G, 0.65, 4.0), (0.26, Fs5, G, 0.6, 3.6)], 1.3)
    reseed(40)
    s["message-sent-instant"] = motif([(0.0, D6, G, 0.6, 7.0)], 0.6, room=0.1, tail=0.5, peak=0.35)

    # outcome-*: generic success / failure
    reseed(41)
    s["outcome-success"] = motif([(0.0, D5, G, 0.65, 3.8), (0.14, A5, G, 0.7, 3.4)], 1.4)
    reseed(42)
    s["outcome-failure"] = motif([(0.0, A5, M, 0.8, 4.0), (0.16, D5, M, 0.85, 3.6)], 1.4)

    # phone-incoming-call: a ring that repeats, warm rather than shrill
    reseed(43)
    s["phone-incoming-call"] = motif(
        [(t0 + dt, f, G, 0.65, 3.4) for t0 in (0.0, 1.2) for dt, f in ((0.0, D5), (0.12, Fs5), (0.24, A5), (0.36, Fs5))],
        2.6, pad_chord=[D4, A4], pad_amp=0.12)

    # service-login / -logout: signing in or out of an online account
    reseed(44)
    s["service-login"] = motif([(0.0, D5, G, 0.55, 4.5), (0.12, A5, G, 0.6, 4.0)], 1.1)
    reseed(45)
    s["service-logout"] = motif([(0.0, A5, G, 0.55, 4.5), (0.12, D5, G, 0.6, 4.0)], 1.1)

    # freedesktop names some apps use: same sounds under the other names
    s["complete"] = s["completion-success"]
    s["camera-shutter"] = s["screen-capture"]

    # Trash emptied: deliberately silent. Shipping an empty file stops the lookup
    # here, so nothing falls back to Ocean.
    for name in SILENT:
        s[name] = np.zeros((int(0.05 * SR), 2))

    return s


# Events that should make no sound at all (silent files, so there is no fallback)
SILENT = ["trash-empty"]

# Perceived loudness targets (LUFS): frequent sounds sit lower, login is the loudest moment
LOUDNESS = {
    "desktop-login": -17.5, "desktop-logout": -19.0,
    "message-new-instant": -21.0, "dialog-warning": -19.5, "dialog-error": -18.5,
    "device-added": -21.5, "device-removed": -21.5,
    "audio-volume-change": -26.0, "screen-capture": -23.0,
    "power-plug": -21.5, "power-unplug": -21.5, "battery-low": -19.5,
    "theme-demo": -19.0,
    "alarm-clock-elapsed": -18.0, "battery-caution": -20.0, "battery-full": -21.5,
    "bell": -22.0, "bell-window-system": -22.0,
    "button-pressed": -26.0, "button-pressed-modifier": -26.0,
    "complete-media-burn": -20.0, "complete-media-error": -19.0,
    "completion-success": -21.0, "completion-fail": -20.0, "completion-partial": -21.0,
    "completion-rotation": -24.0,
    "dialog-error-serious": -18.0, "dialog-error-critical": -17.5,
    "dialog-information": -21.0, "dialog-question": -21.0, "dialog-warning-auth": -19.5,
    "game-over-loser": -20.0, "game-over-winner": -19.0,
    "media-insert-request": -21.0,
    "message-attention": -20.0, "message-contact-in": -22.0, "message-contact-out": -22.0,
    "message-highlight": -20.5, "message-new-email": -21.0, "message-sent-instant": -24.0,
    "outcome-success": -20.0, "outcome-failure": -20.0,
    "phone-incoming-call": -17.5,
    "service-login": -22.0, "service-logout": -22.0,
    "complete": -21.0, "camera-shutter": -23.0,
}


if __name__ == "__main__":
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    for name, data in build().items():
        wavfile.write(out / f"{name}.wav", SR, (data * 32767).astype(np.int16))
        print(f"{name}: {len(data) / SR:.2f}s")
