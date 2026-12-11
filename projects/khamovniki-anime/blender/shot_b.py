import sys, math, random
sys.path.insert(0, '/home/user/filekinemabenzsn/projects/khamovniki-anime/blender')
import anime_kit as K
out, scale = sys.argv[-2], float(sys.argv[-1])
K.reset(); K.setup(int(1080*scale), int(1920*scale), samples=16)
K.sky(top='#f4e6d4', mid='#f4e6d4', horizon='#f4e6d4', strength=0.6)
K.sun(2.5, rot=(math.radians(60), 0, math.radians(-60)), col='#ffe7c2')
wood = K.toon('Wood', '#c98d5a', shade='#8a5639', hi='#e8b482')
K.box((12, 12, 0.1), (0, 2, -0.05), K.toon('Floor', '#b07a4e', shade='#7a4e33'), outline=False)
for k in range(14):
    K.box((12, 0.02, 0.005), (0, -4 + k * 0.6, 0.002), K.toon('FloorJ', '#8f5e3c'), outline=False)
K.box((12, 0.2, 4.2), (0, 3.8, 2.1), K.toon('WallB', '#e9dcc6', shade='#b8a58e'), thick=0.02)
K.box((0.2, 12, 4.2), (3.2, 2, 2.1), K.toon('WallR', '#2f5b48', shade='#1f3d32'), thick=0.02)
# окно слева на улицу
K.box((0.2, 12, 0.9), (-3.2, 2, 0.45), K.toon('WallL', '#e9dcc6'))
K.box((0.2, 12, 0.6), (-3.2, 2, 3.9), K.toon('WallL', '#e9dcc6'))
K.box((0.05, 12, 2.7), (-3.35, 2, 2.25), K.flat('Street', '#cfe6fb', 1.0), outline=False)
for k in range(5):
    K.box((0.25, 0.12, 2.7), (-3.15, -2 + k * 2.2, 2.25), K.toon('Frame', '#1d2a24'), thick=0.008)
for k, c in enumerate(['#f2d48a', '#f3c1c1', '#bfe3cf']):
    K.box((0.05, 3.5, 2.0), (-3.3, -1 + k * 3.8, 2.0), K.flat('Bld' + c, c, 1.0), outline=False)
# меню-доска
K.box((3.4, 0.08, 1.7), (-0.4, 3.68, 2.75), K.toon('Board', '#1f2e28', shade='#141e1a'), thick=0.015)
K.text('МЕНЮ', 0.22, (-0.4, 3.62, 3.35), K.flat('Chalk', '#fdf6e3', 1.0))
for k, t in enumerate(['РАФ НА КОКОСОВОМ', 'МАТЧА С ЗОЛОТОМ', 'ФЛЭТ УАЙТ ГРАНД', 'КРУАССАН ТРЮФЕЛЬ']):
    K.text(t, 0.13, (-0.4, 3.62, 3.0 - k * 0.27), K.flat('Chalk', '#fdf6e3', 1.0))
# полки с банками и стаканами
for k in range(3):
    K.box((1.6, 0.3, 0.05), (2.2, 3.5, 1.6 + k * 0.5), wood, thick=0.008)
    for j in range(5):
        K.cyl(0.07, 0.22, (1.6 + j * 0.3, 3.5, 1.74 + k * 0.5),
              K.toon('Jar' + str(j), ['#e8d2a8', '#3b2a20', '#e07a4a', '#ffffff', '#5a7a4a'][j]), thick=0.006)
# стойка
K.box((4.2, 0.8, 1.05), (-0.4, 2.0, 0.525), K.toon('CounterF', '#2f5b48', shade='#1f3d32', hi='#4f8a70'), thick=0.015)
K.box((4.4, 0.95, 0.08), (-0.4, 2.0, 1.09), K.toon('Marble', '#f6f3ee', shade='#c9c3d3'), thick=0.01)
K.box((0.7, 0.5, 0.55), (-1.6, 2.15, 1.4), K.toon('Machine', '#d9dde4', shade='#8c93a3', hi='#ffffff'), thick=0.01)
K.box((0.72, 0.52, 0.06), (-1.6, 2.15, 1.7), K.toon('MachTop', '#2a2a30'), thick=0.008)
K.cyl(0.16, 0.12, (0.9, 2.0, 1.19), K.toon('Glass', '#e8f2ff', shade='#a7b7d6'), thick=0.006)
K.box((0.32, 0.22, 0.3), (1.4, 2.0, 1.28), K.toon('Pastry', '#ffffff', shade='#c9d3e3'), thick=0.008)
for j in range(3):
    K.sphere(0.06, (1.32 + j * 0.08, 2.0, 1.2), K.toon('Crois', '#e0a050', shade='#a86a2c'), scale=(1.3, 0.8, 0.6), thick=0.004)
