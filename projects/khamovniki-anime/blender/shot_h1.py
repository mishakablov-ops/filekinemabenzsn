import sys, math, random
sys.path.insert(0, '/home/user/filekinemabenzsn/projects/khamovniki-anime/blender')
import anime_kit as K
out, scale = sys.argv[-2], float(sys.argv[-1])
K.reset(); K.setup(int(1080*scale), int(1920*scale), samples=16)
K.sky(top='#141a4a', mid='#33307a', horizon='#8a5aa8', strength=1.3)
K.sun(1.6, rot=(math.radians(60), 0, math.radians(160)), col='#9fb4ff')
G = 0.0
K.box((80, 30, 0.1), (0, 5, -0.05), K.toon('Path', '#6f6a78', shade='#45405a'), outline=False)
K.box((200, 200, 0.1), (0, 110, -0.08), K.toon('GrassN', '#2c4a3e', shade='#1a2e2a'), outline=False)
# пруд
K.box((140, 50, 0.02), (0, 45, 0.0), K.flat('Water', '#1c2c5c', 1.0), outline=False)
K.box((3, 40, 0.03), (8, 45, 0.01), K.flat('MoonRef', '#f7e9b8', 0.9), outline=False)
for k in range(12):
    K.box((rng_w := 0.6 + (k % 3) * 0.4, 0.2, 0.03), (8 + (k % 5 - 2) * 0.7, 26 + k * 3, 0.015), K.flat('MoonRef2', '#fff2c8', 1.0), outline=False)
# луна и звёзды
K.sphere(9, (60, 330, 160), K.flat('Moon', '#fff3cc', 1.4), outline=False)
rng = random.Random(2)
for i in range(120):
    K.sphere(rng.uniform(0.4, 1.0), (rng.uniform(-260, 260), 420, rng.uniform(60, 330)), K.flat('Star', '#ffffff', 1.5), outline=False, segs=6, rings=4)
# монастырь (обобщённо): стена с башнями, собор с пятью главами, колокольня
red = K.toon('Brick', '#c45a48', shade='#7a3242', hi='#f08a70', steps=(0.35,))
white = K.toon('WhiteW', '#f4efe6', shade='#9a94b8', hi='#ffffff', steps=(0.35,))
gold = K.toon('Gold', '#f2c14e', shade='#a0702a', hi='#fff2b0', steps=(0.4,))
Y = 95
K.box((120, 2, 9), (0, Y, 4.5), red, thick=0.08)
for x in range(-58, 60, 3):
    K.box((1.4, 2.2, 1.2), (x, Y, 9.6), red, thick=0.05)
for x in (-60, -30, 30, 60):
    K.cyl(4, 16, (x, Y, 8), red, thick=0.08, verts=8)
    K.cyl(4.6, 1.2, (x, Y, 16.4), white, thick=0.06, verts=8)
    K.cyl(4.4, 7, (x, Y, 20.5), K.toon('RoofG', '#3f7a5a', shade='#244a3a'), r2=0.3, thick=0.06, verts=8)
def dome(x, y, z, r, m):
    K.cyl(r * 0.7, r * 1.2, (x, y, z - r * 0.4), white, thick=0.05, verts=16)
    K.sphere(r, (x, y, z + r * 0.4), m, scale=(1, 1, 1.15), thick=0.05)
    K.cyl(r * 0.45, r * 1.4, (x, y, z + r * 1.6), m, r2=0.02, thick=0.04, verts=16)
    K.box((0.25, 0.25, r * 1.3), (x, y, z + r * 2.7), gold, outline=False)
    K.box((r * 0.8, 0.25, 0.22), (x, y, z + r * 2.9), gold, outline=False)
cy = Y + 25
K.box((26, 22, 20), (-12, cy, 10), white, thick=0.08)
for dx in range(5):
    K.box((1.2, 0.5, 6), (-23 + dx * 5.5, cy - 11.2, 11), K.toon('Win', '#1e2440', shade='#141830'), outline=False)
dome(-12, cy, 23, 4.2, gold)
for dx, dy in ((-7, -6), (7, -6), (-7, 6), (7, 6)):
    dome(-12 + dx, cy + dy, 21.5, 2.6, K.toon('Silver', '#b8c4d8', shade='#6d7898', hi='#ffffff'))
