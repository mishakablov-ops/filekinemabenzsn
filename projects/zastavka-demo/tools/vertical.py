"""Вертикальная продающая версия заставки (14.12.2026, mike: «оформление сырое, ничем не выделяется»).
16:9 ролик в карточке по центру на размытом фоне из него же, сверху плашка и заголовок, снизу три пункта и цена,
в конце карточка с призывом (текст свой у каждого бренда) и «поддержи лайком и подпиской».
    python3 vertical.py --src z02.mp4 --shot z02 --out z02-vert.mp4
Нужны ffmpeg, Pillow, numpy. Шрифты из blender/assets (Inter Black, Montserrat SemiBold, OFL)."""
import argparse, json, os, subprocess, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
A = os.path.join(HERE, '..', 'blender', 'assets')
W, H, FPS, SR = 1080, 1920, 30, 48000
F_BIG = os.path.join(A, 'Inter-Black.otf')
F_MID = os.path.join(A, 'Montserrat-SemiBold.ttf')

# per brand: accent colour, chip, two headline lines, end card (different every time, video-ending-rule 15.11)
BRANDS = {
    'z01': dict(acc='#FF9A52', chip='3D-ВЫВЕСКА ДЛЯ БРЕНДА', h=('ВАШ БРЕНД', 'В 3D-ГОРОДЕ'),
                end=('Ваша студия', 'может светиться так же'), bye='ПОДДЕРЖИ ЛАЙКОМ И ПОДПИСКОЙ — ЗАЖЖЁМ ЕЩЁ'),
    'z02': dict(acc='#FF5A4A', chip='ЗАСТАВКА · КУХНЯ И КАФЕ', h=('ВЫВЕСКА ДЛЯ', 'КАФЕ И КУХНИ'),
                end=('Ваше кафе', 'заслуживает такую вывеску'), bye='ПОДДЕРЖИ ЛАЙКОМ И ПОДПИСКОЙ — ПРИЯТНОГО АППЕТИТА'),
    'z03': dict(acc='#36D6FF', chip='ИНТРО · ИГРОВОЙ КАНАЛ', h=('ИНТРО ДЛЯ', 'ИГРОВОГО КАНАЛА'),
                end=('Твой канал —', 'на новый уровень'), bye='ПОДДЕРЖИ ЛАЙКОМ И ПОДПИСКОЙ — GG'),
    'z04': dict(acc='#E6F0FF', chip='ЗАСТАВКА · АВТО', h=('ЗАСТАВКА ДЛЯ', 'АВТОСЕРВИСА'),
                end=('Ваш сервис', 'заводит с первой секунды'), bye='ПОДДЕРЖИ ЛАЙКОМ И ПОДПИСКОЙ — ПОЕХАЛИ'),
    'z05': dict(acc='#2FE6C8', chip='ИНТРО · ПУТЕШЕСТВИЯ', h=('ИНТРО ДЛЯ', 'ТУРАГЕНТСТВА'),
                end=('Ваши туры', 'начинаются с вывески'), bye='ПОДДЕРЖИ ЛАЙКОМ И ПОДПИСКОЙ — ХОРОШЕЙ ДОРОГИ'),
}
POINTS = ('ваше название и логотип', '3D без съёмок', 'готово за 3 дня')
PRICE = 'от 2 400 ₽'
END_CTA = ('Напишите название —', 'пришлю пример бесплатно')
END_TAIL = 'ссылка в профиле'
END_DUR = 2.8


def hexc(h, a=255):
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) + (a,)


def font(p, s):
    return ImageFont.truetype(p, s)


def ease(x):
    x = min(1.0, max(0.0, x))
    return 1 - (1 - x) ** 3


def back(x):                                       # ease-out with a small overshoot (pop)
    x = min(1.0, max(0.0, x))
    c = 1.70158
    return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2


def text_layer(txt, f, fill, tracking=0):
    """A tight RGBA image of a text line (with optional letter spacing)."""
    if tracking:
        ws = [f.getlength(c) for c in txt]
        w = int(sum(ws) + tracking * (len(txt) - 1)) + 4
    else:
        w = int(f.getlength(txt)) + 4
    asc, desc = f.getmetrics()
    im = Image.new('RGBA', (w, asc + desc + 4), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    if tracking:
        x = 2
        for c, cw in zip(txt, ws):
            d.text((x, 2), c, font=f, fill=fill)
            x += cw + tracking
    else:
        d.text((2, 2), txt, font=f, fill=fill)
    return im


def pill(txt, f, bg, fg, padx=34, pady=14, r=None):
    t = text_layer(txt, f, fg)
    asc, desc = f.getmetrics()
    w, h = t.width + 2 * padx, asc + 2 * pady + 4
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle((0, 0, w - 1, h - 1), r or h // 2, fill=bg)
    im.alpha_composite(t, (padx, pady - 2))
    return im


def pad(im, p):
    out = Image.new('RGBA', (im.width + 2 * p, im.height + 2 * p), (0, 0, 0, 0))
    out.alpha_composite(im, (p, p))
    return out


def glowed(im, rad, col, strength=1.0):
    im = pad(im, rad * 3)
    return Image.alpha_composite(glow(im, rad, col, strength), im)


def glow(im, rad, col, strength=1.0):
    a = np.array(im.split()[-1].filter(ImageFilter.GaussianBlur(rad))).astype(np.float32) * strength
    g = Image.new('RGBA', im.size, col[:3] + (0,))
    g.putalpha(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)))
    return g


