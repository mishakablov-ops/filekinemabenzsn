import sys, math, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter
FB = '/usr/share/fonts/opentype/inter/InterDisplay-Black.otf'
FM = '/usr/share/fonts/opentype/inter/Inter-Bold.otf'
FR = '/usr/share/fonts/opentype/inter/Inter-SemiBold.otf'
ORANGE = (255, 138, 42)
AV = '/home/user/filekinemabenzsn/kinema-extra/skills/reel-studio/engine/public/brand/aipollon-avatar-hermes.png'

def f(p, s): return ImageFont.truetype(p, s)

def caption(img, lead, punch, y=250):
    d = ImageDraw.Draw(img)
    W = img.width
    fl = f(FM, 40)
    tw = d.textlength(lead, font=fl)
    d.text(((W - tw) / 2, y), lead, font=fl, fill=(240, 240, 245), stroke_width=5, stroke_fill=(20, 18, 30))
    fp = f(FB, 78)
    lines = punch.split('\n')
    yy = y + 62
    for ln in lines:
        tw = d.textlength(ln, font=fp)
        x = (W - tw) / 2
        d.rounded_rectangle((x - 22, yy - 4, x + tw + 22, yy + 92), 16, fill=ORANGE, outline=(20, 18, 30), width=6)
        d.text((x, yy), ln, font=fp, fill=(255, 255, 255), stroke_width=6, stroke_fill=(20, 18, 30))
        yy += 108

