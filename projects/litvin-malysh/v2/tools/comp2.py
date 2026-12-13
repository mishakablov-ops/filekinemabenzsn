"""Сборка «Сын Литвина» v2 (13.12.2026): кадры планов (shots2) + свечение, цветокор, виньетка, плашки мест,
титры-панчи, субтитры реплик (мат со звёздочками), интерфейс камеры REC, вспышки телефонов, перемотка «УТРОМ»,
стоп-кадры, счётчик просмотров, концовка-табель и петля в хук.
Запуск: python comp2.py SRC_DIR OUT_DIR [FROM TO]. В SRC_DIR папки планов (H, 1, 2a … 8) с ####.jpg."""
import sys, os, json, math, random, glob
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops, ImageEnhance

W, H, FPS = 1080, 1920, 30
HERE = os.path.dirname(os.path.abspath(__file__))
TLJ = json.load(open(os.path.join(HERE, '..', 'blender', 'timeline2.json'), encoding='utf-8'))
TL = [(s['shot'], s['start'], s['end']) for s in TLJ['shots']]
DUR = {s: e - b for s, b, e in TL}
LINES = {l['key']: (l['start'], l['end']) for l in TLJ['lines']}
FB = '/usr/share/fonts/opentype/inter/InterDisplay-Black.otf'
FM = '/usr/share/fonts/opentype/inter/Inter-Bold.otf'
FS = '/usr/share/fonts/opentype/inter/Inter-SemiBold.otf'
INK = (20, 16, 26)
ORANGE = (255, 138, 42)
YEL = (255, 210, 58)
PINK = (255, 92, 140)
AV = os.path.join(HERE, '..', '..', '..', '..', 'kinema-extra', 'skills', 'reel-studio', 'engine', 'public', 'brand',
                  'aipollon-avatar-hermes.png')
_fc, _cache = {}, {}


def F(p, s):
    if (p, s) not in _fc:
        _fc[(p, s)] = ImageFont.truetype(p, s)
    return _fc[(p, s)]


