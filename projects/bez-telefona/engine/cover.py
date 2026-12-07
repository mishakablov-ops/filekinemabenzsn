import sys
from PIL import Image, ImageDraw, ImageFont
src, out = sys.argv[1], sys.argv[2]
F = "/home/user/algorithm-for-aipollon/pixcine/engine/public/fonts/PxPlus_IBM_VGA_8x16.ttf"
im = Image.open(src).convert("RGB")
W, H = im.size
d = ImageDraw.Draw(im)
# dark gradient behind the title
grad = Image.new("L", (1, 700))
for y in range(700):
    grad.putpixel((0, y), int(200 * (1 - y / 700) ** 1.4))
im.paste((8, 8, 12), (0, 0, W, 700), grad.resize((W, 700)))
d = ImageDraw.Draw(im)

def text(y, s, size, fill, stroke=8):
    f = ImageFont.truetype(F, size)
    w = d.textlength(s, font=f)
    d.text(((W - w) / 2, y), s, font=f, fill=fill, stroke_width=stroke, stroke_fill=(0, 0, 0))
text(150, "НЕДЕЛЯ", 150, (242, 239, 230))
text(320, "БЕЗ ТЕЛЕФОНА", 112, (255, 210, 58))
# badge
f = ImageFont.truetype(F, 54)
s = "ДЕНЬ 7: НОВЫЙ БРО"
w = d.textlength(s, font=f)
x0, y0 = (W - w) / 2 - 34, 510
d.rectangle([x0 - 8, y0 - 8, x0 + w + 76, y0 + 100], fill=(0, 0, 0))
d.rectangle([x0, y0, x0 + w + 68, y0 + 92], fill=(58, 160, 74))
d.text((x0 + 34, y0 + 14), s, font=f, fill=(255, 255, 255), stroke_width=4, stroke_fill=(0, 0, 0))
im.save(out, quality=92)