def scanner(img, cx, cy, level, label, col):
    ov = Image.new('RGBA', img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    r = 125
    for k in range(3):
        d.arc((cx - r - k * 18, cy - r - k * 18, cx + r + k * 18, cy + r + k * 18), 20 + k * 40, 300 + k * 30,
              fill=col + (230 - k * 60,), width=6 - k * 2)
    for a in range(0, 360, 45):
        x1, y1 = cx + math.cos(math.radians(a)) * (r + 50), cy + math.sin(math.radians(a)) * (r + 50)
        x2, y2 = cx + math.cos(math.radians(a)) * (r + 68), cy + math.sin(math.radians(a)) * (r + 68)
        d.line((x1, y1, x2, y2), fill=col + (230,), width=5)
    # панель
    px, py = cx + 150, cy - 290
    px = min(px, img.width - 460)
    d.rounded_rectangle((px, py, px + 420, py + 170), 16, fill=(12, 16, 30, 205), outline=col + (255,), width=4)
    d.text((px + 22, py + 16), 'СКАНЕР КОШЕЛЬКА', font=f(FM, 30), fill=col + (255,))
    d.rectangle((px + 22, py + 66, px + 398, py + 100), outline=col + (255,), width=3)
    d.rectangle((px + 27, py + 71, px + 27 + int(366 * level), py + 95), fill=col + (255,))
    d.text((px + 22, py + 114), label, font=f(FM, 34), fill=(255, 255, 255, 255))
    d.line((px, py + 170, cx + 70, cy - 110), fill=col + (230,), width=4)
    img.alpha_composite(ov)

def speedlines(img, cx, cy, r0=430, n=90, seed=1):
    rng = random.Random(seed)
    ov = Image.new('RGBA', img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    for i in range(n):
        a = rng.uniform(0, 2 * math.pi)
        r1 = r0 + rng.uniform(0, 260)
        w = rng.uniform(0.004, 0.018)
        R = 2400
        pts = [(cx + math.cos(a) * r1, cy + math.sin(a) * r1),
               (cx + math.cos(a - w) * R, cy + math.sin(a - w) * R),
               (cx + math.cos(a + w) * R, cy + math.sin(a + w) * R)]
        d.polygon(pts, fill=(255, 255, 255, rng.randint(150, 235)))
    img.alpha_composite(ov)

def vignette(img, s=0.35):
    W, H = img.size
    m = Image.new('L', (W // 8, H // 8), 0)
    d = ImageDraw.Draw(m)
    d.ellipse((-W // 16, -H // 32, W // 8 + W // 16, H // 8 + H // 32), fill=255)
    m = m.filter(ImageFilter.GaussianBlur(30)).resize((W, H))
    dark = Image.new('RGBA', (W, H), (10, 8, 30, int(255 * s)))
    inv = Image.eval(m, lambda v: 255 - v)
    img.paste(dark, (0, 0), Image.composite(inv, Image.new('L', (W, H), 0), inv))
    return img

def receipt(path):
    W, H = 1080, 1920
    img = Image.new('RGBA', (W, H), (34, 24, 40, 255))
    d = ImageDraw.Draw(img)
    # тёплый фон ресторана: боке
    rng = random.Random(7)
    for i in range(40):
        x, y, r = rng.randint(0, W), rng.randint(0, H), rng.randint(30, 110)
        d.ellipse((x - r, y - r, x + r, y + r), fill=(255, 190, 110, 255) if i % 3 else (255, 140, 90, 255))
    img = img.filter(ImageFilter.GaussianBlur(28))
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, W, H), fill=None)
    ov = Image.new('RGBA', (W, H), (20, 12, 28, 120)); img.alpha_composite(ov)
    d = ImageDraw.Draw(img)
    x0, x1, y0, y1 = 150, 930, 330, 1420
    paper = [(x0, y0), (x1, y0)]
    zig = []
    n = 26
    for i in range(n + 1):
        zig.append((x1 - i * (x1 - x0) / n, y1 + (18 if i % 2 else 0)))
    d.polygon(paper + zig, fill=(252, 250, 244, 255), outline=(20, 18, 30, 255))
    av = Image.open(AV).convert('RGBA').resize((150, 150))
    mk = Image.new('L', (150, 150), 0); ImageDraw.Draw(mk).ellipse((0, 0, 150, 150), fill=255)
    img.paste(av, (W // 2 - 75, y0 + 40), mk)
    d.ellipse((W // 2 - 77, y0 + 38, W // 2 + 77, y0 + 192), outline=(20, 18, 30), width=4)
    def ctr(t, y, font, fill=(20, 18, 30)):
        d.text(((W - d.textlength(t, font=font)) / 2, y), t, font=font, fill=fill)
    ctr('aipollon', y0 + 205, f(FB, 54))
    ctr('@videopollon', y0 + 270, f(FR, 34), (110, 105, 120))
    ctr('КАССОВЫЙ ЧЕК · ХАМОВНИКИ', y0 + 335, f(FM, 30), (110, 105, 120))
    def dash(y):
        for x in range(x0 + 40, x1 - 40, 22):
            d.line((x, y, x + 11, y), fill=(150, 145, 160), width=3)
    dash(y0 + 390)
    rows = [('Раф на кокосовом', 'ОДОБРЕН'), ('Груминг шпица', 'ОПЛАЧЕН'), ('Метр на Остоженке', 'КОВРИК'),
            ('Лайк', 'БЕСПЛАТНО'), ('Подписка', 'БЕЗ АВТОСПИСАНИЯ')]
    fy = y0 + 420
    for a, b in rows:
        d.text((x0 + 50, fy), a, font=f(FR, 34), fill=(20, 18, 30))
        tb = d.textlength(b, font=f(FM, 34))
        d.text((x1 - 50 - tb, fy), b, font=f(FM, 34), fill=(216, 40, 58) if b in ('БЕСПЛАТНО',) else (20, 18, 30))
        fy += 62
    dash(fy + 10)
    # чаевые сердце
    d.text((x0 + 50, fy + 40), 'ЧАЕВЫЕ:', font=f(FB, 52), fill=(20, 18, 30))
    hx, hy = x1 - 130, fy + 70
    heart = [(hx, hy + 38)]
    for t in range(0, 361, 6):
        tt = math.radians(t)
        heart.append((hx + 2.6 * 16 * math.sin(tt) ** 3, hy - 2.6 * (13 * math.cos(tt) - 5 * math.cos(2 * tt) - 2 * math.cos(3 * tt) - math.cos(4 * tt))))
    d.polygon(heart, fill=(232, 44, 70), outline=(20, 18, 30))
    # кнопка
    by = fy + 150
    d.rounded_rectangle((x0 + 50, by, x1 - 50, by + 110), 26, fill=ORANGE, outline=(20, 18, 30), width=5)
    ctr('ПОДПИСАТЬСЯ', by + 26, f(FB, 54), (255, 255, 255))
    # курсор
    cx, cy = x1 - 190, by + 70
    cur = [(cx, cy), (cx, cy + 90), (cx + 24, cy + 68), (cx + 42, cy + 108), (cx + 58, cy + 100), (cx + 40, cy + 62), (cx + 70, cy + 60)]
    d.polygon(cur, fill=(255, 255, 255), outline=(20, 18, 30))
    d.line(cur + [cur[0]], fill=(20, 18, 30), width=5)
    # подпись сверху как субтитр
    fp = f(FB, 84)
    for i, ln in enumerate(['ПОДДЕРЖИ ЛАЙКОМ', 'И ПОДПИСКОЙ']):
        tw = d.textlength(ln, font=fp)
        x = (W - tw) / 2; yy = 1520 + i * 115
        d.text((x, yy), ln, font=fp, fill=(255, 255, 255), stroke_width=7, stroke_fill=(20, 18, 30))
    ctr('единственное бесплатное в Хамовниках', 1760, f(FM, 38), (255, 214, 170))
    img.convert('RGB').save(path, quality=92)

def hooks():
    h = Image.open('full/h1.png').convert('RGBA')
    scanner(h, 540, 960, 0.0, 'БАЛАНС: 0 ₽', (255, 60, 70))
    caption(h, 'Один день в Хамовниках.', 'Я ОБНУЛИЛСЯ', y=230)
    h.convert('RGB').save('out/h1-hook-A-obnulilsya.jpg', quality=92)
    b = Image.open('full/hb.png').convert('RGBA')
    speedlines(b, 300, 900, r0=480, n=60, seed=3)
    caption(b, 'Шпиц в Хамовниках', 'ОДЕТ ЛУЧШЕ ТЕБЯ', y=230)
    b.convert('RGB').save('out/h2-hook-B-shpic.jpg', quality=92)

if __name__ == '__main__' and 'hooks' in sys.argv:
    hooks(); sys.exit()
if __name__ == '__main__':
    src = 'full/'
    a = Image.open(src + 'a.png').convert('RGBA')
    scanner(a, 300, 790, 1.0, 'БАЛАНС: ПОКА ЖИВ', (90, 230, 140))
    caption(a, 'Один день в Хамовниках.', 'ДЕРЖИ КОШЕЛЁК')
    a.convert('RGB').save('out/k1-ostozhenka.jpg', quality=92)
    b = Image.open(src + 'b.png').convert('RGBA')
    scanner(b, 760, 950, 0.38, 'РАФ ОДОБРЕН БАНКОМ', (255, 70, 80))
    caption(b, 'Кофе начинается с', 'ОДОБРЕНИЯ БАНКА')
    b.convert('RGB').save('out/k2-kofeynya.jpg', quality=92)
    c = Image.open(src + 'c.png').convert('RGBA')
    speedlines(c, 540, 830, r0=420)
    caption(c, 'Это не квартира.', 'КОВРИК У ДВЕРИ')
    c.convert('RGB').save('out/k3-vitrina.jpg', quality=92)
    receipt('out/k4-koncovka-chek.jpg')
