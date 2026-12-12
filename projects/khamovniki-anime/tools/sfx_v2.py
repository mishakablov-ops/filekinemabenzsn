"""Звуки v2 без музыки: удары, «дзынь», вжухи, писки + зима: ветер, хруст снега под шагами, далёкий колокол у
Новодевичьего, звон чашек, приборы в ресторане → sfx.wav (48 кГц моно). Запуск: python sfx_v2.py TIMELINE.json OUT.wav"""
import json, sys, numpy as np, wave
SR = 48000
tl = json.load(open(sys.argv[1] if len(sys.argv) > 1 else 'timeline.json'))
OUTF = sys.argv[2] if len(sys.argv) > 2 else 'sfx.wav'
T = tl[-1]['end']
out = np.zeros(int(T * SR) + SR)
rng = np.random.default_rng(1)

def put(sig, t, g=1.0):
    i = int(t * SR); n = min(len(sig), len(out) - i)
    if n > 0: out[i:i + n] += sig[:n] * g

def env(n, a=0.005, r=0.2):
    t = np.arange(n) / SR
    return np.minimum(1, t / a) * np.exp(-t / r)

def lp(x, k):  # простой НЧ-фильтр скользящим средним
    return np.convolve(x, np.ones(k) / k, mode='same')

def hit(d=0.5):
    n = int(d * SR); t = np.arange(n) / SR
    f = 55 + 90 * np.exp(-t * 18)
    return (np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.002, 0.18) + lp(rng.standard_normal(n), 6) * env(n, 0.001, 0.03) * 0.5)

def ding(f=1760, d=0.9):
    n = int(d * SR); t = np.arange(n) / SR
    return (np.sin(2 * np.pi * f * t) + 0.5 * np.sin(2 * np.pi * f * 2.76 * t) + 0.25 * np.sin(2 * np.pi * f * 5.4 * t)) * env(n, 0.002, 0.25) * 0.5

def whoosh(d=0.45, up=True):
    n = int(d * SR); x = rng.standard_normal(n)
    k = np.linspace(40, 4, n).astype(int) if up else np.linspace(4, 40, n).astype(int)
    y = np.array([0.0] * n)
    for seg in range(0, n, 2400):
        kk = max(2, k[seg]); y[seg:seg + 2400] = lp(x[seg:seg + 2400 + kk], kk)[:len(y[seg:seg + 2400])]
    w = np.sin(np.linspace(0, np.pi, n)) ** 2
    return y * w * 1.6

def beep(f=2400, d=0.12):
    n = int(d * SR); t = np.arange(n) / SR
    return np.sign(np.sin(2 * np.pi * f * t)) * 0.25 * env(n, 0.002, 0.08)

def click():
    n = int(0.03 * SR); return rng.standard_normal(n) * env(n, 0.0005, 0.004)

def glitch(d=0.25):
    n = int(d * SR); x = rng.standard_normal(n) * (np.floor(np.arange(n) / 900) % 2)
    return x * 0.35

def squeak(d=0.4):
    n = int(d * SR); t = np.arange(n) / SR
    f = 900 + 500 * np.sin(2 * np.pi * 7 * t)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.linspace(0, np.pi, n)) * 0.25

def shimmer(d=1.6):
    n = int(d * SR); t = np.arange(n) / SR
    s = sum(np.sin(2 * np.pi * f * t + i) for i, f in enumerate([1320, 1660, 1980, 2640]))
    return s * np.sin(np.linspace(0, np.pi, n)) * 0.12

def printer(d=1.0):
    n = int(d * SR); t = np.arange(n) / SR
    return lp(rng.standard_normal(n), 3) * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 22 * t))) * 0.18

def amb(kind, d):
    n = int(d * SR); x = rng.standard_normal(n)
    if kind == 'night': y = lp(x, 120) * 2.0 + lp(x, 30) * 0.15
    elif kind == 'street': y = lp(x, 60) * 1.2 + lp(x, 8) * 0.05
    elif kind == 'cafe': y = lp(x, 20) * 0.25 + lp(x, 200) * 2.0
    elif kind == 'river': y = lp(x, 12) * 0.25 + lp(x, 80) * 1.0
    elif kind == 'rest': y = lp(x, 25) * 0.3 + lp(x, 150) * 2.0
    else: y = lp(x, 100) * 1.0
    fade = np.minimum(1, np.minimum(np.arange(n), n - np.arange(n)) / (0.05 * SR))
    return y * fade * 0.12


def wind(d, gust=0.6):
    n = int(d * SR); x = rng.standard_normal(n)
    y = lp(x, 160) * 2.4 + lp(x, 40) * 0.2
    t = np.arange(n) / SR
    m = 0.55 + 0.45 * np.sin(2 * np.pi * 0.23 * t + rng.uniform(0, 6)) * np.sin(2 * np.pi * 0.11 * t + 1.0)
    fade = np.minimum(1, np.minimum(np.arange(n), n - np.arange(n)) / (0.08 * SR))
    return y * m * fade * 0.09 * gust


