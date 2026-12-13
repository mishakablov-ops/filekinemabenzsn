"""Звук v2 «Первый день сына Литвина в садике»: голос по timeline2.json (оригинальные отрывки Литвина L1–L9 +
Gemini TTS рассказчика, воспитательницы, задиры) и звуки действий. Музыки нет (критерии 15.11).
python audio2.py TIMELINE2.json CLIPS_DIR TTS_DIR SFX_LIB OUT_DIR → voice.wav, sfx.wav (48 кГц, моно)."""
import json, sys, os, wave, subprocess
import numpy as np

SR = 48000
TLP, CL, TTS, LIB, OUT = sys.argv[1:6]
os.makedirs(OUT, exist_ok=True)
TL = json.load(open(TLP, encoding='utf-8'))
seg = {s['shot']: s for s in TL['shots']}
LN = {l['key']: l for l in TL['lines']}
T = TL['shots'][-1]['end']
N = int(T * SR) + SR
rng = np.random.default_rng(7)


def rd(p):
    x = subprocess.run(['ffmpeg', '-v', 'quiet', '-i', p, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'],
                       capture_output=True).stdout
    return np.frombuffer(x, dtype=np.float32).astype(float)


def put(buf, sig, t, g=1.0):
    i = int(round(t * SR))
    if i < 0:
        sig, i = sig[-i:], 0
    n = min(len(sig), len(buf) - i)
    if n > 0:
        buf[i:i + n] += sig[:n] * g


def rms_norm(x, db=-18):
    r = np.sqrt(np.mean(x[np.abs(x) > 0.01] ** 2)) + 1e-9 if np.any(np.abs(x) > 0.01) else 1.0
    return x * (10 ** (db / 20) / r)


# ---------------------------------------------------------------- голос
LEVEL = {'malysh': -17.5, 'narr': -19.5, 'teacher': -19.0, 'bully': -18.5}
voice = np.zeros(N)
for l in TL['lines']:
    src = os.path.join(CL if l['who'] == 'malysh' else TTS, l['file'])
    x = rms_norm(rd(src), LEVEL[l['who']])
    fade = int(0.01 * SR)
    x[:fade] *= np.linspace(0, 1, fade)
    x[-fade:] *= np.linspace(1, 0, fade)
    put(voice, x, l['start'])


# ---------------------------------------------------------------- синтез звуков
def env(n, a=0.004, r=0.2):
    tt = np.arange(n) / SR
    return np.minimum(1, tt / a) * np.exp(-tt / r)


def lp(x, k):
    return np.convolve(x, np.ones(k) / k, mode='same')


def hit(d=0.6):
    n = int(d * SR); tt = np.arange(n) / SR
    f = 50 + 120 * np.exp(-tt * 16)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.002, 0.22) + lp(rng.standard_normal(n), 5) * env(n, 0.001, 0.04) * 0.6


def ding(f=1760, d=0.8):
    n = int(d * SR); tt = np.arange(n) / SR
    return (np.sin(2 * np.pi * f * tt) + 0.5 * np.sin(2 * np.pi * f * 2.76 * tt)) * env(n, 0.002, 0.25) * 0.45


def whoosh(d=0.35):
    n = int(d * SR)
    y = lp(rng.standard_normal(n), 12)
    return y * np.sin(np.linspace(0, np.pi, n)) ** 2 * 1.6


def shutter():
    n = int(0.12 * SR)
    a = lp(rng.standard_normal(n), 3) * env(n, 0.0005, 0.012)
    b = np.zeros(n); k = int(0.06 * SR)
    b[k:] = lp(rng.standard_normal(n - k), 3) * env(n - k, 0.0005, 0.015)
    return (a + b) * 0.9


def beep(f=1000, d=0.12):
    n = int(d * SR); tt = np.arange(n) / SR
    return np.sin(2 * np.pi * f * tt) * np.minimum(1, np.minimum(tt, d - tt) / 0.005) * 0.35


def jingle(d=0.5, n_=14):
    """Звон цепи: много коротких металлических «динь»."""
    n = int(d * SR); y = np.zeros(n)
    for _ in range(n_):
        k = int(rng.uniform(0, d * 0.8) * SR)
        y[k:] += ding(rng.uniform(2600, 4800), d)[:n - k] * rng.uniform(0.15, 0.4)
    return y


def click():
    n = int(0.05 * SR)
    return lp(rng.standard_normal(n), 2) * env(n, 0.0003, 0.006) * 1.2


def rattle_s(d=0.5):
    n = int(d * SR)
    y = np.zeros(n)
    for k in range(0, n, int(0.07 * SR)):
        m = min(int(0.03 * SR), n - k)
        y[k:k + m] += rng.standard_normal(m) * env(m, 0.0005, 0.008)
    return lp(y, 2) * 0.8


