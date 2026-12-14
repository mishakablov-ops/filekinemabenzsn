"""Общий вертикальный ролик «5 вывесок — 5 анимаций» (14.12.2026): из каждой заставки — как собираются буквы
и финальная вспышка, сверху номер и ниша, снизу пункты и цена, в конце призыв.
    python3 reel.py --dir <папка с zastavka-0N-*.mp4> --out reel.mp4"""
import argparse, glob, os, subprocess, wave
import numpy as np
from PIL import Image, ImageDraw
import vertical as V

W, H, FPS, SR = V.W, V.H, V.FPS, V.SR
ORDER = [('z02', 'КУХНЯ И КАФЕ'), ('z04', 'АВТОСЕРВИС'), ('z03', 'ИГРОВОЙ КАНАЛ'), ('z05', 'ТУРАГЕНТСТВО'),
         ('z01', 'ВАШ БРЕНД')]
CUTS = [(0.95, 3.35), (5.85, 6.95)]          # letters arriving, then the glint and the flare
HOOK = ('5 ВЫВЕСОК —', '5 РАЗНЫХ АНИМАЦИЙ')
END = dict(acc='#FFB14A', end=('Какая вывеска', 'будет у вас?'), bye='ПОДДЕРЖИ ЛАЙКОМ И ПОДПИСКОЙ — ВЫБИРАЙ НОМЕР В КОММЕНТАХ')


