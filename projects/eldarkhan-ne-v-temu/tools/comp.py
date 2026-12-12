"""Сборка «Эльдарханы поймут»: кадры планов + титры, телефон (чат/сторис), стоп-кадр, счёт, концовка.
python comp.py FRAMES_DIR TIMELINE.json OUT_DIR [variant a|b] [--still shot t]"""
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
        fs = sorted(glob.glob(os.path.join(src, shot, f'{shot}_*.jpg')) + glob.glob(os.path.join(src, shot, f'{shot}_*.png')))
        _cache[shot] = [(int(os.path.basename(p).split('_')[1][:4]), p) for p in fs]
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


# ---------- телефон ----------
PW, PH = 700, 1300


def phone_frame(screen, x, y, scale=1.0, rot=0.0):
    """Корпус телефона вокруг экрана screen (PW×PH)."""
    body = Image.new('RGBA', (PW + 60, PH + 60), (0, 0, 0, 0))
    d = ImageDraw.Draw(body)
    d.rounded_rectangle((0, 0, PW + 59, PH + 59), 70, fill=(18, 18, 24, 255), outline=(60, 62, 74, 255), width=6)
    m = Image.new('L', (PW, PH), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, PW - 1, PH - 1), 48, fill=255)
    body.paste(screen, (30, 30), m)
    d.rounded_rectangle((PW / 2 - 60, 44, PW / 2 + 120, 78), 17, fill=(8, 8, 10, 255))
    if rot:
        body = body.rotate(rot, resample=Image.BICUBIC, expand=True)
    if scale != 1.0:
        body = body.resize((int(body.width * scale), int(body.height * scale)), Image.LANCZOS)
    return body, (int(x - body.width / 2), int(y - body.height / 2))


def bubble(d, x, y, text, mine, f, maxw=470):
    words, lines, cur = text.split(), [], ''
    for w_ in words:
        tr = (cur + ' ' + w_).strip()
        if d.textlength(tr, font=f) > maxw and cur:
            lines.append(cur)
            cur = w_
        else:
            cur = tr
    lines.append(cur)
    tw = max(d.textlength(l, font=f) for l in lines)
    h = len(lines) * 48 + 30
    x0 = PW - 30 - tw - 44 if mine else 30
    col = (82, 132, 255, 255) if mine else (44, 46, 58, 255)
    d.rounded_rectangle((x0, y, x0 + tw + 44, y + h), 26, fill=col)
    for i, l in enumerate(lines):
        d.text((x0 + 22, y + 14 + i * 48), l, font=f, fill=(255, 255, 255, 255))
    return y + h + 18


CHAT = [  # (время появления, текст, моё?, тип)
    (0.15, 'Брат, выручи 40к до пятницы', False, 'msg'),
    (0.9, 'P2P, связка верная. Через неделю х2', False, 'msg'),
    (1.9, 'Ну ок, держи', True, 'msg'),
    (2.4, '−40 000 ₽', True, 'pay'),
    (3.9, 'НЕДЕЛЮ СПУСТЯ', None, 'stamp'),
    (4.4, 'Ну что там?', True, 'msg'),
    (5.4, 'Вывод завис, брат', False, 'msg'),
]


def chat_screen(t):
    sc = Image.new('RGBA', (PW, PH), (14, 16, 24, 255))
    d = ImageDraw.Draw(sc)
    d.rectangle((0, 0, PW, 170), fill=(26, 28, 38, 255))
    d.ellipse((30, 70, 110, 150), fill=(60, 90, 170, 255))
    d.text((52, 88), 'Э', font=F(FB, 44), fill=(255, 255, 255, 255))
    d.text((130, 76), 'Эльдар P2P', font=F(FM, 40), fill=(255, 255, 255, 255))
    d.text((130, 124), 'был(а) недавно', font=F(FS, 26), fill=(140, 146, 170, 255))
    y = 210
    f = F(FS, 38)
    for t0, text, mine, kind in CHAT:
        if t < t0:
            break
        if kind == 'msg':
            y = bubble(d, 0, y, text, mine, f)
        elif kind == 'pay':
            d.rounded_rectangle((PW - 420, y, PW - 30, y + 150), 26, fill=(30, 170, 90, 255))
            d.text((PW - 395, y + 18), 'Перевод', font=F(FS, 30), fill=(220, 255, 230, 255))
            d.text((PW - 395, y + 60), text, font=F(FB, 56), fill=(255, 255, 255, 255))
            y += 168
        else:
            tw = d.textlength(text, font=F(FB, 34))
            d.rounded_rectangle(((PW - tw) / 2 - 20, y, (PW + tw) / 2 + 20, y + 56), 28, fill=(255, 210, 58, 255))
            d.text(((PW - tw) / 2, y + 8), text, font=F(FB, 34), fill=INK + (255,))
            y += 76
    if y > PH - 60:  # прокрутка
        sc2 = Image.new('RGBA', (PW, PH), (14, 16, 24, 255))
        sc2.paste(sc.crop((0, y - PH + 60, PW, y + 60)), (0, 0))
        sc = sc2
    return sc