bx = 22
z = 0
for k, (w, h) in enumerate([(14, 14), (11, 11), (9, 10), (7.5, 9), (6, 8), (5, 7)]):
    K.cyl(w / 2, h, (bx, Y + 8, z + h / 2), white if k % 2 == 0 else red, thick=0.06, verts=8)
    K.cyl(w / 2 + 0.4, 0.6, (bx, Y + 8, z + h), white, thick=0.04, verts=8)
    z += h
dome(bx, Y + 8, z + 1.5, 2.4, gold)
for x, yy in ((-20, Y + 10), (15, Y + 6), (-40, Y + 5)):
    K.point((x, yy - 25, 6), energy=60000, col='#ffd7a0', r=3)
# деревья вдоль аллеи (силуэты)
for k in range(8):
    K.tree((-14 + k * 4 + (k % 2) * 1.5, 9 + (k % 3) * 2, 0), h=7, seed=k + 40)
# лавочка и фонарь
wood = K.toon('BenchW', '#8a5a3a', shade='#4a2e2a', hi='#c08a5a')
iron = K.toon('Iron', '#22242e')
for k in range(4):
    K.box((1.8, 0.1, 0.04), (0, -0.05 + k * 0.12, 0.45), wood, thick=0.006)
for k in range(3):
    K.box((1.8, 0.04, 0.1), (0, 0.42, 0.6 + k * 0.14), wood, rot=(0.15, 0, 0), thick=0.006)
for sx in (-0.8, 0.8):
    K.box((0.06, 0.5, 0.45), (sx, 0.15, 0.225), iron, thick=0.006)
    K.box((0.06, 0.06, 0.55), (sx, 0.44, 0.72), iron, thick=0.006)
K.cyl(0.07, 4.5, (1.6, 0.4, 2.25), iron, thick=0.01, verts=10)
K.sphere(0.25, (1.6, 0.4, 4.6), K.flat('LampN', '#ffe7a8', 2.5), outline=False)
K.point((1.6, 0.2, 4.2), energy=900, col='#ffd38a', r=0.4)
K.point((0.3, -2.2, 1.6), energy=60, col='#8fa0ff', r=1.0)
# неоновый киоск слева: делает ночь яркой
K.box((1.6, 1.4, 2.6), (-2.7, 1.2, 1.3), K.toon('Kiosk', '#2a2f55', shade='#1a1d3a'), thick=0.015)
K.box((1.5, 0.05, 1.1), (-2.7, 0.48, 1.5), K.flat('KioskWin', '#ffd9a0', 1.6), outline=False)
K.text('24/7 КОФЕ', 0.28, (-2.7, 0.46, 2.35), K.flat('Neon', '#ff4fb4', 4.0))
K.point((-2.4, -0.2, 2.2), energy=500, col='#ff5fc0', r=0.6)
K.point((-0.4, -1.6, 1.7), energy=160, col='#ffd9b0', r=0.8)
# урна
K.cyl(0.2, 0.6, (-1.15, 0.2, 0.3), iron, r2=0.17, thick=0.008)
# герой: сидит, опустошённый
K.person((0.0, 0.12, 0.03), heading=0.0, top='#ff8a2a', legs='#2b3350', pose='sit', expr='sad', name='Hero', h=1.78,
         arms={-1: ((-0.26, -0.12, 1.12), (-0.14, -0.38, 0.98)), 1: ((0.26, -0.12, 1.12), (0.14, -0.38, 0.98))})
# пустой кошелёк в руке
K.box((0.16, 0.03, 0.11), (0.0, -0.44, 0.58), K.toon('Wallet', '#3a2a24'), rot=(0.4, 0, 0), thick=0.005)
# чеки в воздухе и на земле
REC = K.receipts((0, -0.4, 2.2), n=55, spread=(1.7, 1.2, 1.8), seed=1)
rngg = random.Random(9)
mp = K.toon('Receipt', '#fbfaf5', shade='#b8bed0', steps=(0.3,))
for i in range(30):
    K.box((0.08, 0.16, 0.004), (rngg.uniform(-1.6, 1.6), rngg.uniform(-1.8, 0.8), 0.004), mp, rot=(0, 0, rngg.uniform(0, 3)), thick=0.002)
K.camera((0.35, -2.75, 1.05), (0.0, 1.0, 1.35), lens=26)
import bpy
bpy.context.scene.render.filepath = out
bpy.ops.render.render(write_still=True)
