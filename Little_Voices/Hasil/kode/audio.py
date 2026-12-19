"""Original sound design and score for Little Voices, synthesised with numpy.

Nothing here is sampled: rain, room tone, paper, drips, knocks, birds and
music are all generated from noise, sines and plucked strings, so the mix
is reproducible offline. Usage: python3 Hasil/kode/audio.py [narasi.wav]
Writes Hasil/kode/build/mix.wav (48 kHz, 24-bit stereo).
An optional narration WAV (mono or stereo, any rate ffmpeg reads) is mixed
in front and the beds duck under it.
"""
from pathlib import Path
import json, subprocess, sys, wave
import numpy as np

KODE = Path(__file__).resolve().parent
BUILD = KODE / 'build'
SR = 48000
rng = np.random.default_rng(1717)

spec = json.loads((KODE / 'timeline_final.json').read_text(encoding='utf-8'))
SC = {s['adegan']: s for s in spec['adegan']}
CUE = {c['nomor']: c for s in spec['adegan'] for c in s['cue']}
DUR = spec['durasi_detik']
N = int(round(DUR * SR))
t_axis = np.arange(N) / SR


def S(n):  return SC[n]['mulai_frame'] / spec['fps']
def E(n):  return SC[n]['akhir_frame'] / spec['fps']
def C(n):  return CUE[n]['mulai_ms'] / 1000
def CE(n): return CUE[n]['akhir_ms'] / 1000


# ---------------------------------------------------------------- helpers
def env(points, ramp=None):
    """Piecewise-linear envelope over the whole film from (time, value) pairs."""
    pts = sorted(points)
    return np.interp(t_axis, [p[0] for p in pts], [p[1] for p in pts]).astype(np.float32)


def steps(segments, ramp=0.04):
    """Hard-cut envelope: [(start, end, value)], with tiny ramps against clicks."""
    pts = [(0, 0.0)]
    for a, b, v in segments:
        v0 = v if isinstance(v, (tuple, list)) else (v, v)
        pts += [(a, 0.0), (a + ramp, v0[0]), (b - ramp, v0[1]), (b, 0.0)]
    pts.append((DUR + 1, 0.0))
    pts.sort(key=lambda p: p[0])
    # remove zero dips between adjacent segments that share a boundary
    return env(pts)


def fft_filter(x, resp):
    """Zero-phase filter; resp(freq_array) -> gain array."""
    n = len(x)
    nf = 1 << int(np.ceil(np.log2(n)))
    X = np.fft.rfft(x, nf)
    f = np.fft.rfftfreq(nf, 1 / SR)
    return np.fft.irfft(X * resp(f), nf)[:n].astype(np.float32)


def bandpass(lo, hi, order=2):
    def r(f):
        f = np.maximum(f, 1e-3)
        g = np.ones_like(f)
        if lo: g /= np.sqrt(1 + (lo / f) ** (2 * order))
        if hi: g /= np.sqrt(1 + (f / hi) ** (2 * order))
        return g
    return r


def pink_resp(slope=-0.5):
    return lambda f: np.where(f > 20, (np.maximum(f, 20) / 1000) ** slope, 0)


def noise(n=N):
    return rng.standard_normal(n).astype(np.float32)


def conv(x, k):
    n = len(x) + len(k) - 1
    nf = 1 << int(np.ceil(np.log2(n)))
    return np.fft.irfft(np.fft.rfft(x, nf) * np.fft.rfft(k, nf), nf)[:len(x)].astype(np.float32)


def place(buf, sig, at, gain=1.0, pan=0.0):
    """Add mono `sig` into stereo `buf` at time `at` (s) with equal-power pan."""
    i = int(round(at * SR))
    if i >= N or i + len(sig) <= 0:
        return
    s = sig[max(0, -i): N - i] * gain
    i = max(i, 0)
    a = (pan + 1) * np.pi / 4
    buf[0, i:i + len(s)] += s * np.cos(a)
    buf[1, i:i + len(s)] += s * np.sin(a)


def tt(d):
    return np.arange(int(d * SR)) / SR


def norm(x):
    m = np.max(np.abs(x)) or 1.0
    return x / m


# ---------------------------------------------------------------- sources
def drip(size=1.0):
    """Water drop into water: a bubble whose pitch rises, plus a soft tick."""
    d = 0.16 * size + 0.05
    t = tt(d)
    f0 = 900 / size
    f = f0 * (1 + 0.9 * (1 - np.exp(-t / 0.018)))
    ph = 2 * np.pi * np.cumsum(f) / SR
    body = np.sin(ph) * np.exp(-t / (0.028 * size))
    tick = noise(len(t)) * np.exp(-t / 0.002) * 0.25
    return norm(body + fft_filter(tick, bandpass(2000, 9000))).astype(np.float32)


def plung():
    """The big one: deep bubble in the bucket that becomes the gutter splash."""
    t = tt(1.4)
    f = 260 * (1 + 1.2 * (1 - np.exp(-t / 0.05)))
    body = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.12)
    sub = np.sin(2 * np.pi * 95 * t) * np.exp(-t / 0.09) * 0.6
    spl = fft_filter(noise(len(t)), bandpass(700, 7000)) * np.exp(-t / 0.09) * 0.35
    spl2 = fft_filter(noise(len(t)), bandpass(1500, 9000)) * (np.exp(-np.abs(t - 0.07) / 0.02)) * 0.12
    return norm(body + sub + spl + spl2).astype(np.float32)


