"""Звук наброска «въезд в посёлок» (14.12.2026), без музыки (критерии 15.11): тихий загородный вечер (мягкий ветер,
далёкие птицы), порыв ветра с шорохом листьев, пока они летят к стеле (0–1.6 с), мягкий низкий «тук» + светлый звон,
когда лист собрался, щелчки подсветки букв, мотор и скрип ворот, щелчок фонарей.
    python3 sound_poselok.py --fx '<JSON из строки FX сборки>' --events <строка EVENTS> --dur 5 --sfx <blender/kit/audio/sfx> --out zvuk.wav
Громкость к −14 LUFS потом: ffmpeg loudnorm (как у заставок)."""
import argparse
import json
import os
import subprocess
import sys
import wave

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'zastavka-demo', 'tools'))
from sound import SR, load, lp_fast, _put, _env, _noise, _thud, _shimmer   # noqa: E402


def hp(x, cut):
    """high-pass of a mono signal"""
    return x - lp_fast(x[:, None], cut)[:, 0]


def chirp(rng, f0, f1, dur):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = np.linspace(f0, f1, n)
    ph = 2 * np.pi * np.cumsum(f) / SR
    return np.sin(ph) * np.sin(np.pi * t / dur) ** 2


def bird(rng):
    """A short two- or three-note call of a small bird far away."""
    out = []
    for _ in range(rng.integers(2, 4)):
        f0 = rng.uniform(3200, 4800)
        out.append(chirp(rng, f0, f0 * rng.uniform(1.1, 1.35), rng.uniform(0.05, 0.09)))
        out.append(np.zeros(int(rng.uniform(0.03, 0.07) * SR)))
    return np.concatenate(out)


def rustle(rng, dur, dens=0.02):
    """Dry leaves in the air: many tiny filtered noise grains."""
    n = int(dur * SR)
    x = np.zeros(n)
    k = int(dens * n / 50)
    for _ in range(k):
        s = rng.integers(0, max(1, n - 800))
        L = int(rng.uniform(0.004, 0.02) * SR)
        g = rng.standard_normal(L) * np.exp(-np.arange(L) / (L / 3))
        x[s:s + L] += g * rng.uniform(0.3, 1.0)
    return hp(lp_fast(x[:, None], 7000.0)[:, 0], 1500.0)


def coo(rng):
    """A pigeon's soft «ху-хуу-у»: a low voiced hum in three swells (v2, 14.12)."""
    out = []
    for d, f0 in ((0.12, 380.0), (0.28, 420.0), (0.18, 360.0)):
        nn = int(d * SR)
        tt = np.arange(nn) / SR
        f = f0 * (1 + 0.04 * np.sin(2 * np.pi * 6 * tt))
        ph = 2 * np.pi * np.cumsum(f) / SR
        x = np.sin(ph) + 0.45 * np.sin(2 * ph) + 0.2 * np.sin(3 * ph)
        out.append(x * np.sin(np.pi * tt / d) ** 1.5)
        out.append(np.zeros(int(0.04 * SR)))
    x = np.concatenate(out)
    return lp_fast(x[:, None], 1100.0)[:, 0]


def take_off(rng, dur=1.0):
    """A pigeon taking off: a clatter of wing beats, fast and loud first, then fading as it flies away."""
    n = int(dur * SR)
    x = np.zeros(n)
    tt, k = 0.0, 0
    while tt < dur - 0.05:
        L = int(rng.uniform(0.03, 0.05) * SR)
        g = rng.standard_normal(L) * np.exp(-np.arange(L) / (L / 4))
        s0 = int(tt * SR)
        amp = (1.3 if k < 3 else 1.0) * np.exp(-tt / 0.55)
        x[s0:s0 + L] += g[:n - s0] * amp
        tt += 1.0 / (10.5 - 4.0 * min(1.0, tt / 0.8)) * rng.uniform(0.9, 1.1)
        k += 1
    return hp(lp_fast(x[:, None], 3200.0)[:, 0], 250.0)