def story_screen(img_story, t, dur):
    sc = img_story.resize((PW, int(PW * H / W)), Image.LANCZOS).crop((0, 80, PW, 80 + PH)).convert('RGBA')
    d = ImageDraw.Draw(sc)
    k = min(1, t / max(0.1, dur))
    d.rounded_rectangle((24, 24, PW - 24, 32), 4, fill=(255, 255, 255, 90))
    d.rounded_rectangle((24, 24, 24 + (PW - 48) * k, 32), 4, fill=(255, 255, 255, 255))
    d.ellipse((24, 50, 94, 120), fill=(60, 90, 170, 255))
    d.text((44, 62), 'Э', font=F(FB, 38), fill=(255, 255, 255, 255))
    d.text((110, 66), 'eldar.p2p', font=F(FM, 32), fill=(255, 255, 255, 255))
    d.text((290, 70), '12 мин', font=F(FS, 26), fill=(230, 230, 240, 255))
    tag = 'Кофемания'
    tw = d.textlength(tag, font=F(FB, 44))
    d.rounded_rectangle(((PW - tw) / 2 - 24, 980, (PW + tw) / 2 + 24, 1050), 18, fill=(255, 255, 255, 235))
    d.text(((PW - tw) / 2, 988), tag, font=F(FB, 44), fill=INK + (255,))
    return sc


def bill_card(t):
    card = Image.new('RGBA', (620, 820), (0, 0, 0, 0))
    d = ImageDraw.Draw(card)
    d.rounded_rectangle((0, 0, 619, 819), 24, fill=(252, 250, 242, 255), outline=INK + (255,), width=8)
    d.text((40, 36), 'КОФЕМАНИЯ', font=F(FB, 52), fill=INK + (255,))
    d.text((40, 104), 'Счёт · стол 7', font=F(FS, 32), fill=(110, 100, 90, 255))
    rows = [('Эклер ×12', '4 800'), ('Раф ×3', '1 950'), ('Бамбл ×2', '1 400'), ('Шампанское', '27 000'), ('Чаевые «брату»', '4 850')]
    y = 180
    for i, (a, b) in enumerate(rows):
        if t < 0.1 + i * 0.12:
            break
        d.text((40, y), a, font=F(FS, 38), fill=INK + (255,))
        tw = d.textlength(b, font=F(FM, 38))
        d.text((580 - tw, y), b, font=F(FM, 38), fill=INK + (255,))
        y += 70
    d.line((40, 560, 580, 560), fill=INK + (255,), width=4)
    if t > 0.8:
        d.text((40, 590), 'ИТОГО', font=F(FB, 56), fill=RED + (255,))
        tw = d.textlength('40 000 ₽', font=F(FB, 64))
        d.text((580 - tw, 586), '40 000 ₽', font=F(FB, 64), fill=RED + (255,))
        d.text((40, 700), 'Оплачивает: ты', font=F(FM, 40), fill=INK + (255,))
    return card


