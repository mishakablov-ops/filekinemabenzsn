"""Textures for «Посчитаем вечера» (kanal-poschitaem): thermal receipts, the monitor, the phones (PNG for Blender).
    python3 ui_textures.py OUT_DIR
Shared helpers (fonts, colours, the reel thumbnail) come from projects/kanal-bez-lica/tools/ui_textures.py; mon_edit is
made by it too. No sums, no ₽, no links anywhere (mike 26.11 «не называй суммы», knowledge/rules/promo-funnel.md).

Receipts: 3840 px per metre of paper, 0.1 m wide (384 px), the header at the top of the image (printed first). In the
scene the paper rises out of the slot with its free end up, so the text stands upright for a viewer in front.
"""
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'kanal-bez-lica', 'tools'))
OUT = sys.argv[1] if len(sys.argv) > 1 else 'ui'
import ui_textures as K  # noqa: E402  (creates OUT, reads sys.argv[1] the same way)
from PIL import Image, ImageDraw  # noqa: E402

K.OUT = OUT
font, thumb, save = K.font, K.thumb, K.save
BG, CARD, TXT, DIM, ACC, OK, RED = K.BG, K.CARD, K.TXT, K.DIM, K.ACC, K.OK, K.RED
MONO = {'b': ['/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf', 'C:/Windows/Fonts/consolab.ttf'],
        'r': ['/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf', 'C:/Windows/Fonts/consola.ttf']}
K.FONTS.update({'mb': MONO['b'], 'mr': MONO['r']})
PPM = 3840                       # pixels per metre of receipt paper
RW = 384                         # 0.1 m
PAPER = (247, 245, 238)
INK = (46, 44, 52)
LONG_M = 3.6                     # the long receipt texture length, m (>= the longest path in the scene)


def dotted(d, y, left, right, size=30, kind='mr'):
    """«вечер 7 ........ монтаж»: left text, dots, right text (monospace)."""
    f = font(kind, size)
    d.text((18, y), left, font=f, fill=INK, anchor='lm')
    d.text((RW - 18, y), right, font=f, fill=INK, anchor='rm')
    x0 = 18 + d.textlength(left, font=f) + 8
    x1 = RW - 18 - d.textlength(right, font=f) - 8
    x = x0
    while x < x1:
        d.ellipse([x, y + 6, x + 4, y + 10], fill=INK)
        x += 12


def dashes(d, y):
    x = 14
    while x < RW - 14:
        d.line([(x, y), (x + 14, y)], fill=INK, width=3)
        x += 24


def receipt_long():
    """Header at the top, evenings 1..30 down the paper, the total last. In the scene the paper rises out of the slot
    (free end up, text upright for a viewer in front), so the counter ticks up right at the slot; the part that bends
    over and falls to the floor reads upside down, as a real receipt does. receipt_long.json: c (metres of paper from
    the header) of every evening and of the total, so the scene can time the printing to the voice."""
    H = int(LONG_M * PPM)
    im = Image.new('RGB', (RW, H), PAPER)
    d = ImageDraw.Draw(im)
    meta = {}
    y = 70
    d.text((RW / 2, y), 'ЧЕК', font=font('mb', 64), fill=INK, anchor='mm')
    d.text((RW / 2, y + 80), 'КАНАЛ БЕЗ ЛИЦА', font=font('mb', 34), fill=INK, anchor='mm')
    d.text((RW / 2, y + 130), 'ролик в день', font=font('mr', 28), fill=INK, anchor='mm')
    y += 190
    step = int(0.1 * PPM)                        # 0.1 m of paper per evening
    for k in range(1, 31):
        dashes(d, y)
        dotted(d, y + 50, 'ВЕЧЕР %d' % k, 'монтаж', 32, 'mb')
        d.text((18, y + 102), '19:00 — 01:00', font=font('mr', 26), fill=INK, anchor='lm')
        d.text((RW - 18, y + 102), 'ролик 1', font=font('mr', 26), fill=INK, anchor='rm')
        for j, (t, hrs) in enumerate((('нарезка', '3 ч'), ('титры', '2 ч'), ('экспорт', '1 ч'))):
            dotted(d, y + 160 + j * 64, t, hrs, 26)
        meta['e%d' % k] = round((y + 50) / PPM, 4)
        y += step
    dashes(d, y)
    d.text((RW / 2, y + 70), 'ИТОГО:', font=font('mb', 40), fill=INK, anchor='mm')
    d.text((RW / 2, y + 140), '30 ВЕЧЕРОВ', font=font('mb', 52), fill=INK, anchor='mm')
    d.text((RW / 2, y + 200), 'в месяц за монтажом', font=font('mr', 28), fill=INK, anchor='mm')
    meta['total'] = round((y + 140) / PPM, 4)
    meta['end'] = round((y + 260) / PPM, 4)
    meta['tex_len'] = LONG_M
    im.save(os.path.join(OUT, 'receipt_long.png'))
    import json
    with open(os.path.join(OUT, 'receipt_long.json'), 'w') as f:
        json.dump(meta, f, indent=1)
    print('receipt_long: content %.2f m of %.2f m' % (meta['end'], LONG_M))


