"""Звук заставки (06.12.2026): без музыки. Ровный гул вечернего города, щелчок реле + треск неона на каждое зажигание
(времена из строки EVENTS сборки), гудение неона растёт с числом горящих букв, мягкий «вдох» на наезде к логотипу.
    python3 sound.py --events 0.7,1.08,... --dur 7 --sfx <blender/kit/audio/sfx> --out zvuk.wav
Громкость потом приводится к -14 LUFS при сборке MP4 (ffmpeg loudnorm)."""
import argparse, json, subprocess, wave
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


# ----------------------------------------------------------------------------- 14.12.2026: sign animation sounds
def _put(mix, t, sig, gain=1.0, pan=0.0):
    s0 = int(t * SR)
    if s0 >= len(mix) or s0 + len(sig) <= 0:
        return
    if s0 < 0:
        sig, s0 = sig[-s0:], 0
    sig = sig[:len(mix) - s0]
    mix[s0:s0 + len(sig), 0] += sig * gain * (1 - pan)
    mix[s0:s0 + len(sig), 1] += sig * gain * (1 + pan)


def _env(n, att, dec):
    t = np.arange(n) / SR
    return np.minimum(1.0, t / max(att, 1e-4)) * np.exp(-t / dec)


def _noise(rng, dur, cut):
    x = rng.standard_normal(int(dur * SR))
    return lp_fast(x[:, None], cut)[:, 0]


def _whoosh(rng, dur=0.3, lo=500.0, hi=3500.0):
    n = int(dur * SR)
    x = rng.standard_normal(n)
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(n, 1 / SR)
    X *= np.exp(-((np.log(f + 1) - np.log((lo + hi) / 2)) ** 2) / 1.2)
    y = np.fft.irfft(X, n=n)
    y *= np.sin(np.linspace(0, np.pi, n)) ** 2
    return y / (np.abs(y).max() + 1e-9)


def _clank(rng, f0=420.0, dec=0.18):
    n = int(0.6 * SR)
    t = np.arange(n) / SR
    y = sum(np.sin(2 * np.pi * f0 * k * (1 + rng.uniform(-0.01, 0.01)) * t) * np.exp(-t / (dec / k ** 0.5)) / k
            for k in (1, 2.76, 5.4, 8.9))
    y += rng.standard_normal(n) * np.exp(-t / 0.004) * 0.8
    return y / np.abs(y).max()


def _thud(f0=70.0, dec=0.12):
    n = int(0.4 * SR)
    t = np.arange(n) / SR
    f = f0 * (1 + 1.5 * np.exp(-t / 0.02))
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / dec)


def _crackle(rng, dur=0.5, dens=0.006):
    n = int(dur * SR)
    y = np.zeros(n)
    k = rng.random(n) < dens
    y[k] = rng.uniform(-1, 1, k.sum())
    y = y - lp_fast(y[:, None], 3000.0)[:, 0]
    return y * np.exp(-np.arange(n) / (dur * SR * 0.45))


def _hiss(rng, dur=1.0):
    n = int(dur * SR)
    y = rng.standard_normal(n)
    y = y - lp_fast(y[:, None], 2500.0)[:, 0]
    return y * _env(n, 0.05, dur * 0.4)


def _glitch(rng, dur=0.35):
    n = int(dur * SR)
    y = np.zeros(n)
    i = 0
    while i < n:
        L = int(rng.uniform(0.01, 0.05) * SR)
        kind = rng.integers(3)
        t = np.arange(L) / SR
        if kind == 0:
            seg = np.sign(np.sin(2 * np.pi * rng.uniform(200, 1800) * t))
        elif kind == 1:
            seg = np.round(rng.standard_normal(L) * 2) / 2
        else:
            seg = np.zeros(L)
        y[i:i + L] = seg[:n - i] * rng.uniform(0.3, 1.0)
        i += L
    return y


