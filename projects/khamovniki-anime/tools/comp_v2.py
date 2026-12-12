"""Сборка khamovniki-anime v2 (Blender, 12.12): кадры планов shots_v2 + свечение, 2D-снег, цветокор, виньетка,
плашки мест («Остоженка · Хамовники»), титры, сканер, ломки ритма, концовка-чек, петля в H1.
Запуск: python comp_v2.py SRC_DIR OUT_DIR [FROM TO]. В SRC_DIR папки планов (H1, 1a, … 3bh) и proj_*.json."""
import sys, os, json, math, random, glob
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops, ImageEnhance
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import overlay as O

W, H, FPS = 1080, 1920, 30
SRC, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)
# таймлайн (с): план, начало, конец
TL = [('H1', 0.0, 1.3), ('H2', 1.3, 2.3), ('1a', 2.3, 4.3), ('2a', 4.3, 6.0), ('2b', 6.0, 8.3), ('3a', 8.3, 10.6),
      ('3b', 10.6, 12.8), ('4a', 12.8, 15.5), ('4c', 15.5, 17.3), ('5a', 17.3, 19.6), ('5b', 19.6, 21.5),
      ('6b', 21.5, 23.5), ('6c', 23.5, 24.8), ('7', 24.8, 28.5), ('8', 28.5, 34.0)]
_here = os.path.dirname(os.path.abspath(__file__))
_tl = next((q for q in (os.path.join(_here, 'timeline.json'), os.path.join(_here, '..', 'blender', 'timeline.json'))
            if os.path.exists(q)), '')
if _tl:
    TL = [(e['shot'], e['start'], e['end']) for e in json.load(open(_tl))]
CAP = {'H1': ('', 'ОБНУЛИЛСЯ ЗА ДЕНЬ', 0.0), '1a': ('Утро.', 'ДЕРЖИ КОШЕЛЁК', 0.4), '2b': ('Кофе начинается с', 'ОДОБРЕНИЯ БАНКА', 0.5),
       '3b': ('', 'ШПИЦ ОДЕТ ЛУЧШЕ', 0.3), '4a': ('Метр на Остоженке', '≈3 000 000 ₽ ЗА М²', 0.7),
       '4c': ('Это не квартира. Это', 'КОВРИК У ДВЕРИ', 1.1), '5b': ('Бесплатная', 'ТОЛЬКО ПРОБЕЖКА', 0.15), '6c': ('', 'СНАЧАЛА ЦЕНЫ', 0.05),
       '7': ('А теперь моя', 'СИЛА КОНЧИЛАСЬ', 0.5)}
_cache = {}


def frames(shot):
    if shot not in _cache:
        _cache[shot] = sorted(glob.glob(os.path.join(SRC, shot, '*.png')) + glob.glob(os.path.join(SRC, shot, '*.jpg')))
    return _cache[shot]


def shot_img(shot, t_local, dur, reverse=False):
    fs = frames(shot)
    if not fs:
        return Image.new('RGBA', (W, H), (40, 40, 60, 255))
    nf = int(round(dur * FPS))
    f = min(nf, int(t_local * FPS) + 1)
    if reverse:
        f = max(1, nf - f + 1)
    # ближайший отрендеренный кадр не позже f
    best = fs[0]
    for p in fs:
        if int(os.path.basename(p)[:4]) <= f:
            best = p
    im = Image.open(best).convert('RGBA')
    if im.size != (W, H):
        im = im.resize((W, H), Image.LANCZOS)
    return im


def proj(shot, t_local):
    p = os.path.join(SRC, f'proj_{shot}.json')
    if not os.path.exists(p):
        return None
    d = json.load(open(p))
    i = min(len(d) - 1, int(t_local * FPS))
    return d[i]


