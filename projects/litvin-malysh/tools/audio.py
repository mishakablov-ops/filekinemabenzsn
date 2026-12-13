"""Таймлайн + звук «Когда ты сын Литвина»: голос (оригинальные отрывки Литвина + TTS концовки) и звуки действий.
python audio.py CLIPS_DIR SFX_LIB OUT_DIR [tts.wav] → timeline.json, voice.wav, sfx.wav. Музыки нет (критерии 15.11)."""
import json, sys, os, wave, subprocess
import numpy as np

SR = 48000
CL, LIB, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
TTS = sys.argv[4] if len(sys.argv) > 4 else None
os.makedirs(OUT, exist_ok=True)
# план, длительность; реплики: (отрывок, сдвиг от начала плана)
SHOTS = [('s1', 2.6), ('s2', 2.2), ('s3', 2.5), ('s4a', 2.3), ('s4b', 2.6), ('s5a', 2.1), ('s5b', 2.6),
         ('s6', 3.2), ('s7', 1.9), ('s8', 3.4), ('s9', 3.2)]
LINES = [('L1_snimaesh', 's1', 0.45), ('L2_tiktoker', 's2', 0.35), ('L3_nechego_vzyat', 's3', 0.3),
         ('L5_ekstremalchik', 's4a', 0.15), ('L6_kondicii', 's5a', 0.1), ('L4_yarlyki', 's6', 0.3),
         ('L7_klyuchikom', 's7', 0.2)]
tl, t = [], 0.0
for s, d in SHOTS:
    tl.append({'shot': s, 'start': round(t, 3), 'end': round(t + d, 3)})
    t += d
seg = {e['shot']: e for e in tl}
T = t
N = int(T * SR) + SR
rng = np.random.default_rng(3)


def rd(p):
    x = subprocess.run(['ffmpeg', '-v', 'quiet', '-i', p, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True).stdout
    return np.frombuffer(x, dtype=np.float32).astype(float)


def put(buf, sig, t, g=1.0):
    i = int(t * SR)
    n = min(len(sig), len(buf) - i)
    if n > 0 and i >= 0:
        buf[i:i + n] += sig[:n] * g


def rms_norm(x, db=-18):
    r = np.sqrt(np.mean(x ** 2)) + 1e-9
    return x * (10 ** (db / 20) / r)


voice = np.zeros(N)
for name, s, off in LINES:
    x = rms_norm(rd(os.path.join(CL, name + '.wav')))
    put(voice, x, seg[s]['start'] + off)
if TTS and os.path.exists(TTS):
    put(voice, rms_norm(rd(TTS), -20), seg['s8']['start'] + 0.5)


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


def rattle_s(d=0.5):
    n = int(d * SR)
    y = np.zeros(n)
    for k in range(0, n, int(0.07 * SR)):
        m = min(int(0.03 * SR), n - k)
        y[k:k + m] += rng.standard_normal(m) * env(m, 0.0005, 0.008)
    return lp(y, 2) * 0.8


def motor(d, f0=180):
    n = int(d * SR); tt = np.arange(n) / SR
    m = np.sin(2 * np.pi * (f0 + 10 * np.sin(tt * 3)) * tt) + 0.4 * np.sin(2 * np.pi * f0 * 2.01 * tt)
    return np.tanh(2 * m) * 0.12 * np.minimum(1, tt / 0.2)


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
    return np.tile(x, n // len(x) + 1)[:n]


def babble(d, g=1.0):
    """Детский гомон: много коротких высоких «слогов» с шумом."""
    n = int(d * SR)
    y = np.zeros(n)
    for _ in range(int(d * 14)):
        k = rng.integers(0, max(1, n - 8000)); m = int(rng.uniform(0.06, 0.16) * SR)
        tt = np.arange(m) / SR
        f = rng.uniform(320, 620)
        y[k:k + m] += np.sin(2 * np.pi * f * tt * (1 + 0.2 * np.sin(tt * 30))) * np.sin(np.pi * tt / tt[-1]) * rng.uniform(0.02, 0.06)
    return lp(y, 3) * g


sfx = np.zeros(N)
for e in tl[1:]:
    put(sfx, whoosh(), e['start'] - 0.17, 0.45)
put(sfx, hit(), 0.0, 0.7)
put(sfx, beep(1200, 0.1), 0.05, 0.6)                    # запись началась
put(sfx, shutter(), seg['s2']['start'] + 0.1, 0.8)
put(sfx, shutter(), seg['s2']['start'] + 0.7, 0.6)
put(sfx, shutter(), seg['s2']['start'] + 1.6, 0.7)
put(sfx, rattle_s(0.6), seg['s3']['start'] + 0.5, 0.8)    # трясёт пустую копилку
put(sfx, babble(seg['s4b']['end'] - seg['s4a']['start']), seg['s4a']['start'], 0.8)
put(sfx, ding(1760), seg['s4b']['start'] + 0.3, 0.5)
put(sfx, motor(seg['s5b']['end'] - seg['s5a']['start']), seg['s5a']['start'], 1.0)
put(sfx, motor(seg['s7']['end'] - seg['s7']['start'] - 0.5, 200), seg['s7']['start'] + 0.5, 1.2)
try:
    walk = load('mbg-crowd-walk.wav')
    put(sfx, loop(walk, seg['s5b']['end'] - seg['s5a']['start']), seg['s5a']['start'], 0.25)
    put(sfx, load('mbg-swing-creak.wav')[:int(2 * SR)], seg['s5a']['start'] + 0.3, 0.25)
    put(sfx, load('mbg-coins.wav')[:int(0.5 * SR)] * 0, 0, 0)
except Exception as ex:
    print('sfx lib:', ex)
s6 = seg['s6']['start']
for k in range(9):
    put(sfx, shutter(), s6 + 0.15 + k * 0.13 + rng.uniform(0, 0.05), 0.55)
put(sfx, babble(3.0, 0.6), s6, 0.6)
freeze_t = s6 + 1.0
put(sfx, hit(0.9), freeze_t, 1.0)
put(sfx, ding(2600, 1.0), freeze_t + 0.02, 0.25)
put(sfx, ding(2200, 0.25), seg['s7']['start'] + 0.35, 0.6)   # ключик
s9 = seg['s9']
put(sfx, rattle_s(0.4), s9['start'] + 3.2 * 0.35, 1.0)        # лайк-погремушка
put(sfx, ding(1760), s9['start'] + 3.2 * 0.62, 0.8)


def save(x, p):
    x = np.clip(x, -1, 1)
    with wave.open(p, 'w') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((x * 32767).astype(np.int16).tobytes())


save(voice[:int(T * SR)], os.path.join(OUT, 'voice.wav'))
save(sfx[:int(T * SR)] * 0.5, os.path.join(OUT, 'sfx.wav'))
json.dump(tl, open(os.path.join(OUT, 'timeline.json'), 'w'), indent=1)
print('T=%.2f' % T)