def _tick(rng):
    n = int(0.03 * SR)
    y = rng.standard_normal(n) * np.exp(-np.arange(n) / (0.0025 * SR))
    return y - lp_fast(y[:, None], 1800.0)[:, 0]


def _screech(rng, dur=0.28):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = 2300 - 700 * t / dur + 60 * np.sin(2 * np.pi * 30 * t)
    y = np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.6 + rng.standard_normal(n) * 0.25
    return y * _env(n, 0.01, dur * 0.5)


def _zap(rng, dur=0.8):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = 90 + 220 * t / dur
    y = np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * 0.5 + rng.standard_normal(n) * 0.2
    y = lp_fast(y[:, None], 2600.0)[:, 0]
    return y * np.minimum(1, t / 0.05) * np.minimum(1, (dur - t) / 0.08 + 0.0)


def _shimmer(dur=0.8):
    n = int(dur * SR)
    t = np.arange(n) / SR
    y = sum(np.sin(2 * np.pi * f * t + k) for k, f in enumerate((2093, 2637, 3136, 4186)))
    return y / 4 * np.sin(np.linspace(0, np.pi, n)) ** 1.5


def _boom(rng, dur=1.6):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = 48 * (1 + 0.8 * np.exp(-t / 0.05))
    y = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.5)
    y += lp_fast(rng.standard_normal(n)[:, None], 900.0)[:, 0] * np.exp(-t / 0.15) * 0.8
    return y


def fx_layer(mix, fx, rng):
    """Every brand has its own sign animation (sets/zastavka.py STYLE) and so its own sounds; the trace, the glint and the
    final flare are shared: an electric zap, a bright shimmer and a low boom with a chime."""
    st = fx.get('style', 'swing')
    land = fx.get('land', [])
    for i, t in enumerate(land):
        pan = -0.5 + i / max(1, len(land) - 1)
        if st == 'swing':
            _put(mix, t - 0.3, _whoosh(rng, 0.3, 300, 2500), 0.25, pan)
            _put(mix, t, _clank(rng, rng.uniform(380, 520)), 0.28, pan)
        elif st == 'drop':
            _put(mix, t - 0.34, _whoosh(rng, 0.34, 900, 5000), 0.12, pan)
            _put(mix, t, _thud(rng.uniform(80, 110), 0.1), 0.55, pan)
            _put(mix, t + 0.11, _thud(rng.uniform(160, 200), 0.05), 0.18, pan)
        elif st == 'glitch':
            _put(mix, t - 0.42, _glitch(rng, 0.42), 0.16, pan)
            _put(mix, t, _thud(120, 0.06), 0.35, pan)
        elif st == 'slide':
            _put(mix, t - 0.32, _whoosh(rng, 0.34, 200, 1500), 0.45, pan)
            _put(mix, t - 0.02, _screech(rng), 0.12, pan)
            _put(mix, t, _thud(65, 0.14), 0.4, pan)
        elif st == 'flap':
            _put(mix, t, _clank(rng, rng.uniform(900, 1200), 0.05), 0.12, pan)
    for t in fx.get('sparks', []):
        _put(mix, t, _crackle(rng, 0.5), 0.5, rng.uniform(-0.5, 0.5))
    for t in fx.get('steam', []):
        _put(mix, t + 0.02, _hiss(rng, 1.0), 0.06, rng.uniform(-0.4, 0.4))
    for t in fx.get('flaps', []):
        _put(mix, t, _tick(rng), 0.35, rng.uniform(-0.5, 0.5))
    if st == 'glitch':
        _put(mix, 5.15, _glitch(rng, 0.2), 0.14)
    if fx.get('trace'):
        _put(mix, fx['trace'], _zap(rng, 0.8), 0.08, 0.3)
    if fx.get('sweep'):
        _put(mix, fx['sweep'][0], _shimmer(fx['sweep'][1] - fx['sweep'][0] + 0.3), 0.06)
    if fx.get('pulse'):
        _put(mix, fx['pulse'], _boom(rng), 0.6)
        _put(mix, fx['pulse'] + 0.02, _shimmer(0.9), 0.07)