def rustle(d=0.5, lo=900, hi=8000, rough=40):
    t = tt(d)
    am = np.abs(fft_filter(noise(len(t)), bandpass(None, rough))) * 3
    sh = np.sin(np.pi * np.clip(t / d, 0, 1)) ** 0.7
    return norm(fft_filter(noise(len(t)), bandpass(lo, hi)) * am * sh).astype(np.float32)


def thump(f=110, d=0.35, bright=0.3):
    t = tt(d)
    body = np.sin(2 * np.pi * f * t * (1 + 0.4 * np.exp(-t / 0.02))) * np.exp(-t / 0.07)
    click = fft_filter(noise(len(t)), bandpass(300, 3000)) * np.exp(-t / 0.008) * bright
    return norm(body + click).astype(np.float32)


def knock():
    t = tt(0.3)
    modes = [(185, 0.05, 1), (342, 0.035, .6), (571, 0.025, .45), (930, .012, .25)]
    x = sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t / d) for f, d, a in modes)
    x += fft_filter(noise(len(t)), bandpass(800, 5000)) * np.exp(-t / 0.004) * 0.6
    return norm(x).astype(np.float32)


def metal(d=0.9):
    t = tt(d)
    modes = [(312, .3), (517, .22), (811, .18), (1233, .12), (1777, .09), (2690, .06)]
    x = sum(np.sin(2 * np.pi * f * t + rng.uniform(0, 6)) * np.exp(-t / dd) for f, dd in modes)
    x += noise(len(t)) * np.exp(-t / 0.01) * 0.8
    return norm(x).astype(np.float32)


def key_click():
    t = tt(0.05)
    x = fft_filter(noise(len(t)), bandpass(1800, 7000)) * np.exp(-t / 0.004)
    x += np.sin(2 * np.pi * 1300 * t) * np.exp(-t / 0.006) * 0.4
    return norm(x).astype(np.float32)


def tap():
    t = tt(0.04)
    x = fft_filter(noise(len(t)), bandpass(600, 3500)) * np.exp(-t / 0.003)
    return norm(x).astype(np.float32)


def buzz(d=0.45):
    """Phone vibrating on a wooden desk."""
    t = tt(d)
    m = np.sign(np.sin(2 * np.pi * 172 * t)) * 0.6 + np.sin(2 * np.pi * 344 * t) * 0.3
    sh = np.clip(np.minimum(t / 0.02, (d - t) / 0.04), 0, 1)
    return norm(fft_filter(m * sh, bandpass(90, 1800))).astype(np.float32)


def blip(f1=1320, f2=1760):
    t = tt(0.26)
    a = np.sin(2 * np.pi * f1 * t) * np.exp(-t / 0.05) * (t < 0.12)
    b = np.sin(2 * np.pi * f2 * t) * np.exp(-(t - 0.11).clip(0) / 0.07) * (t >= 0.11)
    return norm(a + b).astype(np.float32)


def whoosh(d=0.5):
    t = tt(d)
    x = noise(len(t))
    sh = np.sin(np.pi * t / d) ** 2
    return norm(fft_filter(x * sh, bandpass(1200, 6000))).astype(np.float32)


def chirp():
    d = rng.uniform(0.05, 0.12)
    t = tt(d)
    f0, f1 = rng.uniform(2600, 4200), rng.uniform(3200, 5600)
    f = f0 + (f1 - f0) * (t / d) ** rng.uniform(0.5, 2)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * t / d) ** 2
    return x.astype(np.float32)


def bird_phrase():
    out = []
    for _ in range(rng.integers(2, 6)):
        out.append(chirp())
        out.append(np.zeros(int(rng.uniform(0.03, 0.09) * SR), np.float32))
    return np.concatenate(out)


def scooter(start, end):
    """Small four-stroke scooter: kick start, idle, pull away and fade down the street."""
    d = end - start
    t = tt(d)
    kick = 0.35
    fire = np.interp(t, [0, kick, kick + 1.2, kick + 2.2, kick + 3.5, d], [0, 0, 14, 26, 31, 31])
    ph = 2 * np.pi * np.cumsum(fire) / SR
    pulses = sum(np.sin(k * ph + 0.4 * k) / k ** 0.8 for k in range(1, 14))
    rough = fft_filter(noise(len(t)), bandpass(80, 900)) * (0.6 + 0.4 * np.sin(ph) ** 8)
    eng = fft_filter(pulses + 0.6 * rough, bandpass(35, 1600))
    on = np.clip((t - kick) / 0.15, 0, 1)
    away = np.interp(t, [0, kick + 2.2, d], [1, 1, 0.35])      # rolling away
    x = eng * on * away
    k = np.zeros_like(t)                                         # kick lever + starter clatter
    kk = int(kick * SR)
    k[:kk] = fft_filter(noise(kk), bandpass(300, 3000)) * np.exp(-tt(kick) / 0.08)
    tyre = fft_filter(noise(len(t)), bandpass(600, 5000)) * np.clip((t - kick - 2.0) / 1.0, 0, 1) * away * 0.25
    return norm(x + k * 0.5 + tyre).astype(np.float32)


