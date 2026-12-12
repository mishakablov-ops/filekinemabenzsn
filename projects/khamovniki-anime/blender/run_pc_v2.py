"""Рендер khamovniki-anime v2 на ПК. Запуск (из Blender MCP): Popen([blender, '-b', '--factory-startup', '--python',
run_pc_v2.py, '--', OUT, BLENDER_EXE, SHOTS?]). Кадры JPEG в OUT/<план>/, лог OUT/render_log.txt, проекции OUT/proj_*.json."""
import subprocess, sys, os, time
HERE = os.path.dirname(os.path.abspath(__file__))
args = sys.argv[sys.argv.index('--') + 1:]
OUT, BL = args[0], args[1]
SHOTS = args[2].split(',') if len(args) > 2 else ['H1', '1a', '2a', '2b', '3a', '3bh', '4a', '4c', '5a', '6b', '7']
os.makedirs(OUT, exist_ok=True)
env = dict(os.environ, KH_JPEG='1', KH_SAMPLES='32', KH_TEX=os.path.join(HERE, '_tex'))
log = open(os.path.join(OUT, 'render_log.txt'), 'a', encoding='utf-8')
log.write(f'START {time.strftime("%H:%M:%S")} {SHOTS}\n'); log.flush()
for shot in SHOTS:
    for mode in (['proj'] if shot in ('H1', '1a', '4a', '7') else []) + ['all']:
        t0 = time.time()
        cmd = [BL, '-b', '--factory-startup', '--python', os.path.join(HERE, 'shots_v2.py'), '--', shot, '1.0', '1', OUT]
        if mode == 'proj':
            cmd.append('proj')
        r = subprocess.run(cmd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, creationflags=0x08000000)
        tail = r.stdout.decode('utf-8', 'replace')[-800:] if r.returncode else ''
        log.write(f'DONE {shot} {mode} rc={r.returncode} {time.time()-t0:.0f}s {tail}\n'); log.flush()
log.write(f'ALL DONE {time.strftime("%H:%M:%S")}\n'); log.close()