def crunch(g=1.0):
    n = int(0.11 * SR)
    x = rng.standard_normal(n) * (rng.random(n) < 0.35)
    y = lp(x, 3) - lp(x, 18) * 0.6
    return y * env(n, 0.003, 0.045) * 0.9 * g


def steps(t0, t1, period, g=1.0):
    t = t0
    while t < t1:
        put(crunch(g * rng.uniform(0.8, 1.1)), t)
        t += period * rng.uniform(0.95, 1.05)


def bell(f=196.0, d=3.0):
    n = int(d * SR); t = np.arange(n) / SR
    parts = [(1.0, 1.0), (2.0, 0.5), (2.4, 0.35), (3.0, 0.25), (4.2, 0.15)]
    y = sum(a * np.sin(2 * np.pi * f * k * t) * np.exp(-t * (0.8 + k * 0.5)) for k, a in parts)
    return lp(y, 4) * np.minimum(1, t / 0.004) * 0.35


def clink(f=3100):
    n = int(0.35 * SR); t = np.arange(n) / SR
    return (np.sin(2 * np.pi * f * t) + 0.6 * np.sin(2 * np.pi * f * 1.48 * t)) * env(n, 0.001, 0.06) * 0.3


AMB = {'H1': 'night', 'H2': 'night', '1a': 'street', '2a': 'cafe', '2b': 'cafe', '3a': 'street', '3b': 'street', '4a': 'room',
       '4c': 'street', '5a': 'river', '5b': 'river', '6b': 'rest', '6c': 'rest', '7': 'night', '8': 'room'}
for e in tl:
    s, b, d = e['shot'], e['start'], e['end'] - e['start']
    put(amb(AMB[s], d), b)
    if s not in ('H1', '8'): put(whoosh(0.35), b - 0.12, 0.5)
    v, vl = e['voice_at'], e['voice_len']
    if s in ('H1', 'H2', '1a', '3a', '3b', '4c', '5a', '5b', '7'):
        put(wind(d, 1.3 if s in ('H1', 'H2', '7') else 0.8), b)
    if s == 'H1': put(hit(), 0.0, 0.9); put(ding(), v + 0.55, 0.6); put(bell(), 0.25, 0.35)
    if s == '7': put(bell(), b + 0.4, 0.3)
    if s == '1a': steps(b + 0.1, e['end'] - 0.05, 0.42, 0.8)
    if s == '3a': steps(b + 0.2, e['end'] - 0.1, 0.5, 0.45)
    if s == '5a': steps(b, e['end'] - 0.3, 0.3, 1.0)
    if s == '2a': put(clink(2800), b + 1.0, 0.5)
    if s == '6b': put(clink(3400), b + 1.6, 0.3); put(clink(2600), b + 2.3, 0.25)
    if s == 'H2': put(whoosh(d, up=False), b, 0.9)
    if s == '1a': put(beep(2200), b + 0.4, 0.6); put(beep(2900), b + 0.55, 0.6)
    if s == '2a': put(lp(rng.standard_normal(int(1.0 * SR)), 2) * 0.12 * np.sin(np.linspace(0, np.pi, SR)), b + 0.2)
    if s == '2b': hb = b + d * 0.45; put(beep(1800, 0.25), hb, 0.8); put(glitch(), hb, 0.6); put(hit(0.3), hb, 0.5)
    if s == '3a':
        for k in range(3): put(hit(0.15), v + (0.15 + k * 1.05) * vl / 3.3, 0.45)
    if s == '3b': put(hit(0.6), b + 0.45, 1.0)
    if s == '4a': put(squeak(), b + 0.2, 0.7)
    if s == '4c': put(hit(), b + 1.1, 0.8)
    if s == '5a': put(whoosh(0.5), e['end'] - 0.5, 0.9)
    if s == '5b':
        put(click(), b, 1.0)
        for k in range(3): put(ding(1500 + 300 * k, 0.5), b + 0.35 + 0.35 * k, 0.45)
    if s == '6b': put(shimmer(min(1.8, d)), b + 0.1, 1.0)
    if s == '6c': put(hit(0.4), b + 0.05, 0.8)
    if s == '7': put(ding(880, 1.2), b + 0.1, 0.25)
    if s == '8': put(printer(1.0), b, 1.0); put(ding(2093, 0.8), b + 1.4, 0.5); put(click(), b + 2.5, 1.2)
out = out[:int(T * SR)]
out = out / max(1e-9, np.abs(out).max()) * 0.7
w = wave.open(OUTF, 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
w.writeframes((out * 32767).astype(np.int16).tobytes()); w.close()
print('sfx', T)