def motor(d, f0=180, g=0.12):
    n = int(d * SR); tt = np.arange(n) / SR
    m = np.sin(2 * np.pi * (f0 + 10 * np.sin(tt * 3)) * tt) + 0.4 * np.sin(2 * np.pi * f0 * 2.01 * tt)
    return np.tanh(2 * m) * g * np.minimum(1, tt / 0.2) * np.minimum(1, (d - tt) / 0.25)


def whine(d, f0=520, f1=760):
    """Электромоторчик детской машинки: тонкий вой, растущий по высоте."""
    n = int(d * SR); tt = np.arange(n) / SR
    f = f0 + (f1 - f0) * np.minimum(1, tt / 1.2)
    ph = 2 * np.pi * np.cumsum(f) / SR
    return (np.sin(ph) + 0.3 * np.sin(2 * ph)) * 0.05 * np.minimum(1, tt / 0.15) * np.minimum(1, (d - tt) / 0.2)


def rumble(d, g=0.25):
    """Низкий рокот суперкаров в пробке."""
    n = int(d * SR); tt = np.arange(n) / SR
    m = np.sin(2 * np.pi * (42 + 4 * np.sin(tt * 1.7)) * tt) + 0.6 * np.sin(2 * np.pi * 63 * tt + np.sin(tt * 9))
    noise = lp(rng.standard_normal(n), 40) * 0.6
    return np.tanh(1.6 * (m + noise)) * g * np.minimum(1, tt / 0.3) * np.minimum(1, (d - tt) / 0.3)


def rewind(d=0.35):
    """Перемотка: быстрые «чирпы» вниз."""
    n = int(d * SR); y = np.zeros(n)
    step = int(0.045 * SR)
    for k in range(0, n - step, step):
        tt = np.arange(step) / SR
        f = 2400 - 1800 * tt / tt[-1]
        y[k:k + step] += np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * tt / tt[-1]) * 0.25
    return y + lp(rng.standard_normal(n), 6) * 0.08


def cricket(d=0.8):
    n = int(d * SR); y = np.zeros(n); tt = np.arange(int(0.05 * SR)) / SR
    for k in range(0, n - len(tt), int(0.16 * SR)):
        for j in range(3):
            o = k + int(j * 0.016 * SR)
            m = min(len(tt), n - o)
            y[o:o + m] += np.sin(2 * np.pi * 4300 * tt[:m]) * np.sin(np.pi * tt[:m] / tt[-1]) ** 2 * 0.12
    return y


def babble(d, g=1.0):
    """Детский гомон."""
    n = int(d * SR)
    y = np.zeros(n)
    for _ in range(int(d * 16)):
        k = rng.integers(0, max(1, n - 8000)); m = int(rng.uniform(0.06, 0.16) * SR)
        tt = np.arange(m) / SR
        f = rng.uniform(320, 620)
        y[k:k + m] += np.sin(2 * np.pi * f * tt * (1 + 0.2 * np.sin(tt * 30))) * np.sin(np.pi * tt / tt[-1]) * \
            rng.uniform(0.02, 0.06)
    return lp(y, 3) * g


def pop():
    n = int(0.08 * SR); tt = np.arange(n) / SR
    return np.sin(2 * np.pi * (900 - 5000 * tt) * tt) * env(n, 0.001, 0.02) * 0.5


def load(name):
    with wave.open(os.path.join(LIB, name)) as w:
        sr, ch, sw = w.getframerate(), w.getnchannels(), w.getsampwidth()
        x = np.frombuffer(w.readframes(w.getnframes()), dtype={2: np.int16, 4: np.int32}[sw]).astype(float)
    x = x.reshape(-1, ch).mean(1) / (2 ** (8 * sw - 1))
    if sr != SR:
        x = np.interp(np.arange(0, len(x), sr / SR), np.arange(len(x)), x)
    return x


