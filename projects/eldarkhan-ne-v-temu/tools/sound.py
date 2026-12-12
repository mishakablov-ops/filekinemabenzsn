"""Звук «Эльдарханы поймут»: свой синтезированный фонк-бит (коровий колокол, 808, хэты; без чужих треков),
звуки действий и окружение по таймлайну. python sound.py TIMELINE.json OUT_DIR SFX_LIB → music.wav, sfx.wav"""
import json, sys, os, wave
import numpy as np

SR = 48000
tl = json.load(open(sys.argv[1]))
OUT, LIB = sys.argv[2], sys.argv[3]
os.makedirs(OUT, exist_ok=True)
T = tl[-1]['end']
N = int(T * SR) + SR
rng = np.random.default_rng(7)
seg = {e['shot']: e for e in tl}


def env(n, a=0.004, r=0.2):
    t = np.arange(n) / SR
    return np.minimum(1, t / a) * np.exp(-t / r)


def lp(x, k):
    return np.convolve(x, np.ones(k) / k, mode='same')


def put(buf, sig, t, g=1.0):
    i = int(t * SR)
    n = min(len(sig), len(buf) - i)
    if n > 0 and i >= 0:
        buf[i:i + n] += sig[:n] * g


def load(name):
    with wave.open(os.path.join(LIB, name)) as w:
        sr, ch, sw = w.getframerate(), w.getnchannels(), w.getsampwidth()
        x = np.frombuffer(w.readframes(w.getnframes()), dtype={2: np.int16, 4: np.int32}[sw]).astype(float)
    x = x.reshape(-1, ch).mean(1) / (2 ** (8 * sw - 1))
    if sr != SR:
        x = np.interp(np.arange(0, len(x), sr / SR), np.arange(len(x)), x)
    return x


# ---------- бит ----------
BPM = 132
beat = 60 / BPM


def kick():
    n = int(0.35 * SR); t = np.arange(n) / SR
    f = 48 + 110 * np.exp(-t * 30)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.001, 0.12)


def b808(freq, d):
    n = int(d * SR); t = np.arange(n) / SR
    f = freq * (1 + 0.6 * np.exp(-t * 25))
    x = np.sin(2 * np.pi * np.cumsum(f) / SR)
    return np.tanh(2.2 * x) * env(n, 0.003, d * 0.7) * 0.8


def hat(open_=False):
    n = int((0.18 if open_ else 0.05) * SR)
    x = rng.standard_normal(n)
    x = x - lp(x, 4)
    return x * env(n, 0.001, 0.06 if open_ else 0.012) * 0.35


def clap():
    n = int(0.25 * SR)
    x = rng.standard_normal(n)
    x = lp(x, 2) - lp(x, 12)
    e = env(n, 0.001, 0.07)
    for k in (0.0, 0.011, 0.022):
        e += np.roll(env(n, 0.001, 0.01), int(k * SR)) * 0.6
    return x * e * 0.7


def cowbell(freq, d=0.22):
    n = int(d * SR); t = np.arange(n) / SR
    x = np.sign(np.sin(2 * np.pi * freq * t)) * 0.5 + np.sign(np.sin(2 * np.pi * freq * 1.48 * t)) * 0.5
    x = lp(x, 3) - lp(x, 40)
    return x * env(n, 0.001, 0.09) * 0.5


# мелодия колокола (фригийский лад от ми) — 2 такта по 8 восьмых
E4 = 329.6
scale = {0: 1, 1: 2 ** (1 / 12), 3: 2 ** (3 / 12), 5: 2 ** (5 / 12), 7: 2 ** (7 / 12), 8: 2 ** (8 / 12), 12: 2}
MEL = [0, None, 3, 0, 7, None, 5, 3, 0, None, 3, 5, 8, 7, 5, 3]
BASS = [(0, 41.2, 1.4), (4, 41.2 * 2 ** (3 / 12), 0.9), (6, 41.2 * 2 ** (1 / 12), 0.6),
        (8, 41.2, 1.4), (12, 41.2 * 2 ** (5 / 12), 0.9), (14, 41.2 * 2 ** (3 / 12), 0.6)]

music = np.zeros(N)
s6 = seg['s6']
freeze_t = s6['start'] + (s6['end'] - s6['start']) * 0.42
drop_back = seg['s7']['start']
end_music = T
bar = 0
t = 0.0
while t < end_music:
    for i in range(16):  # 16 восьмых = 2 такта
        tt = t + i * beat / 2
        if freeze_t - 0.02 < tt < drop_back - 0.05:
            continue  # бит обрывается на «не в тему» и возвращается на счёте
        if i % 4 == 0:
            put(music, kick(), tt, 0.9)
        if i % 8 == 4:
            put(music, clap(), tt, 0.6)
        put(music, hat(i % 4 == 2), tt, 0.5)
        if i % 2 == 1 and rng.random() < 0.3:
            put(music, hat(), tt + beat / 4, 0.35)
        m = MEL[i]
        if m is not None:
            put(music, cowbell(E4 * scale[m]), tt, 0.55)
    for st, f, d in BASS:
        tt = t + st * beat / 2
        if freeze_t - 0.02 < tt < drop_back - 0.05:
            continue
        put(music, b808(f, d * beat), tt, 0.9)
    t += 8 * beat
