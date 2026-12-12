"""Планы ролика. Запуск: blender-python shots.py <shot> <out_dir> <scale> [frames f0 f1 step]
Каждый план строит свою сцену и камеру; длительность берётся из timeline.json (если есть) или DUR."""
import sys, os, math, json, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector
import kit as K
import eld as E

FPS = 30
DUR = {'s1': 2.6, 's2': 3.2, 's3': 3.0, 's4': 2.6, 's5': 2.2, 's6': 2.0, 's7': 2.4, 's8': 3.0, 's9': 3.2, 's10': 3.0}
TL = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'timeline.json')
if os.path.exists(TL):
    for e in json.load(open(TL)):
        DUR[e['shot']] = e['end'] - e['start']


def nf(shot):
    return max(2, int(round(DUR[shot] * FPS)))


def cam_move(cam, f0, f1, a, b, ta, tb, lens=None):
    K.key_cam(cam, f0, a, ta, lens)
    K.key_cam(cam, f1, b, tb, lens)
    for fc in K._iter_fcurves(cam):
        for kp in fc.keyframe_points:
            kp.interpolation = 'BEZIER'
            kp.easing = 'EASE_IN_OUT'


def glasses_obj(head_root, hr=0.115 * 1.18, hz=1.64):
    """Отдельные очки (для снятия): дочерний объект корня героя."""
    mg = K.toon('Shades', '#121218', hi='#6a7a9a', steps=(0.5,))
    root = bpy.data.objects.new('Glasses', None)
    K._new(root)
    for side in (-1, 1):
        K.box((0.05, 0.012, 0.034), (0.045 * side * 1.18, 0, 0), mg, bevel=0.008, thick=0.004).parent = root
    K.box((0.05, 0.01, 0.008), (0, 0, hr * 0.07), mg, outline=False).parent = root
    root.parent = head_root
    root.location = (0, -hr * 0.97, hz - hr * 0.02)
    return root


# ---------- планы ----------
def s1():
    """Хук: герой в комнате лицом в камеру, держит телефон, наезд."""
    E.room()
    E.hero((0, 0.3, 0), 0.0, expr='serious', arms={1: ((0.25, -0.12, 1.12), (0.18, -0.34, 1.18))}, phone_hand=1)
    cam = K.camera((0, -2.6, 1.45), (0, 0.3, 1.45), lens=32)
    cam_move(cam, 1, nf('s1'), (0.15, -2.6, 1.42), (0.05, -1.6, 1.55), (0, 0.3, 1.4), (0, 0.3, 1.55))


def s2():
    """Переписка: герой с телефоном, камера чуть сбоку (чат рисуется в 2D)."""
    E.room(seed=1)
    E.hero((0, 0.3, 0), 0.0, expr='normal', arms=E.ARMS_PHONE_R, phone_hand=1)
    cam = K.camera((-1.0, -2.0, 1.6), (0, 0.3, 1.5), lens=30)
    cam_move(cam, 1, nf('s2'), (-1.0, -2.2, 1.6), (-0.6, -1.9, 1.55), (0, 0.3, 1.5), (0, 0.3, 1.5))


def s3():
    """Сторис друга: Эльдар у окна Кофемании с эклером, за окном красная BMW. Рендер = картинка внутри телефона."""
    E.cafe_interior(seed=8)
    E.table((0, 0, 0), r=0.42)
    E.plate((0.05, -0.1, 0.77), r=0.14)
    for k in range(3):
        E.eclair((0.0 + k * 0.05, -0.1 + k * 0.03, 0.78), rot=0.3)
    E.cup((-0.22, 0.0, 0.77))
    E.eldar((0, 0.65, 0), 0.0, pose='sit', expr='smile', glasses=True,
            arms={-1: ((-0.26, -0.15, 1.12), (-0.2, -0.38, 1.25)), 1: ((0.27, -0.12, 1.12), (0.3, -0.3, 1.38))},
            name='EldarS')
    # эклер в поднятой руке
    E.eclair((0.3, 0.33, 0.98), rot=1.2, s=1.3)
    E.chair((0, 0.75, 0), heading=0.0)
    E.bmw((7.8, 1.0, 0), heading=math.pi / 2)
    cam = K.camera((0.0, -1.5, 1.5), (0, 0.6, 1.2), lens=26)
    cam_move(cam, 1, nf('s3'), (0.2, -1.6, 1.45), (-0.1, -1.3, 1.45), (0, 0.6, 1.15), (0, 0.6, 1.2))


