"""Звук заставки (06.12.2026): без музыки. Ровный гул вечернего города, щелчок реле + треск неона на каждое зажигание
(времена из строки EVENTS сборки), гудение неона растёт с числом горящих букв, мягкий «вдох» на наезде к логотипу.
    python3 sound.py --events 0.7,1.08,... --dur 7 --sfx <blender/kit/audio/sfx> --out zvuk.wav
Громкость потом приводится к -14 LUFS при сборке MP4 (ffmpeg loudnorm)."""
import argparse, subprocess, wave
import numpy as np

SR = 48000


def load(path):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-'],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2).copy()


def lp(x, a):                                     # one-pole low-pass, a in (0,1): smaller = darker
    y = np.empty_like(x)
    acc = np.zeros(x.shape[1:], x.dtype)
    for i in range(len(x)):
        acc += a * (x[i] - acc)
        y[i] = acc
    return y


def lp_fast(x, cutoff):
    X = np.fft.rfft(x, axis=0)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    X *= (1 / (1 + (f / cutoff) ** 2))[:, None]
    return np.fft.irfft(X, n=len(x), axis=0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--events', required=True)
    ap.add_argument('--dur', type=float, default=7.0)
    ap.add_argument('--sfx', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--seed', type=int, default=6)
    a = ap.parse_args()
    rng = np.random.default_rng(a.seed)
    ev = [float(t) for t in a.events.split(',')]
    n = int(a.dur * SR)
    t = np.arange(n) / SR
    mix = np.zeros((n, 2))
    # city bed: low brown rumble + distant horns, slow swell
    bed = lp_fast(rng.standard_normal((n, 2)), 180.0)
    bed /= np.abs(bed).max()
    mix += bed * 0.10 * (0.85 + 0.15 * np.sin(2 * np.pi * t / 5.0))[:, None]
    horns = load(f'{a.sfx}/mbg-car-horns.wav')
    k = int(3.2 * SR)
    seg = horns[:min(len(horns), n - k)]
    mix[k:k + len(seg)] += lp_fast(seg, 1500.0) * 0.06
    crowd = load(f'{a.sfx}/mbg-crowd-dense.wav')
    rep = np.tile(crowd, (n // len(crowd) + 1, 1))[:n]
    mix += lp_fast(rep, 900.0) * 0.035
    # neon hum: grows with each lit tube
    hum = load(f'{a.sfx}/mbg-lamp-hum.wav')
    hum = np.tile(hum, (n // len(hum) + 1, 1))[:n]
    g = np.zeros(n)
    for i, e in enumerate(ev):
        g[int(e * SR):] = 0.05 + 0.13 * (i + 1) / len(ev)
    g = lp_fast(g[:, None], 8.0)[:, 0]
    mix += hum * g[:, None]
    # each ignition: relay click + a short crackle of the gas catching
    for i, e in enumerate(ev):
        s0 = int(e * SR)
        L = int(0.006 * SR)
        click = rng.standard_normal(L) * np.exp(-np.arange(L) / (0.0012 * SR))
        cl = click - lp_fast(click[:, None], 2500.0)[:, 0]
        pan = rng.uniform(-0.4, 0.4) + (0.3 if i else -0.3)
        amp = 0.28 if i else 0.4
        mix[s0:s0 + L, 0] += cl * amp * (1 - pan) / 2 * 2
        mix[s0:s0 + L, 1] += cl * amp * (1 + pan) / 2 * 2
        Lz = int(rng.uniform(0.09, 0.16) * SR)
        tz = np.arange(Lz) / SR
        buzz = np.sign(np.sin(2 * np.pi * 100 * tz)) * 0.5 + rng.standard_normal(Lz) * 0.5
        gate = (rng.random(Lz // 240 + 1) > 0.35).repeat(240)[:Lz]
        z = lp_fast((buzz * gate)[:, None], 3500.0)[:, 0] * np.exp(-tz / 0.08) * 0.22
        e2 = s0 + int(0.008 * SR)
        mix[e2:e2 + Lz] += np.stack([z, z], 1)[:max(0, min(Lz, n - e2))]
    # the push-in to the logo (4.3-6.0 s): a soft airy swell
    s0, s1 = int(4.2 * SR), int(6.2 * SR)
    air = lp_fast(rng.standard_normal((s1 - s0, 2)), 1200.0)
    env = np.sin(np.linspace(0, np.pi, s1 - s0)) ** 2
    mix[s0:s1] += air / np.abs(air).max() * env[:, None] * 0.08
    # fade in/out
    f = np.ones(n)
    f[:int(0.3 * SR)] = np.linspace(0, 1, int(0.3 * SR))
    f[-int(0.5 * SR):] = np.linspace(1, 0, int(0.5 * SR))
    mix *= f[:, None]
    mix = np.clip(mix / max(1e-6, np.abs(mix).max()) * 0.8, -1, 1)
    with wave.open(a.out, 'wb') as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((mix * 32767).astype('<i2').tobytes())
    print('SOUND', a.out, f'{a.dur}s', len(ev), 'events')


if __name__ == '__main__':
    main()
