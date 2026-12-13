"""Сборка «Когда ты сын Литвина»: кадры планов + титры, REC-интерфейс камеры, стоп-кадр, концовка-профиль.
python comp.py FRAMES_DIR TIMELINE.json OUT_DIR [--still shot t]"""
import sys, os, json, math, random, glob
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1080, 1920, 30
FB = '/usr/share/fonts/opentype/inter/InterDisplay-Black.otf'
FM = '/usr/share/fonts/opentype/inter/Inter-Bold.otf'
FS = '/usr/share/fonts/opentype/inter/Inter-SemiBold.otf'
INK = (20, 16, 26)
YEL = (255, 210, 58)
RED = (214, 32, 44)
AV = '/home/user/filekinemabenzsn/kinema-extra/skills/reel-studio/engine/public/brand/aipollon-avatar-hermes.png'
_fc = {}


def F(p, s):
    k = (p, s)
    if k not in _fc:
        _fc[k] = ImageFont.truetype(p, s)
    return _fc[k]


def ease(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def pop(t, t0, d=0.2):
    """Масштаб появления с отскоком."""
    x = (t - t0) / d
    if x <= 0:
        return 0.0
    if x < 0.6:
        return max(0.05, ease(x / 0.6) * 1.12)
    if x < 1:
        return 1.12 - 0.12 * ease((x - 0.6) / 0.4)
    return 1.0


# ---------- кадры ----------
_cache = {}


def frames(src, shot):
    if shot not in _cache:
        fs = sorted(glob.glob(os.path.join(src, shot, 'f_*.jpg')))
        _cache[shot] = [(int(os.path.basename(p)[2:6]), p) for p in fs]
    return _cache[shot]


def shot_img(src, shot, f):
    fs = frames(src, shot)
    if not fs:
        return Image.new('RGBA', (W, H), (40, 40, 60, 255))
    best = fs[0][1]
    for n, p in fs:
        if n <= f:
            best = p
    im = Image.open(best).convert('RGBA')
    if im.size != (W, H):
        im = im.resize((W, H), Image.LANCZOS)
    return im


def zoom(im, z, cx=0.5, cy=0.5):
    if z <= 1.001:
        return im
    w, h = int(W / z), int(H / z)
    x0 = int(max(0, min(W - w, cx * W - w / 2)))
    y0 = int(max(0, min(H - h, cy * H - h / 2)))
    return im.crop((x0, y0, x0 + w, y0 + h)).resize((W, H), Image.LANCZOS)


def shake(im, amp, seed):
    rng = random.Random(seed)
    dx, dy = rng.randint(-amp, amp), rng.randint(-amp, amp)
    out = Image.new('RGBA', (W, H), (0, 0, 0, 255))
    out.paste(im, (dx, dy))
    return out


# ---------- графика ----------
def punch(img, text, y=300, t=1.0, t0=0.0, col=YEL, fg=INK, size=84, tilt=0.0):
    """Крупный титр-плашка ЗАГЛАВНЫМИ, появляется с отскоком."""
    s = pop(t, t0)
    if s <= 0:
        return
    lines = text.split('\n')
    f = F(FB, size)
    lay = Image.new('RGBA', (W, 140 * len(lines) + 40), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    yy = 20
    for ln in lines:
        tw = d.textlength(ln, font=f)
        x = (W - tw) / 2
        d.rounded_rectangle((x - 26, yy - 6, x + tw + 26, yy + size + 26), 18, fill=col + (255,), outline=INK + (255,), width=7)
        d.text((x, yy), ln, font=f, fill=fg + (255,))
        yy += size + 46
    if tilt:
        lay = lay.rotate(tilt, resample=Image.BICUBIC, expand=False)
    if abs(s - 1) > 0.01:
        lw, lh = lay.size
        lay = lay.resize((max(1, int(lw * s)), max(1, int(lh * s))), Image.BICUBIC)
    img.alpha_composite(lay, (int((W - lay.width) / 2), int(y - lay.height / 2 + 60)))


def lead(img, text, y=250, t=1.0, t0=0.0):
    if t < t0:
        return
    d = ImageDraw.Draw(img)
    f = F(FM, 44)
    tw = d.textlength(text, font=f)
    d.text(((W - tw) / 2, y), text, font=f, fill=(255, 255, 255), stroke_width=6, stroke_fill=INK)


def speedlines(img, cx, cy, r0=420, n=100, seed=1, a=1.0):
    rng = random.Random(seed)
    ov = Image.new('RGBA', img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    for i in range(n):
        ang = rng.uniform(0, 2 * math.pi)
        r1 = r0 + rng.uniform(0, 260)
        w = rng.uniform(0.004, 0.016)
        R = 2400
        d.polygon([(cx + math.cos(ang) * r1, cy + math.sin(ang) * r1), (cx + math.cos(ang - w) * R, cy + math.sin(ang - w) * R),
                   (cx + math.cos(ang + w) * R, cy + math.sin(ang + w) * R)], fill=(255, 255, 255, int(rng.randint(150, 235) * a)))
    img.alpha_composite(ov)


def flash(img, a):
    if a > 0:
        img.alpha_composite(Image.new('RGBA', (W, H), (255, 255, 255, int(255 * min(1, a)))))


def snow(img, t, seed=4, n=70):
    rng = random.Random(seed)
    d = ImageDraw.Draw(img)
    for i in range(n):
        x0, y0, sp, r = rng.uniform(0, W), rng.uniform(0, H), rng.uniform(60, 160), rng.uniform(3, 8)
        x = (x0 + 30 * math.sin(t * 1.3 + i)) % W
        y = (y0 + sp * t) % H
        d.ellipse((x - r, y - r, x + r, y + r), fill=(255, 255, 255, 200))



WHITE = (255, 255, 255)
PINK = (255, 120, 170)


def sub(img, text, t, t0, y=1290, size=64, col=WHITE):
    """Реплика Литвина: белые буквы с толстой обводкой, слово за словом не нужно — строка целиком с отскоком."""
    s = pop(t, t0, 0.15)
    if s <= 0:
        return
    f = F(FB, size)
    lines = text.split('\n')
    lay = Image.new('RGBA', (W, (size + 30) * len(lines) + 40), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for i, ln in enumerate(lines):
        tw = d.textlength(ln, font=f)
        d.text(((W - tw) / 2, 20 + i * (size + 30)), ln, font=f, fill=col + (255,), stroke_width=9, stroke_fill=INK + (255,))
    if abs(s - 1) > 0.01:
        lay = lay.resize((max(1, int(lay.width * s)), max(1, int(lay.height * s))), Image.BICUBIC)
    img.alpha_composite(lay, (int((W - lay.width) / 2), int(y - lay.height / 2)))


def rec_ui(img, t, label='REC'):
    """Интерфейс камеры телефона: уголки, мигающая точка REC, таймер."""
    d = ImageDraw.Draw(img)
    m, L, w = 60, 110, 8
    for (x, y, sx, sy) in ((m, 230, 1, 1), (W - m, 230, -1, 1), (m, H - 330, 1, -1), (W - m, H - 330, -1, -1)):
        d.line((x, y, x + sx * L, y), fill=(255, 255, 255, 230), width=w)
        d.line((x, y, x, y + sy * L), fill=(255, 255, 255, 230), width=w)
    if int(t * 2.5) % 2 == 0:
        d.ellipse((m + 20, 260, m + 64, 304), fill=(240, 30, 40, 255))
    d.text((m + 80, 256), label, font=F(FB, 44), fill=(255, 255, 255, 255), stroke_width=4, stroke_fill=INK)
    tc = '00:00:%02d' % int(3 + t)
    tw = d.textlength(tc, font=F(FM, 42))
    d.text((W - m - 20 - tw, 258), tc, font=F(FM, 42), fill=(255, 255, 255, 255), stroke_width=4, stroke_fill=INK)


def sparkles(img, t, seed=2, n=26):
    rng = random.Random(seed)
    d = ImageDraw.Draw(img)
    for i in range(n):
        x, y = rng.uniform(80, W - 80), rng.uniform(250, H - 450)
        a = 0.5 + 0.5 * math.sin(t * 9 + i * 1.7)
        r = 10 + 10 * a
        c = (255, 240, 150, int(255 * a))
        d.polygon([(x, y - r), (x + r * 0.3, y - r * 0.3), (x + r, y), (x + r * 0.3, y + r * 0.3), (x, y + r),
                   (x - r * 0.3, y + r * 0.3), (x - r, y), (x - r * 0.3, y - r * 0.3)], fill=c)


def phone_flashes(img, t, seed=5, n=9):
    """Вспышки камер родителей на утреннике."""
    rng = random.Random(seed)
    ov = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    for i in range(n):
        t0 = rng.uniform(0, 1.0)
        k = (t - t0) / 0.12
        if 0 <= k <= 1:
            x, y = rng.uniform(100, W - 100), rng.uniform(900, 1500)
            r = 160 * (1 - k * 0.5)
            for j in range(6):
                rr = r * (1 - j / 6)
                d.ellipse((x - rr, y - rr, x + rr, y + rr), fill=(255, 255, 255, int(60 * (1 - k))))
    img.alpha_composite(ov)


# ---------- концовка: детская карточка профиля ----------
def profile_end(bg, t, dur):
    img = bg.filter(ImageFilter.GaussianBlur(14))
    img.alpha_composite(Image.new('RGBA', (W, H), (40, 30, 70, 140)))
    k = ease(t / 0.35)
    cw, ch = 900, 1060
    card = Image.new('RGBA', (cw, ch), (0, 0, 0, 0))
    d = ImageDraw.Draw(card)
    d.rounded_rectangle((0, 0, cw - 1, ch - 1), 46, fill=(255, 246, 232, 255), outline=(245, 197, 66, 255), width=10)
    # мобиль-игрушки по верху
    cols = [(255, 90, 122), (90, 176, 255), (255, 213, 74), (122, 224, 138), (192, 122, 255)]
    for i in range(9):
        x = 90 + i * 90
        ln = 40 + 20 * (i % 2)
        sw = 8 * math.sin(t * 4 + i)
        d.line((x, 0, x + sw, ln), fill=(160, 150, 170, 255), width=3)
        d.ellipse((x + sw - 16, ln - 4, x + sw + 16, ln + 28), fill=cols[i % 5] + (255,), outline=INK + (255,), width=3)
    try:
        av = Image.open(AV).convert('RGBA').resize((220, 220), Image.LANCZOS)
        m = Image.new('L', (220, 220), 0)
        ImageDraw.Draw(m).ellipse((0, 0, 219, 219), fill=255)
        card.paste(av, ((cw - 220) // 2, 110), m)
    except Exception:
        d.ellipse(((cw - 220) // 2, 110, (cw + 220) // 2, 330), fill=(255, 138, 42, 255))
    d.ellipse(((cw - 220) // 2 - 7, 103, (cw + 220) // 2 + 7, 337), outline=(245, 197, 66, 255), width=7)
    tx = '@aipollon'
    d.text(((cw - d.textlength(tx, font=F(FB, 58))) / 2, 356), tx, font=F(FB, 58), fill=INK + (255,))
    for i, ln in enumerate(['ПОДДЕРЖИ ЛАЙКОМ', 'И ПОДПИСКОЙ']):
        d.text(((cw - d.textlength(ln, font=F(FB, 64))) / 2, 456 + i * 80), ln, font=F(FB, 64), fill=(230, 70, 120, 255))
    liked = t > dur * 0.35
    subbed = t > dur * 0.62
    bx = 80
    d.rounded_rectangle((bx, 670, cw - bx, 790), 60, fill=(230, 50, 90, 255) if liked else (205, 195, 210, 255),
                        outline=INK + (255,), width=5)
    lt = '♥  ПОГРЕМУШКА ЛАЙКА' if liked else '♡  ПОГРЕМУШКА ЛАЙКА'
    d.text(((cw - d.textlength(lt, font=F(FB, 48))) / 2, 698), lt, font=F(FB, 48), fill=(255, 255, 255, 255))
    d.rounded_rectangle((bx, 820, cw - bx, 940), 60, fill=(245, 197, 66, 255) if not subbed else (60, 170, 100, 255),
                        outline=INK + (255,), width=5)
    st = 'ПОДПИСАТЬСЯ' if not subbed else 'НА КОНДИЦИЯХ ✓'
    d.text(((cw - d.textlength(st, font=F(FB, 50))) / 2, 848), st, font=F(FB, 50),
           fill=INK + (255,) if not subbed else (255, 255, 255, 255))
    d.text(((cw - d.textlength('только не снимай', font=F(FS, 36))) / 2, 975), 'только не снимай', font=F(FS, 36),
           fill=(120, 110, 130, 255))
    s = 0.6 + 0.4 * k
    card2 = card.resize((int(cw * s), int(ch * s)), Image.LANCZOS)
    cx, cy = W // 2, 880
    img.alpha_composite(card2, (cx - card2.width // 2, cy - card2.height // 2))
    dd = ImageDraw.Draw(img)
    if k >= 1:
        tgt = (W // 2 + 200, cy - ch // 2 + 730) if t < dur * 0.5 else (W // 2 + 200, cy - ch // 2 + 880)
        phase = (t - dur * (0.2 if t < dur * 0.5 else 0.5)) / (dur * 0.15)
        off = int(120 * (1 - ease(phase)))
        px, py = tgt[0] + off, tgt[1] + off
        dd.polygon([(px, py), (px + 26, py + 70), (px + 40, py + 44), (px + 72, py + 58)], fill=(255, 255, 255, 255), outline=INK)
    return img


# ---------- сборка кадра ----------
TOP = {  # план: (подводка-плашка, когда)
    's1': ('КОГДА ТЫ\nСЫН ЛИТВИНА', 0.0),
    's2': ('ВСЕ ЖДУТ\nПЕРВОЕ «МАМА»', 0.0),
    's4a': ('РОЗЫГРЫШ\nВ САДИКЕ', 0.0),
    's5a': ('ПЕРВЫЙ ВЫЕЗД', 0.0),
    's6': ('УТРЕННИК', 0.0),
    's8': ('СЫН ЛИТВИНА', 0.2),
}
SUB = {  # план: [(текст, с какого момента плана)]
    's1': [('Х*ЛИ ТЫ МЕНЯ\nСНИМАЕШЬ?!', 0.5)],
    's2': [('Я ДОЛБА*Б, ЧТО ЛИ?!', 0.4)],
    's3': [('С МЕНЯ НЕЧЕГО\nВЗЯТЬ, БРАТАН!', 0.35)],
    's4a': [('ЭКСТРЕМАЛЬЧИК,\nДА ТЫ ДОРОГОЙ?', 0.2)],
    's4b': [('ОРГАНИЗУЕМ ТЕБЕ\nМОТОРАШКУ', 0.0)],
    's5a': [('ДВИГАЕМСЯ\nАККУРАТНЕНЬКО', 0.1)],
    's5b': [('НА АККУРАТЕ,\nНА КОНДИЦИЯХ', 0.0)],
    's7': [('ВОТ ТАК ВОТ\nКЛЮЧИКОМ', 0.2)],
    's8': [('ПЕРЕХОДИ В ПРОФИЛЬ.\nТОЛЬКО НЕ СНИМАЙ', 0.5)],
}
FREEZE = 1.0   # стоп-кадр на утреннике, с от начала s6


def render_frame(src, tl, n):
    t = n / FPS
    seg = next((e for e in tl if e['start'] <= t < e['end']), tl[-1])
    shot, tl0, dur = seg['shot'], t - seg['start'], seg['end'] - seg['start']
    f = int(tl0 * FPS) + 1
    if shot == 's9':
        last = next(e for e in tl if e['shot'] == 's8')
        bg = shot_img(src, 's8', int((last['end'] - last['start']) * FPS))
        return profile_end(bg, tl0, dur)
    if shot == 's6' and tl0 >= FREEZE:
        k = tl0 - FREEZE
        img = zoom(shot_img(src, 's6', int(FREEZE * FPS)), 1.0 + 0.6 * ease(k / 0.25), 0.47, 0.5)
        speedlines(img, W * 0.47, H * 0.5, r0=480, seed=int(k * 15) % 4)
        img = shake(img, 10 if k < 0.5 else 3, int(k * 30))
        flash(img, 0.85 - k * 5)
        punch(img, 'УТРЕННИК', y=240, t=1, t0=0)
        sub(img, 'И КТО ДАЛ ПРАВО\nЯРЛЫКИ НА МЕНЯ\nВЕШАТЬ?!', k, 0.05, y=1330, size=66, col=(255, 230, 80))
        return img
    img = shot_img(src, shot, f)
    if shot in ('s1', 's8'):
        rec_ui(img, t, 'REC' if shot == 's1' else 'REC')
    if shot == 's6':
        phone_flashes(img, tl0)
        rec_ui(img, t, 'REC')
    if shot == 's4b':
        sparkles(img, tl0)
    if shot == 's3':
        img = zoom(img, 1.0 + 0.05 * tl0)
    if shot in TOP:
        txt, t0 = TOP[shot]
        punch(img, txt, y=300 if shot not in ('s1', 's6', 's8') else 360, t=tl0 + (1 if shot == 's1' else 0), t0=t0)
    for txt, t0 in SUB.get(shot, []):
        sub(img, txt, tl0, t0, col=(255, 230, 80) if shot == 's1' else WHITE)
    if shot == 's1' and 0.45 < tl0 < 0.75:
        img = shake(img, 12, n)
    if shot in ('s5b', 's4b') and tl0 < 0.08:
        flash(img, 0.6)
    return img


if __name__ == '__main__':
    src, tlp, out = sys.argv[1], sys.argv[2], sys.argv[3]
    tl = json.load(open(tlp))
    os.makedirs(out, exist_ok=True)
    if '--still' in sys.argv:
        i = sys.argv.index('--still')
        shot, tt = sys.argv[i + 1], float(sys.argv[i + 2])
        e = next(e for e in tl if e['shot'] == shot)
        nn = int((e['start'] + tt) * FPS)
        render_frame(src, tl, nn).convert('RGB').save(os.path.join(out, f'{shot}_{tt:.2f}.jpg'), quality=92)
    else:
        a, b = (int(x) for x in sys.argv[4:6]) if len(sys.argv) > 5 else (0, int(tl[-1]['end'] * FPS))
        for nn in range(a, b):
            p = os.path.join(out, f'{nn:05d}.jpg')
            if not os.path.exists(p):
                render_frame(src, tl, nn).convert('RGB').save(p, quality=93)
