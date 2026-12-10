import sys, math, random
sys.path.insert(0, '/home/user/filekinemabenzsn/projects/khamovniki-anime/blender')
import anime_kit as K
out, scale = sys.argv[-2], float(sys.argv[-1])
K.reset(); K.setup(int(1080*scale), int(1920*scale), samples=16)
K.sky()
K.sun(3.0, rot=(math.radians(52), 0, math.radians(-30)))
G = 0.15
# улица: фасады вдоль X, фасад смотрит в -Y, линия фасада y=0. Повернём особняки: используем mansion с face и поворот сцены
# проще: строим своё — витрина агентства
mw = K.toon('WallAg', '#e8dcc8', shade='#b5a48c')
K.box((60, 0.4, 0.15), (0, -6, 0.075), K.toon('Tile', '#c9c3bb', shade='#8f8c97'), outline=False)
K.box((60, 12, 0.15), (0, -6, 0.075), K.toon('Tile', '#c9c3bb', shade='#8f8c97'), outline=False)
for k in range(40):
    K.box((0.03, 12, 0.01), (-24 + k * 1.2, -6, G + 0.003), K.toon('TileJ', '#b3ada6'), outline=False)
K.box((60, 8, 0.1), (0, -16, -0.05), K.toon('Asphalt', '#5b5f6e', shade='#3b3e4d'), outline=False)
K.box((60, 6, 0.15), (0, -23, 0.075), K.toon('Tile', '#c9c3bb', shade='#8f8c97'), outline=False)
K.box((60, 0.25, 0.17), (0, -12.1, 0.085), K.toon('Curb', '#e2ded6'), thick=0.01)
# фасад агентства: комната внутри (y 0..3.5), камера внутри смотрит на улицу через стекло
mt = K.toon('FrameA', '#1d1d27')
K.box((7, 0.4, 8.0), (0, 0.0, G + 3.0 + 4.0), mw, thick=0.03)       # стена над витриной
K.box((0.6, 0.4, 3.0), (-3.2, 0.0, G + 1.5), mw, thick=0.02)
K.box((0.6, 0.4, 3.0), (3.2, 0.0, G + 1.5), mw, thick=0.02)
K.box((7, 4, 0.1), (0, 2.0, G + 0.05), K.toon('FloorIn', '#d9cbb5', shade='#a99a85'), outline=False)
K.box((7, 4, 0.1), (0, 2.0, G + 3.05), K.toon('Ceil', '#f3ede3', shade='#c4bcb0'), outline=False)
for x in (-0.72, 0.72):
    K.box((0.12, 0.14, 3.0), (x, 0.0, G + 1.5), mt, thick=0.008)
K.box((6.0, 0.14, 0.14), (0, 0.0, G + 2.95), mt, thick=0.008)
K.box((6.0, 0.25, 0.3), (0, 0.0, G + 0.15), mt, thick=0.008)
# блики стекла (аниме-штрихи)
mshine = K.flat('Shine', '#ffffff', 1.0)
for x, w in ((-0.5, 0.05), (-0.42, 0.02), (0.55, 0.035)):
    K.box((w, 0.01, 0.7), (x, 0.03, G + 2.3), mshine, rot=(0, 0.55, 0), outline=False)
# объявления на боковых стёклах, лицом внутрь
mp = K.toon('Card', '#ffffff', shade='#d6dbe6')
rng = random.Random(4)
for i, (x, z) in enumerate([(-1.2, 2.2), (1.2, 2.2), (-1.2, 1.2), (1.2, 1.2)]):
    K.box((0.8, 0.03, 0.9), (x, 0.06, G + z), mp, thick=0.006)
    K.box((0.68, 0.035, 0.36), (x, 0.08, G + z + 0.19), K.flat('Photo' + str(i), rng.choice(['#9ccbe8', '#bfe3cf', '#f2d48a']), 1.0), outline=False)
    K.box((0.4, 0.04, 0.2), (x, 0.085, G + z + 0.12), K.flat('House', '#f3c1c1', 1.0), outline=False)
    K.text('ОСТОЖЕНКА', 0.07, (x, 0.09, G + z - 0.1), K.flat('Ink', '#1d1d27', 1.0), rot=(math.pi / 2, 0, math.pi))
    K.text('3 МЛН / м²', 0.1, (x, 0.09, G + z - 0.28), K.flat('Red', '#d8283a', 1.0), rot=(math.pi / 2, 0, math.pi))
K.box((0.4, 0.03, 0.42), (0.5, 0.06, G + 1.25), mp, thick=0.004)
K.box((0.34, 0.035, 0.16), (0.5, 0.075, G + 1.35), K.flat('Photo9', '#9ccbe8', 1.0), outline=False)
K.text('ОСТОЖЕНКА', 0.035, (0.5, 0.08, G + 1.21), K.flat('Ink', '#1d1d27', 1.0), rot=(math.pi / 2, 0, math.pi))
K.text('3 МЛН / м²', 0.05, (0.5, 0.08, G + 1.12), K.flat('Red', '#d8283a', 1.0), rot=(math.pi / 2, 0, math.pi))
K.point((0, 2.5, G + 2.8), energy=250, col='#fff1dc', r=1.0)
K.point((0, -1.5, G + 2.0), energy=150, col='#fff8ee', r=1.0)
# соседние особняки
for k, (x, c) in enumerate([(-7.5, '#bfe3cf'), (0, '#f3c1c1'), (-15, '#f2d48a'), (7.5, '#cfe0f5'), (15, '#f6e3b4')]):
    K.box((8, 8, 12), (x, -25.0, G + 6), K.toon('W' + c, c), thick=0.03)
    for fz in range(3):
        for wx in (-2.4, 0, 2.4):
            K.box((1.25, 0.12, 1.9), (x + wx, -20.98, G + 1.8 + fz * 3.6), K.toon('Trim', '#fbf6ec'), thick=0.01)
            K.box((1.0, 0.14, 1.65), (x + wx, -20.97, G + 1.8 + fz * 3.6), K.toon('Glass', '#3d5f8f', shade='#263d63', hi='#cfe6ff', steps=(0.5,)), outline=False)
for k in range(4):
    K.tree((-9.5 + k * 7, -10.5, G), h=6, seed=k)
K.gelik((-4, -13.3, 0), heading=0, col='#141418')
K.sedan((3.5, -13.3, 0), heading=0, col='#e9edf3')
for k in range(5):
    K.person((-5 + k * 2.4 + rng.uniform(-0.4, 0.4), -2.4 - rng.uniform(0, 2), G), heading=rng.choice([math.pi/2, -math.pi/2]),
             top=rng.choice(['#e8e1d5', '#2a2f45', '#c8a27a', '#f0b6c8']), girl=k % 2 == 0,
             hair_style='long' if k % 2 == 0 else 'spiky', hair=rng.choice(['#1f2238', '#6b4630', '#e6c27a']),
             pose='walk', name=f'W{k}')
# герой прилип к витрине: лицом к стеклу (+Y), руки на стекле
K.person((0.05, -0.17, G), heading=math.pi, top='#ff8a2a', legs='#2b3350', expr='shock', name='Hero', h=1.78,
         arms={-1: ((-0.33, -0.1, 1.3), (-0.26, -0.2, 1.6)), 1: ((0.33, -0.1, 1.3), (0.26, -0.2, 1.6))})
K.camera((0.15, 1.7, 1.72), (0.02, -1.0, 1.6), lens=24)
import bpy
bpy.context.scene.render.filepath = out
bpy.ops.render.render(write_still=True)