def receipt_normal(name, lines, length=0.34):
    """A short receipt: header at the top of the image, printed first, so the lines come out in reading order."""
    H = int(length * PPM)
    im = Image.new('RGB', (RW, H), PAPER)
    d = ImageDraw.Draw(im)
    y = 70
    for kind, a, b in lines:
        if kind == 'big':
            d.text((RW / 2, y), a, font=font('mb', 60), fill=INK, anchor='mm')
            y += 86
        elif kind == 'mid':
            d.text((RW / 2, y), a, font=font('mb', 36), fill=INK, anchor='mm')
            y += 62
        elif kind == 'row':
            dotted(d, y, a, b, 30, 'mb')
            y += 58
        elif kind == 'small':
            d.text((RW / 2, y), a, font=font('mr', 27), fill=INK, anchor='mm')
            y += 48
        elif kind == 'dash':
            dashes(d, y)
            y += 34
    im.save(os.path.join(OUT, name + '.png'))
    print(name, 'content %.2f m of %.2f m' % (y / PPM, length))


def receipts():
    receipt_long()
    receipt_normal('receipt_short', [('big', 'KINEMA', ''), ('small', 'ролик из одной фразы', ''), ('dash', '', ''),
                                     ('row', 'настроим за тебя', '✓'), ('row', 'один раз', '✓'), ('dash', '', ''),
                                     ('mid', 'ДАЛЬШЕ —', ''), ('mid', 'СКОЛЬКО ХОЧЕШЬ', '')])
    receipt_normal('receipt_like', [('big', 'СПАСИБО', ''), ('small', 'что досмотрел', ''), ('dash', '', ''),
                                    ('row', 'лайк', '✓'), ('row', 'подписка', '✓'), ('dash', '', ''),
                                    ('mid', 'ИТОГО:', ''), ('mid', 'ТЫ КРАСАВА', '')])


# ----------------------------------------------------------------------------- monitor: one phrase -> a reel (new look)
PROMPT = 'ролик про то, как выглядел бы город через 100 лет'
STEPS = ['Сценарий', 'Голос', '3D', 'Субтитры']


def mon2():
    """Chat-like: the phrase in a bubble, then four step cards slide in one per word, the 9:16 preview on the right."""
    W, H = 1600, 900
    for st in range(-1, len(STEPS) + 1):
        for typed in ([0.0, 0.35, 0.7, 1.0] if st == -1 else [1.0]):
            im = Image.new('RGB', (W, H), (14, 16, 22))
            d = ImageDraw.Draw(im)
            d.rectangle([0, 0, 380, H], fill=(22, 24, 32))
            d.text((40, 60), 'KINEMA', font=font('b', 46), fill=ACC)
            for j, t in enumerate(('Новый ролик', 'Мои ролики', 'Стили', 'Голос')):
                d.rounded_rectangle([30, 150 + j * 80, 350, 210 + j * 80], 16, fill=(40, 44, 58) if j == 0 else (22, 24, 32))
                d.text((60, 180 + j * 80), t, font=font('r', 28), fill=TXT if j == 0 else DIM, anchor='lm')
            s = PROMPT[:int(round(len(PROMPT) * typed))]
            if st == -1:
                d.rounded_rectangle([430, 760, W - 50, 850], 45, fill=CARD, outline=ACC, width=4)
                d.text((470, 805), (s or 'Напиши одну фразу…') + ('|' if s else ''), font=font('r', 32),
                       fill=TXT if s else DIM, anchor='lm')
            else:
                tw = d.textlength(PROMPT, font=font('r', 30))
                d.rounded_rectangle([W - 90 - tw - 60, 60, W - 60, 140], 34, fill=(60, 66, 92))
                d.text((W - 90 - tw - 30, 100), PROMPT, font=font('r', 30), fill=TXT, anchor='lm')
                for k, name in enumerate(STEPS):
                    if k >= st + 1 and st < len(STEPS):
                        break
                    y = 190 + k * 120
                    done = k < st
                    d.rounded_rectangle([430, y, 1010, y + 100], 22, fill=CARD)
                    d.ellipse([460, y + 22, 516, y + 78], fill=OK if done else (70, 74, 90))
                    if done:
                        d.line([(474, y + 51), (486, y + 63), (505, y + 37)], fill=BG, width=7)
                    d.text((545, y + 50), name, font=font('b', 38), fill=TXT if done else DIM, anchor='lm')
                    d.text((990, y + 50), 'готово' if done else '…', font=font('r', 28), fill=OK if done else DIM, anchor='rm')
                d.rounded_rectangle([1090, 180, 1500, 860], 26, fill=(8, 8, 10))
                if st >= len(STEPS):
                    thumb(d, (1105, 195, 1485, 845), 44)
                    d.ellipse([1255, 480, 1335, 560], fill=(255, 255, 255))
                    d.polygon([(1283, 498), (1283, 542), (1317, 520)], fill=BG)
                    d.rounded_rectangle([430, 700, 900, 760], 30, fill=OK)
                    d.text((665, 730), 'Ролик готов ✓', font=font('b', 32), fill=BG, anchor='mm')
                else:
                    d.rounded_rectangle([1150, 510, 1440, 526], 8, fill=(60, 62, 72))
                    d.rounded_rectangle([1150, 510, 1150 + max(16, 290 * st / len(STEPS)), 526], 8, fill=ACC)
            save(im, ('mon2_type%d' % int(typed * 100)) if st == -1 else ('mon2_build%d' % st))