def footstep():
    t = tt(0.22)
    x = np.sin(2 * np.pi * 70 * t) * np.exp(-t / 0.03) * 0.6
    x += fft_filter(noise(len(t)), bandpass(900, 7000)) * np.exp(-t / 0.05) * 0.5
    return norm(x).astype(np.float32)


# ---------------------------------------------------------------- instruments
A4 = 440.0
NOTE = {'C': -9, 'D': -7, 'E': -5, 'F': -4, 'G': -2, 'A': 0, 'B': 2}


def hz(name):
    """'F#4' -> Hz."""
    letter, rest = name[0], name[1:]
    acc = 0
    while rest and rest[0] in '#b':
        acc += 1 if rest[0] == '#' else -1
        rest = rest[1:]
    return A4 * 2 ** ((NOTE[letter] + acc + 12 * (int(rest) - 4)) / 12)


def piano(f, dur=2.5, vel=0.6):
    d = dur + 1.2
    t = tt(d)
    x = np.zeros_like(t)
    B = 0.00035
    for k in range(1, 10):
        fk = f * k * np.sqrt(1 + B * k * k)
        if fk > 16000: break
        t60 = 3.4 * (220 / f) ** 0.35 / k ** 0.55
        amp = (vel ** (0.6 + 0.15 * k)) / k ** 1.15
        x += amp * np.sin(2 * np.pi * fk * t + 0.3 * k) * np.exp(-6.9 * t / t60)
    x *= np.minimum(t / 0.004, 1)
    rel = np.clip((d - t) / 1.2, 0, 1) ** 2  # damper
    x *= np.where(t > dur, rel, 1)
    ham = fft_filter(noise(len(t)), bandpass(500, 4000)) * np.exp(-t / 0.006) * 0.04 * vel
    return (x + ham).astype(np.float32) * 0.5


def pluck(f, dur=2.0, vel=0.6, bright=0.5):
    """Karplus-Strong nylon-ish string."""
    n = int(dur * SR)
    P = int(SR / f)
    y = np.zeros(n + P + 1, np.float32)
    exc = rng.uniform(-1, 1, P).astype(np.float32)
    exc = fft_filter(exc, bandpass(None, 1500 + 6000 * bright))[:P] if P > 64 else exc
    y[:P] = exc * vel
    decay = 0.996
    i = P
    while i < len(y):
        j = min(i + P, len(y))
        seg = y[i - P:j - P]
        nxt = np.concatenate([y[i - P + 1:j - P + 1]])
        y[i:j] = decay * 0.5 * (seg + nxt[:len(seg)])
        i = j
    out = y[P:P + n]
    t = tt(n / SR)
    out *= np.clip((dur - t) / 0.08, 0, 1)
    return out.astype(np.float32) * 0.8


def pad(freqs, dur, vel=0.3, attack=1.5, release=2.0, bright=0.5):
    d = dur + release
    t = tt(d)
    x = np.zeros_like(t)
    for f in freqs:
        for det in (-0.12, 0.0, 0.11):
            ff = f * 2 ** (det / 12)
            for k in range(1, 8):
                if ff * k > 9000: break
                x += np.sin(2 * np.pi * ff * k * t + rng.uniform(0, 6)) * (bright ** (k - 1)) / k
    sh = np.minimum(t / attack, 1) * np.where(t > dur, np.clip(1 - (t - dur) / release, 0, 1), 1)
    sh = sh ** 1.5
    trem = 1 + 0.06 * np.sin(2 * np.pi * 0.23 * t)
    return (x * sh * trem * vel / (len(freqs) * 6)).astype(np.float32)


def chord(names):
    return [hz(n) for n in names.split()]


# ---------------------------------------------------------------- reverb
def reverb_ir(seconds=2.6, damp=4500, pre=0.012):
    t = tt(seconds)
    ir = np.stack([noise(len(t)), noise(len(t))])
    e = np.exp(-6.9 * t / seconds)
    ir *= e
    ir = np.stack([fft_filter(ch, bandpass(180, damp)) for ch in ir])
    z = np.zeros((2, int(pre * SR)), np.float32)
    ir = np.concatenate([z, ir], axis=1)
    return ir / np.sqrt(np.sum(ir ** 2) / 2)


def reverb(buf, ir, wet):
    out = np.stack([conv(buf[c], ir[c]) for c in range(2)])
    return buf + out * wet