def frames(src, t0, t1, sw, sh):
    n = int(round((t1 - t0) * FPS))
    p = subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(t0), '-i', src, '-frames:v', str(n), '-f', 'rawvideo',
                        '-pix_fmt', 'rgb24', '-'], capture_output=True, check=True).stdout
    k = sw * sh * 3
    return [p[i * k:(i + 1) * k] for i in range(len(p) // k)]


def audio(src, t0, t1):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(t0), '-t', str(t1 - t0), '-i', src, '-f', 'f32le', '-ac',
                          '2', '-ar', str(SR), '-'], capture_output=True).stdout
    a = np.frombuffer(raw, np.float32).reshape(-1, 2).copy()
    f = min(len(a), int(0.015 * SR))
    if f:
        a[:f] *= np.linspace(0, 1, f)[:, None]
        a[-f:] *= np.linspace(1, 0, f)[:, None]
    return a


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dir', required=True)
    ap.add_argument('--out', required=True)
    a = ap.parse_args()
    fb = V.font(V.F_BIG, 96)
    hook1 = V.text_layer(HOOK[0], fb, (255, 255, 255, 255))
    segs = []                                   # (rgb bytes, sw, sh, shot, label, t_in_seg, seg_index, first_of_shot)
    auds = []
    for si, (shot, label) in enumerate(ORDER):
        src = glob.glob(os.path.join(a.dir, f'zastavka-{shot[1:]}-*.mp4'))[0]
        pr = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height',
                             '-of', 'csv=p=0', src], capture_output=True, check=True, text=True).stdout.strip().split(',')
        sw, sh = int(pr[0]), int(pr[1])
        k = 0
        for ci, (t0, t1) in enumerate(CUTS):
            for fr in frames(src, t0, t1, sw, sh):
                segs.append((fr, sw, sh, shot, label, k / FPS, si))
                k += 1
            auds.append(audio(src, t0, t1))
    n_clip = len(segs)
    n_all = n_clip + int(V.END_DUR * FPS)
    tmpv = a.out + '.v.mp4'
    enc = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}',
                            '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'slow', '-b:v', '10M', '-maxrate', '12M', '-bufsize', '20M',
                            '-pix_fmt', 'yuv420p', '-movflags', '+faststart', tmpv], stdin=subprocess.PIPE)
    lay = {}
    cache = {}
    py = 700
    end_fr = None
    for i in range(n_all):
        t = i / FPS
        if i < n_clip:
            fr, sw, sh, shot, label, ts, si = segs[i]
            b = V.BRANDS[shot]
            acc = V.hexc(b['acc'])
            if shot not in cache:
                L = V.build_static(b)
                cw = W - 56
                chh = int(cw * sh / sw)
                mask = V.rounded_mask(cw, chh, 30)
                border = Image.new('RGBA', (cw + 12, chh + 12), (0, 0, 0, 0))
                ImageDraw.Draw(border).rounded_rectangle((0, 0, cw + 11, chh + 11), 36, outline=acc, width=4)
                bglow = V.glow(V.pad(border, 66), 22, acc, 1.6)
                num = V.pill(f'№{si + 1}', V.font(V.F_BIG, 54), acc, (14, 14, 18, 255), padx=30, pady=12)
                lab = V.glowed(V.text_layer(label, V.font(V.F_BIG, 84), acc), 16, acc, 0.8)
                cache[shot] = (L, cw, chh, mask, border, bglow, num, lab)
            L, cw, chh, mask, border, bglow, num, lab = cache[shot]
            im = Image.frombytes('RGB', (sw, sh), fr)
            cv = V.background(im)
            card = im.resize((cw, chh), Image.LANCZOS).convert('RGBA')
            card.putalpha(mask)
            cx0 = (W - cw) // 2
            cv.alpha_composite(bglow, (cx0 - 72, py - 72))
            cv.alpha_composite(card, (cx0, py))
            cv.alpha_composite(border, (cx0 - 6, py - 6))
            if si == 0 and t < 1.6:             # the hook over the first segment
                k = V.ease(t / 0.3)
                V.put(cv, hook1, W / 2, 330, k, dy=40 * (1 - k))
                h2 = cache.setdefault('hook2', V.glowed(V.text_layer(HOOK[1], V.font(V.F_BIG, 74), acc), 16, acc, 0.8))
                k2 = V.ease((t - 0.15) / 0.3)
                V.put(cv, h2, W / 2, 450, k2, dy=40 * (1 - k2))
            else:
                k = V.ease(ts / 0.25) if not (si == 0) else V.ease((t - 1.6) / 0.25)
                V.put(cv, num, W / 2, 300, k, scale=max(0.01, V.back(min(1, ts / 0.3)) if si else 1.0))
                V.put(cv, lab, W / 2, 440, k, dy=30 * (1 - k))
            for r_i, r in enumerate(L['rows']):
                V.put(cv, r, W / 2, 1390 + 78 * r_i, V.ease((t - 0.8 - 0.25 * r_i) / 0.3))
            tp = 1.8
            sc = V.back((t - tp) / 0.4) if t > tp else 0.0
            V.put(cv, L['price'], W / 2, 1680, 1.0 if t > tp else 0.0, scale=max(0.01, sc))
            if i == n_clip - 1:
                end_fr = (im, cw, chh, mask)
        else:
            te = t - n_clip / FPS
            if 'end' not in lay:
                b = dict(V.BRANDS['z01'])
                b.update(END)
                lay['end'] = V.build_static(b)
            L = lay['end']
            acc = V.hexc(END['acc'])
            im, cw, chh, mask = end_fr
            sm = im.resize((im.width // 10, im.height // 10)).resize((W, H), Image.BILINEAR)
            cv = Image.fromarray((np.asarray(sm).astype(np.float32) * 0.3).astype(np.uint8)).convert('RGBA')
            ks = V.ease(te / 0.6)
            s = 1.0 - 0.18 * ks
            c = im.resize((int(cw * s), int(chh * s)), Image.LANCZOS).convert('RGBA')
            c.putalpha(V.rounded_mask(c.width, c.height, 26))
            yc = py + (chh - c.height) / 2 + (330 - py) * ks
            cv.alpha_composite(V.glow(V.pad(c, 60), 26, acc, 0.9), (int((W - c.width) / 2) - 60, int(yc) - 60))
            cv.alpha_composite(c, (int((W - c.width) / 2), int(yc)))
            V.put(cv, L['e1'], W / 2, 1000, V.ease((te - 0.35) / 0.35), dy=40 * (1 - V.ease((te - 0.35) / 0.35)))
            V.put(cv, L['e2'], W / 2, 1100, V.ease((te - 0.5) / 0.35), dy=40 * (1 - V.ease((te - 0.5) / 0.35)))
            V.put(cv, L['c1'], W / 2, 1290, V.ease((te - 0.85) / 0.35))
            V.put(cv, L['c2'], W / 2, 1365, V.ease((te - 1.0) / 0.35))
            sc = V.back((te - 1.3) / 0.4) if te > 1.3 else 0.0
            V.put(cv, L['tail'], W / 2, 1520, 1.0 if te > 1.3 else 0.0, scale=max(0.01, sc))
            V.put(cv, L['bye'], W / 2, 1700, V.ease((te - 1.6) / 0.4))
        enc.stdin.write(cv.convert('RGB').tobytes())
    enc.stdin.close()
    enc.wait()
    n = int(n_all / FPS * SR)
    mix = np.zeros((n, 2), np.float32)
    pos = 0
    for au in auds:
        L_ = min(len(au), n - pos)
        mix[pos:pos + L_] += au[:L_]
        pos += len(au)
    c0 = int(n_clip / FPS * SR)
    for dt, f0 in ((0.75, 1318.5), (0.9, 1975.5)):
        s0 = c0 + int(dt * SR)
        Lc = int(1.0 * SR)
        tt = np.arange(Lc) / SR
        ch = (np.sin(2 * np.pi * f0 * tt) + 0.3 * np.sin(2 * np.pi * f0 * 2 * tt)) * np.exp(-tt / 0.35) * 0.07
        mix[s0:s0 + Lc] += np.stack([ch, ch], 1)[:max(0, min(Lc, n - s0))]
    f = np.ones(n, np.float32)
    f[-int(0.4 * SR):] = np.linspace(1, 0, int(0.4 * SR))
    mix *= f[:, None]
    tmpa = a.out + '.a.wav'
    with wave.open(tmpa, 'wb') as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((np.clip(mix, -1, 1) * 32767).astype('<i2').tobytes())
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', tmpv, '-i', tmpa, '-c:v', 'copy', '-af',
                    V.gain_to(tmpa, -14.0), '-ar', '48000', '-c:a', 'aac', '-b:a', '192k', '-shortest',
                    '-movflags', '+faststart', a.out], check=True)
    os.remove(tmpv)
    os.remove(tmpa)
    print('REEL', a.out, f'{n_all / FPS:.2f}s')


if __name__ == '__main__':
    main()
