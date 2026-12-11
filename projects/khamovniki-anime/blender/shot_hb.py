import sys, math, random
import time; T0=time.time()
sys.path.insert(0, '/home/user/filekinemabenzsn/projects/khamovniki-anime/blender')
import anime_kit as K
out, scale = sys.argv[-2], float(sys.argv[-1])
K.reset()
K.setup(int(1080*scale), int(1920*scale), samples=16)
K.sky()
K.sun(3.2, rot=(math.radians(55), 0, math.radians(-140)))
xr = K.street()
G = 0.15
# левая сторона: особняки Остоженки
cols = ['#f2d48a', '#bfe3cf', '#f3c1c1', '#cfe0f5', '#f6e3b4', '#e8c8a8', '#d8e8c0']
shops = {1: ('КОФЕ', '#2b4a3a', '#2f6b4f'), 3: ('БУТИК', '#1d1d27', '#7a2840'), 5: ('ЦВЕТЫ', '#b0476a', '#f2a6bd'),
         7: ('АПТЕКА', '#2f8f5a', None), 9: ('ГАЛЕРЕЯ', '#3b3a5c', '#c9a24a')}
y = -12
i = 0
while y < 150:
    w = random.Random(i).choice([10, 12, 14])
    K.mansion(-3.0, y, y + w - 0.2, floors=random.Random(i+7).choice([2, 3, 3]), col=cols[i % len(cols)], face=1,
              shop=shops.get(i), seed=i)
    y += w; i += 1
# правая сторона
y = -12; j = 0
while y < 150:
    w = random.Random(j+50).choice([12, 14, 16])
    K.mansion(xr + 4.0, y, y + w - 0.2, floors=random.Random(j+9).choice([3, 4]), col=cols[(j+3) % len(cols)],
              face=-1, shop=shops.get(j+2) if j % 2 else None, seed=j+30)
    y += w; j += 1
K.glass_tower(-25, 175, 22, 22, 95)
K.glass_tower(30, 200, 18, 18, 75, col='#b5d3ef')
for k, (cx, cy, cz, s) in enumerate([(-40, 260, 70, 30), (35, 300, 95, 40), (0, 340, 130, 45), (-80, 320, 40, 25)]):
    K.cloud((cx, cy, cz), s, seed=k)
# деревья и фонари
for k in range(9):
    K.tree((1.0, 7 + k * 11, G), h=6.5, seed=k)
    K.lamp((1.25, 2 + k * 11, G), face=1)
    K.tree((xr + 1.2, 3 + k * 11, G), h=6.0, seed=k+20)
# машины у бордюра и на дороге
K.gelik((2.75, 3.5, 0), heading=math.pi/2)
K.sedan((2.75, 10.5, 0), heading=math.pi/2, col='#e9edf3')
K.gelik((2.75, 17.5, 0), heading=math.pi/2, col='#f1f3f6', name='G2')
K.sedan((2.75, 24.5, 0), heading=math.pi/2, col='#24304f')
K.gelik((7.6, 14, 0), heading=-math.pi/2, col='#141418', name='G3')
K.sedan((5.0, 30, 0), heading=math.pi/2, col='#8c1d2b', name='S3')
K.gelik((xr - 1.1, 8, 0), heading=-math.pi/2, col='#2d2d35', name='G4')
# прохожие
rng = random.Random(3)
tops = ['#e8e1d5', '#2a2f45', '#c8a27a', '#9fb7d9', '#f0b6c8', '#3c5a46', '#d9d9df', '#5a4a6a']
hairs = ['#1f2238', '#6b4630', '#e6c27a', '#2b1d18', '#b04a3a', '#3a3a48']
for k in range(16):
    yy = 3 + k * 2.6 + rng.uniform(-0.6, 0.6)
    xx = rng.uniform(-2.2, 0.2)
    girl = rng.random() < 0.5
    K.person((xx, yy, G), heading=rng.choice([0, math.pi]) + rng.uniform(-0.3, 0.3), top=rng.choice(tops),
             legs='skirt' if girl and rng.random() < 0.5 else rng.choice(['#2d3550', '#1d1d22', '#cfc6b6']),
             hair=rng.choice(hairs), girl=girl, hair_style='long' if girl else 'spiky', pose='walk',
             h=rng.uniform(1.62, 1.86), name=f'P{k}', bag=rng.choice([None, None, '#c98a4a', '#1d1d22']))
for k in range(8):
    K.person((xr + rng.uniform(1.5, 3.5), 4 + k * 4, G), heading=rng.choice([0, math.pi]), top=rng.choice(tops),
             hair=rng.choice(hairs), girl=k % 2 == 0, hair_style='long' if k % 2 == 0 else 'spiky', pose='walk',
             name=f'R{k}')
# шпиц в пуховике + хозяйка
K.spitz((-0.6, -1.6, G), heading=0.2)
K.person((-0.25, -0.75, G), heading=0.1, top='#f3e6d8', legs='skirt', girl=True, hair_style='long', hair='#e6c27a',
         pose='walk', stride=0.2, name='Owner', bag='#c98a4a',
         arms={-1: ((-0.26, -0.08, 1.12), (-0.3, -0.25, 0.92)), 1: None} if False else None)
import bpy
from mathutils import Vector
cu = bpy.data.curves.new('Leash', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 0.006
sp = cu.splines.new('BEZIER'); sp.bezier_points.add(1)
p0, p1 = Vector((-0.5, -1.0, G + 0.86)), Vector((-0.6, -1.85, G + 0.42))
sp.bezier_points[0].co = p0; sp.bezier_points[1].co = p1
for bp in sp.bezier_points: bp.handle_left_type = bp.handle_right_type = 'AUTO'
lo = bpy.data.objects.new('Leash', cu); bpy.context.scene.collection.objects.link(lo); cu.materials.append(K.toon('LeashM', '#d8283a'))
K.camera((-0.25, -2.75, 0.3), (-0.62, 0.5, 1.05), lens=22)
import bpy, time; print("BUILD", time.time()-T0, flush=True)
bpy.context.scene.render.filepath = out
bpy.ops.render.render(write_still=True)
