"""Рендер всех планов на ПК (Eevee GPU) последовательно; кадры JPEG в D:\\aipollon\\eldarkhan\\frames\\<план>."""
import subprocess, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
BL = sys.argv[1]
OUT = r'D:\aipollon\eldarkhan\frames'
SHOTS = sys.argv[2].split(',') if len(sys.argv) > 2 else ['s1', 's6', 's3', 's8', 's2', 's4', 's5', 's7', 's9']
env = dict(os.environ, TEMP=os.path.join(HERE, 'tmp'), TMP=os.path.join(HERE, 'tmp'))
os.makedirs(env['TEMP'], exist_ok=True)
log = open(os.path.join(HERE, 'render_log.txt'), 'a', encoding='utf-8')
for s in SHOTS:
    t0 = time.time()
    log.write(f'start {s}\n'); log.flush()
    r = subprocess.run([BL, '-b', '--factory-startup', '--python', os.path.join(HERE, 'shots.py'), '--',
                        s, os.path.join(OUT, s), '1.0', 'anim', '1'], env=env, capture_output=True,
                       creationflags=0x08000000)
    err = r.stderr.decode('utf-8', 'replace')[-800:] if r.returncode else ''
    log.write(f'done {s} rc={r.returncode} {time.time() - t0:.0f}s {err}\n'); log.flush()
log.write('ALL DONE\n')