# ----------------------------------------------------------------------------- monitor: topics
TOPICS = [('Факты', (255, 168, 96)), ('Истории', (120, 176, 255)), ('Юмор', (255, 214, 92)),
          ('Реклама своего дела', (110, 220, 200)), ('Лайфхаки', (220, 140, 110)), ('Обзоры', (196, 140, 255)),
          ('Новости', (90, 150, 220)), ('Мотивация', (255, 120, 140)), ('Кулинария', (240, 160, 90)),
          ('Спорт', (120, 210, 150)), ('Игры', (170, 120, 255)), ('Путешествия', (90, 200, 230))]


def mon_topics():
    """Tiles of topics; frames 0..4: none, then Факты, Истории, Юмор, Реклама своего дела picked one by one."""
    W, H = 1600, 900
    for sel in range(5):
        im = Image.new('RGB', (W, H), BG)
        d = ImageDraw.Draw(im)
        d.text((80, 50), 'Тема ролика', font=font('b', 50), fill=TXT)
        d.text((W - 80, 75), 'любая', font=font('b', 34), fill=ACC, anchor='rm')
        for k, (name, col) in enumerate(TOPICS):
            c, r = k % 4, k // 4
            x, y = 80 + c * 370, 150 + r * 245
            on = k < sel
            d.rounded_rectangle([x, y, x + 340, y + 215], 22, fill=col if (on or sel == 0) else tuple(int(v * 0.45) for v in col),
                                outline=ACC if on else None, width=8)
            d.rounded_rectangle([x, y + 145, x + 340, y + 215], 22, fill=(0, 0, 0))
            fs = 34 if len(name) < 12 else 26
            d.text((x + 24, y + 180), name, font=font('b', fs), fill=TXT, anchor='lm')
            if on:
                d.ellipse([x + 270, y + 16, x + 324, y + 70], fill=OK)
                d.line([(x + 283, y + 44), (x + 294, y + 55), (x + 312, y + 31)], fill=BG, width=7)
        save(im, 'mon_topics%d' % sel)


# ----------------------------------------------------------------------------- phone: «Ролик готов»
def phone_ready():
    W, H = 720, 1560
    for n in range(2):
        im = Image.new('RGB', (W, H), (40, 30, 26))
        d = ImageDraw.Draw(im)
        for yy in range(H):                                  # warm evening wallpaper
            t = yy / H
            d.line([(0, yy), (W, yy)], fill=(int(70 + 120 * t), int(52 + 60 * t), int(64 + 20 * t)))
        d.text((W / 2, 200), '18:42', font=font('b', 130), fill=TXT, anchor='mm')
        d.text((W / 2, 300), 'суббота, 28 ноября', font=font('r', 34), fill=(230, 224, 220), anchor='mm')
        if n:
            y = 420
            d.rounded_rectangle([30, y, W - 30, y + 250], 38, fill=(250, 248, 244))
            d.rounded_rectangle([56, y + 30, 136, y + 110], 20, fill=ACC)
            d.text((96, y + 70), '▶', font=font('b', 40), fill=BG, anchor='mm')
            d.text((160, y + 48), 'KINEMA', font=font('b', 30), fill=(90, 90, 100), anchor='lm')
            d.text((W - 60, y + 48), 'сейчас', font=font('r', 26), fill=(120, 120, 130), anchor='rm')
            d.text((160, y + 100), 'Ролик готов ✓', font=font('b', 40), fill=(20, 20, 24), anchor='lm')
            d.text((160, y + 150), 'сценарий · голос · 3D · субтитры', font=font('r', 25), fill=(70, 70, 80), anchor='lm')
            d.text((160, y + 198), 'нажми, чтобы посмотреть', font=font('r', 25), fill=(120, 120, 130), anchor='lm')
        save(im, 'phone_ready%d' % n)


