"""Обрезка тишины, выбор дублей, ускорение, таймлайн планов по голосу → blender/timeline.json + voice_<v>.wav
Запуск: python timing.py <raw_dir> <work_dir>"""
import json, subprocess, sys, os
RAW, W = sys.argv[1], sys.argv[2]
HERE = os.path.dirname(os.path.abspath(__file__))
PICK = {'h1': 1, 'e1': 1, 'h2': 1, 'h3': 1, 'h4': 2, 'h5': 1, 'e2': 2, 'h6': 1, 'h7': 2, 'h8a': 2, 'h8b': 1}
SPEED = {'e2': 1.0, 'e1': 1.12}
SHOTS = [('s1', ['h1']), ('s2', ['e1', 'h2']), ('s3', ['h3']), ('s4', ['h4']), ('s5', ['h5']), ('s6', ['e2']),
         ('s7', ['h6']), ('s8', ['h7']), ('s9', ['h8'])]
LEAD = {'s1': 0.05, 's6': 0.35}
GAP = 0.15
TAIL = {'s6': 0.5, 's9': 0.6}
os.makedirs(f'{W}/fast', exist_ok=True)


def dur(p):
    return float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', p]))


def prep(k):
    src = f'{RAW}/{k}_t{PICK[k]}.wav'
    dst = f'{W}/fast/{k}.wav'
    sp = SPEED.get(k, 1.1)
    af = ('silenceremove=start_periods=1:start_threshold=-42dB,areverse,silenceremove=start_periods=1:start_threshold=-42dB,'
          f'areverse,atempo={sp}')
    subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', src, '-af', af, '-ar', '48000', '-ac', '1', dst], check=True)
    return dst, dur(dst)


for variant in ('a', 'b'):
    t, tl, parts = 0.0, [], []
    for shot, keys in SHOTS:
        keys = [('h8a' if variant == 'a' else 'h8b') if k == 'h8' else k for k in keys]
        start = t
        t += LEAD.get(shot, 0.0)
        for k in keys:
            p, d = prep(k)
            parts.append((p, t))
            t += d + GAP
        t += TAIL.get(shot, 0.0)
        tl.append({'shot': shot, 'start': round(start, 3), 'end': round(t, 3), 'voice': keys})
    if variant == 'a':
        tl.append({'shot': 's10', 'start': round(t, 3), 'end': round(t + 2.6, 3), 'voice': []})
        t += 2.6
    json.dump(tl, open(f'{W}/timeline_{variant}.json', 'w'), indent=1)
    flt = ''.join(f'[{i}:a]adelay={int(s * 1000)}|{int(s * 1000)}[a{i}];' for i, (p, s) in enumerate(parts))
    mix = ''.join(f'[a{i}]' for i in range(len(parts))) + f'amix=inputs={len(parts)}:normalize=0,apad=whole_dur={t}[out]'
    cmd = ['ffmpeg', '-loglevel', 'error', '-y'] + sum([['-i', p] for p, s in parts], []) + \
          ['-filter_complex', flt + mix, '-map', '[out]', '-ar', '48000', '-ac', '1', f'{W}/voice_{variant}.wav']
    subprocess.run(cmd, check=True)
    for e in tl:
        print(variant, e)
    print(variant, 'TOTAL', round(t, 2))