music = np.tanh(music * 1.2) * 0.8

# ---------- звуки ----------
sfx = np.zeros(N)


def hit(d=0.6):
    n = int(d * SR); t = np.arange(n) / SR
    f = 50 + 120 * np.exp(-t * 16)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.002, 0.22) + lp(rng.standard_normal(n), 5) * env(n, 0.001, 0.04) * 0.6


def ding(f=1760, d=0.8):
    n = int(d * SR); t = np.arange(n) / SR
    return (np.sin(2 * np.pi * f * t) + 0.5 * np.sin(2 * np.pi * f * 2.76 * t)) * env(n, 0.002, 0.25) * 0.45


def whoosh(d=0.4):
    n = int(d * SR)
    x = rng.standard_normal(n)
    y = np.zeros(n)
    for k0 in range(0, n, 1200):
        k = int(30 - 26 * k0 / n) + 2
        y[k0:k0 + 1200] = lp(x[k0:k0 + 1200 + k], k)[:len(y[k0:k0 + 1200])]
    return y * np.sin(np.linspace(0, np.pi, n)) ** 2 * 1.4


def pop_(f=900):
    n = int(0.09 * SR); t = np.arange(n) / SR
    return np.sin(2 * np.pi * (f + 600 * np.exp(-t * 60)) * t) * env(n, 0.001, 0.03) * 0.5


def loop(x, d):
    n = int(d * SR)
    return np.tile(x, n // len(x) + 1)[:n]


for e in tl[1:]:
    put(sfx, whoosh(), e['start'] - 0.2, 0.5)
put(sfx, hit(), 0.0, 0.8)
# чат: пузыри и перевод
s2 = seg['s2']['start']
for k in (0.15, 0.9, 1.9, 4.4, 5.4):
    put(sfx, pop_(1100 if k in (1.9, 4.4) else 800), s2 + k, 0.8)
put(sfx, ding(1320), s2 + 2.4, 0.8)
put(sfx, ding(1760), s2 + 2.5, 0.6)
put(sfx, hit(0.4), s2 + 3.9, 0.5)
# сторис: звук вывода «ошибка»
s3 = seg['s3']['start']
put(sfx, ding(440, 0.4), s3 + 2.3, 0.7)
put(sfx, ding(415, 0.5), s3 + 2.45, 0.7)
try:
    crowd = load('mbg-crowd-walk.wav')
    put(sfx, loop(crowd, seg['s4']['end'] - seg['s4']['start']), seg['s4']['start'], 0.35)
    put(sfx, loop(crowd, seg['s8']['end'] - seg['s8']['start']), seg['s8']['start'], 0.3)
    cafe = load('mbg-crowd-dense.wav')
    put(sfx, loop(cafe, seg['s7']['end'] - seg['s5']['start']), seg['s5']['start'], 0.18)
    put(sfx, load('mbg-car-horns.wav')[:int(1.5 * SR)], seg['s8']['start'] + 0.8, 0.35)
    put(sfx, load('mbg-paper-slide.wav')[:int(1.2 * SR)], seg['s7']['start'] + (seg['s7']['end'] - seg['s7']['start']) * 0.45, 0.8)
    put(sfx, load('mbg-coins.wav')[:int(1.0 * SR)], seg['s7']['end'] - 0.9, 0.5)
except Exception as ex:
    print('sfx lib:', ex)
# стоп-кадр: удар + звон
put(sfx, hit(0.9), freeze_t, 1.0)
put(sfx, ding(2600, 1.2), freeze_t + 0.02, 0.3)
# мотор BMW в погоне
s8 = seg['s8']
n = int((s8['end'] - s8['start']) * SR); tt = np.arange(n) / SR
eng = np.tanh(3 * np.sin(2 * np.pi * (70 + 8 * tt) * tt) + 0.3 * rng.standard_normal(n)) * 0.25
put(sfx, lp(eng, 20) * np.minimum(1, tt / 0.3), s8['start'], 0.6)
if 's10' in seg:
    s10 = seg['s10']
    put(sfx, pop_(700), s10['start'] + (s10['end'] - s10['start']) * 0.35, 1.0)
    put(sfx, ding(1760), s10['start'] + (s10['end'] - s10['start']) * 0.62, 0.8)


def save(x, p):
    x = np.clip(x, -1, 1)
    with wave.open(p, 'w') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((x * 32767).astype(np.int16).tobytes())


save(music[:int(T * SR)], os.path.join(OUT, 'music.wav'))
save(sfx[:int(T * SR)], os.path.join(OUT, 'sfx.wav'))
print('ok', T)