# ----------------------------------------------------------------------------- phones: three vertical feeds (overlays)
def phone_feeds():
    """Three generic vertical-feed overlays (RGBA) over the same reel, no real logos: the platform names come as chips
    in the storyboard on their words."""
    W, H = 720, 1560
    looks = [dict(acc=(255, 60, 92), tabs=('Подписки', 'Для вас'), bar=(255, 255, 255)),
             dict(acc=(255, 40, 40), tabs=('Главная', 'Короткие'), bar=(255, 40, 40)),
             dict(acc=(80, 140, 255), tabs=('Клипы', 'Рекомендации'), bar=(80, 140, 255))]
    for i, L in enumerate(looks):
        im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        sh = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        g = ImageDraw.Draw(sh)
        g.rectangle([0, 0, W, 220], fill=(0, 0, 0, 80))
        g.rectangle([0, 1200, W, H], fill=(0, 0, 0, 120))
        im = Image.alpha_composite(im, sh)
        d = ImageDraw.Draw(im)
        d.text((260, 140), L['tabs'][0], font=font('b', 30), fill=(255, 255, 255, 170), anchor='mm')
        d.text((480, 140), L['tabs'][1], font=font('b', 32), fill=(255, 255, 255, 255), anchor='mm')
        d.rounded_rectangle([440, 170, 520, 176], 3, fill=L['bar'] + (255,))
        x = W - 72
        for j in range(4):
            cy = 760 + j * 130
            d.ellipse([x - 40, cy - 40, x + 40, cy + 40], fill=(20, 20, 26, 150))
            if j == 0:
                K.heart(d, x, cy - 4, 28, L['acc'] + (255,))
            elif j == 1:
                d.rounded_rectangle([x - 22, cy - 18, x + 22, cy + 14], 10, fill=(255, 255, 255, 235))
            elif j == 2:
                d.polygon([(x + 22, cy), (x - 4, cy - 22), (x - 4, cy - 8), (x - 24, cy - 8), (x - 24, cy + 8), (x - 4, cy + 8),
                           (x - 4, cy + 22)], fill=(255, 255, 255, 235))
            else:
                d.ellipse([x - 20, cy - 20, x + 20, cy + 20], outline=(255, 255, 255, 235), width=6)
        d.text((40, 1330), '@aipollon', font=font('b', 34), fill=(255, 255, 255, 255))
        d.text((40, 1382), 'ролик из одной фразы', font=font('r', 29), fill=(255, 255, 255, 240))
        d.rectangle([0, 1528, W, 1534], fill=(255, 255, 255, 70))
        d.rectangle([0, 1528, int(W * 0.45), 1534], fill=L['bar'] + (230,))
        im.save(os.path.join(OUT, 'phone_feed%d.png' % i))


# ----------------------------------------------------------------------------- phone: comment «чек»
def phone_check():
    W, H = 720, 1560
    word = 'чек'
    for typed in range(len(word) + 2):                       # 0..3 letters, the last frame lights the send button
        im = Image.new('RGB', (W, H), BG)
        d = ImageDraw.Draw(im)
        thumb(d, (0, 0, W, 900), 61)
        d.rounded_rectangle([0, 860, W, H], 40, fill=(28, 29, 36))
        d.text((W / 2, 910), 'Комментарии', font=font('b', 32), fill=TXT, anchor='mm')
        d.text((W / 2, 1150), 'Напиши первым', font=font('r', 30), fill=DIM, anchor='mm')
        n = min(typed, len(word))
        d.rounded_rectangle([30, 1420, W - 140, 1510], 45, fill=(48, 50, 60), outline=ACC if n else None, width=3)
        d.text((70, 1465), word[:n] + ('|' if typed <= len(word) else ''), font=font('b', 36), fill=TXT, anchor='lm')
        d.ellipse([W - 120, 1420, W - 30, 1510], fill=ACC if typed > len(word) else (60, 62, 72))
        d.polygon([(W - 92, 1445), (W - 92, 1485), (W - 52, 1465)], fill=BG)
        save(im, 'phone_check%d' % typed)


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    K.mon_edit()
    receipts()
    mon2()
    mon_topics()
    phone_ready()
    phone_feeds()
    phone_check()
    print('UI ->', OUT, len(os.listdir(OUT)), 'files')