def shake(im, amp, seed):
    rng = random.Random(seed)
    dx, dy = rng.randint(-amp, amp), rng.randint(-amp, amp)
    big = im.resize((int(W * 1.04), int(H * 1.04)))
    x0 = (big.width - W) // 2 + dx; y0 = (big.height - H) // 2 + dy
    return big.crop((x0, y0, x0 + W, y0 + H))


def glitch(im, k):
    r, g, b, a = im.split()
    r = ImageChops.offset(r, 12 * k, 0); b = ImageChops.offset(b, -12 * k, 0)
    return Image.merge('RGBA', (r, g, b, a))


def flash(im, a, col=(255, 255, 255)):
    ov = Image.new('RGBA', im.size, col + (int(255 * max(0, min(1, a))),))
    im = im.copy(); im.alpha_composite(ov); return im


def zoom(im, z, cx=0.5, cy=0.5):
    if z <= 1.001:
        return im
    w, h = int(W / z), int(H / z)
    x0 = int(min(max(0, cx * W - w / 2), W - w)); y0 = int(min(max(0, cy * H - h / 2), H - h))
    return im.crop((x0, y0, x0 + w, y0 + h)).resize((W, H), Image.LANCZOS)


# ---------------------------------------------------------------- v2: свет, снег, цвет, плашки
NIGHT_SHOTS = {'H1', 'H2', '7'}
WARM_SHOTS = {'2a', '2b', '6b'}
SNOW = {'H1': 1.0, 'H2': 1.0, '1a': 0.8, '3a': 0.8, '3bh': 0.8, '4a': 0.35, '4c': 0.6, '5a': 0.8, '7': 1.0}
LOC = {'H1': ('Новодевичий монастырь', 'ХАМОВНИКИ · НОЧЬ'), '1a': ('Остоженка', 'ХАМОВНИКИ · УТРО'),
       '2a': ('Кофейня на Остоженке', 'ХАМОВНИКИ'), '3a': ('ул. Льва Толстого', 'ХАМОВНИКИ'),
       '4a': ('Остоженка', 'АГЕНТСТВО НЕДВИЖИМОСТИ'), '5a': ('Фрунзенская набережная', 'ХАМОВНИКИ'),
       '6b': ('Ресторан с видом на ХХС', 'ХАМОВНИКИ · ВЕЧЕР'), '7': ('Новодевичий монастырь', 'ХАМОВНИКИ · НОЧЬ')}
_vig = None


