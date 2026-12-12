"""Обложка v1a: крупно Эльдар после снятых очков, линии, титр-завязка сверху и реплика мема пузырём."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageDraw, ImageFilter
import comp as C
src, out = sys.argv[1], sys.argv[2]
img = C.zoom(C.shot_img(src, 's6', 84), 1.45, 0.5, 0.5)
C.speedlines(img, C.W / 2, C.H * 0.5, r0=560, n=110, seed=3, a=0.8)
d = ImageDraw.Draw(img)
# затемнение сверху и снизу под титры
grad = Image.new('L', (1, C.H))
for y in range(C.H):
    grad.putpixel((0, y), int(170 * max(0, 1 - y / 620) + 150 * max(0, (y - 1250) / 670)))
img.alpha_composite(Image.merge('RGBA', [Image.new('L', (C.W, C.H), 10)] * 3 + [grad.resize((C.W, C.H))]))
C.punch(img, 'ЗАНЯЛ ДРУГУ\n40 000 ₽', y=170, t=1, t0=0, size=104)
# пузырь-реплика
b = Image.new('RGBA', (960, 330), (0, 0, 0, 0))
bd = ImageDraw.Draw(b)
bd.rounded_rectangle((0, 0, 959, 280), 50, fill=(255, 255, 255, 255), outline=C.INK + (255,), width=9)
bd.polygon([(600, 272), (700, 272), (560, 330)], fill=(255, 255, 255, 255), outline=C.INK + (255,))
bd.line((600, 272, 700, 272), fill=(255, 255, 255, 255), width=12)
f = C.F(C.FB, 86)
for i, ln in enumerate(['А*УЕТЬ ТЫ НЕ В ТЕМУ,', 'БРААААТ']):
    tw = bd.textlength(ln, font=C.F(C.FB, 76 if i == 0 else 96))
    bd.text(((960 - tw) / 2, 30 + i * 110), ln, font=C.F(C.FB, 76 if i == 0 else 96), fill=C.RED + (255,))
b = b.rotate(180, expand=False).rotate(180)  # без поворота, место для варианта
img.alpha_composite(b.rotate(-3, resample=Image.BICUBIC, expand=True), (40, 1260))
C.punch(img, 'ЭЛЬДАРХАНЫ ПОЙМУТ', y=1590, t=1, t0=0, size=62)
img.convert('RGB').save(out, quality=94)