def s4():
    """Герой идёт к Кофемании, у входа красная BMW, улица живёт."""
    n = nf('s4')
    car, xr = E.kofemania_street(frames=(1, n))
    yc = 1.0
    K.walker((-0.4, -6.0, 0.15), 0.0, 1.3, (1, n), top=E.HERO_TOP, legs='#22263a', hair='#2a2238', name='HeroW', h=1.76)
    # walker смотрит в -Y при heading 0, нам нужно идти к +Y → heading pi
    hw = bpy.data.objects['Walker']
    hw.rotation_euler = (0, 0, math.pi)
    hw.animation_data_clear()
    for f, y in ((1, -9.0), (n, -9.0 + 1.3 * n / FPS)):
        hw.location = (-0.6, y, 0.15)
        hw.keyframe_insert('location', frame=f)
    K._lin(hw)
    cam = K.camera((3.8, -15, 1.3), (-2.5, -1, 2.6), lens=26)
    cam_move(cam, 1, n, (4.0, -16.5, 1.25), (3.4, -12.5, 1.35), (-2.5, -4, 2.7), (-2.6, yc - 1, 2.6))


def cafe_core(stand=True):
    E.cafe_interior(seed=5)
    E.table((0, 0, 0), r=0.42)
    E.plate((0.0, -0.08, 0.77), r=0.15)
    for k in range(4):
        E.eclair((-0.06 + k * 0.04, -0.1 + k * 0.02, 0.78), rot=0.4)
    E.cup((0.24, 0.05, 0.77))
    E.cup((-0.24, 0.1, 0.77))
    E.chair((0, 0.75, 0), heading=0.0)


def s5():
    """«Брат, верни сорок»: герой стоит у столика, протягивает ладонь; камера из-за плеча Эльдара на лицо героя."""
    cafe_core()
    E.eldar((0, 0.65, 0), 0.0, pose='sit', expr='normal', glasses=True, arms=E.ARMS_CROSS, name='EldarC')
    E.hero((0.35, -0.95, 0), math.pi * 0.95, expr='serious', arms=E.ARMS_ASK)
    cam = K.camera((-0.45, 1.4, 1.55), (0.35, -0.95, 1.55), lens=40)
    cam_move(cam, 1, nf('s5'), (-0.5, 1.5, 1.5), (-0.35, 1.1, 1.55), (0.35, -0.95, 1.5), (0.35, -0.95, 1.6))


def s6():
    """Ответ: крупно Эльдар, медленно снимает очки (наезд; стоп-кадр и линии — в монтаже)."""
    cafe_core()
    n = nf('s6')
    root = E.eldar((0, 0.65, 0), 0.0, pose='sit', expr='normal', glasses=False, arms=E.ARMS_SHRUG, name='EldarC')
    # голова сидящего ниже на 0.42
    g = glasses_obj(root, hz=1.64 - 0.42)
    g.keyframe_insert('location', frame=1)
    g.keyframe_insert('rotation_euler', frame=1)
    g.location = (0.18, -0.25, 1.64 - 0.42 - 0.35)
    g.rotation_euler = (0.5, 0, 0.6)
    g.keyframe_insert('location', frame=int(n * 0.45))
    g.keyframe_insert('rotation_euler', frame=int(n * 0.45))
    cam = K.camera((0.2, -0.6, 1.3), (0, 0.65, 1.22), lens=40)
    cam_move(cam, 1, n, (0.18, -1.0, 1.32), (0.06, -0.55, 1.28), (0, 0.65, 1.2), (0, 0.65, 1.24))


def s7():
    """Эльдар уходит, официант кладёт счёт перед героем (герой сел за столик)."""
    cafe_core()
    n = nf('s7')
    E.hero((0, -0.65, 0), math.pi, pose='sit', expr='sad', name='HeroS')
    E.chair((0, -0.75, 0), heading=math.pi)
    w = K.person((0.75, 0.1, 0), math.pi * 0.35, top='#f6f6f6', legs='#1a1a1a', hair='#1a1410', name='Waiter',
                 arms={-1: ((-0.27, -0.15, 1.15), (-0.2, -0.45, 1.0))})
    bill = K.box((0.12, 0.2, 0.02), (0.5, 0.0, 0.95), K.toon('Bill', '#2a1a14', hi='#6a4a3a'), thick=0.004)
    bill.keyframe_insert('location', frame=1)
    bill.location = (0.1, -0.22, 0.785)
    bill.keyframe_insert('location', frame=int(n * 0.5))
    # Эльдар уходит к двери на заднем плане
    K.walker((0.8, -2.6, 0), -math.pi / 2, 1.3, (1, n), top=K.plaid(), legs='#3b5a8c', hair='#1c1512',
             hair_style='curly', beard=True, glasses=True, name='EldarW', h=1.8)
    cam = K.camera((0.3, 1.9, 1.5), (0, -0.65, 1.0), lens=30)
    cam_move(cam, 1, n, (0.5, 2.1, 1.55), (0.2, 1.7, 1.4), (0, -0.7, 1.05), (0, -0.6, 0.95))


