"""Планы «Сын Литвина» v2 (13.12.2026). Таймлайн и липсинк — timeline2.json / lipsync.json (tools/make_tl.py).
Запуск: blender -b --factory-startup --python shots2.py -- SHOT SCALE STEP OUTDIR [FRAMES|proj]
SHOT: H 1 2a 2b 3a 3b 4a 4b 5a 5b 6a 6b 6c 7 8. Кадры: OUTDIR/SHOT/####.(png|jpg). env LV_SAMPLES, LV_JPEG, KH_TEX."""
import sys, os, math, random, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector, Euler
import anime_kit as K
import anime_v2 as V
import anime_city as C
import mal2 as M
import sets2 as S

HERE = os.path.dirname(os.path.abspath(__file__))
FPS = 30
TL = json.load(open(os.path.join(HERE, 'timeline2.json'), encoding='utf-8'))
LIPS = json.load(open(os.path.join(HERE, 'lipsync.json')))
SH = {s['shot']: (s['start'], s['end']) for s in TL['shots']}
LN = {l['key']: (l['start'], l['end']) for l in TL['lines']}


def nframes(shot):
    a, b = SH[shot]
    return int(round((b - a) * FPS))


def lf(shot, key):
    """Кадр плана (с 1), на котором начинается реплика key."""
    return int(round((LN[key][0] - SH[shot][0]) * FPS)) + 1


def cam_path(cam, f0, f1, p0, p1, t0, t1, lens0=None, lens1=None, ease=True, n=8):
    for i in range(n + 1):
        u = i / n
        e = u * u * (3 - 2 * u) if ease else u
        f = f0 + (f1 - f0) * u
        K.key_cam(cam, f, Vector(p0).lerp(Vector(p1), e), Vector(t0).lerp(Vector(t1), e),
                  (lens0 + (lens1 - lens0) * e) if lens0 else None)


def cam_keys(cam, keys):
    """keys: [(frame, loc, target, lens)] — проводка по точкам (Безье)."""
    for f, p, t, l in keys:
        K.key_cam(cam, f, Vector(p), Vector(t), l)


def lips(ch, key, f0, closed='angry', half='growl', opn='yell', until=None):
    """Рот по громкости реплики: уровни 0/1/2 → выражения closed/half/opn."""
    names = (closed, half, opn)
    prev = None
    for i, lv in enumerate(LIPS[key]):
        f = f0 + i
        if until and f > until:
            break
        if lv != prev:
            V.expr_key(ch, names[lv], f)
            prev = lv
    V.expr_key(ch, closed, f0 + len(LIPS[key]))


def P(ch, pose, f=None):
    V.set_pose(ch, pose, frame=f)


