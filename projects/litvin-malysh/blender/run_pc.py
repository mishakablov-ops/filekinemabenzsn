"""Рендер на ПК: python run_pc.py <blender.exe> <still|anim> [s1,s2,...] [scale]
still → D:\\aipollon\\litvin\\stills, anim → D:\\aipollon\\litvin\\frames\\<план>. Лог: render_log.txt рядом."""
import subprocess, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
BL, MODE = sys.argv[1], sys.argv[2]
SHOTS = sys.argv[3].split(',') if len(sys.argv) > 3 else ['s1', 's2', 's3', 's4a', 's4b', 's5a', 's5b', 's6', 's7', 's8']
SCALE = sys.argv[4] if len(sys.argv) > 4 else ('0.5' if MODE == 'still' else '1.0')
ROOT = r'D:\aipollon\litvin'
env = dict(os.environ, TEMP=os.path.join(HERE, 'tmp'), TMP=os.path.join(HERE, 'tmp'))
os.makedirs(env['TEMP'], exist_ok=True)
log = open(os.path.join(HERE, 'render_log.txt'), 'a', encoding='utf-8')
for s in SHOTS:
    t0 = time.time()
    out = os.path.join(ROOT, 'stills') if MODE == 'still' else os.path.join(ROOT, 'frames', s)
    log.write(f'start {MODE} {s}\n'); log.flush()
    r = subprocess.run([BL, '-b', '--factory-startup', '--python', os.path.join(HERE, 'shots.py'), '--', s, out, MODE, SCALE],
                       env=env, capture_output=True, creationflags=0x08000000)
    err = r.stderr.decode('utf-8', 'replace')[-800:] if r.returncode else ''
    log.write(f'done {s} rc={r.returncode} {time.time() - t0:.0f}s {err}\n'); log.flush()
log.write('ALL DONE\n'); log.flush()