# ---------------------------------------------------------------- the mix
def build(narration=None):
    amb = np.zeros((2, N), np.float32)   # rain and rooms (dry-ish)
    sfx = np.zeros((2, N), np.float32)   # spot effects
    mus = np.zeros((2, N), np.float32)   # score

    # ---- rain bed: bright (outside) and dark (through walls) versions
    def rain_layer():
        hiss = fft_filter(noise(), lambda f: bandpass(350, 9000)(f) * pink_resp(-0.35)(f))
        imp = np.zeros(N, np.float32)
        k = rng.poisson(240 * DUR)
        idx = rng.integers(0, N, k)
        imp[idx] = rng.standard_normal(k) * rng.uniform(0.2, 1, k) ** 2
        pat = fft_filter(imp, bandpass(1400, 7500)) * 6
        rumble = fft_filter(noise(), bandpass(40, 260)) * 0.8
        return hiss + pat + rumble
    rainL, rainR = rain_layer(), rain_layer()
    rain_out = np.stack([rainL, rainR])
    rain_in = np.stack([fft_filter(rainL, bandpass(60, 1500, 3)), fft_filter(rainR, bandpass(60, 1500, 3))]) * 1.6
    # roof patter (seng): ringing impacts
    imp = np.zeros(N, np.float32)
    k = rng.poisson(55 * DUR)
    imp[rng.integers(0, N, k)] = rng.uniform(0.2, 1, k) ** 2
    ring = metal(0.12) * np.exp(-tt(0.12) / 0.03)
    roof = conv(imp, ring) * 0.5
    roof = np.stack([roof, np.roll(roof, 913)])

    lvl_out = steps([
        (S(1), E(1), (0.55, 0.42)),
        (S(6), C(30), (0.5, 0.35)),
        (S(13), C(72) + 0.2, 0.12), (C(72) + 0.2, E(13), (0.55, 0.45)),
        (S(15), E(15), (0.16, 0.0)),
    ])
    lvl_in = steps([
        (S(1), E(1), 0.12),
        (S(3), E(3), 0.32), (S(4), E(4), 0.18),
        (S(6), E(6), (0.55, 0.6)),
        (S(7), C(39) - 0.6, 0.42), (C(39) - 0.6, C(39) - 0.1, (0.42, 0.06)),
        (C(39) - 0.1, E(7), (0.06, 0.25)),
        (S(8), E(8), (0.3, 0.2)),
        (S(11), E(11), (0.0, 0.0)),
        (S(12), E(12), 0.24), (S(13), E(13), 0.28),
        (S(14), E(14), (0.2, 0.02)),
    ], ramp=0.05)
    # scene 11: rain returns slowly as he comes back to the kiosk, gone before "Kita."
    lvl_in += env([(S(11), 0), (S(11) + 3.0, 0.0), (C(63), 0.22), (CE(64) - 0.1, 0.03),
                   (CE(64) + 0.3, 0.0), (DUR, 0)]) * (t_axis < E(11))
    lvl_roof = steps([(S(6), E(6), (0.5, 0.25)), (S(13), E(13), 0.15), (S(1), E(1), 0.08)])
    amb += rain_out * lvl_out * 0.12 + rain_in * lvl_in * 0.12 + roof * lvl_roof * 0.12

    # ---- room tone: copier fan + lamp hum in the kiosk at night
    hum = sum(np.sin(2 * np.pi * 100 * k * t_axis) / k ** 1.4 for k in range(1, 6)).astype(np.float32)
    fan = fft_filter(noise(), bandpass(120, 700))
    room = hum * 0.01 + fan * 0.05
    lvl_room = steps([(S(3), E(3), 1), (S(4), E(4), 0.6), (S(6), E(6), 0.6), (S(7), E(7), 1),
                      (S(8), E(8), 1), (C(60), E(11), 0.5), (S(12), E(12), 1), (S(13), E(13), 0.6),
                      (S(14), E(14), (1, 0.5))])
    amb += np.stack([room, np.roll(room, 2400)]) * lvl_room * 0.5

    # ---- daytime campus (2) and afternoon street (5): air, distant traffic
    air = fft_filter(noise(), lambda f: bandpass(80, 5000)(f) * pink_resp(-0.8)(f))
    traffic = fft_filter(noise(), bandpass(60, 400)) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.07 * t_axis))
    day = air * 0.04 + traffic * 0.05
    amb += np.stack([day, np.roll(day, 5000)]) * steps([(S(2), E(2), 0.9), (S(5), E(5), 0.7)])

    # ---- golden-hour village (9, 10): breeze, insects, birds, far-off play
    breeze = fft_filter(noise(), bandpass(100, 1800)) * (0.5 + 0.5 * np.sin(2 * np.pi * 0.11 * t_axis) ** 2)
    insects = fft_filter(noise(), bandpass(4200, 6200, 3)) * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 28 * t_axis)))
    vil = breeze * 0.05 + insects * 0.012
    lvl_vil = steps([(S(9) + 0.35, E(10), 1)]) + env([(0, 0), (S(11) - 0.01, 0), (S(11), 0.6), (S(11) + 4, 0.0), (DUR, 0)])
    amb += np.stack([vil, np.roll(vil, 3100)]) * lvl_vil
    t0 = S(9) + 1.0
    while t0 < E(10) - 0.5:
        place(sfx, bird_phrase(), t0, 0.025, rng.uniform(-0.8, 0.8))
        t0 += rng.uniform(1.4, 3.2)
    for at in (S(9) + 3.2, S(9) + 7.5, S(10) + 2.1, S(10) + 9.0):  # distant kicks
        place(sfx, fft_filter(thump(90, 0.25, 0.6), bandpass(80, 1200)), at, 0.05, rng.uniform(-0.5, 0.5))

    # ---- dawn birds (14 → 15)
    t0 = C(79)
    while t0 < DUR - 1:
        g = 0.012 if t0 < S(15) else 0.022
        place(sfx, bird_phrase(), t0, g, rng.uniform(-0.9, 0.9))
        t0 += rng.uniform(1.0, 2.6)
    amb += np.stack([air, np.roll(air, 7000)]) * 0.035 * env([(0, 0), (C(79), 0), (S(15), 0.6), (DUR, 0.8)])

    # ---- spot effects, scene by scene
    place(sfx, buzz(), C(2) + 0.15, 0.10, -0.2)                     # 1: the group again
    place(sfx, buzz(), C(2) + 0.75, 0.08, -0.2)
    place(sfx, blip(), S(2) + 0.1, 0.06, 0.1)                       # 2: photo arrives
    place(sfx, tap(), C(6) + 0.05, 0.08)                            #    he calls
    for i, at in enumerate(np.linspace(C(10), C(10) + 1.0, 4)):    # 3: scrolling
        place(sfx, tap(), at, 0.03, 0.1)
    place(sfx, rustle(0.6, 600, 6000), C(19), 0.06, 0.2)           # 4: binding
    place(sfx, thump(120, 0.35), C(19) + 0.55, 0.12, 0.15)
    place(sfx, rustle(0.4, 500, 5000), C(20) - 0.3, 0.04, -0.2)
    for k in range(9):                                              # 5: pencil
        place(sfx, rustle(rng.uniform(0.12, 0.3), 2500, 9000, 90), C(24) + 0.2 + k * 0.42, 0.035, 0.15)
    for k in range(6):                                              #    calculator
        place(sfx, key_click(), C(26) - 1.3 + k * 0.19 + rng.uniform(0, 0.04), 0.05, -0.2)
    gust = fft_filter(noise(int(3.2 * SR)), bandpass(80, 1400)) * np.sin(np.pi * tt(3.2) / 3.2) ** 2
    place(sfx, norm(gust), C(28) - 0.3, 0.16, -0.3)                 # 6: wind lifts the tin
    place(sfx, metal(1.1), C(28) + 0.35, 0.07, 0.4)
    place(sfx, metal(0.7), C(28) + 0.62, 0.045, 0.5)
    splash = fft_filter(noise(int(0.8 * SR)), bandpass(500, 8000)) * np.exp(-tt(0.8) / 0.18)
    place(sfx, norm(splash), C(29), 0.09, 0.2)
    place(sfx, thump(95, 0.4, 0.5), C(30) + 1.0, 0.10, -0.1)        #    cartons
    place(sfx, rustle(0.5, 300, 3000, 25), C(30) + 1.1, 0.05, -0.1)
    place(sfx, thump(150, 0.3, 0.6), C(30) + 2.0, 0.08, 0.1)
    place(sfx, thump(240, 0.25, 0.4), C(31) + 0.5, 0.10, 0.3)       #    bucket on chair
    # drips into the bucket from the moment it is placed until the Plung
    drips = list(np.arange(C(31) + 1.1, C(42), 1.37) + rng.uniform(-0.12, 0.12, 100)[:len(np.arange(C(31) + 1.1, C(42), 1.37))])
    drips += [C(42) + 0.05, CE(42) + 0.1]                            # 8: "di sela dua tetes air"
    for at in drips:
        if S(7) <= at < E(7) or S(8) <= at < E(8):
            g = 0.045
        else:
            g = 0.07
        place(sfx, drip(rng.uniform(0.85, 1.1)), at, g, 0.35)
    place(sfx, plung(), C(47) - 0.02, 0.28, 0.0)                     # 9: bucket → gutter
    place(sfx, rustle(0.35, 800, 6000), C(50) + 0.6, 0.04, -0.3)     #    ball lifted
    for k in range(6):                                               #    Putri running
        place(sfx, fft_filter(footstep(), bandpass(80, 4000)), C(51) + 0.2 + k * 0.27, 0.035, 0.3 - k * 0.08)
    place(sfx, tap(), C(66) + 0.2, 0.05)                              # 12: opens chat
    for rep in range(3):                                              #    types, deletes x3
        base = C(67) + rep * 1.15
        for k in range(5): place(sfx, tap(), base + k * 0.11, 0.04, 0.05)
    for k in range(10): place(sfx, tap(), C(68) + 0.1 + k * 0.08, 0.03, 0.05)
    for k in range(22): place(sfx, tap(), C(69) + k * 0.13 + rng.uniform(0, 0.03), 0.04, 0.05)
    place(sfx, whoosh(0.45), CE(70) - 0.55, 0.05, 0.2)                #    sent
    for k, d in enumerate((0.1, 0.36, 0.62)):                         # 13: knock knock knock
        place(sfx, knock(), C(71) + d, 0.28, -0.25)
    place(sfx, metal(0.4), C(72) + 0.05, 0.03, -0.3)                  #    door latch
    place(sfx, rustle(0.8, 200, 2500, 15), C(74), 0.04, -0.1)         #    wet raincoat
    # 14: typing that slows down, the print key, the copier, the warm page
    t0 = S(14) + 0.15
    while t0 < C(80):
        place(sfx, key_click(), t0, 0.04, rng.uniform(-0.15, 0.15))
        frac = (t0 - S(14)) / (C(80) - S(14))
        t0 += rng.uniform(0.07, 0.16) / max(0.12, 1 - frac) ** 1.3 * 0.9
    place(sfx, key_click(), C(80) + 0.55, 0.09, 0.0)                  #    print
    dprint = 3.4
    tp = tt(dprint)
    motor = (np.sin(2 * np.pi * 92 * tp) * 0.5 + fft_filter(noise(len(tp)), bandpass(300, 2500)) * 0.4)
    motor *= (0.7 + 0.3 * np.sign(np.sin(2 * np.pi * 11 * tp))) * np.clip(np.minimum(tp / 0.3, (dprint - tp) / 0.4), 0, 1)
    place(sfx, norm(motor).astype(np.float32), C(80) + 0.8, 0.05, 0.25)
    place(sfx, rustle(1.4, 400, 5000, 12), C(81) + 0.1, 0.07, 0.2)    #    the page slides out
    # 15: drizzle on the umbrella, seventeen steps, two people
    umb = np.zeros(N, np.float32)
    k = int(30 * (E(15) - S(15)))
    umb[rng.integers(int(S(15) * SR), int(E(15) * SR), k)] = rng.uniform(0.2, 1, k)
    umb = conv(umb, fft_filter(noise(int(0.03 * SR)), bandpass(600, 3000)) * np.exp(-tt(0.03) / 0.006))
    amb += np.stack([umb, umb]) * 0.05 * env([(0, 0), (S(15), 0.0), (S(15) + 0.05, 1), (C(86), 0.5), (DUR - 1.5, 0), (DUR, 0)])
    var = spec.get('varian', {}).get('kode')
    if var == 'A':     # Dimas kick-starts the scooter and they ride the seventeen steps
        place(sfx, scooter(C(84) + 0.4, DUR), C(84) + 0.4, 0.11, 0.1)
    elif var == 'C':   # he walks alone, sends the message; Dimas waits by the gate
        place(sfx, whoosh(0.45), CE(85) - 0.5, 0.05, 0.1)
        for i, at in enumerate(np.linspace(C(86), CE(87) - 0.1, 9)):
            place(sfx, footstep(), at, 0.045, -0.1 if i % 2 else 0.1)
    else:              # seventeen steps, two people
        step_t = np.linspace(C(84) + 0.9, CE(87) - 0.1, 17)
        for i, at in enumerate(step_t):
            place(sfx, footstep(), at, 0.05, -0.15 if i % 2 else 0.05)
            place(sfx, footstep(), at + 0.11, 0.035, 0.25 if i % 2 else 0.1)

    # ---- score ---------------------------------------------------------
    # 1: no music. In the pause after "Kamu kapan?" one open fifth, very low.
    place(mus, piano(hz('B1'), 2.4, 0.35), CE(3) + 0.05, 0.9, -0.2)
    place(mus, piano(hz('F#2'), 2.4, 0.3), CE(3) + 0.05, 0.6, 0.2)
    # 2: daylight. A bright little guitar figure that stops at "Dasi itu punyaku."
    beat = 60 / 112
    arp = ['D3', 'A3', 'D4', 'F#4', 'A3', 'D4', 'B2', 'F#3', 'B3', 'D4', 'F#3', 'B3',
           'G2', 'D3', 'G3', 'B3', 'D3', 'G3', 'A2', 'E3', 'A3', 'C#4', 'E3', 'A3']
    t0, i = S(2) + 0.25, 0
    while t0 < C(8) - 0.15:
        place(mus, pluck(hz(arp[i % len(arp)]), 1.6, 0.5 + 0.1 * (i % 3 == 0)), t0, 0.32,
              -0.3 if i % 2 else 0.3)
        t0 += beat / 2
        i += 1
    place(mus, pad(chord('G2 D3 B3'), CE(9) - C(8), 0.18, attack=0.8, release=0.6, bright=0.35), C(8), 1.0)
    # 3: night drone, barely there
    place(mus, pad(chord('B1 F#2'), E(3) - S(3) - 0.5, 0.25, attack=2.5, release=0.4, bright=0.3), S(3), 1.0)
    # 4: sparse piano, slowing on "namaku"
    notes4 = [(C(16), 'B3'), (C(17) + 0.6, 'D4'), (C(18), 'F#4'), (C(19) + 0.4, 'E4'), (C(19) + 2.0, 'D4'),
              (C(20) + 0.2, 'C#4'), (C(20) + 1.4, 'B3')]
    for at, n in notes4:
        place(mus, piano(hz(n), 2.6, 0.38), at, 0.8, 0.1)
    place(mus, piano(hz('B2'), 3.5, 0.3), C(16), 0.6, -0.2)
    place(mus, piano(hz('G2'), 3.5, 0.3), C(19) + 0.4, 0.6, -0.2)
    # 5: afternoon, two soft dyads, then nothing after the number
    place(mus, piano(hz('G3'), 2.5, 0.3), C(21), 0.6); place(mus, piano(hz('D4'), 2.5, 0.3), C(21), 0.5)
    place(mus, piano(hz('A3'), 2.5, 0.3), C(23), 0.6); place(mus, piano(hz('E4'), 2.5, 0.28), C(23), 0.5)
    # 6: storm, then piano enters when he finally cries
    place(mus, pad(chord('B1 F#2 D3'), E(6) - C(32), 0.22, attack=1.2, release=0.3, bright=0.3), C(32), 1.0)
    for k, n in enumerate(['F#4', 'E4', 'D4', 'C#4']):
        place(mus, piano(hz(n), 2.0, 0.34), C(32) + 0.3 + k * 1.15, 0.75, 0.15)
    # 7: low and still; everything falls away before the last question
    place(mus, pad(chord('E2 B2 G3'), C(39) - 0.6 - S(7), 0.2, attack=1.5, release=0.5, bright=0.3), S(7), 1.0)
    # 8: the small voice: a high, soft voice of the piano, then a resolve when he nods
    place(mus, pad(chord('G2 D3'), E(8) - S(8), 0.14, attack=2.0, release=0.4, bright=0.25), S(8), 1.0)
    for k, n in enumerate(['D6', 'A5', 'B5', 'F#5']):
        place(mus, piano(hz(n), 1.6, 0.22), C(44) + k * 0.55, 0.45, 0.35)
    place(mus, piano(hz('D3'), 3.0, 0.32), C(46) + 0.6, 0.7, -0.1)
    place(mus, piano(hz('F#3'), 3.0, 0.3), C(46) + 0.6, 0.55, 0.0)
    place(mus, piano(hz('A3'), 3.0, 0.3), C(46) + 0.6, 0.5, 0.1)
    # 9-10: golden flashback. The "Kita" theme on guitar and piano.
    theme = [('A4', 1), ('F#4', .5), ('A4', .5), ('B4', 1), ('A4', 1),
             ('F#4', 1.5), ('E4', .5), ('D4', 2),
             ('B3', 1), ('D4', .5), ('E4', .5), ('F#4', 1), ('A4', 1),
             ('E4', 4),
             ('A4', 1), ('F#4', .5), ('A4', .5), ('B4', 1), ('D5', 1),
             ('C#5', 1.5), ('B4', .5), ('A4', 2),
             ('G4', 1), ('F#4', 1), ('E4', 1), ('D4', 1),
             ('D4', 4)]
    harm = ['D3 A3', 'B2 F#3', 'G2 D3', 'A2 E3', 'D3 A3', 'F#2 C#3', 'G2 A2', 'D3 A3']

    def play_theme(start, bpm, mel_gain, inst, bars=range(8), arp_gain=0.22, pad_gain=0.0, last_hold=4.0):
        b = 60 / bpm
        pos = 0.0
        bar_start = {}
        acc = 0.0
        idx = 0
        for bar in range(8):  # map melody beats to bars (4 beats each)
            bar_start[bar] = bar * 4
        for n, d in theme:
            bar = int(pos // 4)
            if bar in bars:
                at = start + (pos - min(bars) * 4) * b
                dur = d * b + (last_hold if (bar == max(bars) and pos + d >= (max(bars) + 1) * 4) else 0.3)
                place(mus, inst(hz(n), dur, 0.5), at, mel_gain, 0.05)
            pos += d
        for bar in bars:
            base = start + (bar - min(bars)) * 4 * b
            lo, hi = harm[bar].split()
            for k in range(4):
                nn = [lo, hi, hz_up(hi), hi][k]
                f = hz(nn) if isinstance(nn, str) else nn
                place(mus, pluck(f, 1.8, 0.45, 0.3), base + k * b, arp_gain, -0.35 + 0.2 * k)
            if pad_gain:
                place(mus, pad([hz(lo), hz(hi), hz(hi) * 1.26], 4 * b, 0.2, attack=1.0, release=1.5, bright=0.3),
                      base, pad_gain)
        return start + len(list(bars)) * 4 * b

    def hz_up(n):
        return hz(n) * 2

    end_fb = play_theme(C(48) - 0.2, 92, 0.5, lambda f, d, v: pluck(f, d + 0.6, 0.55, 0.7), bars=range(8),
                        arp_gain=0.2)
    # 11: "Tiga dan empat." three notes, then four
    for k in range(3):
        place(mus, piano(hz(['D4', 'E4', 'F#4'][k]), 1.2, 0.33), C(62) + k * 0.16, 0.6, -0.2 + k * 0.1)
    for k in range(4):
        place(mus, piano(hz(['D4', 'E4', 'F#4', 'A4'][k]), 1.6, 0.35), C(62) + 0.62 + k * 0.14, 0.6, 0.1 + k * 0.08)
    # silence, then one warm chord for "Kita."
    kita = C(65)
    for n, g in (('D2', .7), ('A2', .5), ('F#3', .45), ('E4', .3), ('A4', .35), ('D5', .3)):
        place(mus, piano(hz(n), E(11) - kita + 0.5, 0.42), kita, g * 0.9, rng.uniform(-0.3, 0.3))
    place(mus, pad(chord('D3 A3 E4 F#4'), E(11) - kita, 0.22, attack=0.6, release=0.35, bright=0.35), kita, 1.0)
    # 12: hesitation pulse, then the theme's first phrase, slower
    for k in range(int((C(69) - C(67)) / 0.86)):
        place(mus, thump(52, 0.5, 0.05), C(67) + k * 0.86, 0.08)
    play_theme(C(69), 76, 0.55, lambda f, d, v: piano(f, d, 0.45), bars=range(2), arp_gain=0.0,
               pad_gain=0.6, last_hold=1.0)
    # 13: small humour after "boleh gantian?"
    place(mus, pluck(hz('A4'), 0.5, 0.5, 0.6), CE(76) - 0.55, 0.25, 0.2)
    place(mus, pluck(hz('D5'), 0.9, 0.55, 0.6), CE(76) - 0.32, 0.25, -0.1)
    # 14: dawn. The theme on piano over a pad, arriving at "namaku"
    end14 = play_theme(S(14) + 0.3, 88, 0.55, lambda f, d, v: piano(f, d, 0.48), bars=range(4, 8),
                       arp_gain=0.12, pad_gain=0.5, last_hold=1.5)
    # 15: the old question (the open fifth from the opening), answered in D
    place(mus, piano(hz('B1'), 1.8, 0.3), C(83) + 0.1, 0.75, -0.2)
    place(mus, piano(hz('F#2'), 1.8, 0.26), C(83) + 0.1, 0.5, 0.2)
    for n, g in (('D2', .6), ('A2', .45), ('D3', .45), ('F#3', .4), ('A3', .35)):
        place(mus, piano(hz(n), 3.0, 0.4), C(84) + 0.05, g, rng.uniform(-0.3, 0.3))
    play_theme(C(85) - 0.2, 84, 0.45, lambda f, d, v: piano(f, d, 0.42), bars=range(0, 2), arp_gain=0.1,
               pad_gain=0.45, last_hold=0.5)
    fin = C(88)
    for n, g in (('D2', .6), ('A2', .45), ('F#3', .4), ('E4', .25), ('A4', .3), ('D5', .32), ('F#5', .18)):
        place(mus, piano(hz(n), DUR - fin, 0.4), fin, g, rng.uniform(-0.4, 0.4))
    place(mus, pad(chord('D3 A3 F#4'), DUR - fin - 0.3, 0.22, attack=0.8, release=1.0, bright=0.35), fin, 1.0)

    # ---- busses: reverb, hard cuts on the score at scene boundaries that cross worlds
    mus = reverb(mus, reverb_ir(2.8, 5000), 0.35)
    sfx = reverb(sfx, reverb_ir(0.9, 6000, 0.005), 0.15)
    master = amb + sfx + mus * 0.9
    master = cut_tails(master, mus, sfx)
    if narration is not None:
        nar = narration[:, :N] if narration.shape[1] >= N else np.pad(narration, ((0, 0), (0, N - narration.shape[1])))
        level = np.abs(nar).mean(axis=0)
        level = fft_filter(level, bandpass(None, 3))
        duck = 1 - 0.6 * np.clip(level / (level.max() * 0.25 + 1e-9), 0, 1)
        master = master * duck + nar
    # final fade to black at the end of the tail
    master *= env([(0, 1), (DUR - 1.0, 1), (DUR, 0)])
    master *= env([(0, 0), (0.02, 1), (DUR, 1)])
    return master


def cut_tails(master, mus, sfx):
    """Hard cuts in picture are hard cuts in sound: where the film jumps between
    worlds (night, day, memory, morning), mute the score for the first 120 ms so
    no ringing note bleeds over the cut. New notes start after that. 8 -> 9 is the
    Plung bridge and is allowed to ring."""
    world = {1: 'n', 2: 'd', 3: 'n', 4: 'n', 5: 'd', 6: 'n', 7: 'n', 8: 'n', 9: 'm', 10: 'm', 11: 'm',
             12: 'n', 13: 'n', 14: 'p', 15: 'p'}
    soft = np.ones(N, np.float32)
    for a, b in zip(range(1, 15), range(2, 16)):
        if world[a] != world[b] and b != 9:
            i = int(S(b) * SR)
            soft[max(0, i - int(0.01 * SR)): i + int(0.12 * SR)] = 0
    return master - mus * 0.9 * (1 - soft)


def write_wav(path, x):
    x = np.clip(x, -1, 1)
    pcm = (x.T * 8388607).astype(np.int32)
    b = np.zeros((pcm.shape[0], 2, 3), np.uint8)
    for c in range(2):
        v = pcm[:, c].astype(np.uint32)
        b[:, c, 0] = v & 255; b[:, c, 1] = (v >> 8) & 255; b[:, c, 2] = (v >> 16) & 255
    with wave.open(str(path), 'wb') as w:
        w.setnchannels(2); w.setsampwidth(3); w.setframerate(SR)
        w.writeframes(b.tobytes())


def read_any(path):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(path), '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-'],
                         check=True, capture_output=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2).T.copy()


def main():
    BUILD.mkdir(exist_ok=True)
    nar = read_any(sys.argv[1]) if len(sys.argv) > 1 else None
    m = build(nar)
    # gentle bus compression + soft limiter, then peak at -1 dBFS
    peak = np.max(np.abs(m))
    m = m / peak * 0.9
    m = np.tanh(m * 1.4) / np.tanh(1.4)
    m *= 10 ** (-1 / 20) / np.max(np.abs(m))
    out = BUILD / 'mix.wav'
    write_wav(out, m)
    print(out)


if __name__ == '__main__':
    main()
