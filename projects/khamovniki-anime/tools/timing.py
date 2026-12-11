"""Выбор дублей, ускорение ×SPEED без смены высоты, таймлайн планов по голосу → timeline.json + voice.wav"""
import json, subprocess, os
SPEED = 1.15
GAP = 0.12
ORDER = ['H1', 'H2', '1a', '2a', '2b', '3a', '3b', '4a', '4c', '5a', '5b', '6b', '6c', '7', '8']
PICK = {'H1': 1, 'H2': 1, '1a': 2, '2a': 1, '2b': 2, '3a': 2, '3b': 2, '4a': 2, '4c': 2, '5a': 1, '5b': 2, '6b': 2, '6c': 2, '7': 2, '8': 2}
LEAD = {'H1': 0.05}          # голос с первого кадра
TAIL = {'8': 1.6, '7': 0.2}  # концовка: клик «подписаться» + петля
os.makedirs('voice/fast', exist_ok=True)
t = 0.0
tl = []
parts = []
for k in ORDER:
    src = f'voice/trim/{k}_t{PICK[k]}.wav'
    dst = f'voice/fast/{k}.wav'
    subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', src, '-af', f'atempo={SPEED}', '-ar', '48000', '-ac', '1', dst], check=True)
    d = float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', dst]))
    lead = LEAD.get(k, 0.0)
    dur = round(lead + d + GAP + TAIL.get(k, 0.0), 3)
    dur = max(dur, 1.1)
    tl.append({'shot': k, 'start': round(t, 3), 'end': round(t + dur, 3), 'voice_at': round(t + lead, 3), 'voice_len': round(d, 3)})
    t += dur
json.dump(tl, open('timeline.json', 'w'), indent=1)
# склейка голоса
flt = ''.join(f'[{i}:a]adelay={int(e["voice_at"]*1000)}|{int(e["voice_at"]*1000)}[a{i}];' for i, e in enumerate(tl))
mix = ''.join(f'[a{i}]' for i in range(len(tl))) + f'amix=inputs={len(tl)}:normalize=0,apad=whole_dur={t}[out]'
cmd = ['ffmpeg', '-loglevel', 'error', '-y'] + sum([['-i', f'voice/fast/{e["shot"]}.wav'] for e in tl], []) + \
      ['-filter_complex', flt + mix, '-map', '[out]', '-ar', '48000', '-ac', '1', 'voice/voice.wav']
subprocess.run(cmd, check=True)
for e in tl: print(e)
print('TOTAL', round(t, 2))