def bloom(im, strength=0.45, thr=205):
    """Свечение только ярких мест (фонари, гирлянды, окна, неон). thr — порог яркости 0–255."""
    small = im.convert('RGB').resize((W // 4, H // 4), Image.BILINEAR)
    lum = small.convert('L').point(lambda v: 255 if v > thr else int(255 * max(0, v - thr + 40) / 40) if v > thr - 40 else 0)
    if thr > 220:  # днём светятся только тёплые/цветные огни, не белый снег и рубашки
        r_, g_, b_ = small.split()
        warm = ImageChops.subtract(r_, b_).point(lambda v: 255 if v > 45 else int(v * 255 / 45))
        lum = ImageChops.multiply(lum, warm)
    hi = Image.composite(small, Image.new('RGB', small.size, (0, 0, 0)), lum)
    g = hi.filter(ImageFilter.GaussianBlur(7))
    g2 = hi.filter(ImageFilter.GaussianBlur(18))
    g = ImageChops.add(g, g2)
    g = g.resize((W, H), Image.BILINEAR).point(lambda v: int(v * strength))
    rgb = ImageChops.screen(im.convert('RGB'), g)
    return rgb.convert('RGBA')


def vignette(im, k=0.22):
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
    dark = Image.new('RGBA', (W, H), (14, 10, 30, 255))
    mask = _vig.point(lambda v: int(v * k))
    return Image.composite(dark, im, mask)


def grade(im, shot):
    rgb = im.convert('RGB')
    if shot in NIGHT_SHOTS:
        rgb = ImageEnhance.Color(rgb).enhance(1.12)
        rgb = ImageEnhance.Contrast(rgb).enhance(1.06)
        tint = Image.new('RGB', (W, H), (40, 30, 90))
        rgb = Image.blend(rgb, ImageChops.screen(rgb, tint), 0.35)
    elif shot in WARM_SHOTS:
        rgb = ImageEnhance.Color(rgb).enhance(1.1)
        rgb = ImageEnhance.Contrast(rgb).enhance(1.05)
        rgb = Image.blend(rgb, ImageChops.multiply(rgb, Image.new('RGB', (W, H), (255, 236, 214))), 0.5)
    else:
        rgb = ImageEnhance.Color(rgb).enhance(1.12)
        rgb = ImageEnhance.Contrast(rgb).enhance(1.05)
        rgb = Image.blend(rgb, ImageChops.multiply(rgb, Image.new('RGB', (W, H), (246, 244, 255))), 0.5)
    return rgb.convert('RGBA')


def snow(im, shot, tl, amount=1.0, frozen=False):
    if amount <= 0:
        return im
    rng = random.Random(hash(shot) % 10007)
    t = 0.9 if frozen else tl
    far = Image.new('RGBA', (W, H), (0, 0, 0, 0)); df = ImageDraw.Draw(far)
    near = Image.new('RGBA', (W // 2, H // 2), (0, 0, 0, 0)); dn = ImageDraw.Draw(near)
    col = (255, 255, 255)
    for layer, n, r0, r1, v0, v1, a in ((0, 170, 2, 3.5, 60, 110, 170), (1, 70, 4, 7, 140, 220, 220), (2, 9, 12, 20, 300, 420, 150)):
        for i in range(int(n * amount)):
            x0, y0 = rng.uniform(0, W), rng.uniform(0, H)
            r, v = rng.uniform(r0, r1), rng.uniform(v0, v1)
            ph, sw = rng.uniform(0, 6.28), rng.uniform(8, 30) * (1 + layer)
            x = (x0 + math.sin(t * 1.3 + ph) * sw + t * 25) % (W + 40) - 20
            y = (y0 + v * t) % (H + 40) - 20
            if layer < 2:
                df.ellipse((x - r, y - r, x + r, y + r), fill=col + (a,))
            else:
                xs, ys, rs = x / 2, y / 2, r / 2
                dn.ellipse((xs - rs, ys - rs, xs + rs, ys + rs), fill=col + (a,))
    near = near.filter(ImageFilter.GaussianBlur(3)).resize((W, H), Image.BILINEAR)
    far = far.filter(ImageFilter.GaussianBlur(0.8))
    im.alpha_composite(far)
    im.alpha_composite(near)
    return im


def place_plate(im, shot, tl):
    if shot not in LOC:
        return
    title, sub = LOC[shot]
    k = min(1.0, tl / 0.22)
    e = 1 - (1 - k) ** 3
    ft, fs = O.f(O.FB, 46), O.f(O.FM, 26)
    tmp = ImageDraw.Draw(im)
    tw = max(tmp.textlength(title, font=ft), tmp.textlength(sub, font=fs) * 1.08)
    pw, ph = int(tw + 140), 128
    pl = Image.new('RGBA', (pw + 12, ph + 12), (0, 0, 0, 0)); d = ImageDraw.Draw(pl)
    d.rounded_rectangle((8, 8, pw + 8, ph + 8), 22, fill=(10, 8, 20, 120))
    d.rounded_rectangle((0, 0, pw, ph), 22, fill=(22, 26, 52, 235), outline=(255, 255, 255, 255), width=4)
    # булавка
    cx, cy = 54, 52
    d.ellipse((cx - 24, cy - 24, cx + 24, cy + 24), fill=O.ORANGE + (255,), outline=(20, 18, 30, 255), width=4)
    d.polygon([(cx - 15, cy + 16), (cx + 15, cy + 16), (cx, cy + 50)], fill=O.ORANGE + (255,))
    d.line([(cx - 15, cy + 16), (cx, cy + 50), (cx + 15, cy + 16)], fill=(20, 18, 30, 255), width=4)
    d.ellipse((cx - 8, cy - 8, cx + 8, cy + 8), fill=(255, 255, 255, 255))
    d.text((100, 14), title, font=ft, fill=(255, 255, 255, 255))
    xs = 102
    for ch in sub:
        d.text((xs, 76), ch, font=fs, fill=(255, 190, 120, 255))
        xs += d.textlength(ch, font=fs) + 2.5
    x = int(-pw + (48 + pw) * e)
    im.alpha_composite(pl, (x, 1330))


def post(im, shot, tl, frozen=False):
    if shot in NIGHT_SHOTS:
        im = bloom(im, 0.8, 205)
    else:
        im = bloom(im, 0.45 if shot in WARM_SHOTS else 0.35, 238)
    im = grade(im, shot)
    im = snow(im, shot, tl, SNOW.get(shot, 0.0), frozen)
    im = vignette(im, 0.3 if shot in NIGHT_SHOTS else 0.2)
    return im


def caption_at(im, shot, tl):
    if shot not in CAP:
        return
    lead, punch, t0 = CAP[shot]
    if tl < t0:
        return
    O.caption(im, lead, punch, y=230)


def scanner2(img, cx, cy, level, label, col):
    """Сканер кошелька v2: тонкий прицел вокруг головы, панель сбоку и выше лица (лицо не закрывать)."""
    ov = Image.new('RGBA', img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    r = 118
    for k in range(3):
        d.arc((cx - r - k * 18, cy - r - k * 18, cx + r + k * 18, cy + r + k * 18), 20 + k * 40, 300 + k * 30,
              fill=col + (220 - k * 60,), width=5 - k)
    for a in range(0, 360, 45):
        x1, y1 = cx + math.cos(math.radians(a)) * (r + 48), cy + math.sin(math.radians(a)) * (r + 48)
        x2, y2 = cx + math.cos(math.radians(a)) * (r + 64), cy + math.sin(math.radians(a)) * (r + 64)
        d.line((x1, y1, x2, y2), fill=col + (220,), width=4)
    pw, ph = 420, 170
    if cx > W * 0.5:
        px = cx - r - 70 - pw
    else:
        px = cx + r + 70
    px = max(24, min(px, W - pw - 24))
    py = max(470, cy - r - 150)
    d.rounded_rectangle((px, py, px + pw, py + ph), 16, fill=(12, 16, 30, 215), outline=col + (255,), width=4)
    d.text((px + 22, py + 16), 'СКАНЕР КОШЕЛЬКА', font=O.f(O.FM, 30), fill=(255, 255, 255, 255))
    d.rectangle((px + 22, py + 66, px + 398, py + 100), outline=col + (255,), width=3)
    if level > 0:
        d.rectangle((px + 27, py + 71, px + 27 + int(366 * level), py + 95), fill=col + (255,))
    d.text((px + 22, py + 114), label, font=O.f(O.FM, 34), fill=col + (255,))
    ax = px + pw if px < cx else px
    ang = math.atan2(py + ph / 2 - cy, ax - cx)
    d.line((ax, py + ph / 2, cx + math.cos(ang) * (r + 10), cy + math.sin(ang) * (r + 10)), fill=col + (220,), width=4)
    img.alpha_composite(ov)


def scanner_at(im, shot, tl, level, label, col, blink=False):
    p = proj(shot, tl)
    if not p:
        return
    if blink and int(tl * 6) % 2:
        col = tuple(int(c * 0.55) for c in col)
    scanner2(im, int(p[0] * W), int(p[1] * H), level, label, col)


def rewind_lines(im, k):
    ov = Image.new('RGBA', im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    rng = random.Random(k)
    for i in range(40):
        y = rng.randint(0, H); h = rng.randint(2, 10)
        d.rectangle((0, y, W, y + h), fill=(255, 255, 255, rng.randint(60, 180)))
    d.polygon([(470, 860), (540, 820), (540, 900)], fill=(255, 255, 255, 230))
    d.polygon([(540, 860), (610, 820), (610, 900)], fill=(255, 255, 255, 230))
    im.alpha_composite(ov)


def split_3b(tl):
    top = post(shot_img('3a', min(SHOTS_DUR['3a'] - 0.05, SHOTS_DUR['3a'] * 0.45 + tl), SHOTS_DUR['3a']), '3a', 2.0 + tl)
    bot = post(shot_img('3bh', tl, SHOTS_DUR['3b']), '3bh', tl)
    im = Image.new('RGBA', (W, H), (20, 18, 30, 255))
    im.paste(top.crop((0, 300, W, 1260)), (0, 0))
    im.paste(bot.crop((0, 380, W, 1340)), (0, 960))
    d = ImageDraw.Draw(im)
    d.rectangle((0, 950, W, 970), fill=(20, 18, 30))
    if tl > 0.45:
        k = min(1.0, (tl - 0.45) / 0.12)
        sc = 2.2 - 1.2 * k
        st = Image.new('RGBA', (900, 260), (0, 0, 0, 0)); sd = ImageDraw.Draw(st)
        sd.rounded_rectangle((10, 10, 890, 250), 24, outline=(216, 40, 58, 255), width=14)
        f = O.f(O.FB, 74)
        t = 'ПОБЕДИТЕЛЬ: ШПИЦ'
        sd.text(((900 - sd.textlength(t, font=f)) / 2, 80), t, font=f, fill=(216, 40, 58, 255))
        st = st.rotate(-12, expand=True, resample=Image.BICUBIC)
        st = st.resize((int(st.width * sc), int(st.height * sc)))
        im.alpha_composite(st, (W // 2 - st.width // 2, 1000 - st.height // 2))
    return im


def tags_5b(im, tl):
    items = [('СМУЗИ', '₽₽'), ('КРОССОВКИ', '₽₽₽'), ('САМОКАТ', '₽₽₽₽')]
    for i, (a, b) in enumerate(items):
        t0 = 0.35 + i * 0.35
        if tl < t0:
            continue
        k = min(1.0, (tl - t0) / 0.1)
        x, y = [(130, 760), (560, 980), (180, 1220)][i]
        tag = Image.new('RGBA', (420, 150), (0, 0, 0, 0)); d = ImageDraw.Draw(tag)
        d.rounded_rectangle((4, 4, 416, 146), 20, fill=(255, 255, 255, 255), outline=(20, 18, 30, 255), width=6)
        d.ellipse((24, 60, 48, 84), fill=(20, 18, 30, 255))
        d.text((70, 18), a, font=O.f(O.FM, 40), fill=(20, 18, 30, 255))
        d.text((70, 70), b, font=O.f(O.FB, 56), fill=(216, 40, 58, 255))
        tag = tag.rotate([-8, 6, -4][i], expand=True, resample=Image.BICUBIC)
        s = 0.6 + 0.4 * k
        tag = tag.resize((int(tag.width * s), int(tag.height * s)))
        im.alpha_composite(tag, (x, y))


def menu_6c(tl):
    im = Image.new('RGBA', (W, H), (42, 30, 26, 255)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((90, 300, 990, 1650), 30, fill=(251, 246, 236, 255), outline=(20, 18, 30, 255), width=8)
    d.text((W / 2 - d.textlength('МЕНЮ', font=O.f(O.FB, 80)) / 2, 360), 'МЕНЮ', font=O.f(O.FB, 80), fill=(42, 30, 26))
    rows = [('Устрицы', '₽₽₽₽'), ('Тартар', '₽₽₽₽₽'), ('Стейк', '₽₽₽₽₽₽'), ('Салат', '₽₽₽₽'), ('Десерт', '₽₽₽₽₽'), ('Вода', '₽₽₽')]
    for i, (a, b) in enumerate(rows):
        y = 540 + i * 165
        d.text((150, y), a, font=O.f(O.FR, 62), fill=(42, 30, 26))
        for x in range(470, 640, 22):
            d.ellipse((x, y + 50, x + 6, y + 56), fill=(150, 140, 130))
        d.text((930 - d.textlength(b, font=O.f(O.FB, 66)), y - 4), b, font=O.f(O.FB, 66), fill=(216, 40, 58))
    k = min(1.0, max(0.0, (tl - 0.12) / 0.12))
    im = zoom(im, 1.0 + 1.3 * k + 0.35 * max(0.0, tl - 0.24), 0.74, 0.55 + 0.04 * max(0.0, tl - 0.24))
    if 0.12 < tl < 0.3:
        im = shake(im, 14, int(tl * 100))
    return im


def receipt_8(tl):
    """Концовка: чек печатается, «ЧАЕВЫЕ ❤» загорается, курсор жмёт «Подписаться» → «Вы подписаны»."""
    im = Image.new('RGBA', (W, H), (34, 24, 40, 255)); d = ImageDraw.Draw(im)
    rng = random.Random(7)
    for i in range(40):
        x, y, r = rng.randint(0, W), rng.randint(0, H), rng.randint(30, 110)
        x = (x + int(tl * (14 + i % 7 * 6))) % (W + 200) - 100
        y = int(y - tl * (8 + i % 5 * 4))
        d.ellipse((x - r, y - r, x + r, y + r), fill=(255, 190, 110, 255) if i % 3 else (255, 140, 90, 255))
    im = im.filter(ImageFilter.GaussianBlur(28))
    im.alpha_composite(Image.new('RGBA', (W, H), (20, 12, 28, 120)))
    d = ImageDraw.Draw(im)
    # терминал сверху
    d.rounded_rectangle((200, 420, 880, 520), 30, fill=(34, 36, 46), outline=(10, 10, 16), width=6)
    d.rectangle((240, 480, 840, 500), fill=(10, 10, 16))
    # чек выезжает
    full = 1050
    k = min(1.0, tl / 1.0)
    L = int(full * (1 - (1 - k) ** 2))
    paper = Image.new('RGBA', (740, full + 30), (0, 0, 0, 0)); p = ImageDraw.Draw(paper)
    zig = [(740 - i * 740 / 24, full + (18 if i % 2 else 0)) for i in range(25)]
    p.polygon([(0, 0), (740, 0)] + zig, fill=(252, 250, 244, 255), outline=(20, 18, 30, 255))
    av = Image.open(O.AV).convert('RGBA').resize((130, 130))
    mk = Image.new('L', (130, 130), 0); ImageDraw.Draw(mk).ellipse((0, 0, 130, 130), fill=255)
    paper.paste(av, (305, 40), mk)
    def ctr(t, y, font, fill=(20, 18, 30)):
        p.text(((740 - p.textlength(t, font=font)) / 2, y), t, font=font, fill=fill)
    ctr('aipollon', 180, O.f(O.FB, 50)); ctr('@videopollon', 240, O.f(O.FR, 32), (110, 105, 120))
    ctr('КАССОВЫЙ ЧЕК · ХАМОВНИКИ', 295, O.f(O.FM, 28), (110, 105, 120))
    for x in range(40, 700, 22): p.line((x, 345, x + 11, 345), fill=(150, 145, 160), width=3)
    rows = [('Раф на кокосовом', 'ОДОБРЕН'), ('Груминг шпица', 'ОПЛАЧЕН'), ('Метр на Остоженке', 'КОВРИК'),
            ('Лайк', 'БЕСПЛАТНО'), ('Подписка', 'БЕЗ АВТОСПИСАНИЯ')]
    for i, (a, b) in enumerate(rows):
        y = 370 + i * 58
        p.text((40, y), a, font=O.f(O.FR, 32), fill=(20, 18, 30))
        p.text((700 - p.textlength(b, font=O.f(O.FM, 32)), y), b, font=O.f(O.FM, 32), fill=(216, 40, 58) if b == 'БЕСПЛАТНО' else (20, 18, 30))
    for x in range(40, 700, 22): p.line((x, 670, x + 11, 670), fill=(150, 145, 160), width=3)
    p.text((40, 700), 'ЧАЕВЫЕ:', font=O.f(O.FB, 50), fill=(20, 18, 30))
    lit = tl > 1.4
    hx, hy = 620, 730
    heart = []
    hs = 2.4 * (1.25 if 1.4 < tl < 1.6 else 1.0)
    for t in range(0, 361, 6):
        tt = math.radians(t)
        heart.append((hx + hs * 16 * math.sin(tt) ** 3, hy - hs * (13 * math.cos(tt) - 5 * math.cos(2 * tt) - 2 * math.cos(3 * tt) - math.cos(4 * tt))))
    p.polygon(heart, fill=(232, 44, 70) if lit else (230, 226, 232), outline=(20, 18, 30))
    subbed = tl > 2.6
    p.rounded_rectangle((40, 820, 700, 930), 26, fill=(120, 190, 120) if subbed else O.ORANGE, outline=(20, 18, 30), width=5)
    ctr('ВЫ ПОДПИСАНЫ ✓' if subbed else 'ПОДПИСАТЬСЯ', 846, O.f(O.FB, 50), (255, 255, 255))
    crop = paper.crop((0, full + 30 - L - 30 if L < full else 0, 740, full + 30)) if False else paper.crop((0, max(0, full + 30 - L), 740, full + 30))
    im.alpha_composite(crop, (170, 500 + int(7 * math.sin(tl * 2.6))))
    # курсор
    if tl > 1.8:
        k2 = min(1.0, (tl - 1.8) / 0.6)
        cx = int(1000 - (1000 - 640) * k2); cy = int(1700 - (1700 - 1380) * k2)
        if 2.45 < tl < 2.65:
            cx += 4; cy += 4
        cur = [(cx, cy), (cx, cy + 90), (cx + 24, cy + 68), (cx + 42, cy + 108), (cx + 58, cy + 100), (cx + 40, cy + 62), (cx + 70, cy + 60)]
        d.polygon(cur, fill=(255, 255, 255), outline=(20, 18, 30)); d.line(cur + [cur[0]], fill=(20, 18, 30), width=5)
    # титр сверху (зона титров, не ниже 80 %)
    fp = O.f(O.FB, 70)
    for i, ln in enumerate(['ПОДДЕРЖИ ЛАЙКОМ', 'И ПОДПИСКОЙ']):
        tw = d.textlength(ln, font=fp)
        d.text(((W - tw) / 2, 190 + i * 92), ln, font=fp, fill=(255, 255, 255), stroke_width=7, stroke_fill=(20, 18, 30))
    if lit:
        t = 'единственное бесплатное в Хамовниках'
        d.text(((W - d.textlength(t, font=O.f(O.FM, 36))) / 2, 1600), t, font=O.f(O.FM, 36), fill=(255, 214, 170))
    return im


SHOTS_DUR = {s: e - b for s, b, e in TL}


def render_frame(n):
    t = n / FPS
    for shot, b, e in TL:
        if b <= t < e:
            break
    tl, dur = t - b, e - b
    if shot == 'H1':
        im = post(shot_img('H1', tl, dur), 'H1', tl)
        place_plate(im, 'H1', tl)
        scanner_at(im, 'H1', tl, 0.0, 'БАЛАНС: 0 ₽', (255, 60, 70), blink=True)
    elif shot == 'H2':
        im = post(shot_img('H1', SHOTS_DUR['H1'] * (1 - tl / dur), SHOTS_DUR['H1']), 'H2', SHOTS_DUR['H1'] - tl * 2)
        k = tl / dur
        im = ImageEnhance.Brightness(im).enhance(1 + 1.2 * k)
        rewind_lines(im, n)
        im = flash(im, max(0, (k - 0.7) / 0.3))
    elif shot == '1a':
        im = post(shot_img('1a', tl, dur), '1a', tl)
        place_plate(im, '1a', tl)
        if tl > 0.3:
            scanner_at(im, '1a', tl, 1.0, 'БАЛАНС: ПОКА ЖИВ', (90, 230, 140))
    elif shot == '2a':
        im = post(shot_img('2a', tl, dur), '2a', tl)
        place_plate(im, '2a', tl)
    elif shot == '2b':
        im = post(shot_img('2b', tl, dur), '2b', tl)
        hit = dur * 0.45
        if tl > hit:
            im = shake(im, 18 if tl - hit < 0.4 else 5, n)
            if tl - hit < 0.15:
                im = glitch(im, 2)
            im = flash(im, 0.35 * max(0, 1 - (tl - hit) / 0.3), (255, 40, 60))
    elif shot == '3a':
        im = post(shot_img('3a', tl, dur), '3a', tl)
        place_plate(im, '3a', tl)
    elif shot == '3b':
        im = split_3b(tl)
    elif shot == '4a':
        im = post(shot_img('4a', tl, dur), '4a', tl)
        p = proj('4a', tl)
        cx, cy = (int(p[0] * W), int(p[1] * H)) if p else (540, 820)
        O.speedlines(im, cx, cy, r0=460, n=34, seed=n // 3)
        place_plate(im, '4a', tl)
    elif shot == '4c':
        im = post(shot_img('4c', tl, dur), '4c', tl)
        if 1.1 < tl < 1.3:
            im = shake(im, 14, n)
    elif shot == '5a':
        im = post(shot_img('5a', tl, dur), '5a', tl)
        place_plate(im, '5a', tl)
    elif shot == '5b':
        im = post(shot_img('5a', SHOTS_DUR['5a'] * 0.75, SHOTS_DUR['5a']), '5a', 0.9, frozen=True)
        im = zoom(im, 1.0 + 0.08 * tl / dur, 0.62, 0.42)
        im = ImageEnhance.Color(im).enhance(0.35)
        O.speedlines(im, 540, 900, r0=420, n=80, seed=5 + n // 2)
        if tl < 0.08:
            im = flash(im, 0.8)
        tags_5b(im, tl)
    elif shot == '6b':
        im = post(shot_img('6b', tl, dur), '6b', tl)
        place_plate(im, '6b', tl)
        if tl > dur - 0.6:
            im = zoom(im, 1 + 0.6 * (tl - dur + 0.6) / 0.6, 0.5, 0.48)
            im = shake(im, 6, n)
    elif shot == '6c':
        im = menu_6c(tl)
    elif shot == '7':
        im = post(shot_img('7', tl, dur), '7', tl)
        scanner_at(im, '7', tl, 0.0, 'БАЛАНС: 0 ₽', (255, 60, 70), blink=True)
    else:
        im = zoom(receipt_8(tl), 1.0 + 0.035 * tl / dur, 0.5, 0.5)
        if tl > dur - 0.5:  # чек уезжает вверх, под ним снова кадр H1 → петля
            k = (tl - dur + 0.5) / 0.5
            base = post(shot_img('H1', 0.0, SHOTS_DUR['H1']), 'H1', 0.0)
            base.alpha_composite(im, (0, -int(H * k * k)))
            im = base
    caption_at(im, shot if shot != 'H2' else '-', tl)
    return im.convert('RGB')


if __name__ == '__main__':
    total = int(TL[-1][2] * FPS)
    a = int(sys.argv[3]) if len(sys.argv) > 3 else 0
    b = int(sys.argv[4]) if len(sys.argv) > 4 else total
    for n in range(a, b):
        render_frame(n).save(os.path.join(OUT, f'{n:05d}.jpg'), quality=90)