def s8():
    """Погоня: красная BMW с табличкой «ТЫ НЕ В ТЕМУ», за ней герой на самокате с плакатом «ДОЛГ ЗА ЭКЛЕР 40К»."""
    n = nf('s8')
    car, xr = E.kofemania_street(frames=(1, n), bmw_parked=False, people=True, seed=7)
    v_car, v_hero = 8.8, 8.6
    T = n / FPS
    car = E.bmw((3.3, -10, 0), heading=math.pi / 2, name='BMWrun')
    sc = E.scooter((0, 0, 0.0), heading=math.pi / 2)
    rider = E.hero((0, 0, 0.17), math.pi - 0.5, expr='angry',
                   arms={-1: ((-0.24, -0.25, 1.15), (-0.26, -0.45, 1.08)), 1: ((0.26, -0.25, 1.15), (0.2, -0.45, 1.3))})
    rig = bpy.data.objects.new('RiderRig', None)
    K._new(rig)
    sc.parent = rig
    rider.parent = rig
    rider.location = (0, 0, 0.17)
    pole = K.cyl(0.015, 1.3, (0.0, -0.35, 1.85), K.toon('Pole', '#8a6a4a'), outline=False, verts=6)
    pole.parent = rig
    sb = E.sign_board('ДОЛГ ЗА\nЭКЛЕР 40К', (0.0, -0.35, 2.6), w=1.4, h=0.75, size=0.22)
    sb.rotation_euler = (0, 0, math.pi / 2)
    sb.parent = rig
    cb = E.sign_board('ТЫ НЕ В ТЕМУ', (0, 0, 0), w=2.0, h=0.5, col='#141418', txt='#ffd23a', size=0.26)
    cb.parent = car
    cb.location = (-0.6, 0, 2.05)
    cb.rotation_euler = (0, 0, 0)
    for ob, x, y0, v in ((car, 3.3, -5.0, v_car), (rig, 2.9, -12.0, v_hero)):
        for f in (1, n):
            ob.location = (x, y0 + v * (f - 1) / FPS, ob.location.z)
            ob.keyframe_insert('location', frame=f)
        K._lin(ob)
    rig.rotation_euler = (0, 0, 0)
    cam = K.camera((9.5, -12, 1.6), (3, -8, 1.3), lens=24)
    cam.animation_data_clear()
    for f in (1, n):
        ym = -8.5 + 8.7 * (f - 1) / FPS
        K.key_cam(cam, f, (7.0, ym - 9.0, 1.1), (3.0, ym - 1.0, 1.8), 24)
    K._lin(cam)


def s9():
    """Финал: герой дома один, ест эклер. Последний кадр рифмуется с первым (та же комната, тот же ракурс)."""
    E.room()
    E.hero((0, 0.3, 0), 0.0, expr='sad', arms={1: ((0.25, -0.12, 1.12), (0.08, -0.28, 1.5))})
    E.eclair((0.06, -0.08, 1.5), rot=0.5, s=1.3)
    cam = K.camera((0.05, -1.6, 1.55), (0, 0.3, 1.55), lens=32)
    cam_move(cam, 1, nf('s9'), (0.05, -1.5, 1.6), (0.15, -2.6, 1.42), (0, 0.3, 1.55), (0, 0.3, 1.4))


SHOTS = dict(s1=s1, s2=s2, s3=s3, s4=s4, s5=s5, s6=s6, s7=s7, s8=s8, s9=s9)

if __name__ == '__main__':
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    shot, out, scale = argv[0], argv[1], float(argv[2])
    mode = argv[3] if len(argv) > 3 else 'still'
    K.reset()
    sc = K.setup(int(1080 * scale), int(1920 * scale), samples=16)
    SHOTS[shot]()
    os.makedirs(out, exist_ok=True)
    n = nf(shot)
    if mode == 'still':
        fr = int(argv[4]) if len(argv) > 4 else max(1, n // 2)
        sc.frame_set(fr)
        sc.render.filepath = os.path.join(out, f'{shot}.png')
        bpy.ops.render.render(write_still=True)
    else:  # anim: шаг 2 (аниме-«двойки»)
        step = int(argv[4]) if len(argv) > 4 else 2
        sc.render.image_settings.file_format = 'JPEG'
        sc.render.image_settings.quality = 92
        for f in range(1, n + 1, step):
            p = os.path.join(out, f'{shot}_{f:04d}.jpg')
            if os.path.exists(p):
                continue
            sc.frame_set(f)
            sc.render.filepath = p
            bpy.ops.render.render(write_still=True)