def tick(rng, f=2400.0):
    L = int(0.03 * SR)
    t = np.arange(L) / SR
    return (np.sin(2 * np.pi * f * t) * 0.6 + rng.standard_normal(L) * 0.4) * np.exp(-t / 0.006)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--fx', required=True)
    ap.add_argument('--events', default='')
    ap.add_argument('--dur', type=float, default=5.0)
    ap.add_argument('--sfx', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--seed', type=int, default=14)
    a = ap.parse_args()
    fx = json.loads(a.fx)
    rng = np.random.default_rng(a.seed)
    n = int(a.dur * SR)
    t = np.arange(n) / SR
    mix = np.zeros((n, 2))
    # bed: soft evening wind, slowly breathing
    w = lp_fast(rng.standard_normal((n, 2)), 400.0)
    w /= np.abs(w).max()
    mix += w * 0.08 * (0.8 + 0.2 * np.sin(2 * np.pi * t / 3.7))[:, None]
    for tb in sorted(rng.uniform(0.3, a.dur - 0.6, 5)):                  # birds far away
        _put(mix, tb, bird(rng), 0.025, rng.uniform(-0.7, 0.7))
    # v2: pigeons on the stele coo softly, then the gate startles them and they clatter up and away
    tb = fx.get('birds') or []
    if tb:
        _put(mix, 0.75, coo(rng), 0.05, -0.3)
        _put(mix, 1.85, coo(rng), 0.04, 0.0)
        for i, t0 in enumerate(tb):
            _put(mix, t0, take_off(rng, 1.0 + 0.2 * i), 0.22, -0.35 + 0.15 * i)
        for tb2 in (3.4, 3.9, 4.4):                                     # starlings chattering over the street
            _put(mix, tb2, bird(rng), 0.035, rng.uniform(-0.4, 0.4))
    # the gust that brings the leaves (0 - t_fill), with the leaves rustling in it
    l0, l1 = fx.get('leaves', [0.15, 1.6])
    g0, g1 = 0.0, l1 + 0.3
    m = int((g1 - g0) * SR)
    gust = lp_fast(rng.standard_normal((m, 2)), 900.0)
    gust /= np.abs(gust).max()
    env = np.sin(np.linspace(0, np.pi, m)) ** 1.5
    pan = np.linspace(0.6, -0.3, m)                                     # from the right to the sign
    gust[:, 0] *= 1 - pan
    gust[:, 1] *= 1 + pan
    mix[:m] += gust * env[:, None] * 0.22
    r = rustle(rng, g1 - g0, 0.06)
    _put(mix, g0, r * np.sin(np.linspace(0, np.pi, len(r))) ** 0.8, 0.35, 0.2)
    # the leaf forms: a soft low thud and a light chime
    _put(mix, l1, _thud(62.0, 0.22), 0.5)
    _put(mix, l1 + 0.02, _shimmer(1.2), 0.05)
    # each letter of the name lights: a small relay tick, panned left to right
    land = fx.get('land', [])
    for i, tl in enumerate(land):
        _put(mix, tl, tick(rng, 2200 + 60 * (i % 5)), 0.12, -0.5 + i / max(1, len(land) - 1))
    # the gate: motor hum and the iron creaking
    ga, gb = fx.get('gate', [2.6, 4.3])
    motor = load(os.path.join(a.sfx, 'mbg-gate-motor.wav'))
    seg = motor[:int((gb - ga + 0.2) * SR)]
    e = np.ones(len(seg))
    e[:int(0.15 * SR)] = np.linspace(0, 1, int(0.15 * SR))
    e[-int(0.3 * SR):] = np.linspace(1, 0, int(0.3 * SR))
    s0 = int(ga * SR)
    mix[s0:s0 + len(seg)] += seg[:n - s0] * e[:n - s0, None] * 0.35
    creak = load(os.path.join(a.sfx, 'mbg-swing-creak.wav'))
    c = lp_fast(creak[:int(1.2 * SR)], 2500.0)
    s0 = int((ga + 0.3) * SR)
    mix[s0:s0 + len(c)] += c[:n - s0] * 0.12
    _put(mix, gb, _thud(90.0, 0.08), 0.25)                               # the leaves reach their stops
    # lanterns switch on: a click
    if fx.get('lanterns'):
        _put(mix, fx['lanterns'], tick(rng, 1500.0), 0.25, 0.2)
        _put(mix, fx['lanterns'] + 0.05, tick(rng, 1300.0), 0.2, -0.2)
    f = np.ones(n)
    f[:int(0.25 * SR)] = np.linspace(0, 1, int(0.25 * SR))
    f[-int(0.45 * SR):] = np.linspace(1, 0, int(0.45 * SR))
    mix *= f[:, None]
    mix = np.clip(mix / max(1e-6, np.abs(mix).max()) * 0.8, -1, 1)
    with wave.open(a.out, 'wb') as wv:
        wv.setnchannels(2)
        wv.setsampwidth(2)
        wv.setframerate(SR)
        wv.writeframes((mix * 32767).astype('<i2').tobytes())
    print('SOUND', a.out, f'{a.dur}s')


if __name__ == '__main__':
    main()
