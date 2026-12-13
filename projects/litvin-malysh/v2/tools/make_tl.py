"""Таймлайн v2 и липсинк: пишет blender/timeline2.json (планы, реплики, титры) и blender/lipsync.json
(уровень рта по кадрам 30 fps для каждой реплики: 0 закрыт, 1 приоткрыт, 2 открыт).
Запуск: python make_tl.py CLIPS_DIR VOICE_DIR."""
import sys, os, json, subprocess
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
BL = os.path.join(HERE, '..', 'blender')
CLIPS, VOICE = sys.argv[1], sys.argv[2]
FPS = 30
SHOTS = [('H', 0.0, 2.5), ('RW', 2.5, 2.85), ('1', 2.85, 6.35), ('2a', 6.35, 8.45), ('2b', 8.45, 10.7),
         ('3a', 10.7, 14.2), ('3b', 14.2, 15.7), ('4a', 15.7, 18.75), ('4b', 18.75, 21.0), ('5a', 21.0, 23.9),
         ('5b', 23.9, 25.8), ('6a', 25.8, 27.1), ('6b', 27.1, 29.0), ('6c', 29.0, 31.8), ('7', 31.8, 36.4), ('8', 36.4, 39.2),
         ('9', 39.2, 41.7)]
# реплика: (ключ, файл, начало в ролике, кто говорит)
LINES = [('L1', CLIPS + '/L1_snimaesh.wav', 0.20, 'malysh'), ('n1', VOICE + '/n1.wav', 2.95, 'narr'),
         ('L6', CLIPS + '/L6_kondicii.wav', 6.45, 'malysh'), ('t1', VOICE + '/t1.wav', 10.75, 'teacher'),
         ('L9', CLIPS + '/L9_nesesh.wav', 14.25, 'malysh'), ('b1', VOICE + '/b1.wav', 15.75, 'bully'),
         ('L3', CLIPS + '/L3_nechego_vzyat.wav', 18.85, 'malysh'), ('L5', CLIPS + '/L5_ekstremalchik.wav', 21.1, 'malysh'),
         ('L2', CLIPS + '/L2_tiktoker.wav', 27.2, 'malysh'), ('L4', CLIPS + '/L4_yarlyki.wav', 29.05, 'malysh'),
         ('n5', VOICE + '/n5.wav', 31.9, 'narr'), ('n6', VOICE + '/n6.wav', 36.8, 'narr')]


def load(p):
    a = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'quiet', '-i', p, '-ac', '1', '-ar', '48000', '-f', 'f32le', '-'],
                                     capture_output=True).stdout, dtype=np.float32)
    return a


out, lips = {'fps': FPS, 'shots': [], 'lines': []}, {}
for s, a, b in SHOTS:
    out['shots'].append({'shot': s, 'start': a, 'end': b})
for key, path, t0, who in LINES:
    a = load(path)
    dur = len(a) / 48000
    out['lines'].append({'key': key, 'file': os.path.basename(path), 'start': t0, 'end': round(t0 + dur, 3), 'who': who})
    n = int(dur * FPS) + 1
    w = 48000 // FPS
    rms = np.array([np.sqrt(np.mean(a[i * w:(i + 1) * w] ** 2) + 1e-12) for i in range(n)])
    mx = np.percentile(rms, 95)
    lv = []
    for i, r in enumerate(rms):
        v = 2 if r > 0.5 * mx else (1 if r > 0.18 * mx else 0)
        lv.append(v)
    # не держать рот открытым дольше 4 кадров подряд — «слоги»
    run = 0
    for i in range(len(lv)):
        run = run + 1 if lv[i] == 2 else 0
        if run > 4:
            lv[i] = 1
            run = 0
    lips[key] = lv
json.dump(out, open(os.path.join(BL, 'timeline2.json'), 'w'), ensure_ascii=False, indent=1)
json.dump(lips, open(os.path.join(BL, 'lipsync.json'), 'w'))
for l in out['lines']:
    print(l)