def ease(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def pop(t, t0, d=0.2):
    x = (t - t0) / d
    if x <= 0:
        return 0.0
    if x < 0.6:
        return max(0.05, ease(x / 0.6) * 1.12)
    if x < 1:
        return 1.12 - 0.12 * ease((x - 0.6) / 0.4)
    return 1.0


# ---------------------------------------------------------------- кадры
def frames(shot):
    if shot not in _cache:
        fs = sorted(glob.glob(os.path.join(SRC, shot, '*.jpg')) + glob.glob(os.path.join(SRC, shot, '*.png')))
        _cache[shot] = [(int(os.path.basename(p)[:4]), p) for p in fs]
    return _cache[shot]


def shot_img(shot, tl):
    fs = frames(shot)
    if not fs:
        im = Image.new('RGBA', (W, H), (60, 60, 90, 255))
        ImageDraw.Draw(im).text((80, 900), 'нет кадров ' + shot, font=F(FM, 60), fill=(255, 255, 255))
        return im
    f = min(int(round(DUR[shot] * FPS)), int(tl * FPS) + 1)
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
    x0 = int(min(max(0, cx * W - w / 2), W - w))
    y0 = int(min(max(0, cy * H - h / 2), H - h))
    return im.crop((x0, y0, x0 + w, y0 + h)).resize((W, H), Image.LANCZOS)


def shake(im, amp, seed):
    rng = random.Random(seed)
    dx, dy = rng.randint(-amp, amp), rng.randint(-amp, amp)
    big = im.resize((int(W * 1.04), int(H * 1.04)))
    x0, y0 = (big.width - W) // 2 + dx, (big.height - H) // 2 + dy
    return big.crop((x0, y0, x0 + W, y0 + H))


def flash(im, a, col=(255, 255, 255)):
    if a > 0:
        im.alpha_composite(Image.new('RGBA', (W, H), col + (int(255 * min(1, a)),)))
    return im


# ---------------------------------------------------------------- свет и цвет (как khamovniki v2)
NIGHT = {'7'}
WARM = {'1', '8'}
_vig = None


def bloom(im, strength=0.4, thr=230):
    small = im.convert('RGB').resize((W // 4, H // 4), Image.BILINEAR)
    lum = small.convert('L').point(lambda v: 255 if v > thr else int(255 * max(0, v - thr + 40) / 40) if v > thr - 40 else 0)
    if thr > 220:
        r_, g_, b_ = small.split()
        warm = ImageChops.subtract(r_, b_).point(lambda v: 255 if v > 45 else int(v * 255 / 45))
        lum = ImageChops.multiply(lum, warm)
    hi = Image.composite(small, Image.new('RGB', small.size, (0, 0, 0)), lum)
    g = ImageChops.add(hi.filter(ImageFilter.GaussianBlur(7)), hi.filter(ImageFilter.GaussianBlur(18)))
    g = g.resize((W, H), Image.BILINEAR).point(lambda v: int(v * strength))
    return ImageChops.screen(im.convert('RGB'), g).convert('RGBA')


def vignette(im, k=0.2):
    global _vig
    if _vig is None:
        sm = Image.new('L', (108, 192), 0)
        px = sm.load()
        for y in range(192):
            for x in range(108):
                dx, dy = (x - 54) / 54, (y - 96) / 96
                r = math.sqrt(dx * dx * 1.1 + dy * dy * 0.9)
                px[x, y] = int(255 * min(1.0, max(0.0, (r - 0.55) / 0.75)) ** 1.6)
        _vig = sm.resize((W, H), Image.BILINEAR)
    return Image.composite(Image.new('RGBA', (W, H), (14, 10, 30, 255)), im, _vig.point(lambda v: int(v * k)))


def grade(im, shot):
    rgb = im.convert('RGB')
    rgb = ImageEnhance.Color(rgb).enhance(1.12)
    rgb = ImageEnhance.Contrast(rgb).enhance(1.05)
    if shot in NIGHT:
        rgb = Image.blend(rgb, ImageChops.screen(rgb, Image.new('RGB', (W, H), (40, 30, 90))), 0.35)
    elif shot in WARM:
        rgb = Image.blend(rgb, ImageChops.multiply(rgb, Image.new('RGB', (W, H), (255, 232, 210))), 0.5)
    else:
        rgb = Image.blend(rgb, ImageChops.multiply(rgb, Image.new('RGB', (W, H), (250, 246, 255))), 0.4)
    return rgb.convert('RGBA')


def post(im, shot):
    im = bloom(im, 0.8, 205) if shot in NIGHT else bloom(im, 0.45 if shot in WARM else 0.35, 236)
    im = grade(im, shot)
    return vignette(im, 0.3 if shot in NIGHT else 0.18)


# ---------------------------------------------------------------- титры
def caption(im, lead, punch, t, t0, y=230):
    if t < t0:
        return
    d = ImageDraw.Draw(im)
    if lead:
        fl = F(FM, 42)
        tw = d.textlength(lead, font=fl)
        d.text(((W - tw) / 2, y), lead, font=fl, fill=(244, 244, 248), stroke_width=6, stroke_fill=INK)
    s = pop(t, t0, 0.22)
    fp = F(FB, 80)
    lines = punch.split('\n')
    lay = Image.new('RGBA', (W, 112 * len(lines) + 30), (0, 0, 0, 0))
    dl = ImageDraw.Draw(lay)
    yy = 12
    for ln in lines:
        tw = dl.textlength(ln, font=fp)
        x = (W - tw) / 2
        dl.rounded_rectangle((x - 24, yy - 4, x + tw + 24, yy + 96), 18, fill=ORANGE + (255,), outline=INK + (255,), width=6)
        dl.text((x, yy), ln, font=fp, fill=(255, 255, 255, 255), stroke_width=6, stroke_fill=INK + (255,))
        yy += 112
    if abs(s - 1) > 0.01:
        lay = lay.resize((max(1, int(lay.width * s)), max(1, int(lay.height * s))), Image.BICUBIC)
    im.alpha_composite(lay, ((W - lay.width) // 2, int(y + 62 + (112 * len(lines) + 30) * (1 - s) / 2)))


def sub(im, text, t, t0, t1, y=1530, size=62, col=(255, 255, 255)):
    """Реплика героя: белые буквы с толстой обводкой, появление с отскоком."""
    if not (t0 <= t < t1):
        return
    s = pop(t, t0, 0.14)
    f = F(FB, size)
    lines = text.split('\n')
    lay = Image.new('RGBA', (W, (size + 26) * len(lines) + 40), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for i, ln in enumerate(lines):
        tw = d.textlength(ln, font=f)
        d.text(((W - tw) / 2, 20 + i * (size + 26)), ln, font=f, fill=col + (255,), stroke_width=9, stroke_fill=INK + (255,))
    if abs(s - 1) > 0.01:
        lay = lay.resize((max(1, int(lay.width * s)), max(1, int(lay.height * s))), Image.BICUBIC)
    im.alpha_composite(lay, ((W - lay.width) // 2, int(y - lay.height / 2)))


def plate(im, title, subt, tl, y=1290, hold=2.0):
    """Плашка места слева: выезжает, держится hold секунд и уезжает, чтобы не закрывать героя на крупных планах."""
    k = ease(tl / 0.25) - ease((tl - hold) / 0.3)
    if k <= 0:
        return
    ft, fs = F(FB, 44), F(FM, 25)
    d0 = ImageDraw.Draw(im)
    tw = max(d0.textlength(title, font=ft), d0.textlength(subt, font=fs) * 1.1)
    pw, ph = int(tw + 132), 122
    pl = Image.new('RGBA', (pw + 12, ph + 12), (0, 0, 0, 0))
    d = ImageDraw.Draw(pl)
    d.rounded_rectangle((8, 8, pw + 8, ph + 8), 22, fill=(10, 8, 20, 120))
    d.rounded_rectangle((0, 0, pw, ph), 22, fill=(22, 26, 52, 235), outline=(255, 255, 255, 255), width=4)
    cx, cy = 52, 50
    d.ellipse((cx - 23, cy - 23, cx + 23, cy + 23), fill=ORANGE + (255,), outline=INK + (255,), width=4)
    d.polygon([(cx - 14, cy + 15), (cx + 14, cy + 15), (cx, cy + 48)], fill=ORANGE + (255,))
    d.ellipse((cx - 8, cy - 8, cx + 8, cy + 8), fill=(255, 255, 255, 255))
    d.text((96, 12), title, font=ft, fill=(255, 255, 255, 255))
    d.text((98, 74), subt, font=fs, fill=(255, 190, 120, 255))
    im.alpha_composite(pl, (int(-pw + (48 + pw) * k), y))


def speedlines(im, cx, cy, r0=420, n=90, seed=1, a=1.0):
    rng = random.Random(seed)
    ov = Image.new('RGBA', im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    for i in range(n):
        ang = rng.uniform(0, 2 * math.pi)
        r1 = r0 + rng.uniform(0, 260)
        w = rng.uniform(0.004, 0.016)
        d.polygon([(cx + math.cos(ang) * r1, cy + math.sin(ang) * r1), (cx + math.cos(ang - w) * 2400, cy + math.sin(ang - w) * 2400),
                   (cx + math.cos(ang + w) * 2400, cy + math.sin(ang + w) * 2400)], fill=(255, 255, 255, int(rng.randint(150, 235) * a)))
    im.alpha_composite(ov)


def rec_ui(im, t):
    d = ImageDraw.Draw(im)
    m, L, w = 56, 104, 8
    for (x, y, sx, sy) in ((m, 200, 1, 1), (W - m, 200, -1, 1), (m, H - 360, 1, -1), (W - m, H - 360, -1, -1)):
        d.line((x, y, x + sx * L, y), fill=(255, 255, 255, 230), width=w)
        d.line((x, y, x, y + sy * L), fill=(255, 255, 255, 230), width=w)
    if int(t * 2.5) % 2 == 0:
        d.ellipse((m + 22, 228, m + 62, 268), fill=(240, 30, 40, 255))
    d.text((m + 78, 222), 'REC', font=F(FB, 42), fill=(255, 255, 255, 255), stroke_width=4, stroke_fill=INK)
    tc = '00:00:%02d' % int(12 + t)
    tw = d.textlength(tc, font=F(FM, 40))
    d.text((W - m - 22 - tw, 224), tc, font=F(FM, 40), fill=(255, 255, 255, 255), stroke_width=4, stroke_fill=INK)


def phone_flashes(im, t, seed=5, n=10, y0=1000, y1=1500):
    rng = random.Random(seed)
    ov = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    for i in range(n):
        t0 = rng.uniform(0, 1.6)
        k = (t - t0) / 0.12
        x, y = rng.uniform(100, W - 100), rng.uniform(y0, y1)
        if 0 <= k <= 1:
            r = 150 * (1 - k * 0.5)
            for j in range(6):
                rr = r * (1 - j / 6)
                d.ellipse((x - rr, y - rr, x + rr, y + rr), fill=(255, 255, 255, int(60 * (1 - k))))
    im.alpha_composite(ov)


def sparkles(im, t, seed=2, n=30, box=(80, 500, W - 80, H - 500)):
    rng = random.Random(seed)
    d = ImageDraw.Draw(im)
    for i in range(n):
        x, y = rng.uniform(box[0], box[2]), rng.uniform(box[1], box[3])
        a = 0.5 + 0.5 * math.sin(t * 9 + i * 1.7)
        r = 10 + 12 * a
        d.polygon([(x, y - r), (x + r * 0.3, y - r * 0.3), (x + r, y), (x + r * 0.3, y + r * 0.3), (x, y + r),
                   (x - r * 0.3, y + r * 0.3), (x - r, y), (x - r * 0.3, y - r * 0.3)], fill=(255, 240, 150, int(255 * a)))


def rewind_lines(im, k):
    ov = Image.new('RGBA', im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    rng = random.Random(k)
    for i in range(40):
        y = rng.randint(0, H)
        h = rng.randint(2, 10)
        d.rectangle((0, y, W, y + h), fill=(255, 255, 255, rng.randint(60, 180)))
    d.polygon([(470, 860), (540, 820), (540, 900)], fill=(255, 255, 255, 230))
    d.polygon([(540, 860), (610, 820), (610, 900)], fill=(255, 255, 255, 230))
    im.alpha_composite(ov)


def views_card(im, t, t0, dur):
    """Карточка просмотров у планшета: глаз + счётчик крутится до 10 000 000."""
    if t < t0:
        return
    k = ease((t - t0) / dur)
    n = int(10_000_000 * k ** 0.6)
    s = pop(t, t0, 0.2)
    txt = '{:,}'.format(n).replace(',', ' ')
    cw, ch = 640, 150
    card = Image.new('RGBA', (cw, ch), (0, 0, 0, 0))
    d = ImageDraw.Draw(card)
    d.rounded_rectangle((0, 0, cw - 1, ch - 1), 40, fill=(18, 18, 30, 235), outline=(255, 255, 255, 255), width=5)
    # глаз
    ex, ey = 86, 75
    d.ellipse((ex - 46, ey - 26, ex + 46, ey + 26), fill=(255, 255, 255, 255))
    d.ellipse((ex - 18, ey - 18, ex + 18, ey + 18), fill=(255, 92, 140, 255))
    d.ellipse((ex - 7, ey - 7, ex + 7, ey + 7), fill=INK + (255,))
    f = F(FB, 70)
    d.text((160, 32), txt, font=f, fill=(255, 255, 255, 255))
    if abs(s - 1) > 0.01:
        card = card.resize((max(1, int(cw * s)), max(1, int(ch * s))), Image.BICUBIC)
    im.alpha_composite(card, ((W - card.width) // 2, 640 - card.height // 2))   # над окном, лицо открыто
    # летящие сердечки
    d2 = ImageDraw.Draw(im)
    rng = random.Random(3)
    for i in range(12):
        st = t0 + rng.uniform(0, dur)
        u = (t - st) / 1.2
        if 0 <= u <= 1:
            x = W / 2 + rng.uniform(-260, 260) + 40 * math.sin(u * 6 + i)
            y = 600 - u * 380
            r = 22 + rng.uniform(0, 12)
            a = int(255 * (1 - u))
            c = (255, 70, 110, a)
            d2.ellipse((x - r, y - r, x, y), fill=c)
            d2.ellipse((x, y - r, x + r, y), fill=c)
            d2.polygon([(x - r, y - r / 2), (x + r, y - r / 2), (x, y + r * 0.9)], fill=c)


# ---------------------------------------------------------------- концовка: табель садика
def tabel(bg, t, dur):
    img = bg.filter(ImageFilter.GaussianBlur(14))
    img.alpha_composite(Image.new('RGBA', (W, H), (40, 30, 70, 140)))
    k = ease(t / 0.35)
    cw, ch = 900, 1120
    card = Image.new('RGBA', (cw, ch), (0, 0, 0, 0))
    d = ImageDraw.Draw(card)
    d.rounded_rectangle((0, 0, cw - 1, ch - 1), 46, fill=(255, 248, 236, 255), outline=(255, 170, 60, 255), width=10)
    # линейки тетради
    for yy in range(120, ch - 40, 46):
        d.line((40, yy, cw - 40, yy), fill=(190, 215, 245, 255), width=2)
    d.line((120, 30, 120, ch - 30), fill=(255, 150, 150, 255), width=3)
    try:
        av = Image.open(AV).convert('RGBA').resize((190, 190), Image.LANCZOS)
        m = Image.new('L', (190, 190), 0)
        ImageDraw.Draw(m).ellipse((0, 0, 189, 189), fill=255)
        card.paste(av, ((cw - 190) // 2, 60), m)
    except Exception:
        d.ellipse(((cw - 190) // 2, 60, (cw + 190) // 2, 250), fill=ORANGE + (255,))
    d.ellipse(((cw - 190) // 2 - 6, 54, (cw + 190) // 2 + 6, 256), outline=(255, 170, 60, 255), width=6)
    tx = '@aipollon'
    d.text(((cw - d.textlength(tx, font=F(FB, 54))) / 2, 268), tx, font=F(FB, 54), fill=INK + (255,))
    st = 'ТАБЕЛЬ · ДЕТСКИЙ САД «ЗВЁЗДОЧКА»'
    d.text(((cw - d.textlength(st, font=F(FM, 28))) / 2, 336), st, font=F(FM, 28), fill=(110, 100, 130, 255))
    rows = [('Поведение', 'НА КОНДИЦИЯХ'), ('Цепь', 'НЕ СДАНА'), ('Телефон', 'НЕ СНИМАТЬ'), ('Банда', '4 МОТОРАШКИ')]
    yy = 400
    for a, b in rows:
        d.text((150, yy), a, font=F(FS, 36), fill=INK + (255,))
        tb = d.textlength(b, font=F(FM, 36))
        d.text((cw - 70 - tb, yy), b, font=F(FM, 36), fill=(216, 40, 58, 255) if b == 'НЕ СДАНА' else INK + (255,))
        yy += 58
    for i, ln in enumerate(['ПОДДЕРЖИ ЛАЙКОМ', 'И ПОДПИСКОЙ']):
        d.text(((cw - d.textlength(ln, font=F(FB, 60))) / 2, 660 + i * 74), ln, font=F(FB, 60), fill=(230, 70, 120, 255))
    liked = t > dur * 0.35
    subbed = t > dur * 0.62
    bx = 90
    d.rounded_rectangle((bx, 836, cw - bx, 946), 56, fill=(230, 50, 90, 255) if liked else (205, 195, 210, 255),
                        outline=INK + (255,), width=5)
    lt = '♥  ЛАЙК — ПЯТЁРКА' if liked else '♡  ЛАЙК — ПЯТЁРКА'
    d.text(((cw - d.textlength(lt, font=F(FB, 46))) / 2, 862), lt, font=F(FB, 46), fill=(255, 255, 255, 255))
    d.rounded_rectangle((bx, 966, cw - bx, 1076), 56, fill=(60, 170, 100, 255) if subbed else (255, 200, 60, 255),
                        outline=INK + (255,), width=5)
    st = 'В БАНДЕ ✓' if subbed else 'ВСТУПИТЬ В БАНДУ'
    d.text(((cw - d.textlength(st, font=F(FB, 48))) / 2, 993), st, font=F(FB, 48),
           fill=(255, 255, 255, 255) if subbed else INK + (255,))
    s = 0.6 + 0.4 * k
    card2 = card.resize((int(cw * s), int(ch * s)), Image.LANCZOS)
    cx, cy = W // 2, 900
    img.alpha_composite(card2, (cx - card2.width // 2, cy - card2.height // 2))
    dd = ImageDraw.Draw(img)
    if k >= 1:
        tgt = (W // 2 + 190, cy - ch // 2 + 900) if t < dur * 0.5 else (W // 2 + 190, cy - ch // 2 + 1030)
        ph = (t - dur * (0.2 if t < dur * 0.5 else 0.5)) / (dur * 0.15)
        off = int(120 * (1 - ease(ph)))
        px, py = tgt[0] + off, tgt[1] + off
        dd.polygon([(px, py), (px + 26, py + 70), (px + 40, py + 44), (px + 72, py + 58)], fill=(255, 255, 255, 255), outline=INK)
    return img


# ---------------------------------------------------------------- что где
PLATES = {'1': ('Пентхаус в Дубае', 'УТРО · ПЕРВЫЙ ДЕНЬ В САДУ'), '2a': ('Дубай, бульвар', 'ПУТЬ В САДИК'),
          '3a': ('Группа «Солнышко»', 'ДЕТСКИЙ САД «ЗВЁЗДОЧКА»'), '6a': ('Утренник', 'МУЗЫКАЛЬНЫЙ ЗАЛ'),
          '7': ('Детская', 'НОЧЬ'), '8': ('Дубай', 'ЗАКАТ · ПУТЬ ДОМОЙ')}
# H: t0 < 0 — кадр 0 сразу с заголовком (хук)
CAPS = {'H': ('', 'СЫН ЛИТВИНА\nНА УТРЕННИКЕ', -0.3), '1': ('Первый день в садике.', 'СОБИРАЕТСЯ САМ', 0.6),
        '2b': ('Пробка из суперкаров —', '200 М ДО САДИКА', 0.15), '3a': ('', 'СДАЁМ ТЕЛЕФОНЫ', 1.0),
        '4b': ('Карманы пустые.', 'ЦЕПЬ НЕ В СЧЁТ', 0.7), '5b': ('', 'МОТОРАШКИ\nВСЕЙ ГРУППЕ', 0.1),
        '7': ('Камеру он не любит.', 'А ПРОСМОТРЫ — ЛЮБИТ', 2.05), '8': ('Через час —', 'СВОЯ БАНДА', 0.3)}
# (текст, ключ реплики, сдвиг начала, сдвиг конца от начала реплики или None = до конца)
SUBS = [('Х*ЛИ ТЫ МЕНЯ\nСНИМАЕШЬ, Б**ДЬ?!', 'L1', 0.0, None),
        ('ДВИГАЕМСЯ\nАККУРАТНЕНЬКО!', 'L6', 0.0, 1.65), ('НА АККУРАТЕ,\nНА КОНДИЦИЯХ', 'L6', 1.65, None),
        ('ТАК, НОВЕНЬКИЙ!', 't1', 0.0, 1.4), ('ТЕЛЕФОН И ЦЕПОЧКУ\nСДАЁМ', 't1', 1.4, None),
        ('ЧЁ НЕСЁШЬ, Б**ДЬ, А?', 'L9', 0.0, None), ('СЛЫШЬ, МАЛОЙ.\nЦЕПЬ ДАВАЙ', 'b1', 0.0, None),
        ('С МЕНЯ НЕЧЕГО\nВЗЯТЬ, БРАТАН!', 'L3', 0.0, None), ('ЭКСТРЕМАЛЬЧИК,\nДА ТЫ ДОРОГОЙ?', 'L5', 0.0, 1.6),
        ('ОРГАНИЗУЕМ ТЕБЕ\nМОТОРАШКУ!', 'L5', 1.6, None), ('Я ДОЛБА*Б, ЧТО ЛИ?!', 'L2', 0.0, None),
        ('И КТО ДАЛ ПРАВО\nЯРЛЫКИ НА МЕНЯ ВЕШАТЬ?!', 'L4', 0.0, None)]
FREEZE = {'H': 0.32, '6c': 0.5}   # стоп-кадр: последние N секунд плана


def subs_at(im, t):
    for text, key, a, b in SUBS:
        s0, s1 = LINES[key]
        t0 = s0 + a
        t1 = (s0 + b) if b is not None else s1 + 0.12
        sub(im, text, t, t0, t1)


def render_frame(n):
    t = n / FPS
    for shot, b, e in TL:
        if b <= t < e:
            break
    tl, dur = t - b, e - b
    if shot == 'RW':
        hd = DUR['H']
        k = tl / dur
        im = post(shot_img('H', hd * (1 - k)), 'H')
        im = ImageEnhance.Brightness(im).enhance(1 + 1.0 * k)
        rewind_lines(im, n)
        caption(im, '', 'УТРОМ', tl, 0.05, y=820)
        im = flash(im, max(0, (k - 0.75) / 0.25))
    elif shot == '9':
        bg = post(shot_img('8', min(DUR['8'] - 0.05, 0.2 + tl)), '8')   # под размытием едет банда — кадр не «замерзает»
        im = tabel(bg, tl, dur)
        if tl > dur - 0.45:   # петля: табель уезжает вверх, под ним кадр хука
            k = (tl - dur + 0.45) / 0.45
            base = post(shot_img('H', 0.0), 'H')
            base.alpha_composite(im, (0, -int(H * k * k)))
            im = base
    else:
        fr = FREEZE.get(shot)
        frozen = fr is not None and tl > dur - fr
        src_t = (dur - fr) if frozen else tl
        im = post(shot_img(shot, src_t), shot)
        if frozen:
            k = (tl - (dur - fr)) / fr
            im = ImageEnhance.Color(im).enhance(0.4)
            im = zoom(im, 1.0 + 0.1 * k, 0.5, 0.45)
            speedlines(im, 540, 880, r0=440, n=80, seed=n // 2)
            if k < 0.12:
                im = flash(im, 0.7)
            im = shake(im, 8, n)
        if shot in PLATES:
            plate(im, PLATES[shot][0], PLATES[shot][1], tl)
        if shot in ('H', '6b', '6c'):
            rec_ui(im, t)
        if shot == '6b':
            phone_flashes(im, tl, n=12, y0=700, y1=1100)
        if shot == '6a' and 0.5 < tl < 0.75:
            sparkles(im, tl, seed=9, n=14, box=(300, 500, 780, 900))
        if shot == '5b':
            sparkles(im, tl, seed=4, n=30, box=(60, 900, W - 60, 1500))
        if shot == '7':
            views_card(im, tl, 0.6, 2.6)
        if shot == '6c' and frozen:
            caption(im, '', 'КТО ДАЛ ПРАВО?!', tl, dur - fr + 0.02)
        if shot == '3b' or shot == '4b':
            pass
    if shot in CAPS:
        lead, punch, t0 = CAPS[shot]
        caption(im, lead, punch, tl, t0)
    if shot not in ('9', 'RW'):
        subs_at(im, t)
    return im.convert('RGB')


if __name__ == '__main__':
    SRC, OUT = sys.argv[1], sys.argv[2]
    os.makedirs(OUT, exist_ok=True)
    total = int(round(TL[-1][2] * FPS))
    a = int(sys.argv[3]) if len(sys.argv) > 3 else 0
    b = int(sys.argv[4]) if len(sys.argv) > 4 else total
    for n in range(a, b):
        render_frame(n).save(os.path.join(OUT, f'{n:05d}.jpg'), quality=92)
