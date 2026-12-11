"""Анимация планов ролика khamovniki-anime по раскадровке v2 (поправка 30–35 с).
Запуск: python anim.py -- SHOT SCALE STEP OUTDIR   (кадры OUTDIR/SHOT/####.png)"""
import sys, os, math, random
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import anime_kit as K
import bpy
from mathutils import Vector

FPS = 30
# план: (длительность, с)
SHOTS = {'H1': 1.3, '1a': 2.0, '2a': 1.7, '2b': 2.3, '3a': 2.3, '4a': 2.7, '4c': 1.8, '5a': 2.3, '6b': 2.0,
         '6c': 1.3, '7': 3.7}
_tlp = os.path.join(HERE, 'timeline.json')
if os.path.exists(_tlp):
    import json as _json
    for _e in _json.load(open(_tlp)):
        SHOTS[_e['shot']] = _e['end'] - _e['start']
G = 0.15


def load_set(name, scale):
    """Выполняет сцену из shot_<name>.py до строки с камерой."""
    src = open(os.path.join(HERE, f'shot_{name}.py')).read()
    src = src.split('K.camera(')[0]
    src = src.replace('out, scale = sys.argv[-2], float(sys.argv[-1])', f'out, scale = None, {scale}')
    g = {'__name__': 'set', '__file__': os.path.join(HERE, f'shot_{name}.py')}
    exec(compile(src, f'shot_{name}.py', 'exec'), g)
    return g


def cam():
    c = bpy.data.cameras.new('Cam'); c.clip_end = 2000
    ob = bpy.data.objects.new('Cam', c); bpy.context.scene.collection.objects.link(ob)
    bpy.context.scene.camera = ob
    return ob


def hide_named(prefix):
    import re
    for o in list(bpy.data.objects):
        if re.fullmatch(prefix + r'\d+', o.name):
            o.hide_render = True
            for c in o.children_recursive:
                c.hide_render = True


def remove_root(name):
    ob = bpy.data.objects.get(name)
    if not ob:
        return
    for c in ob.children_recursive:
        bpy.data.objects.remove(c, do_unlink=True)
    bpy.data.objects.remove(ob, do_unlink=True)


def crowd(n, x_rng, y_rng, nf, seed=0, z=G):
    rng = random.Random(seed)
    tops = ['#e8e1d5', '#2a2f45', '#c8a27a', '#9fb7d9', '#f0b6c8', '#3c5a46', '#d9d9df', '#5a4a6a', '#7a2840', '#f2d48a']
    hairs = ['#1f2238', '#6b4630', '#e6c27a', '#2b1d18', '#b04a3a', '#3a3a48', '#d9d9df']
    for k in range(n):
        girl = rng.random() < 0.5
        toward = rng.random() < 0.5
        K.walker((rng.uniform(*x_rng), rng.uniform(*y_rng), z), 0.0 if toward else math.pi,
                 rng.uniform(1.1, 1.5), (1, nf), step_frames=rng.choice([7, 8, 9]),
                 top=rng.choice(tops), legs='skirt' if girl and rng.random() < 0.5 else rng.choice(['#2d3550', '#1d1d22', '#cfc6b6', '#5a6a8a']),
                 hair=rng.choice(hairs), girl=girl, hair_style='long' if girl else 'spiky', h=rng.uniform(1.6, 1.88),
                 bag=rng.choice([None, None, '#c98a4a', '#1d1d22', '#e8e1d5']), name=f'C{seed}_{k}', stride=rng.uniform(0.2, 0.3))