def coast_bed(mix, t, rng):
    """Sea road at sunset (z05, 14.12.2026): surf below the cliff in slow swells, a light wind, two or three distant
    gulls, the camper van pulling away at the start. All synthesised, no music."""
    n = len(t)
    surf = lp_fast(rng.standard_normal((n, 2)), 500.0)
    surf /= np.abs(surf).max()
    sw = 0.35 + 0.65 * np.clip(np.sin(2 * np.pi * (t / 4.6) + 0.6), 0, 1) ** 1.5      # a wave rolls in and washes out
    mix += surf * 0.16 * sw[:, None]
    wash = rng.standard_normal((n, 2))
    wash = wash - lp_fast(wash, 2500.0)
    wash = lp_fast(wash, 7000.0)
    wash /= np.abs(wash).max()
    sw2 = np.clip(np.sin(2 * np.pi * (t / 4.6) + 0.1), 0, 1) ** 3
    mix += wash * 0.05 * sw2[:, None]
    wind = lp_fast(rng.standard_normal((n, 2)), 700.0) - lp_fast(rng.standard_normal((n, 2)), 150.0)
    wind /= np.abs(wind).max()
    mix += wind * 0.05 * (0.6 + 0.4 * np.sin(2 * np.pi * t / 3.1 + 1.0))[:, None]
    for t0, pan, amp in ((1.6, -0.5, 0.05), (2.05, -0.4, 0.035), (4.9, 0.4, 0.04)):        # distant gulls
        L = int(0.32 * SR)
        tt = np.arange(L) / SR
        f = 1250 + 650 * np.sin(np.pi * tt / 0.32) ** 0.6 - 300 * tt / 0.32
        ph = 2 * np.pi * np.cumsum(f) / SR
        call = np.sin(ph) + 0.5 * np.sin(2 * ph) + 0.25 * np.sin(3 * ph)
        call *= np.sin(np.pi * tt / 0.32) ** 0.8 * (0.7 + 0.3 * np.sin(2 * np.pi * 23 * tt))
        call = lp_fast(call[:, None], 3000.0)[:, 0] * amp
        s0 = int(t0 * SR)
        e0 = min(n, s0 + L)
        mix[s0:e0, 0] += call[:e0 - s0] * (1 - pan)
        mix[s0:e0, 1] += call[:e0 - s0] * (1 + pan)
    L = int(3.5 * SR)                                                                      # the van pulls away
    tt = np.arange(L) / SR
    f = 46 - 8 * tt / 3.5
    ph = 2 * np.pi * np.cumsum(f) / SR
    eng = np.sign(np.sin(ph)) * 0.4 + np.sin(2 * ph) * 0.4 + rng.standard_normal(L) * 0.3
    eng = lp_fast(eng[:, None], 400.0)[:, 0] * np.exp(-tt / 1.1) * 0.22
    mix[:L, 0] += eng * np.linspace(1.0, 1.4, L)
    mix[:L, 1] += eng * np.linspace(1.0, 0.6, L)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--events', required=True)
    ap.add_argument('--dur', type=float, default=7.0)
    ap.add_argument('--sfx', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--seed', type=int, default=6)
    ap.add_argument('--bed', default='city', help='14.12.2026: city | coast (sea road: surf, wind, gulls, a van driving off)')
    ap.add_argument('--fx', default='', help='14.12.2026: JSON from the FX line of the build (sign animation cues)')
    a = ap.parse_args()
    rng = np.random.default_rng(a.seed)
    ev = [float(t) for t in a.events.split(',')]
    n = int(a.dur * SR)
    t = np.arange(n) / SR
    mix = np.zeros((n, 2))
    if a.bed == 'coast':
        coast_bed(mix, t, rng)
    else:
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
    if a.fx:
        fx_layer(mix, json.loads(a.fx), rng)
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