def sway(ch, f0, f1, amp=2.0, period=40, bones=('chest', 'head'), seed=0):
    """Лёгкое «живое» покачивание (без застываний)."""
    rng = random.Random(seed)
    ph = rng.uniform(0, 6)
    for f in range(f0, f1 + 1, max(4, period // 4)):
        for i, b in enumerate(bones):
            pb = ch.rig.pose.bones[b]
            e = pb.rotation_euler.copy()
            pb.rotation_euler = (e.x + math.radians(amp * 0.5 * math.sin(ph + f * 2 * math.pi / period + i)),
                                 e.y, e.z + math.radians(amp * math.sin(ph + f * 2 * math.pi / period * 0.7 + i * 2)))
            pb.keyframe_insert('rotation_euler', frame=f)
            pb.rotation_euler = e


def hide_until(obs, f_show, f_hide=None):
    for o in obs if isinstance(obs, (list, tuple)) else [obs]:
        for ob in [o] + list(o.children_recursive):
            ob.hide_render = True
            ob.keyframe_insert('hide_render', frame=1)
            ob.hide_render = False
            ob.keyframe_insert('hide_render', frame=f_show)
            if f_hide:
                ob.hide_render = True
                ob.keyframe_insert('hide_render', frame=f_hide)


def show_until(obs, f_hide):
    for o in obs if isinstance(obs, (list, tuple)) else [obs]:
        for ob in [o] + list(o.children_recursive):
            ob.hide_render = False
            ob.keyframe_insert('hide_render', frame=1)
            ob.hide_render = True
            ob.keyframe_insert('hide_render', frame=f_hide)


def hand_world(ch, sfx='.R', k=1.0):
    bpy.context.view_layer.update()
    b = ch.rig.pose.bones['hand' + sfx]
    return ch.rig.matrix_world @ (b.head + (b.tail - b.head) * k)


# ---------------------------------------------------------------- позы (градусы; X− = рука вперёд/вверх)
STAND = {}
HIP_L = {'upperarm.L': (-8, 0, -38), 'forearm.L': (-95, 0, 0), 'hand.L': (0, 0, 20)}
POINT_R = {'upperarm.R': (-82, 0, -4), 'forearm.R': (-8, 0, 0), 'hand.R': (0, 0, 0)}
CROSS = {'upperarm.L': (-30, 0, 10), 'forearm.L': (-100, 0, 30), 'upperarm.R': (-30, 0, -10), 'forearm.R': (-100, 0, -30)}
SHRUG = {'upperarm.L': (-20, 0, -42), 'forearm.L': (-62, -40, 0), 'upperarm.R': (-20, 0, 42), 'forearm.R': (-62, 40, 0),
         'hand.L': (0, -50, 0), 'hand.R': (0, 50, 0), 'head': (0, 0, 8), 'chest': (-4, 0, 0)}
SPREAD = {'upperarm.L': (-40, -20, -28), 'forearm.L': (-40, 0, 0), 'upperarm.R': (-40, 20, 28), 'forearm.R': (-40, 0, 0),
          'chest': (8, 0, 0), 'head': (-6, 0, 0)}
DRIVE = dict(V.SIT)
DRIVE.update({'upperarm.L': (-58, -8, 10), 'forearm.L': (-38, 0, -10), 'upperarm.R': (-58, 8, -10),
              'forearm.R': (-38, 0, 10), 'thigh.L': (-80, 0, -6), 'thigh.R': (-80, 0, 6), 'shin.L': (40, 0, 0),
              'shin.R': (40, 0, 0)})
HANDS_UP = {'upperarm.L': (-160, -10, 20), 'forearm.L': (-30, 0, 0), 'upperarm.R': (-160, 10, -20), 'forearm.R': (-30, 0, 0)}
HANDS_NECK = {'upperarm.L': (-70, -30, 30), 'forearm.L': (-110, 0, 0), 'upperarm.R': (-70, 30, -30), 'forearm.R': (-110, 0, 0)}
CAP_R = {'upperarm.R': (-150, 30, -30), 'forearm.R': (-80, 0, 0)}
FINGER_GUN = {'upperarm.R': (-75, 10, -6), 'forearm.R': (-20, 0, 0), 'hand.R': (0, 0, -10)}
OFFER = {'upperarm.L': (-55, -10, 12), 'forearm.L': (-40, 0, 0), 'upperarm.R': (-55, 10, -12), 'forearm.R': (-40, 0, 0),
         'spine': (8, 0, 0), 'chest': (10, 0, 0), 'head': (6, 0, 0)}
DEMAND_R = {'upperarm.R': (-65, 0, -6), 'forearm.R': (-25, 0, 0), 'hand.R': (0, 70, 0), 'chest': (8, 0, 0), 'head': (12, 0, 0),
            'upperarm.L': (-8, 0, -14)}
PHONE_UP = {'upperarm.R': (-78, 12, -10), 'forearm.R': (-62, 0, 0), 'upperarm.L': (-70, -20, 14), 'forearm.L': (-72, 0, 0)}
SIT_LOW = dict(V.SIT)
SIT_LOW.update({'thigh.L': (-68, 0, -4), 'thigh.R': (-68, 0, 4), 'shin.L': (100, 0, 0), 'shin.R': (100, 0, 0),
                'hips_loc': (0, -0.55, 0)})
MOTO = dict(V.SIT)
MOTO.update({'thigh.L': (-70, 0, -16), 'thigh.R': (-70, 0, 16), 'shin.L': (60, 0, 0), 'shin.R': (60, 0, 0),
             'upperarm.L': (-55, -10, 20), 'forearm.L': (-30, 0, 0), 'upperarm.R': (-55, 10, -20), 'forearm.R': (-30, 0, 0),
             'chest': (12, 0, 0)})
BED = dict(V.SIT)
BED.update({'thigh.L': (-86, 0, -3), 'thigh.R': (-86, 0, 3), 'shin.L': (0, 0, 0), 'shin.R': (0, 0, 0),
            'upperarm.L': (-40, -10, 14), 'forearm.L': (-70, 0, 0), 'upperarm.R': (-40, 10, -14), 'forearm.R': (-70, 0, 0),
            'chest': (-10, 0, 0), 'spine': (-14, 0, 0), 'head': (14, 0, 0)})


def pose_with(*ds):
    out = {}
    for d in ds:
        out.update(d)
    return out


# ---------------------------------------------------------------- массовка
def costume_kids(seats, seed=0, heading=0.0, f1=60, rim=None):
    """Дети на утреннике: зайчики (ушки) и снежинки."""
    rng = random.Random(seed)
    out = []
    for i, (x, y) in enumerate(seats):
        girl = i % 2 == 0
        k = M.kid('Kid%d' % i, seed=seed * 10 + i, girl=girl, top_col='#ffffff' if girl else '#e9e9f2', rim=rim)
        if girl:
            # снежинка: голубая юбка, блёстки-корона
            pass
        else:
            M.bunny_ears(k, name='ears')
        M.place(k, x, y, heading=heading + rng.uniform(-0.25, 0.25))
        V.blinks(k, 1, f1, base=rng.choice(['normal', 'smile']), seed=i + seed)
        sway(k, 1, f1, amp=3, seed=i)
        out.append(k)
    return out


def seated_parents(seats, f1, seed=0, phones=True, faces='smile', rim=None, skip=()):
    rng = random.Random(seed)
    out = []
    for i, (x, y) in enumerate(seats):
        if i in skip:
            continue
        p = M.parent_adult('Par%d' % i, seed=seed * 7 + i, rim=rim)
        M.place(p, x, y + 0.05, heading=math.pi)
        pose = dict(SIT_LOW)
        if phones:
            pose.update(PHONE_UP)
        P(p, pose)
        M.sit_on(p, 0.345, butt=0.09)
        V.blinks(p, 1, f1, base=faces if rng.random() < 0.7 else 'normal', seed=i)
        if phones:
            ph = M.phone('Ph%d' % i, screen=rng.choice(['#bfe3ff', '#ffe0f0', '#d8ffe0']))
            hw = hand_world(p, '.R', 0.9)
            ph.location = hw + Vector((0.06, 0.06, 0.06))
            ph.rotation_euler = (0, 0, math.pi)
            sway_phone(ph, f1, seed=i)
        out.append(p)
    return out


def sway_phone(ph, f1, seed=0):
    rng = random.Random(seed)
    base = ph.location.copy()
    for f in range(1, f1 + 1, 10):
        ph.location = base + Vector((rng.uniform(-0.008, 0.008), 0, rng.uniform(-0.008, 0.008)))
        ph.keyframe_insert('location', frame=f)
    ph.location = base


# ---------------------------------------------------------------- планы
def shot_H(nf):
    """Хук: утренник, малыш в ушках орёт в камеру-телефон L1."""
    S.light_matinee()
    mm, seats = S.matinee()
    m = M.malysh(ears=True, rim=('#fff6e0', 0.9))
    M.place(m, 0, 1.3)
    f = lf('H', 'L1')
    P(m, pose_with(HIP_L), 1)
    P(m, pose_with(HIP_L, {'head': (-6, 0, 0)}), f)
    P(m, pose_with(HIP_L, POINT_R, {'chest': (6, 0, 0), 'head': (-4, 0, 6)}), f + 8)
    P(m, pose_with(HIP_L, POINT_R, {'chest': (10, 0, 0), 'head': (-2, 0, -4)}), nf)
    V.expr_key(m, 'angry', 1)
    lips(m, 'L1', f)
    kids = costume_kids([(-1.4, 2.4), (1.3, 2.5), (-2.4, 3.1), (0.4, 3.3), (2.2, 2.9), (-0.9, 3.6)], seed=1, f1=nf)
    for k in kids:
        V.expr_key(k, 'shock', 1)
    tch = M.teacher(rim=('#fff6e0', 0.6))
    M.place(tch, -2.6, 2.2, heading=0.5)
    V.blinks(tch, 1, nf, base='shock')
    cam = K.camera((0.2, -0.35, 0.7), (0.0, 1.3, 0.8), lens=30)
    cam_path(cam, 1, nf, (0.22, -0.4, 0.68), (0.08, 0.2, 0.74), (0.0, 1.3, 0.82), (0.0, 1.3, 0.86), 30, 32)
    return m


def shot_1(nf):
    """Пентхаус: малыш перед зеркалом (камера) надевает цепь, поправляет кепку, ухмылка + «пистолетик»."""
    S.light_penthouse()
    S.penthouse()
    m = M.malysh(rim=('#ffe0b8', 1.0))
    M.place(m, 0, 0.6)
    chain_on = m.chain
    # цепь в руках (до кадра 46)
    Bc = C.Batch('ChainHand')
    for j in range(26):
        a = 2 * math.pi * j / 26
        Bc.sph(0.011, (math.cos(a) * 0.075, 0, -0.07 - math.sin(a) * 0.05 - 0.05 * (math.sin(a) < 0) * abs(math.sin(a))), M.gold(),
               segs=6, rings=4)
    Bc.sph(0.028, (0, 0, -0.17), M.gold(), scale=(1, 0.3, 1), segs=12, rings=6)
    ch_prop = M.group('ChainProp', Bc.done())
    P(m, HANDS_UP, 1)
    P(m, HANDS_UP, 18)
    P(m, HANDS_NECK, 40)
    P(m, HANDS_NECK, 48)
    P(m, {'upperarm.L': (-6, 0, -10), 'forearm.L': (-20, 0, 0), 'upperarm.R': (-6, 0, 10), 'forearm.R': (-20, 0, 0)}, 58)
    P(m, CAP_R, 68)
    P(m, CAP_R, 74)
    P(m, pose_with(FINGER_GUN, {'upperarm.L': (-6, 0, -10), 'forearm.L': (-20, 0, 0), 'head': (4, 0, -8)}), 86)
    P(m, pose_with(FINGER_GUN, {'upperarm.L': (-6, 0, -10), 'forearm.L': (-20, 0, 0), 'head': (6, 0, -10)}), nf)
    bpy.context.scene.frame_set(1)
    bpy.context.view_layer.update()
    M.attach(ch_prop, m, 'hand.R', offset=(0.07, 0.0, 0.0), rot=(0, 0, 0))
    show_until(ch_prop, 46)
    hide_until(chain_on, 46)
    V.expr_key(m, 'serious', 1)
    V.expr_key(m, 'blink', 50)
    V.expr_key(m, 'serious', 53)
    V.expr_key(m, 'smirk', 76)
    V.expr_key(m, 'blink', 92)
    V.expr_key(m, 'smirk', 95)
    cam = K.camera((0.05, -0.95, 0.72), (0.0, 0.6, 0.66), lens=28)
    cam_path(cam, 1, nf, (0.35, -0.95, 0.74), (0.06, -0.5, 0.7), (0.0, 0.7, 0.62), (0.0, 0.6, 0.64), 24, 28)
    return m


def car_with_malysh(cx, cy, heading, lid=False):
    root, parts = M.kid_car('KidCar', trunk=lid)
    root.location = (cx, cy, 0.0)
    root.rotation_euler = (0, 0, heading)
    m = M.malysh(rim=('#fff1d6', 1.0))
    P(m, DRIVE)
    m.rig.parent = root
    seat = parts['seat']
    m.rig.location = (seat.x, seat.y + 0.02, 0.0)
    m.rig.rotation_euler = (0, 0, 0)
    bpy.context.view_layer.update()
    M.sit_on(m, root.matrix_world.translation.z + seat.z, butt=0.05)
    return root, parts, m


def drive(root, f0, f1, start, heading, speed):
    d = Vector((0, -1, 0))
    d.rotate(Euler((0, 0, heading)))
    root.rotation_euler = (0, 0, heading)
    root.location = Vector(start)
    root.keyframe_insert('location', frame=f0)
    root.location = Vector(start) + d * speed * (f1 - f0) / FPS
    root.keyframe_insert('location', frame=f1)
    K._lin(root)
    return d


def shot_2a(nf):
    """Улица: малыш медленно едет на жёлтом электрокаре к камере, за ним ползёт пробка суперкаров. L6."""
    S.light_street('day')
    S.street('day')
    y0 = 20.0
    sp = 0.9
    root, parts, m = car_with_malysh(1.8, y0, 0.0)
    drive(root, 1, nf, (1.8, y0, 0.0), 0.0, sp)
    f = lf('2a', 'L6')
    V.expr_key(m, 'serious', 1)
    lips(m, 'L6', f, closed='serious', half='talk', opn='talk')
    sway(m, 1, nf, amp=2, bones=('head',))
    supercars_queue(y0, sp, nf, n=6)
    d = sp * nf / FPS
    cam = K.camera((2.4, y0 - 3.2, 0.55), (1.8, y0 + 2, 0.75), lens=26)
    cam_path(cam, 1, nf, (2.5, y0 - 3.2, 0.55), (2.2, y0 - 2.3 - d, 0.66), (1.7, y0 + 3, 0.8), (1.75, y0 + 2 - d, 0.75), 24, 30,
             ease=False)
    return m


def supercars_queue(y0, sp, nf, n=6, cols=('#ff6a1a', '#c8ff3a', '#f4f4f4', '#e8203a', '#1a1a22', '#3a7aff', '#ffd21f')):
    roots = []
    for i in range(n):
        B = C.Batch('SC%d' % i)
        S.supercar(B, (0, 0, 0), 0.0, col=cols[i % len(cols)])
        r = M.group('SCroot%d' % i, B.done())
        yy = y0 + 4.2 + i * 6.2
        drive(r, 1, nf, (1.8 + (0.4 if i % 2 else -0.2), yy, 0.0), 0.0, sp)
        roots.append(r)
    # встречка — едут нормально
    for i in range(3):
        B = C.Batch('SCo%d' % i)
        S.supercar(B, (0, 0, 0), 0.0, col=('#7a3aff', '#ffffff', '#ff3a8a')[i])
        r = M.group('SCoroot%d' % i, B.done())
        drive(r, 1, nf, (-2.4, 8 + i * 30, 0.0), math.pi, 14.0)
    return roots


def shot_2b(nf):
    """Общий план сверху: крошечный жёлтый кар и длинный хвост суперкаров, пальмы, башни, впереди ворота садика."""
    S.light_street('day')
    sp = 0.9
    y0 = 20.0 - sp * nframes('2a') / FPS
    S.street('day', gate_y=y0 - 7.0)
    root, parts, m = car_with_malysh(1.8, y0, 0.0)
    drive(root, 1, nf, (1.8, y0, 0.0), 0.0, sp)
    V.expr_key(m, 'serious', 1)
    supercars_queue(y0, sp, nf, n=8)
    cam = K.camera((-8, y0 - 14, 9), (1.8, y0 + 12, 0.5), lens=24)
    cam_path(cam, 1, nf, (-7.5, y0 - 16, 10.5), (-5.0, y0 - 11, 6.0), (1.8, y0 + 14, 0.5), (1.8, y0 + 8, 0.6), 22, 26)
    return m


def group_kids(spots, seed=3, f1=60, faces='normal', look=None):
    rng = random.Random(seed)
    out = []
    for i, (x, y) in enumerate(spots):
        k = M.kid('GK%d' % i, seed=seed * 10 + i)
        M.place(k, x, y)
        if look:
            M.face_to(k, look)
        V.blinks(k, 1, f1, base=faces if isinstance(faces, str) else faces[i % len(faces)], seed=i)
        sway(k, 1, f1, amp=3, seed=i + seed)
        out.append(k)
    return out


def shot_3a(nf):
    """Группа: воспитательница с корзинкой «сдаём телефоны», малыш спиной к камере. t1."""
    S.light_group()
    S.group()
    tch = M.teacher(rim=('#fff6e0', 0.7))
    M.place(tch, 0.0, 0.85)
    m = M.malysh(rim=('#fff6e0', 0.9))
    M.place(m, 0.05, -0.35, heading=math.pi)
    P(m, {'head': (-14, 0, 0)}, 1)
    P(m, CROSS, 1)
    P(m, pose_with(CROSS, {'head': (-16, 0, 6)}), nf)
    bk = M.basket()
    P(tch, OFFER, 1)
    f = lf('3a', 't1')
    P(tch, OFFER, f + 30)
    P(tch, pose_with(OFFER, {'head': (2, 0, -6)}), f + 52)
    P(tch, pose_with(OFFER, {'head': (4, 0, 4)}), nf)
    bpy.context.scene.frame_set(1)
    hl, hr = hand_world(tch, '.L', 0.7), hand_world(tch, '.R', 0.7)
    bk.location = (hl + hr) / 2 + Vector((0, 0, -0.2))
    bk.scale = (0.8, 0.8, 0.8)
    V.expr_key(tch, 'smile', 1)
    lips(tch, 't1', f, closed='smile', half='talk', opn='talk')
    group_kids([(-2.0, 1.6), (2.2, 1.4), (-1.2, 2.8), (1.4, 3.0), (3.0, 2.3)], seed=3, f1=nf, look=(0, 0, 0))
    cam = K.camera((0.35, -1.3, 0.85), (0.0, 0.85, 1.25), lens=28)
    cam_path(cam, 1, nf, (0.42, -1.35, 0.82), (0.3, -1.0, 0.86), (0.0, 0.85, 1.3), (0.0, 0.85, 1.32), 28, 32)
    return tch


def shot_3b(nf):
    """Крупно малыш: «Чё несёшь, б**дь, а?» L9."""
    S.light_group()
    S.group()
    m = M.malysh(rim=('#fff6e0', 0.9))
    M.place(m, 0.05, -0.35)
    f = lf('3b', 'L9')
    P(m, CROSS, 1)
    P(m, pose_with(SPREAD), f + 6)
    P(m, pose_with(SPREAD, {'head': (-8, 0, 8)}), nf)
    V.expr_key(m, 'angry', 1)
    lips(m, 'L9', f)
    group_kids([(-1.8, 1.2), (1.9, 1.5), (-0.9, 2.4), (1.0, 2.6)], seed=4, f1=nf, faces='shock', look=(0, -0.35, 0))
    cam = K.camera((0.0, -1.2, 0.62), (0.05, -0.35, 0.72), lens=30)
    cam_path(cam, 1, nf, (0.12, -1.3, 0.6), (0.05, -1.0, 0.64), (0.05, -0.35, 0.74), (0.05, -0.35, 0.76), 30, 34)
    return m


def shot_4a(nf):
    """Задира нависает (снизу из-за плеча малыша): «Слышь, малой. Цепь давай.» b1."""
    S.light_group()
    S.group()
    b = M.bully(rim=('#fff6e0', 0.7))
    M.place(b, 0.0, 0.7)
    m = M.malysh()
    M.place(m, -0.12, -0.3, heading=math.pi)
    P(m, {'head': (-22, 0, 0)}, 1)
    f = lf('4a', 'b1')
    P(b, {'upperarm.L': (-10, 0, -18), 'forearm.L': (-30, 0, 0), 'chest': (10, 0, 0), 'head': (16, 0, 0)}, 1)
    P(b, pose_with(DEMAND_R, {'upperarm.L': (-10, 0, -18)}), f + 34)
    P(b, pose_with(DEMAND_R, {'upperarm.L': (-10, 0, -18), 'head': (16, 0, 6)}), nf)
    V.expr_key(b, 'serious', 1)
    lips(b, 'b1', f, closed='serious', half='talk', opn='talk')
    group_kids([(-1.9, 1.9), (2.0, 1.7), (-0.8, 3.0), (1.2, 3.2)], seed=5, f1=nf, faces='shock', look=(0, 0.2, 0))
    cam = K.camera((0.5, -1.5, 0.45), (0.0, 0.7, 1.0), lens=26)
    cam_path(cam, 1, nf, (0.55, -1.65, 0.42), (0.45, -1.35, 0.44), (0.02, 0.7, 0.98), (0.0, 0.7, 1.05), 26, 30)
    return b


def pocket_flaps(m, f_show):
    """Вывернутые белые карманы у бёдер."""
    obs = []
    for sx in (1, -1):
        Bp = C.Batch('Pocket%d' % sx)
        Bp.sph(0.05, (0, 0, 0), V.mat('PocketW', '#f4f4f8', shade='#b8bccb', step=0.4, floodlit=True), scale=(0.5, 0.9, 1.1),
               segs=10, rings=6, outline=0.004)
        o = M.group('PocketR%d' % sx, Bp.done())
        bpy.context.view_layer.update()
        hip = m.rig.matrix_world @ m.rig.pose.bones['hips'].head
        o.location = hip + Vector((sx * 0.15, -0.03, -0.07))
        hide_until(o, f_show)
        obs.append(o)
    return obs


def shot_4b(nf):
    """Малыш выворачивает пустые карманы: «С меня нечего взять, братан!» L3."""
    S.light_group()
    S.group()
    m = M.malysh(rim=('#fff6e0', 0.9))
    M.place(m, 0.05, -0.3)
    f = lf('4b', 'L3')
    P(m, {'upperarm.L': (-4, 0, -12), 'upperarm.R': (-4, 0, 12)}, 1)
    P(m, SHRUG, f + 8)
    P(m, pose_with(SHRUG, {'head': (-4, 0, -8)}), nf)
    pocket_flaps(m, f + 8)
    V.expr_key(m, 'normal', 1)
    lips(m, 'L3', f, closed='smirk', half='talk', opn='talk')
    group_kids([(-1.6, 1.2), (1.8, 1.3), (-0.6, 2.3)], seed=6, f1=nf, faces='smile', look=(0, -0.3, 0))
    cam = K.camera((0.0, -1.4, 0.7), (0.05, -0.3, 0.6), lens=28)
    cam_path(cam, 1, nf, (-0.25, -1.55, 0.72), (0.15, -1.3, 0.68), (0.05, -0.3, 0.6), (0.05, -0.3, 0.62), 28, 30)
    return m


def shot_5a(nf):
    """Двое сбоку: малыш с ухмылкой «Экстремальчик, да ты дорогой? Организуем тебе моторашку!» L5."""
    S.light_group()
    S.group()
    m = M.malysh(rim=('#fff6e0', 0.9))
    b = M.bully(rim=('#fff6e0', 0.7))
    M.place(m, -0.32, 0.0, heading=math.pi / 2 - 0.25)
    M.place(b, 0.4, 0.05, heading=-math.pi / 2 + 0.2)
    f = lf('5a', 'L5')
    P(m, {'upperarm.L': (-4, 0, -12)}, 1)
    P(m, pose_with({'upperarm.R': (-100, 30, -20), 'forearm.R': (-30, 0, 0), 'head': (-14, 0, 0)}), f + 20)
    P(m, pose_with({'upperarm.R': (-100, 30, -20), 'forearm.R': (-30, 0, 0), 'head': (-14, 0, 6)}), f + 50)
    P(m, pose_with(FINGER_GUN, {'head': (-12, 0, 0)}), nf)
    P(b, {'head': (18, 0, 0), 'chest': (6, 0, 0)}, 1)
    P(b, {'head': (14, 0, 4), 'chest': (2, 0, 0)}, nf)
    V.expr_key(b, 'serious', 1)
    V.expr_key(b, 'shock', f + 40)
    V.expr_key(b, 'smile', nf - 15)
    lips(m, 'L5', f, closed='smirk', half='talk', opn='talk', until=nf)
    group_kids([(-1.8, 1.8), (1.8, 1.9), (-0.4, 2.9), (0.9, 3.0)], seed=7, f1=nf, faces='normal', look=(0, 0, 0))
    cam = K.camera((0.0, -1.7, 0.8), (0.0, 0.0, 0.75), lens=22)
    cam_path(cam, 1, nf, (-0.35, -1.75, 0.78), (0.3, -1.6, 0.82), (0.0, 0.05, 0.74), (0.0, 0.05, 0.76), 22, 24)
    return m


def shot_5b(nf):
    """Ряд мотоциклов с бантами, дети сбегаются (шок → радость)."""
    S.light_group()
    S.group()
    motos = []
    cols = ['#ff4a6a', '#3a8aff', '#ffd25a', '#2ab05a', '#c79bff']
    for i in range(5):
        r = M.toy_moto('Moto%d' % i, col=cols[i], bow=['#ff2a4a', '#ffffff', '#ff2a4a', '#ffd25a', '#ff8ac0'][i])
        r.location = (-1.6 + i * 0.8, 0.9, 0.0)
        r.rotation_euler = (0, 0, 0.3)
        motos.append(r)
    kids = []
    rng = random.Random(9)
    for i, (x, y, tx, ty) in enumerate(((-2.9, -0.4, -1.9, 0.2), (2.9, -0.3, 1.9, 0.3), (-2.4, 2.8, -1.5, 1.7),
                                        (2.5, 2.9, 1.5, 1.8), (0.2, 3.6, 0.1, 2.0))):
        k = M.kid('RK%d' % i, seed=40 + i)
        dx, dy = tx - x, ty - y
        dist = math.hypot(dx, dy)
        V.walk(k, 1, nf, speed=dist / (nf / FPS), cycle=16, start=(x, y), heading=math.atan2(dx, -dy), run=True, z=k.zoff)
        V.expr_key(k, 'shock', 1)
        V.expr_key(k, 'smile', 22 + i * 3)
        kids.append(k)
    b = M.bully()
    M.place(b, 2.1, 1.3, heading=-math.pi / 2 - 0.3)
    P(b, {'upperarm.L': (-150, -20, 20), 'upperarm.R': (-150, 20, -20), 'forearm.L': (-20, 0, 0), 'forearm.R': (-20, 0, 0)}, 12)
    cam = K.camera((-2.2, -1.8, 0.8), (-1.2, 0.9, 0.35), lens=26)
    cam_path(cam, 1, nf, (-2.3, -1.9, 0.85), (1.6, -1.8, 0.95), (-1.4, 0.9, 0.35), (1.4, 0.9, 0.4), 26, 26)
    return None


def shot_6a(nf):
    """Утренник: воспитательница надевает малышу ушки зайчика. Малыш: «Чё?!»"""
    S.light_matinee()
    mm, seats = S.matinee()
    m = M.malysh(ears=True, rim=('#fff6e0', 0.9))
    M.place(m, 0, 1.3)
    ears = m.ears
    for o in ears:
        o.hide_render = True
        o.keyframe_insert('hide_render', frame=1)
        o.hide_render = False
        o.keyframe_insert('hide_render', frame=16)
    tch = M.teacher(rim=('#fff6e0', 0.6))
    M.place(tch, 0.62, 1.5)
    M.face_to(tch, (0.0, 1.3, 0))
    BEND = {'spine': (22, 0, 0), 'chest': (16, 0, 0), 'head': (10, 0, 0)}
    P(tch, pose_with(BEND, {'upperarm.L': (-95, -20, 10), 'forearm.L': (-50, 0, 0), 'upperarm.R': (-95, 20, -10),
                            'forearm.R': (-50, 0, 0)}), 1)
    P(tch, pose_with(BEND, {'upperarm.L': (-80, -24, 10), 'forearm.L': (-40, 0, 0), 'upperarm.R': (-80, 24, -10),
                            'forearm.R': (-40, 0, 0)}), 16)
    P(tch, pose_with(BEND, {'upperarm.L': (-80, -24, 10), 'forearm.L': (-40, 0, 0), 'upperarm.R': (-80, 24, -10),
                            'forearm.R': (-40, 0, 0)}), 20)
    P(tch, {'spine': (0, 0, 0), 'chest': (0, 0, 0), 'head': (4, 0, 0), 'upperarm.L': (-20, 0, -10), 'forearm.L': (-20, 0, 0),
            'upperarm.R': (-20, 0, 10), 'forearm.R': (-20, 0, 0)}, 34)
    V.expr_key(tch, 'smile', 1)
    P(m, {'upperarm.L': (-4, 0, -12), 'upperarm.R': (-4, 0, 12)}, 1)
    P(m, {'upperarm.L': (-4, 0, -12), 'upperarm.R': (-4, 0, 12), 'head': (-12, 0, 0)}, 18)
    P(m, pose_with(CROSS, {'head': (-6, 0, 0)}), nf)
    V.expr_key(m, 'normal', 1)
    V.expr_key(m, 'shock', 17)
    V.expr_key(m, 'angry', 30)
    costume_kids([(-1.4, 2.4), (1.3, 2.5), (-2.4, 3.1), (0.4, 3.4), (2.2, 2.9)], seed=2, f1=nf)
    cam = K.camera((0.3, -0.5, 0.85), (0.2, 1.4, 0.95), lens=28)
    cam_path(cam, 1, nf, (0.35, -0.55, 0.85), (0.22, -0.2, 0.86), (0.22, 1.4, 0.98), (0.12, 1.35, 0.92), 28, 32)
    return m


def shot_6b(nf):
    """Из-за плеча малыша на зал: два ряда родителей снимают на телефоны. L2 (голос малыша, спиной)."""
    S.light_matinee()
    mm, seats = S.matinee()
    m = M.malysh(ears=True)
    M.place(m, 0.0, -0.9, heading=0.0)
    P(m, pose_with(HIP_L, POINT_R), 1)
    P(m, pose_with(HIP_L, POINT_R, {'head': (0, 0, 10)}), nf)
    V.expr_key(m, 'angry', 1)
    pars = seated_parents(seats, nf, seed=3)
    for p in pars:
        V.expr_key(p, 'shock', int(nf * 0.6))
    cam = K.camera((0.35, 0.3, 0.95), (0.0, -3.4, 0.95), lens=26)
    cam_path(cam, 1, nf, (0.4, 0.4, 0.92), (0.3, 0.05, 0.98), (0.0, -3.6, 0.9), (-0.3, -3.6, 0.95), 24, 28)
    return m


def shot_6c(nf):
    """Крупно малыш в ушках: «И кто дал право ярлыки на меня вешать?!» L4, в конце — стоп-кадр в монтаже."""
    S.light_matinee()
    mm, seats = S.matinee()
    m = M.malysh(ears=True, rim=('#fff6e0', 1.0))
    M.place(m, 0, 1.3)
    f = lf('6c', 'L4')
    P(m, pose_with(SPREAD), 1)
    P(m, pose_with(SPREAD, {'head': (-10, 0, -6)}), f + 30)
    P(m, pose_with(HIP_L, POINT_R, {'head': (-8, 0, 4)}), f + 55)
    P(m, pose_with(HIP_L, POINT_R, {'head': (-8, 0, 0)}), nf)
    V.expr_key(m, 'angry', 1)
    lips(m, 'L4', f)
    costume_kids([(-1.4, 2.4), (1.3, 2.5), (-2.4, 3.1), (0.4, 3.4), (2.2, 2.9)], seed=3, f1=nf)
    cam = K.camera((0.0, -0.4, 0.7), (0.0, 1.3, 0.82), lens=32)
    cam_path(cam, 1, nf, (0.18, -0.35, 0.66), (0.04, 0.35, 0.72), (0.0, 1.3, 0.84), (0.0, 1.3, 0.88), 32, 36)
    return m


def shot_7(nf):
    """Ночь, детская: малыш в кровати-машинке смотрит планшет — свои просмотры. Ухмылка."""
    S.light_night()
    S.nursery()
    m = M.malysh(cap=False, chain=True, rim=('#9fd0ff', 1.0))
    M.place(m, 0.0, 1.2)
    P(m, BED)
    M.sit_on(m, 0.53, butt=0.05)
    sway(m, 1, nf, amp=1.5, bones=('head',))
    tab = M.tablet()
    bpy.context.view_layer.update()
    hl, hr = hand_world(m, '.L', 0.6), hand_world(m, '.R', 0.6)
    tab.location = (hl + hr) / 2 + Vector((0, -0.06, -0.02))
    tab.rotation_euler = (math.radians(-55), 0, 0)
    K.point(tab.location + Vector((0, -0.05, 0.12)), energy=18, col='#9fd0ff', r=0.05)
    blanket = C.Batch('Blanket')
    blanket.loft([((0, 0.15, 0.62), 0.5, 0.16), ((0, 0.6, 0.66), 0.52, 0.2), ((0, 1.1, 0.64), 0.5, 0.14)],
                 V.mat('Blanket', '#7fb0ff', shade='#4a6ac0', pattern=('stripes', '#ffffff', 0.18, 'Y'), floodlit=True),
                 segs=14, outline=0.008)
    blanket.done()
    V.expr_key(m, 'normal', 1)
    t_love = int(round((31.9 + 2.3 - SH['7'][0]) * FPS))
    V.expr_key(m, 'blink', 40)
    V.expr_key(m, 'normal', 43)
    V.expr_key(m, 'smirk', t_love)
    cam = K.camera((0.15, -0.5, 1.15), (0.0, 1.25, 1.05), lens=30)
    cam_path(cam, 1, nf, (0.3, -0.7, 1.2), (0.08, -0.2, 1.1), (0.0, 1.3, 1.05), (0.0, 1.3, 1.08), 28, 34)
    return m


def shot_8(nf):
    """Закат: малыш уезжает на каре, за ним банда на мотоциклах с бантами."""
    S.light_street('sunset')
    S.street('sunset')
    sp = 2.2
    y0 = 6.0
    root, parts, m = car_with_malysh(1.8, y0, math.pi)
    drive(root, 1, nf, (1.8, y0, 0.0), math.pi, sp)
    V.expr_key(m, 'smirk', 1)
    cols = ['#ff4a6a', '#3a8aff', '#ffd25a', '#2ab05a']
    for i in range(4):
        r = M.toy_moto('GM%d' % i, col=cols[i], bow=None)
        k = M.kid('GMK%d' % i, seed=50 + i)
        P(k, MOTO)
        k.rig.parent = r
        k.rig.location = (0, 0.12, 0.0)
        k.rig.rotation_euler = (0, 0, 0)
        bpy.context.view_layer.update()
        M.sit_on(k, 0.455, butt=0.05)
        V.expr_key(k, 'smile', 1)
        sway(k, 1, nf, amp=3, seed=i)
        xx = 1.8 + (-0.7 if i % 2 else 0.7)
        drive(r, 1, nf, (xx, y0 - 1.8 - (i // 2) * 1.5, 0.0), math.pi, sp)
    d = sp * nf / FPS
    cam = K.camera((3.0, y0 - 7.0, 1.6), (1.8, y0 + 4, 0.6), lens=26)
    cam_path(cam, 1, nf, (3.2, y0 - 7.5, 1.3), (2.6, y0 - 6.0 + d * 0.8, 3.2), (1.8, y0 + 3, 0.6), (1.8, y0 + 6 + d, 1.4), 26, 24,
             ease=False)
    return m


BUILD = {'H': shot_H, '1': shot_1, '2a': shot_2a, '2b': shot_2b, '3a': shot_3a, '3b': shot_3b, '4a': shot_4a, '4b': shot_4b,
         '5a': shot_5a, '5b': shot_5b, '6a': shot_6a, '6b': shot_6b, '6c': shot_6c, '7': shot_7, '8': shot_8}


def build(shot, scale=1.0, samples=16):
    V.reset()
    V.NIGHT = None
    V.CHAR_TINT = None
    V.FOG.update({'on': True, 'col': '#c8d6ee', 'start': 12.0, 'end': 260.0, 'max': 0.82})
    K.setup(int(1080 * scale), int(1920 * scale), samples=samples)
    nf = nframes(shot)
    sc = bpy.context.scene
    sc.frame_start, sc.frame_end = 1, nf
    hero = BUILD[shot](nf)
    sc.frame_set(1)
    return nf, hero


def hero_proj(hero, sc, nf, out):
    from bpy_extras.object_utils import world_to_camera_view
    res = []
    for f in range(1, nf + 1):
        sc.frame_set(f)
        p = V.head_world(hero) + Vector((0, 0, 0.02))
        v = world_to_camera_view(sc, sc.camera, p)
        res.append([round(v.x, 4), round(1 - v.y, 4)])
    json.dump(res, open(out, 'w'))


if __name__ == '__main__':
    argv = sys.argv[sys.argv.index('--') + 1:]
    shot, scale, step, outdir = argv[0], float(argv[1]), int(argv[2]), argv[3]
    nf, hero = build(shot, scale, samples=int(os.environ.get('LV_SAMPLES', '16')))
    sc = bpy.context.scene
    sc.frame_step = step
    od = os.path.join(outdir, shot)
    os.makedirs(od, exist_ok=True)
    sc.render.filepath = od + '/'
    jpg = bool(os.environ.get('LV_JPEG'))
    if jpg:
        sc.render.image_settings.file_format = 'JPEG'
        sc.render.image_settings.quality = 93
    only = argv[4] if len(argv) > 4 else None
    if only == 'proj':
        if hero is not None:
            hero_proj(hero, sc, nf, os.path.join(outdir, f'proj_{shot}.json'))
        sys.exit(0)
    if only:
        for f in only.split(','):
            f = min(nf, int(f))
            sc.frame_set(f)
            sc.render.filepath = od + f'/{f:04d}' + ('.jpg' if jpg else '.png')
            bpy.ops.render.render(write_still=True)
    else:
        bpy.ops.render.render(animation=True)
