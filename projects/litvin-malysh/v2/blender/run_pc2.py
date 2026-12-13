"""Рендер «Сын Литвина» v2 на ПК. Запуск (из Blender MCP): Popen([blender_python, run_pc2.py, BLENDER_EXE, OUT, SHOTS, MODE]).
MODE: 'all' — все кадры; '1,40' — только эти кадры каждого плана; 'mid' — середина плана. JPEG в OUT/<план>/,
лог OUT/render_log.txt."""
import subprocess, sys, os, time, json
HERE = os.path.dirname(os.path.abspath(__file__))
BL, OUT = sys.argv[1], sys.argv[2]
SHOTS = sys.argv[3].split(',') if len(sys.argv) > 3 and sys.argv[3] != 'ALL' else \
    ['H', '1', '2a', '2b', '3a', '3b', '4a', '4b', '5a', '5b', '6a', '6b', '6c', '7', '8']
MODE = sys.argv[4] if len(sys.argv) > 4 else 'all'
SAMPLES = sys.argv[5] if len(sys.argv) > 5 else '32'
os.makedirs(OUT, exist_ok=True)
TL = json.load(open(os.path.join(HERE, 'timeline2.json'), encoding='utf-8'))
NF = {s['shot']: int(round((s['end'] - s['start']) * 30)) for s in TL['shots']}
env = dict(os.environ, LV_JPEG='1', LV_SAMPLES=SAMPLES, KH_TEX=os.path.join(HERE, '_tex'))
log = open(os.path.join(OUT, 'render_log.txt'), 'a', encoding='utf-8')
log.write(f'START {time.strftime("%H:%M:%S")} {SHOTS} {MODE}\n'); log.flush()
for shot in SHOTS:
    t0 = time.time()
    cmd = [BL, '-b', '--factory-startup', '--python', os.path.join(HERE, 'shots2.py'), '--', shot, '1.0', '1', OUT]
    if MODE == 'mid':
        cmd.append(str(NF[shot] // 2))
    elif MODE != 'all':
        cmd.append(MODE)
    r = subprocess.run(cmd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, creationflags=0x08000000)
    out = r.stdout.decode('utf-8', 'replace')
    bad = 'Traceback' in out or 'Error' in out
    tail = out[-1500:] if (r.returncode or bad) else ''
    log.write(f'DONE {shot} rc={r.returncode} {time.time()-t0:.0f}s {tail}\n'); log.flush()
log.write(f'ALL DONE {time.strftime("%H:%M:%S")}\n'); log.close()