# светильники
for x in (-2.3, 1.5):
    K.cyl(0.006, 1.2, (x, 2.0, 3.6), K.toon('Cord', '#222222'), outline=False, verts=6)
    K.cyl(0.18, 0.22, (x, 2.0, 2.95), K.toon('Shade', '#e5b84a', shade='#a4802c'), r2=0.05, thick=0.008)
    K.sphere(0.06, (x, 2.0, 2.83), K.flat('Bulb', '#fff4c8', 2.0), outline=False)
    K.point((x, 2.0, 2.7), energy=120, col='#ffd99a')
K.point((0, -1.5, 2.8), energy=300, col='#fff1dc', r=1.0)
# растения
for p in ((2.6, 3.2), (-2.7, 3.2)):
    K.cyl(0.22, 0.45, (p[0], p[1], 0.22), K.toon('Pot', '#d6d2cc'), r2=0.17, thick=0.01)
    for j in range(6):
        K.sphere(0.25, (p[0] + random.Random(j).uniform(-0.2, 0.2), p[1], 0.75 + j * 0.12),
                 K.toon('Leaf', '#7cc35e', shade='#3d7a4a'), scale=(1, 0.6, 0.7), thick=0.01)
# бариста-сенсей
K.person((-0.5, 2.6, 0), heading=0.0, top='#f2efe8', legs='#1d1d22', hair='#3a3a48', expr='serious', name='Barista',
         arms={-1: ((-0.25, -0.05, 1.12), (-0.12, -0.3, 1.15)), 1: ((0.25, -0.05, 1.12), (0.12, -0.3, 1.18))})
K.box((0.36, 0.05, 0.55), (-0.5, 2.36, 1.12), K.toon('Apron', '#2f5b48'), thick=0.008)
# посетители у окна
K.box((0.7, 0.7, 0.04), (-2.4, 0.2, 0.75), wood, thick=0.008)
K.cyl(0.04, 0.75, (-2.4, 0.2, 0.37), K.toon('Leg', '#222222'), thick=0.006)
K.person((-2.4, -0.25, 0), heading=math.pi, top='#9fb7d9', girl=True, hair_style='long', hair='#e6c27a', name='C1',
         arms={-1: ((-0.25, 0.1, 1.1), (-0.12, 0.3, 1.25)), 1: ((0.25, 0.1, 1.1), (0.1, 0.3, 1.25))})
K.person((-2.6, 0.75, 0), heading=0.3, top='#3c5a46', hair='#6b4630', name='C2')
# герой с кофе, шок
K.person((0.45, 0.2, 0), heading=-0.15, top='#ff8a2a', legs='#2b3350', expr='shock', name='Hero',
         arms={1: ((0.27, -0.1, 1.15), (0.16, -0.32, 1.33)), -1: ((-0.24, 0.0, 1.12), (-0.27, -0.05, 0.86))})
cupx, cupy, cupz = 0.45 + 0.16 * math.cos(-0.15) + 0.32 * math.sin(-0.15) * 0, 0.2 - 0.34, 1.42
K.cyl(0.045, 0.16, (0.62, -0.13, 1.42), K.toon('Cup', '#ffffff', shade='#c9d3e3'), r2=0.055, thick=0.006)
K.cyl(0.058, 0.025, (0.62, -0.13, 1.51), K.toon('Lid', '#3b2a20'), thick=0.004)
K.cyl(0.05, 0.05, (0.62, -0.13, 1.41), K.toon('Sleeve', '#c98d5a'), r2=0.054, thick=0.004)
K.camera((0.35, -1.9, 1.5), (0.0, 2.0, 1.75), lens=30)
import bpy
bpy.context.scene.render.filepath = out
bpy.ops.render.render(write_still=True)