def put(canvas, im, cx, y, alpha=1.0, scale=1.0, dy=0):
    if alpha <= 0.001:
        return
    if scale != 1.0:
        im = im.resize((max(1, int(im.width * scale)), max(1, int(im.height * scale))), Image.LANCZOS)
    if alpha < 1.0:
        im = im.copy()
        im.putalpha(Image.fromarray((np.array(im.split()[-1]) * alpha).astype(np.uint8)))
    canvas.alpha_composite(im, (int(cx - im.width / 2), int(y + dy - im.height / 2)))


def check_icon(col, s=46):
    im = Image.new('RGBA', (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse((0, 0, s - 1, s - 1), fill=col)
    d.line((s * 0.27, s * 0.52, s * 0.44, s * 0.69, s * 0.74, s * 0.33), fill=(12, 12, 16, 255), width=max(3, s // 9),
           joint='curve')
    return im


def build_static(b):
    acc = hexc(b['acc'])
    L = {}
    L['chip'] = pill(b['chip'], font(F_MID, 30), acc, (14, 14, 18, 255), padx=26, pady=12)
    fb = font(F_BIG, 104)
    L['h1'] = text_layer(b['h'][0], fb, (255, 255, 255, 255))
    t2 = text_layer(b['h'][1], fb, acc)
    if t2.width > W - 90:                           # a long second line shrinks to fit
        t2 = text_layer(b['h'][1], font(F_BIG, int(104 * (W - 90) / t2.width)), acc)
    L['h2'] = glowed(t2, 18, acc, 0.9)
    fp = font(F_MID, 46)
    rows = []
    for p in POINTS:
        ic = check_icon(acc)
        tx = text_layer(p, fp, (240, 240, 245, 255))
        im = Image.new('RGBA', (ic.width + 22 + tx.width, max(ic.height, tx.height)), (0, 0, 0, 0))
        im.alpha_composite(ic, (0, (im.height - ic.height) // 2))
        im.alpha_composite(tx, (ic.width + 22, (im.height - tx.height) // 2 - 4))
        rows.append(im)
    wmax = max(r.width for r in rows)
    L['rows'] = []
    for r in rows:                                  # left-aligned block, centred as a whole
        im = Image.new('RGBA', (wmax, r.height), (0, 0, 0, 0))
        im.alpha_composite(r, (0, 0))
        L['rows'].append(im)
    pr = pill(PRICE, font(F_BIG, 70), acc, (14, 14, 18, 255), padx=48, pady=18)
    L['price'] = glowed(pr, 26, acc, 0.8)
    # end card
    fe = font(F_BIG, 84)
    L['e1'] = text_layer(b['end'][0], fe, (255, 255, 255, 255))
    L['e2'] = text_layer(b['end'][1], font(F_BIG, 60), (255, 255, 255, 235))
    if L['e2'].width > W - 80:
        L['e2'] = text_layer(b['end'][1], font(F_BIG, int(60 * (W - 80) / L['e2'].width)), (255, 255, 255, 235))
    c1 = text_layer(END_CTA[0], font(F_MID, 52), acc)
    c2 = text_layer(END_CTA[1], font(F_MID, 52), acc)
    L['c1'] = glowed(c1, 14, acc, 0.7)
    L['c2'] = glowed(c2, 14, acc, 0.7)
    L['tail'] = pill(END_TAIL + '  ↓', font(F_MID, 40), (255, 255, 255, 235), (14, 14, 18, 255), padx=30, pady=12)
    L['bye'] = text_layer(b['bye'], font(F_MID, 28), (255, 255, 255, 200), tracking=2)
    if L['bye'].width > W - 60:
        L['bye'] = text_layer(b['bye'], font(F_MID, int(28 * (W - 60) / L['bye'].width)), (255, 255, 255, 200), tracking=2)
    return L


def rounded_mask(w, h, r):
    m = Image.new('L', (w, h), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, w - 1, h - 1), r, fill=255)
    return m


def background(fr):
    """Cover-scaled, heavily blurred and darkened copy of the frame + a soft vignette."""
    sm = fr.resize((W // 8, int(fr.height * (W // 8) * 1.0 / fr.width * 3.2)))      # cover-ish, cheap
    sm = sm.resize((W // 8, H // 8)).filter(ImageFilter.GaussianBlur(5))
    bg = sm.resize((W, H), Image.BILINEAR)
    a = np.asarray(bg).astype(np.float32) * 0.42
    yy = (np.arange(H)[:, None] / H - 0.5) * 2
    xx = (np.arange(W)[None, :] / W - 0.5) * 2
    vig = 1 - 0.35 * np.clip(xx ** 2 * 0.6 + yy ** 2, 0, 1)
    a *= vig[:, :, None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert('RGBA')


def gain_to(path, target=-14.0):
    """ffmpeg filter that brings the file to `target` LUFS (one measured gain + a limiter); single-pass loudnorm
    lands ~2.5 LU low on 10-second clips."""
    err = subprocess.run(['ffmpeg', '-nostats', '-i', path, '-af', 'ebur128', '-f', 'null', '-'], capture_output=True,
                         text=True).stderr
    i_val = float([l for l in err.splitlines() if l.strip().startswith('I:')][-1].split()[1])
    return f'volume={target - i_val:.2f}dB,alimiter=limit=0.84:level=false'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--src', required=True)
    ap.add_argument('--shot', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--start', type=float, default=0.0)
    a = ap.parse_args()
    b = BRANDS[a.shot]
    acc = hexc(b['acc'])
    L = build_static(b)
    pr = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'stream=width,height,duration,codec_type',
                                    '-of', 'json', a.src], capture_output=True, check=True).stdout)
    vs = next(s for s in pr['streams'] if s['codec_type'] == 'video')
    sw, sh = int(vs['width']), int(vs['height'])
    dur = float(vs['duration']) - a.start
    n_clip = int(round(dur * FPS))
    n_all = n_clip + int(END_DUR * FPS)
    dec = subprocess.Popen(['ffmpeg', '-v', 'error', '-ss', str(a.start), '-i', a.src, '-f', 'rawvideo', '-pix_fmt',
                            'rgb24', '-'], stdout=subprocess.PIPE)
    tmpv = a.out + '.v.mp4'
    enc = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}',
                            '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'slow', '-b:v', '10M', '-maxrate', '12M', '-bufsize', '20M',
                            '-pix_fmt', 'yuv420p', '-movflags', '+faststart', tmpv], stdin=subprocess.PIPE)
    pw = W - 0                                      # the card: full width, 16:9
    ph = int(pw * sh / sw)
    py = 700
    mask = rounded_mask(pw - 56, int((pw - 56) * sh / sw), 30)
    cw, chh = mask.size
    cx0 = (W - cw) // 2
    border = Image.new('RGBA', (cw + 12, chh + 12), (0, 0, 0, 0))
    ImageDraw.Draw(border).rounded_rectangle((0, 0, cw + 11, chh + 11), 36, outline=acc, width=4)
    bglow = glow(pad(border, 66), 22, acc, 1.6)
    last = None
    end_bg = None
    end_card = None
    for i in range(n_all):
        t = i / FPS
        if i < n_clip:
            raw = dec.stdout.read(sw * sh * 3)
            if len(raw) < sw * sh * 3:
                raw = last
            last = raw
        fr = Image.frombytes('RGB', (sw, sh), last)
        if i < n_clip:
            cv = background(fr)
            card = fr.resize((cw, chh), Image.LANCZOS).convert('RGBA')
            card.putalpha(mask)
            cv.alpha_composite(bglow, (cx0 - 72, py - 72))
            cv.alpha_composite(card, (cx0, py))
            cv.alpha_composite(border, (cx0 - 6, py - 6))
            # top: chip + headline
            put(cv, L['chip'], W / 2, 250, ease((t - 0.1) / 0.3), dy=30 * (1 - ease((t - 0.1) / 0.3)))
            put(cv, L['h1'], W / 2, 390, ease((t - 0.25) / 0.35), dy=50 * (1 - ease((t - 0.25) / 0.35)))
            put(cv, L['h2'], W / 2, 510, ease((t - 0.45) / 0.35), dy=50 * (1 - ease((t - 0.45) / 0.35)))
            # bottom: three points, then the price
            for k, r in enumerate(L['rows']):
                tk = 1.3 + 0.35 * k
                put(cv, r, W / 2, 1390 + 78 * k, ease((t - tk) / 0.3), dy=0)
                if t > tk:
                    pass
            tp = 2.6
            sc = back((t - tp) / 0.4) if t > tp else 0.0
            put(cv, L['price'], W / 2, 1680, min(1.0, (t - tp) / 0.15) if t > tp else 0, scale=max(0.01, sc))
            if i == n_clip - 1:
                end_bg = fr
                end_card = fr.resize((cw, chh), Image.LANCZOS).convert('RGBA')
                end_card.putalpha(mask)
        else:
            te = t - n_clip / FPS
            k = ease(te / 0.5)
            base = end_bg
            sm = base.resize((sw // 10, sh // 10)).filter(ImageFilter.GaussianBlur(1 + 3 * k)).resize((W, H), Image.BILINEAR)
            arr = np.asarray(sm).astype(np.float32) * (0.42 - 0.12 * k)
            cv = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).convert('RGBA')
            # the lit sign stays as a card and glides up, the pitch appears under it
            ks = ease(te / 0.6)
            sc_card = 1.0 - 0.18 * ks
            ccw, cch = int(cw * sc_card), int(chh * sc_card)
            card = end_card.resize((ccw, cch), Image.LANCZOS)
            yc = py + (chh - cch) / 2 + (330 - py) * ks
            cv.alpha_composite(glow(pad(card, 60), 26, acc, 0.9), (int((W - ccw) / 2) - 60, int(yc) - 60))
            cv.alpha_composite(card, (int((W - ccw) / 2), int(yc)))
            put(cv, L['e1'], W / 2, 1000, ease((te - 0.35) / 0.35), dy=40 * (1 - ease((te - 0.35) / 0.35)))
            put(cv, L['e2'], W / 2, 1100, ease((te - 0.5) / 0.35), dy=40 * (1 - ease((te - 0.5) / 0.35)))
            put(cv, L['c1'], W / 2, 1290, ease((te - 0.85) / 0.35))
            put(cv, L['c2'], W / 2, 1365, ease((te - 1.0) / 0.35))
            sc = back((te - 1.3) / 0.4) if te > 1.3 else 0.0
            put(cv, L['tail'], W / 2, 1520, 1.0 if te > 1.3 else 0.0, scale=max(0.01, sc))
            put(cv, L['bye'], W / 2, 1700, ease((te - 1.6) / 0.4))
        enc.stdin.write(cv.convert('RGB').tobytes())
    enc.stdin.close()
    enc.wait()
    dec.wait()
    # audio: the clip's own sound, then a soft whoosh into the end card and a quiet two-note chime
    rawa = subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(a.start), '-i', a.src, '-f', 'f32le', '-ac', '2', '-ar',
                           str(SR), '-'], capture_output=True).stdout
    au = np.frombuffer(rawa, np.float32).reshape(-1, 2).copy() if rawa else np.zeros((int(dur * SR), 2), np.float32)
    n = int(n_all / FPS * SR)
    mix = np.zeros((n, 2), np.float32)
    mix[:min(n, len(au))] += au[:n]
    rng = np.random.default_rng(3)
    s0 = int(n_clip / FPS * SR) - int(0.25 * SR)
    L1 = int(0.6 * SR)
    wn = rng.standard_normal(L1).astype(np.float32)
    wn = np.convolve(wn, np.ones(40) / 40, 'same')
    wn *= np.sin(np.linspace(0, np.pi, L1)) ** 2
    mix[s0:s0 + L1] += np.stack([wn, wn], 1)[:max(0, min(L1, n - s0))] * 0.5
    for dt, f0 in ((0.75, 1318.5), (0.9, 1975.5)):
        c0 = int((n_clip / FPS + dt) * SR)
        Lc = int(1.0 * SR)
        tt = np.arange(Lc) / SR
        ch = (np.sin(2 * np.pi * f0 * tt) + 0.3 * np.sin(2 * np.pi * f0 * 2 * tt)) * np.exp(-tt / 0.35) * 0.07
        mix[c0:c0 + Lc] += np.stack([ch, ch], 1)[:max(0, min(Lc, n - c0))]
    fade = np.ones(n, np.float32)
    fade[-int(0.4 * SR):] = np.linspace(1, 0, int(0.4 * SR))
    mix *= fade[:, None]
    tmpa = a.out + '.a.wav'
    with wave.open(tmpa, 'wb') as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((np.clip(mix, -1, 1) * 32767).astype('<i2').tobytes())
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', tmpv, '-i', tmpa, '-c:v', 'copy', '-af',
                    gain_to(tmpa, -14.0), '-ar', '48000', '-c:a', 'aac', '-b:a', '192k', '-shortest',
                    '-movflags', '+faststart', a.out], check=True)
    os.remove(tmpv)
    os.remove(tmpa)
    print('VERTICAL', a.out, f'{n_all / FPS:.2f}s')


if __name__ == '__main__':
    main()
