"""Обложка v2: кадр-фон + крупный заголовок внутри зоны 3:4 (y 240…1680), чтобы читался и в сетке профиля.
python cover2.py BG.jpg OUT.jpg"""
import sys, os
from PIL import Image, ImageDraw, ImageEnhance
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comp2 as C

bg = Image.open(sys.argv[1]).convert('RGBA').resize((C.W, C.H))
im = C.post(bg, '6c') if len(sys.argv) < 4 else bg
im = ImageEnhance.Contrast(im).enhance(1.05)
d = ImageDraw.Draw(im)
fp = C.F(C.FB, 112)
lines = ['СЫН ЛИТВИНА', 'ИДЁТ В САДИК']
y = 300
for i, ln in enumerate(lines):
    tw = d.textlength(ln, font=fp)
    x = (C.W - tw) / 2
    fill = C.ORANGE if i == 0 else (255, 255, 255)
    txt = (255, 255, 255) if i == 0 else C.INK
    d.rounded_rectangle((x - 30, y - 6, x + tw + 30, y + 132), 24, fill=fill + (255,), outline=C.INK + (255,), width=8)
    d.text((x, y), ln, font=fp, fill=txt + (255,), stroke_width=7 if i == 0 else 0, stroke_fill=C.INK + (255,))
    y += 156
fs = C.F(C.FB, 66)
s = 'КТО ДАЛ ПРАВО?!'
tw = d.textlength(s, font=fs)
d.text(((C.W - tw) / 2, 1720), s, font=fs, fill=(255, 255, 255, 255), stroke_width=10, stroke_fill=C.INK + (255,))
im.convert('RGB').save(sys.argv[2], quality=93)