# ---------- концовка (вариант a) ----------
def profile_end(bg, t, dur):
    img = bg.filter(ImageFilter.GaussianBlur(14))
    img.alpha_composite(Image.new('RGBA', (W, H), (20, 14, 10, 150)))
    k = ease(t / 0.35)
    cw, ch = 900, 1040
    card = Image.new('RGBA', (cw, ch), (0, 0, 0, 0))
    d = ImageDraw.Draw(card)
    d.rounded_rectangle((0, 0, cw - 1, ch - 1), 40, fill=(36, 28, 24, 255), outline=(255, 207, 106, 255), width=8)
    # гирлянда по верху, как на фасаде
    for i in range(22):
        x = 40 + i * 38
        yb = 34 + 10 * math.sin(i / 21 * math.pi)
        on = (int(t * 8) + i) % 3 != 0
        d.ellipse((x - 8, yb - 8, x + 8, yb + 8), fill=(255, 214, 120, 255) if on else (120, 96, 60, 255))
    try:
        av = Image.open(AV).convert('RGBA').resize((220, 220), Image.LANCZOS)
        m = Image.new('L', (220, 220), 0)
        ImageDraw.Draw(m).ellipse((0, 0, 219, 219), fill=255)
        card.paste(av, ((cw - 220) // 2, 90), m)
    except Exception:
        d.ellipse(((cw - 220) // 2, 90, (cw + 220) // 2, 310), fill=(255, 138, 42, 255))
    d.ellipse(((cw - 220) // 2 - 6, 84, (cw + 220) // 2 + 6, 316), outline=(255, 207, 106, 255), width=6)
    tx = '@aipollon'
    d.text(((cw - d.textlength(tx, font=F(FB, 58))) / 2, 336), tx, font=F(FB, 58), fill=(255, 255, 255, 255))
    for i, ln in enumerate(['ПОДДЕРЖИ ЛАЙКОМ', 'И ПОДПИСКОЙ']):
        d.text(((cw - d.textlength(ln, font=F(FB, 64))) / 2, 440 + i * 80), ln, font=F(FB, 64), fill=(255, 207, 106, 255))
    # кнопки: лайк «В ТЕМУ» и подписка
    liked = t > dur * 0.35
    subbed = t > dur * 0.62
    bx = 80
    d.rounded_rectangle((bx, 650, cw - bx, 770), 60, fill=(214, 32, 44, 255) if liked else (70, 60, 56, 255))
    lt = '♥  ЭТО В ТЕМУ' if liked else '♡  ЭТО В ТЕМУ'
    d.text(((cw - d.textlength(lt, font=F(FB, 52))) / 2, 676), lt, font=F(FB, 52), fill=(255, 255, 255, 255))
    d.rounded_rectangle((bx, 800, cw - bx, 920), 60, fill=(255, 207, 106, 255) if not subbed else (60, 160, 90, 255))
    st = 'ПОДПИСАТЬСЯ' if not subbed else 'ТЫ В ТЕМЕ, БРАТ ✓'
    d.text(((cw - d.textlength(st, font=F(FB, 50))) / 2, 828), st, font=F(FB, 50),
           fill=INK + (255,) if not subbed else (255, 255, 255, 255))
    s = 0.6 + 0.4 * k
    card2 = card.resize((int(cw * s), int(ch * s)), Image.LANCZOS)
    cx, cy = W // 2, 860
    img.alpha_composite(card2, (cx - card2.width // 2, cy - card2.height // 2))
    # курсор-палец
    dd = ImageDraw.Draw(img)
    if k >= 1:
        tgt = (W // 2 + 180, cy - ch // 2 + 710) if t < dur * 0.5 else (W // 2 + 180, cy - ch // 2 + 860)
        phase = (t - dur * (0.2 if t < dur * 0.5 else 0.5)) / (dur * 0.15)
        off = int(120 * (1 - ease(phase)))
        px, py = tgt[0] + off, tgt[1] + off
        dd.polygon([(px, py), (px + 26, py + 70), (px + 40, py + 44), (px + 72, py + 58)], fill=(255, 255, 255, 255), outline=INK)
    punch(img, 'ЭЛЬДАРХАНЫ ПОЙМУТ', y=210, t=1, t0=0, size=70)
    return img


# ---------- сборка кадра ----------
CAPS = {  # план: (титр, когда от начала плана)
    's1': ('ЗАНЯЛ ДРУГУ\n40 000 ₽', 0.0),
    's4': ('ПОЕХАЛ\nВ КОФЕМАНИЮ', 0.15),
    's5': ('БРАТ,\nВЕРНИ 40', 0.25),
    's8': ('ОДНА ТЕМА', 0.3),
}


def render_frame(src, tl, n, variant):
    t = n / FPS
    seg = next((e for e in tl if e['start'] <= t < e['end']), tl[-1])
    shot, tl0, dur = seg['shot'], t - seg['start'], seg['end'] - seg['start']
    f = int(tl0 * FPS) + 1
    if shot == 's10':
        last = next(e for e in tl if e['shot'] == 's9')
        bg = shot_img(src, 's9', int((last['end'] - last['start']) * FPS))
        return profile_end(bg, tl0, dur)
    if shot == 's6':
        fr = int(dur * FPS * 0.2)          # стоп на «а*уеть» — дальше «ты не в тему, брааат» под титр
        if f < fr:
            img = shot_img(src, 's6', f)
        else:  # стоп-кадр (кадр, где очки уже сняты): рывок, линии, тряска
            k = (f - fr) / FPS
            img = zoom(shot_img(src, 's6', int(dur * FPS * 0.46)), 1.0 + 0.5 * ease(k / 0.25), 0.5, 0.47)
            speedlines(img, W / 2, H * 0.47, r0=520, seed=int(k * 15) % 4)
            img = shake(img, 10 if k < 0.6 else 4, int(k * 30))
            flash(img, 0.85 - k * 5)
            punch(img, 'А*УЕТЬ ТЫ НЕ В ТЕМУ,\nБРААААТ', y=1300, t=k, t0=0.05, col=(255, 255, 255), fg=RED, size=74, tilt=3)
            return img
        return img
    img = shot_img(src, shot, f)
    if shot == 's1':
        img = zoom(img, 1.0 + 0.04 * tl0)
    if shot in ('s4', 's8'):
        snow(img, t)
    if shot == 's2':
        sc = chat_screen(tl0)
        ph, pos = phone_frame(sc, W / 2, H * 0.52, scale=1.0 + 0.04 * ease(tl0 / dur), rot=-3)
        img.alpha_composite(Image.new('RGBA', (W, H), (0, 0, 0, 80)))
        img.alpha_composite(ph, pos)
    if shot == 's3':
        bg = shot_img(src, 's9', 1)
        bg = bg.filter(ImageFilter.GaussianBlur(10))
        sc = story_screen(img, tl0, dur)
        z = 1.0 + 0.25 * ease((tl0 - 2.4) / 0.4) if tl0 > 2.4 else 1.0
        ph, pos = phone_frame(sc, W / 2, H * 0.5, scale=0.98 * z, rot=2)
        bg.alpha_composite(ph, pos)
        img = bg
        if tl0 > 2.3:
            punch(img, 'ВЫВОД ЗАВИС', y=260, t=tl0, t0=2.3, col=RED, fg=(255, 255, 255))
    if shot == 's7' and tl0 > dur * 0.45:
        k = tl0 - dur * 0.45
        card = bill_card(k).rotate(-4, expand=True, resample=Image.BICUBIC)
        y = int(H * 0.48 - card.height / 2 + 500 * (1 - ease(k / 0.25)))
        img.alpha_composite(Image.new('RGBA', (W, H), (0, 0, 0, int(110 * ease(k / 0.25)))))
        img.alpha_composite(card, ((W - card.width) // 2, y))
    if shot in CAPS:
        txt, t0 = CAPS[shot]
        punch(img, txt, y=300, t=tl0, t0=t0)
    if shot == 's9':
        punch(img, 'ЭЛЬДАРХАНЫ\nПОЙМУТ', y=300, t=tl0, t0=0.3)
    # короткая вспышка-склейка в начале планов-ломок
    if shot in ('s4', 's8') and tl0 < 0.08:
        flash(img, 0.6)
    return img


if __name__ == '__main__':
    src, tlp, out = sys.argv[1], sys.argv[2], sys.argv[3]
    variant = sys.argv[4] if len(sys.argv) > 4 else 'a'
    tl = json.load(open(tlp))
    os.makedirs(out, exist_ok=True)
    if '--still' in sys.argv:
        i = sys.argv.index('--still')
        shot, tt = sys.argv[i + 1], float(sys.argv[i + 2])
        e = next(e for e in tl if e['shot'] == shot)
        n = int((e['start'] + tt) * FPS)
        render_frame(src, tl, n, variant).convert('RGB').save(os.path.join(out, f'{shot}_{tt:.2f}.jpg'), quality=92)
    else:
        a, b = (int(x) for x in sys.argv[5:7]) if len(sys.argv) > 6 else (0, int(tl[-1]['end'] * FPS))
        for n in range(a, b):
            p = os.path.join(out, f'{n:05d}.jpg')
            if not os.path.exists(p):
                render_frame(src, tl, n, variant).convert('RGB').save(p, quality=93)