def loop(x, d):
    n = int(d * SR)
    y = np.tile(x, n // len(x) + 1)[:n]
    f = int(0.3 * SR)
    y[:f] *= np.linspace(0, 1, f); y[-f:] *= np.linspace(1, 0, f)
    return y


def S(k):
    return seg[k]['start']


def D(k):
    return seg[k]['end'] - seg[k]['start']


sfx = np.zeros(N)
for s in TL['shots'][1:]:
    if s['shot'] not in ('RW',):
        put(sfx, whoosh(), s['start'] - 0.17, 0.4)
# H — утренник, запись, стоп-кадр
put(sfx, hit(), 0.0, 0.7)
put(sfx, beep(1200, 0.1), 0.05, 0.6)
put(sfx, babble(D('H'), 0.5), 0.0, 0.6)
for k in range(4):
    put(sfx, shutter(), 0.6 + k * 0.4 + rng.uniform(0, 0.1), 0.45)
fz = seg['H']['end'] - 0.32
put(sfx, hit(0.8), fz, 0.6)
put(sfx, ding(2600, 0.8), fz + 0.02, 0.22)
# перемотка «УТРОМ»
put(sfx, rewind(D('RW') + 0.05), S('RW'), 0.9)
# 1 — пентхаус: цепь, кепка, «пистолетик»
put(sfx, jingle(0.6), S('1') + 0.2, 0.5)
put(sfx, jingle(0.5, 10), S('1') + 46 / 30, 0.8)
put(sfx, whoosh(0.2), S('1') + 66 / 30, 0.3)
put(sfx, click(), S('1') + 86 / 30, 0.9)
put(sfx, ding(3200, 0.5), S('1') + 86 / 30 + 0.05, 0.35)
# 2 — бульвар: машинка пищит, за ней рокочет пробка суперкаров, гудки
d2 = seg['2b']['end'] - S('2a')
put(sfx, whine(d2), S('2a'), 0.5)
put(sfx, rumble(d2), S('2a'), 0.4)
try:
    put(sfx, load('mbg-car-horns.wav')[:int(1.6 * SR)], S('2b') + 0.4, 0.35)
except Exception as ex:
    print('horns:', ex)
# 3 — группа: гомон, корзинка с телефонами
d3 = seg['3b']['end'] - S('3a')
put(sfx, babble(d3, 0.45), S('3a'), 0.45)
put(sfx, rattle_s(0.35), S('3a') + 0.4, 0.5)
put(sfx, hit(0.4), S('3b') + 0.02, 0.45)
# 4 — задира; пустые карманы и сверчки
put(sfx, hit(0.9), S('4a') + 0.03, 0.6)
put(sfx, whoosh(0.2), S('4b') + 0.12, 0.4)
put(sfx, cricket(0.9), S('4b') + 1.25, 0.9)
# 5 — моторашки
put(sfx, ding(1760, 0.9), S('5b') + 0.05, 0.6)
put(sfx, ding(2350, 0.9), S('5b') + 0.2, 0.45)
put(sfx, motor(D('5b') - 0.3, 260, 0.08), S('5b') + 0.3, 1.0)
put(sfx, babble(D('5b'), 0.8), S('5b'), 0.8)
# 6 — утренник: уши, вспышки телефонов, стоп-кадр
d6 = seg['6c']['end'] - S('6a')
try:
    put(sfx, loop(load('mbg-crowd-dense.wav'), d6), S('6a'), 0.12)
except Exception as ex:
    print('crowd:', ex)
put(sfx, ding(2800, 0.6), S('6a') + 0.55, 0.4)
for k in range(12):
    put(sfx, shutter(), S('6b') + 0.05 + k * 0.13 + rng.uniform(0, 0.05), 0.5)
fz6 = seg['6c']['end'] - 0.5
put(sfx, hit(0.9), fz6, 0.6)
put(sfx, ding(2600, 1.0), fz6 + 0.02, 0.25)
# 7 — ночь, планшет: «дзынь» уведомлений, пока крутятся просмотры
for k in range(9):
    put(sfx, ding(2093 if k % 2 else 2637, 0.35), S('7') + 0.65 + k * 0.28, 0.18)
for k in range(6):
    put(sfx, pop(), S('7') + 1.0 + k * 0.4, 0.4)
# 8 — закат: машинка и мотоциклы банды
put(sfx, whine(D('8'), 560, 700), S('8'), 0.35)
put(sfx, motor(D('8'), 240, 0.07), S('8'), 0.6)
# 9 — табель: шуршание листа, лайк, вступить в банду, уход в петлю
d9 = D('9')
try:
    put(sfx, load('mbg-paper-slide.wav')[:int(0.6 * SR)], S('9'), 0.5)
except Exception as ex:
    print('paper:', ex)
put(sfx, click(), S('9') + d9 * 0.35 - 0.02, 1.0)
put(sfx, ding(1760), S('9') + d9 * 0.35, 0.8)
put(sfx, click(), S('9') + d9 * 0.62 - 0.02, 1.0)
put(sfx, ding(2350), S('9') + d9 * 0.62, 0.8)
put(sfx, whoosh(0.45), seg['9']['end'] - 0.45, 0.6)


def save(x, p):
    x = np.clip(x, -1, 1)
    with wave.open(p, 'w') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((x * 32767).astype(np.int16).tobytes())


save(voice[:int(T * SR)], os.path.join(OUT, 'voice.wav'))
save(sfx[:int(T * SR)] * 0.5, os.path.join(OUT, 'sfx.wav'))
print('T=%.2f' % T)