def build(shot, scale):
    nf = int(round(SHOTS[shot] * FPS))
    if shot in ('H1', '7'):
        g = load_set('h1', scale)
        c = cam()
        if shot == 'H1':
            K.key_cam(c, 1, (0.35, -2.75, 1.1), (0.0, 1.0, 1.4), 26)
            K.key_cam(c, nf, (0.22, -1.85, 1.22), (0.0, 1.0, 1.32), 30)
        else:
            K.key_cam(c, 1, (0.22, -1.85, 1.22), (0.0, 1.0, 1.32), 30)
            K.key_cam(c, nf, (0.45, -3.4, 1.15), (0.0, 1.0, 1.55), 26)
        K.fall(g['REC'], 1, nf, speed=0.7, seed=3)
    elif shot == '1a':
        g = load_set('a', scale)
        hide_named('P'); hide_named('R')   # статичная массовка из пробного кадра → живая
        remove_root('Hero')
        K.person((-0.6, -0.9, G), heading=0.25, top='#ff8a2a', legs='#2b3350', expr='smile', name='Hero', h=1.78,
                 arms={-1: ((-0.27, -0.02, 1.13), (-0.26, -0.12, 0.9)), 1: ((0.27, -0.02, 1.13), (0.24, -0.14, 0.9))})
        crowd(14, (-2.4, 0.4), (4, 40), nf, seed=1)
        crowd(6, (11.5, 14), (0, 30), nf, seed=2)
        c = cam()
        K.key_cam(c, 1, (0.15, -3.3, 0.6), (-0.55, 0.5, 1.55), 26)
        K.key_cam(c, nf, (0.0, -2.6, 0.95), (-0.58, 0.5, 1.5), 28)
    elif shot in ('2a', '2b'):
        g = load_set('b', scale)
        c = cam()
        if shot == '2a':
            remove_root('Hero')
            for o in list(bpy.data.objects):
                if o.name.startswith(('Cup', 'Lid', 'Sleeve')) and o.location.y < 0:
                    o.hide_render = True
            steam = K.flat('Steam', '#ffffff', 1.0)
            for i in range(4):
                o = K.sphere(0.012 + i * 0.003, (-0.2 + 0.01 * (i % 2), 1.95, 1.27 + i * 0.035), steam, outline=False, segs=10, rings=6)
                o.keyframe_insert('location', frame=1)
                o.location.z += 0.18; o.location.x += 0.03 * (i % 2)
                o.keyframe_insert('location', frame=nf)
            K.cyl(0.06, 0.1, (-0.2, 1.95, 1.18), K.toon('CupW', '#ffffff', shade='#c9d3e3'), r2=0.05, thick=0.005)
            K.key_cam(c, 1, (-0.1, 0.55, 1.55), (-0.5, 2.6, 1.6), 38)
            K.key_cam(c, nf, (-0.3, 1.0, 1.6), (-0.5, 2.6, 1.62), 42)
        else:
            # терминал + рука с картой
            K.box((0.16, 0.24, 0.06), (0.25, 1.75, 1.16), K.toon('Term', '#22242e'), thick=0.006)
            K.box((0.12, 0.13, 0.005), (0.25, 1.77, 1.195), K.flat('TermScr', '#7fe3ff', 1.4), outline=False)
            K.text('ОПЛАТА', 0.02, (0.25, 1.75, 1.2), K.flat('TermTxt', '#0b2a3a', 1.0), rot=(0, 0, 0))
            hand = bpy.data.objects.new('HandRig', None); bpy.context.scene.collection.objects.link(hand)
            sk = K.toon('Skin', K.SKIN, shade='#f0a98f', steps=(0.45,))
            for o in (K.sphere(0.05, (0, 0, 0), sk, scale=(1.1, 1.3, 0.6), thick=0.004),
                      K.limb((0, -0.05, 0), (0, -0.4, 0.06), 0.045, K.toon('Top#ff8a2a', '#ff8a2a', steps=(0.22,))),
                      K.box((0.086, 0.054, 0.003), (0, -0.05, 0.03), K.toon('Card', '#1d1d27', hi='#c9a24a'), thick=0.002)):
                o.parent = hand
            hand.location = (0.25, 1.25, 1.35); hand.keyframe_insert('location', frame=1)
            hand.location = (0.25, 1.68, 1.24); hand.keyframe_insert('location', frame=int(nf * 0.45))
            hand.keyframe_insert('location', frame=nf)
            K.key_cam(c, 1, (0.6, 1.1, 1.45), (0.25, 1.78, 1.17), 38)
            K.key_cam(c, nf, (0.55, 1.25, 1.4), (0.25, 1.78, 1.17), 46)
    elif shot == '3a':
        g = load_set('hb', scale)
        hide_named('P'); hide_named('R')
        remove_root('Owner')
        dog = [o for o in bpy.data.objects if o.name == 'Dog'][0]
        dog.keyframe_insert('location', frame=1)
        for f in range(1, nf + 1, 4):   # шажки: подпрыгивание
            dog.location = (-0.6, -1.6 - 0.45 * (f - 1) / FPS, G + (0.02 if (f // 4) % 2 else 0.0))
            dog.keyframe_insert('location', frame=f)
        K.walker((-0.25, -0.75, G), 0.1, 0.45, (1, nf), step_frames=8, top='#f3e6d8', legs='skirt', girl=True,
                 hair_style='long', hair='#e6c27a', bag='#c98a4a', name='Own', expr='smile', stride=0.2)
        crowd(10, (-2.4, 0.4), (4, 35), nf, seed=3)
        c = cam()
        K.key_cam(c, 1, (-0.45, -2.9, 0.32), (-0.5, 0.5, 1.05), 22)
        K.key_cam(c, nf, (-0.5, -2.75 - 0.5 * SHOTS['3a'], 0.34), (-0.5, 0.5 - 0.45 * SHOTS['3a'], 1.0), 22)
        leash = bpy.data.objects.get('Leash')
        if leash: leash.hide_render = True
    elif shot == '4a':
        g = load_set('c', scale)
        c = cam()
        K.key_cam(c, 1, (0.35, 1.9, 1.7), (0.02, -1.0, 1.62), 24)
        K.key_cam(c, nf, (0.05, 1.3, 1.72), (0.02, -1.0, 1.66), 26)
    elif shot == '4c':
        build_door()
        c = cam()
        K.key_cam(c, 1, (0.2, -3.2, 1.7), (0.0, 0.0, 1.8), 30)
        K.key_cam(c, nf, (0.25, -1.9, 0.95), (0.2, -0.8, 0.2), 34)
    elif shot == '5a':
        build_embankment(nf)
        c = cam()
        K.key_cam(c, 1, (-1.0, -3.2, 1.3), (-0.5, 2.0, 1.3), 28)
        K.key_cam(c, nf, (-1.0 + 2.8 * SHOTS['5a'], -3.2, 1.3), (-0.5 + 2.8 * SHOTS['5a'], 2.0, 1.3), 28)
    elif shot in ('6b', '6c'):
        build_restaurant(shot, nf)
        c = cam()
        if shot == '6b':
            K.key_cam(c, 1, (0.1, -1.5, 1.35), (0.0, 0.3, 1.3), 30)
            K.key_cam(c, nf, (0.05, -0.85, 1.4), (0.0, 0.3, 1.38), 38)
        else:
            K.key_cam(c, 1, (0.02, -0.8, 1.2), (0.03, -0.29, 0.84), 40)
            K.key_cam(c, nf, (0.06, -0.75, 1.17), (0.1, -0.3, 0.84), 75)
    return nf


def build_door():
    K.reset(); K.setup(); K.sky()
    K.sun(3.0, rot=(math.radians(50), 0, math.radians(-25)))
    wall = K.toon('DoorWall', '#f2d48a'); trim = K.toon('Trim', '#fbf6ec')
    K.box((8, 0.5, 6), (0, 0.4, 3), wall, thick=0.03)
    K.box((3.0, 1.6, 0.3), (0, -0.6, 0.15), K.toon('Step', '#d9d3c8', shade='#9a96a8'), thick=0.01)
    K.box((8, 8, 0.1), (0, -4, -0.05), K.toon('Tile', '#c9c3bb', shade='#8f8c97'), outline=False)
    for x in (-1.2, 1.2):
        K.cyl(0.18, 3.6, (x, -0.1, 2.1), trim, thick=0.01)
    K.box((3.0, 0.5, 0.4), (0, -0.1, 4.05), trim, thick=0.015)
    dw = K.toon('DoorWood', '#4a2a22', shade='#2a1416', hi='#8a5a42')
    for x in (-0.45, 0.45):
        K.box((0.86, 0.12, 2.5), (x, 0.12, 1.55), dw, thick=0.01)
        K.box((0.6, 0.13, 0.9), (x, 0.1, 2.0), K.toon('Panel', '#5a342a', shade='#2a1416'), thick=0.006)
        K.cyl(0.03, 0.3, (x * 0.2, 0.0, 1.45), K.toon('GoldH', '#f2c14e', shade='#a0702a', hi='#fff2b0'), thick=0.004)
    K.box((1.3, 0.8, 0.03), (0, -0.75, 0.315), K.toon('Mat', '#7a5a3a', shade='#4a3424'), thick=0.006)
    K.text('WELCOME', 0.12, (0, -0.75, 0.335), K.flat('MatTxt', '#c9a24a', 1.0), rot=(0, 0, 0))
    # ценник на коврике (бирка с ниткой)
    K.box((0.4, 0.22, 0.006), (0.35, -0.98, 0.335), K.toon('Tag', '#ffffff', shade='#c9d3e3'), rot=(0, 0, 0.3), thick=0.003)
    K.text('3 000 000', 0.06, (0.35, -0.98, 0.34), K.flat('TagTxt', '#d8283a', 1.0), rot=(0, 0, 0.3))
    K.cyl(0.003, 0.25, (0.22, -0.86, 0.333), K.flat('Thread', '#d8283a', 1.0), rot=(math.pi / 2, 0, -0.6), outline=False)
    for x in (-2.2, 2.2):
        K.cyl(0.35, 0.7, (x, -0.8, 0.5), K.toon('Pot', '#2a2f45'), r2=0.28, thick=0.01)
        K.sphere(0.45, (x, -0.8, 1.15), K.toon('Leaf', '#7cc35e', shade='#3d7a4a', hi='#c4ec8a', steps=(0.45,)), scale=(1, 1, 1.4), thick=0.01)
    K.point((0, -1.2, 2.6), energy=150, col='#ffe6c0', r=0.6)


def build_embankment(nf):
    K.reset(); K.setup(); K.sky()
    K.sun(3.2, rot=(math.radians(55), 0, math.radians(-120)))
    K.box((400, 6, 0.15), (100, 0, 0.075), K.toon('Tile', '#c9c3bb', shade='#8f8c97'), outline=False)
    K.box((400, 20, 0.1), (100, -13, -0.05), K.toon('Asphalt', '#5b5f6e', shade='#3b3e4d'), outline=False)
    gran = K.toon('Granite', '#b88a7a', shade='#7a5a5a', hi='#e0b8a8')
    K.box((400, 0.6, 1.0), (100, 3.2, 0.5), gran, thick=0.02)
    K.box((400, 0.8, 0.12), (100, 3.2, 1.06), gran, thick=0.01)
    K.box((600, 160, 0.05), (100, 85, -1.0), K.flat('River', '#4a86c8', 1.0), outline=False)
    for k in range(40):
        K.box((random.Random(k).uniform(2, 6), 0.15, 0.03), (random.Random(k + 9).uniform(-40, 240), random.Random(k + 5).uniform(8, 60), -0.95), K.flat('Ripple', '#cfe6fb', 1.0), outline=False)
    # стадион вдали (чаша) и зелень
    K.cyl(70, 22, (60, 260, 11), K.toon('Stadium', '#e8e8ee', shade='#9aa0b8'), r2=78, thick=0.15, verts=48)
    K.cyl(78.5, 2.0, (60, 260, 23), K.toon('Roof', '#b8c4d8'), thick=0.08, verts=48)
    for k in range(25):
        K.tree((-60 + k * 14, 200 + (k % 3) * 8, 0), h=14, seed=k + 70)
    K.glass_tower(-80, 320, 30, 30, 120)
    for k, (cx, cy, cz, s) in enumerate([(-60, 400, 90, 40), (80, 420, 120, 50), (200, 380, 70, 35)]):
        K.cloud((cx, cy, cz), s, seed=k + 5)
    for k in range(20):
        K.tree((-10 + k * 9, -2.6, 0.15), h=6.5, seed=k)
        K.lamp((-6 + k * 9, 2.6, 0.15), face=-1)
    K.gelik((-20, -9, 0), heading=math.pi / 2 * -1 + math.pi / 2 * 0, col='#141418')
    # бегуны: герой + массовка (все в одинаковых дорогих костюмах)
    v = 2.8
    K.walker((-0.8, 0.6, G), math.pi / 2, v, (1, nf), step_frames=5, top='#ff8a2a', legs='#2b3350', expr='smile', name='HeroRun', stride=0.32)
    for k in range(7):
        K.walker((-6 + k * 3.5, -0.6 + (k % 3) * 0.6, G), -math.pi / 2 if k % 2 else math.pi / 2, random.Random(k).uniform(2.2, 3.2), (1, nf),
                 step_frames=5, top='#d9d9df', legs='#1d1d22', girl=k % 2 == 0, hair_style='long' if k % 2 == 0 else 'spiky',
                 hair=['#e6c27a', '#1f2238', '#6b4630'][k % 3], name=f'Run{k}', stride=0.3)
    # самокат впритык к камере в конце
    sc = bpy.data.objects.new('Scooter', None); bpy.context.scene.collection.objects.link(sc)
    rider = K.person((0, 0, 0.25), -math.pi / 2, top='#2a2f45', legs='#1d1d22', name='Rider')
    rider.parent = sc
    deck = K.box((1.0, 0.18, 0.06), (0, 0, 0.2), K.toon('Deck', '#22242e'), thick=0.006); deck.parent = sc
    K.cyl(0.03, 1.0, (0.45, 0, 0.7), K.toon('Deck', '#22242e')).parent = sc
    fe = nf
    sc.location = (-0.5 + 2.8 * SHOTS['5a'] + 6, -2.2, 0.15 - 0.15); sc.keyframe_insert('location', frame=int(nf * 0.55))
    sc.location = (-0.5 + 2.8 * SHOTS['5a'] - 1.0, -2.2, 0.0); sc.keyframe_insert('location', frame=fe)
    K._lin(sc)


def build_restaurant(shot, nf):
    K.reset(); K.setup(); K.sky(top='#1a1f4a', mid='#5a3f7a', horizon='#f0a070', strength=1.2)
    K.sun(1.2, rot=(math.radians(70), 0, math.radians(-60)), col='#ffb27a')
    K.box((20, 20, 0.1), (0, 3, -0.05), K.toon('Deck', '#8a5a3a', shade='#4a2e2a'), outline=False)
    K.box((20, 0.3, 4), (0, 6, 2), K.toon('RWall', '#3a2a3a', shade='#221a24'), thick=0.02)
    for k in range(5):
        K.box((1.4, 0.32, 2.2), (-6 + k * 3, 5.95, 1.6), K.flat('RWin', '#ffcf8a', 1.4), outline=False)
    # гирлянды
    bulb = K.flat('Bulb', '#fff0b0', 3.0)
    for row in range(3):
        for k in range(30):
            x = -7 + k * 0.5
            K.sphere(0.045, (x, -1 + row * 2.5, 2.8 - 0.25 * math.sin(math.pi * (k % 10) / 10)), bulb, outline=False, segs=8, rings=4)
    K.point((0, -0.6, 2.2), energy=300, col='#ffcf8a', r=1.0)
    K.point((-3, 2, 2.5), energy=300, col='#ffb070', r=1.0)
    # столы с гостями
    wood = K.toon('Table', '#f4efe6', shade='#b8aa98')
    for k, (x, y) in enumerate([(-2.2, 2.0), (2.0, 2.4), (-3.5, 4.2), (3.2, 4.5)]):
        K.box((0.9, 0.9, 0.05), (x, y, 0.75), wood, thick=0.006)
        K.cyl(0.04, 0.75, (x, y, 0.37), K.toon('Leg', '#222222'), thick=0.004)
        for sd in (-1, 1):
            K.person((x + 0.55 * sd, y, 0.03), math.pi / 2 * sd, top=['#e8e1d5', '#7a2840', '#2a2f45', '#f0b6c8'][(k + sd) % 4],
                     pose='sit', girl=(k + sd) % 2 == 0, hair_style='long' if (k + sd) % 2 == 0 else 'spiky',
                     hair=['#e6c27a', '#1f2238', '#6b4630'][k % 3], name=f'Gst{k}{sd}', expr='smile')
        K.cyl(0.03, 0.18, (x, y, 0.87), K.toon('Wine', '#7a1f3a'), r2=0.04, thick=0.004)
    # стол героя
    K.box((0.8, 0.7, 0.05), (0, 0.15, 0.75), wood, thick=0.006)
    K.cyl(0.04, 0.75, (0, 0.15, 0.37), K.toon('Leg', '#222222'), thick=0.004)
    expr = 'shock'
    K.person((0, 0.62, 0.03), 0.0, top='#ff8a2a', legs='#2b3350', pose='sit', expr=expr, name='Hero',
             arms={-1: ((-0.27, -0.15, 1.1), (-0.17, -0.42, 1.12)), 1: ((0.27, -0.15, 1.1), (0.17, -0.42, 1.12))})
    # раскрытое меню: страница стоит перед лицом наклонно
    menu = K.toon('Menu', '#2a1e1a', shade='#140c0a', hi='#5a3a2a')
    K.box((0.46, 0.012, 0.3), (0, -0.25, 0.84), menu, rot=(math.radians(-60), 0, 0), thick=0.004)
    page = K.toon('Page', '#fbf6ec', shade='#d6cbb5')
    K.box((0.42, 0.014, 0.27), (0, -0.258, 0.845), page, rot=(math.radians(-60), 0, 0), outline=False)
    font = K.FONT_INTER
    rot = (math.radians(30), 0, 0)
    import math as _m
    for i, (name, pr) in enumerate([('Устрицы', '₽₽₽₽'), ('Тартар', '₽₽₽₽₽'), ('Стейк', '₽₽₽₽₽₽'), ('Вода', '₽₽₽')]):
        z = 0.92 - i * 0.05
        y = -0.25 - (0.92 - z) * _m.tan(_m.radians(30)) - 0.012
        K.text(name, 0.026, (-0.1, y, z - 0.055), K.flat('Ink', '#2a1e1a', 1.0), rot=rot, align='CENTER', font=font, extrude=0.0)
        K.text(pr, 0.026, (0.11, y, z - 0.055), K.flat('Red', '#d8283a', 1.0), rot=rot, align='CENTER', font=font, extrude=0.0)
    if shot == '6b':
        glow = K.flat('MenuGlow', '#fff6c8', 3.0)
        K.box((0.5, 0.005, 0.34), (0, -0.262, 0.85), glow, rot=(math.radians(-60), 0, 0), outline=False).hide_render = True
        K.point((0, -0.4, 1.05), energy=80, col='#fff2c0', r=0.2)
        for k in range(10):
            a = -1.2 + k * 0.27
            ray = K.box((0.012, 0.004, 0.9), (math.sin(a) * 0.35, -0.32, 1.0 + math.cos(a) * 0.35), K.flat('Ray', '#fff6c8', 2.0),
                        rot=(0, a, 0), outline=False)


if __name__ == '__main__':
    argv = sys.argv[sys.argv.index('--') + 1:]
    shot, scale, step, outdir = argv[0], float(argv[1]), int(argv[2]), argv[3]
    nf = build(shot, scale)
    sc = bpy.context.scene
    sc.render.resolution_x, sc.render.resolution_y = int(1080 * scale), int(1920 * scale)
    sc.render.fps = FPS
    sc.frame_start, sc.frame_end, sc.frame_step = 1, nf, step
    od = os.path.join(outdir, shot)
    os.makedirs(od, exist_ok=True)
    sc.render.filepath = od + '/'
    if os.environ.get('KH_JPEG'):
        sc.render.image_settings.file_format = 'JPEG'
        sc.render.image_settings.quality = 93
    if os.environ.get('KH_SAMPLES'):
        sc.eevee.taa_render_samples = int(os.environ['KH_SAMPLES'])
    only = argv[4] if len(argv) > 4 else None
    if only == 'proj':
        import json
        from bpy_extras.object_utils import world_to_camera_view
        hero = bpy.data.objects.get('Hero') or bpy.data.objects.get('HeroRunb')
        res = []
        for f in range(1, nf + 1):
            sc.frame_set(f)
            if hero is None:
                res.append(None); continue
            sitdz = 0.42 if shot in ('H1', '7', '6b') else 0.0
            p = hero.matrix_world @ Vector((0, 0, 1.66 - sitdz))
            v = world_to_camera_view(sc, sc.camera, p)
            res.append([round(v.x, 4), round(1 - v.y, 4)])
        json.dump(res, open(os.path.join(outdir, f'proj_{shot}.json'), 'w'))
        sys.exit(0)
    if only:
        sc.frame_set(int(only)); sc.render.filepath = od + f'/{int(only):04d}.png'
        bpy.ops.render.render(write_still=True)
    else:
        bpy.ops.render.render(animation=True)
