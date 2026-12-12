"""Планы аниме-ролика «Как тратят деньги в Хамовниках» v2 (12.12.2026). Тот же голос и таймлайн (timeline.json).
Запуск: blender -b --factory-startup --python shots_v2.py -- SHOT SCALE STEP OUTDIR [FRAME|proj]
SHOT: H1 1a 2a 2b 3a 3bh 4a 4c 5a 6b 7. Кадры пишутся в OUTDIR/SHOT/####.(png|jpg)."""
import sys, os, math, random, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector, Euler
import anime_kit as K
import anime_v2 as V
import anime_city as C

HERE = os.path.dirname(os.path.abspath(__file__))
FPS = 30
TL = json.load(open(os.path.join(HERE, 'timeline.json')))
DUR = {s['shot'] if isinstance(s, dict) else s[0]: None for s in []}


def nframes(shot):
    tl = TL['shots'] if isinstance(TL, dict) and 'shots' in TL else TL
    for s in tl:
        name = s['shot'] if isinstance(s, dict) else s[0]
        if name == shot:
            a, b = (s['start'], s['end']) if isinstance(s, dict) else (s[1], s[2])
            return int(round((b - a) * FPS))
    return {'3bh': 53}.get(shot, 60)


def cam_path(cam, f0, f1, p0, p1, t0, t1, lens0=None, lens1=None, ease=True, n=8):
    """Плавная проводка камеры: позиция и цель интерполируются (smoothstep), ключи каждые (f1-f0)/n кадров."""
    for i in range(n + 1):
        u = i / n
        e = u * u * (3 - 2 * u) if ease else u
        f = f0 + (f1 - f0) * u
        loc = Vector(p0).lerp(Vector(p1), e)
        tgt = Vector(t0).lerp(Vector(t1), e)
        lens = None
        if lens0:
            lens = lens0 + (lens1 - lens0) * e
        K.key_cam(cam, f, loc, tgt, lens)
    for fc in K._iter_fcurves(cam):
        for kp in fc.keyframe_points:
            kp.interpolation = 'BEZIER'
    if cam.data.animation_data:
        pass


def receipts(center, n=40, spread=(3, 2, 3), seed=0):
    rng = random.Random(seed)
    mp = V.mat('Receipt', '#fbfaf5', shade='#b8bed0', step=0.3, floodlit=True)
    ml = V.mat('RLine', '#8a90a8', step=0.3, floodlit=True)
    out = []
    cx, cy, cz = center
    for i in range(n):
        loc = (cx + rng.uniform(-1, 1) * spread[0], cy + rng.uniform(-1, 1) * spread[1], cz + rng.uniform(-1, 1) * spread[2])
        rot = (rng.uniform(0, 3), rng.uniform(0, 3), rng.uniform(0, 3))
        B = C.Batch('Rc%d' % i)
        B.box((0.08, 0.003, 0.17), (0, 0, 0), mp, outline=0.002)
        for k in range(5):
            B.box((0.05, 0.004, 0.006), (-0.005, 0, 0.06 - k * 0.025), ml)
        obs = B.done()
        root = obs[0]
        for o in obs[1:]:
            o.parent = root
        root.location = loc
        root.rotation_euler = rot
        out.append(root)
    return out


def hero_proj(hero, sc, nf, out):
    from bpy_extras.object_utils import world_to_camera_view
    res = []
    for f in range(1, nf + 1):
        sc.frame_set(f)
        p = V.head_world(hero) + Vector((0, 0, 0.02))
        v = world_to_camera_view(sc, sc.camera, p)
        res.append([round(v.x, 4), round(1 - v.y, 4)])
    json.dump(res, open(out, 'w'))


# ------------------------------------------------------------------ планы
def shot_night(shot, nf):
    import set_novodevichy as S
    S.sky_night()
    mm = S.build()
    B = C.Batch('Bench')
    C.bench(B, (0, 0.62, 0.15), heading=0.0, mm=mm)
    B.done()
    hero = V.make_char('Hero', rim=('#ffd9a8', 1.0))
    hero.rig.location = (0, 0.5, 0.15)
    V.set_pose(hero, V.SIT)
    # голова опущена, потом поднимает взгляд
    sad = dict(V.SIT)
    sad.update({'head': (18, 0, 0), 'neck': (10, 0, 0), 'chest': (10, 0, 0)})
    V.set_pose(hero, sad, frame=1)
    if shot == 'H1':
        # хук: с первого кадра лицо героя крупно и видно, шок через ~1 с, камера наезжает
        sad0 = dict(sad)
        sad0.update({'head': (8, 0, 0), 'neck': (5, 0, 0)})
        V.set_pose(hero, sad0, frame=1)
        up = dict(sad)
        up.update({'head': (-2, 0, 0), 'neck': (2, 0, 0)})
        V.set_pose(hero, up, frame=int(nf * 0.36))
        V.expr_key(hero, 'sad', 1)
        V.expr_key(hero, 'shock', int(nf * 0.36))
        cam = K.camera((0.35, -1.6, 1.12), (0.0, 0.5, 1.42), lens=32)
        cam_path(cam, 1, nf, (0.35, -1.6, 1.12), (0.15, -0.95, 1.25), (0.0, 0.5, 1.42), (0.0, 0.5, 1.4), 32, 36)
    else:
        V.blinks(hero, 1, nf, base='sad', seed=7)
        cam = K.camera((0.25, -1.4, 1.2), (0.0, 0.5, 1.4), lens=30)
        cam_path(cam, 1, nf, (0.25, -1.4, 1.2), (1.2, -5.2, 1.6), (0.0, 0.5, 1.4), (0.0, 0.5, 2.6), 30, 24)
    rc = receipts((0, 0.0, 3.2), n=46, spread=(2.6, 2.0, 1.6), seed=3)
    K.fall(rc, 1, nf, speed=0.7, seed=5)
    return hero


def shot_1a(nf):
    import set_ostozhenka as S
    S.sky_dawn()
    mm, chars = S.build(crowd=True, near=(6, 16), f0=1, f1=nf)
    hero = V.make_char('Hero')
    V.walk(hero, 1, nf, speed=1.3, start=(9.0, 14.4), heading=-0.45, z=0.15)
    V.blinks(hero, 1, nf, seed=1)
    cam = K.camera((7.4, 10.6, 0.55), (8.3, 14.0, 1.9), lens=20)
    cam_path(cam, 1, nf, (7.4, 10.6, 0.55), (7.2, 9.7, 0.65), (8.3, 14.0, 1.9), (7.7, 12.5, 1.9), 20, 20, ease=False)
    return hero


def shot_2a(nf):
    import set_cafe as S
    S.light_morning()
    mm = S.build()
    b = V.make_char('Barista', kind='female', top='shirt', top_col='#f6f3ee', legs_col='#2a2a30', hair='bun',
                    hair_col='#3a2418', hair_hi='#7a5038', iris=('#2a4a3a', '#6fbf8f'), lip='#d9606e', apron='#2f5a45',
                    shoes_col='#2a2024', h=1.66, blush=True)
    b.rig.location = (0.1, 1.65, 0.0)
    p0 = {'upperarm.R': (-30, 0, -4), 'forearm.R': (-55, 0, 22), 'upperarm.L': (-28, 0, 4), 'forearm.L': (-55, 0, -22),
          'head': (8, 0, -6), 'neck': (4, 0, 0), 'chest': (6, 0, 0)}
    p1 = dict(p0)
    p1.update({'upperarm.R': (-48, 0, -4), 'forearm.R': (-50, 0, 22), 'upperarm.L': (-46, 0, 4), 'forearm.L': (-50, 0, -22),
               'head': (4, 0, 8)})
    V.set_pose(b, p0, frame=1)
    V.set_pose(b, p1, frame=int(nf * 0.6))
    V.expr_key(b, 'normal', 1)
    V.expr_key(b, 'smile', int(nf * 0.35))
    B = C.Batch('Counter')
    S.cup(B, (0.1, 1.22, 1.16), mm, s=1.3)
    # предметы на стойке
    S.cup(B, (-0.9, 0.75, 1.16), mm, s=1.0)
    jar = V.mat('TipJar', '#cfe6f6', step=0.5, hi='#ffffff')
    B.cyl(0.08, 0.2, (-0.45, 0.62, 1.22), jar, segs=14, outline=0.004)
    C.text('ЧАЕВЫЕ', 0.03, (-0.45, 0.535, 1.22), V.mat('Ink', '#2a1e1a', step=0.2))
    B.box((0.14, 0.12, 0.1), (0.75, 0.6, 1.17), V.mat('Napkin', '#2a2a30', step=0.4), outline=0.004)
    B.done()
    cam = K.camera((0.35, -1.3, 1.36), (0.1, 1.65, 1.48), lens=42)
    cam_path(cam, 1, nf, (0.35, -1.3, 1.36), (0.3, -0.9, 1.4), (0.1, 1.65, 1.48), (0.1, 1.65, 1.5), 42, 46)
    return None


def shot_2b(nf):
    """Оплата: камера со стороны гостя на уровне стойки, терминал «890 ₽» крупно, рука с картой въезжает справа,
    за стойкой бариста (не в фокусе внимания), кофемашина, полки, неон."""
    import set_cafe as S
    S.light_morning()
    mm = S.build()
    b = V.make_char('Barista', kind='female', top='shirt', top_col='#f6f3ee', legs_col='#2a2a30', hair='bun',
                    hair_col='#3a2418', hair_hi='#7a5038', iris=('#2a4a3a', '#6fbf8f'), lip='#d9606e', apron='#2f5a45',
                    shoes_col='#2a2024', h=1.66, blush=True)
    b.rig.location = (0.55, 1.7, 0.0)
    p0 = {'upperarm.R': (-30, 0, -4), 'forearm.R': (-55, 0, 22), 'upperarm.L': (-28, 0, 4), 'forearm.L': (-55, 0, -22),
          'head': (6, 0, 0), 'neck': (2, 0, 0), 'chest': (4, 0, 0)}
    V.set_pose(b, p0, frame=1)
    V.expr_key(b, 'normal', 1)
    V.expr_key(b, 'smile', int(nf * 0.55))
    B = C.Batch('Term')
    dark = V.mat('Term', '#2a2a32', step=0.4, hi='#7a7a8a', hi_step=0.8)
    # терминал: основание + наклонённый корпус с экраном к гостю (-Y)
    B.box((0.1, 0.1, 0.03), (0.7, 0.74, 1.135), dark, outline=0.004)
    tilt = math.radians(28)
    c0 = Vector((0.7, 0.72, 1.18))
    nrm = Vector((0, -math.sin(tilt), math.cos(tilt)))
    upv = Vector((0, math.cos(tilt), math.sin(tilt)))

    def on_top(x, y, dz=0.0):
        return tuple(c0 + Vector((x, 0, 0)) + upv * y + nrm * (0.015 + dz))

    B.box((0.088, 0.16, 0.03), tuple(c0), dark, rot=(tilt, 0, 0), outline=0.004)
    B.box((0.07, 0.07, 0.003), on_top(0, -0.035, 0.0015), V.glow('TermScr', '#bfe8ff', 1.4), rot=(tilt, 0, 0))
    for i in range(3):
        for j in range(3):
            B.box((0.018, 0.012, 0.004), on_top(-0.022 + i * 0.022, 0.018 + j * 0.017, 0.002),
                  V.mat('Key', '#d9dde6', step=0.4), rot=(tilt, 0, 0))
    cro = V.mat('Croissant', '#e8a24a', shade='#a8622a', hi='#ffe0a0', step=0.42, hi_step=0.85)
    for k in range(3):
        B.sph(0.09, (0.25 + k * 0.16, 0.95 + (k % 2) * 0.06, 1.16), cro, scale=(1.4, 0.7, 0.55), segs=12, rings=6, smooth=True,
              outline=0.004)
    S.cup(B, (0.34, 0.5, 1.16), mm, s=1.2)
    jar = V.mat('TipJar', '#cfe6f6', step=0.5, hi='#ffffff')
    B.cyl(0.07, 0.17, (0.05, 0.95, 1.205), jar, segs=14, outline=0.004)
    for k in range(5):
        B.box((0.05, 0.004, 0.03), (0.05 + (k - 2) * 0.012, 0.95, 1.16 + k * 0.02), V.mat('Bill', '#c9a0d6', step=0.4),
              rot=(0, 0.3 * (k - 2), 0.4 * k))
    # табличка-домик на стойке: адрес кофейни
    tent = V.mat('Tent', '#1f2a26', step=0.4)
    for sgn in (1, -1):
        B.box((0.2, 0.004, 0.13), (1.0, 0.62 + sgn * 0.025, 1.18), tent, rot=(sgn * math.radians(20), 0, 0), outline=0.003)
    B.done()
    C.text('890 ₽', 0.024, on_top(0, -0.04, 0.0035), V.glow('TermTxt', '#0f2a44', 0.6), rot=(tilt, 0, 0), extrude=0.0)
    # чек выползает из терминала после оплаты
    R = C.Batch('Receipt')
    R.box((0.055, 0.003, 0.1), (0, 0, 0.05), V.mat('Receipt', '#fbfbf6', step=0.35), outline=0.002)
    for k in range(5):
        R.box((0.035 - 0.004 * (k % 2), 0.0035, 0.004), (0, -0.0005, 0.08 - k * 0.013), V.mat('RcInk', '#6a6a72', step=0.3))
    for o in R.done():
        o.location = on_top(0, 0.08, -0.005)
        o.rotation_euler = (math.radians(-12), 0, 0)
        o.scale = (1, 1, 0.02)
        o.keyframe_insert('scale', frame=int(nf * 0.52))
        o.scale = (1, 1, 1)
        o.keyframe_insert('scale', frame=int(nf * 0.85))
    C.text('ЧАЕВЫЕ', 0.022, (0.05, 0.878, 1.2), V.mat('Ink', '#2a1e1a', step=0.2), rot=(math.pi / 2, 0, 0), extrude=0.0)
    for txt, sz, zz, col in (('ОСТОЖЕНКА, 7', 0.021, 1.2, '#ffd36a'), ('кофе · выпечка', 0.016, 1.165, '#f4f1e6')):
        C.text(txt, sz, (1.0, 0.594 - (1.2 - zz) * 0.36, zz), V.glow('TentTxt' + col, col, 1.0),
               rot=(math.pi / 2 - math.radians(20), 0, 0), extrude=0.0)
    # рука героя с картой (рукав худи + кисть + карта), въезжает справа-снизу к терминалу
    H = C.Batch('Arm')
    sl = V.mat('Top#ff8a2a', '#ff8a2a', step=0.22)
    cuff = V.mat('Top2#e8741c', '#e8741c', step=0.22)
    skin = V.mat('Skin' + V.SKIN, V.SKIN, shade=V.SKIN_SH, step=0.45)
    H.loft([(Vector((0, 0.42, 0)), 0.07, 0.065), (Vector((0, 0.12, 0)), 0.058, 0.055), (Vector((0, 0.02, 0)), 0.054, 0.052)], sl, segs=16, outline=0.004)
    H.loft([(Vector((0, 0.03, 0)), 0.056, 0.054), (Vector((0, -0.01, 0)), 0.056, 0.054)], cuff, segs=16, outline=0.004, cap0=False, cap1=False)
    H.loft([(Vector((0, -0.005, 0)), 0.036, 0.024), (Vector((0, -0.06, 0.004)), 0.042, 0.022), (Vector((0, -0.105, 0.006)), 0.035, 0.018)],
           skin, segs=12, outline=0.003, ref=Vector((1, 0, 0)))
    H.seg((-0.03, -0.03, 0.01), (-0.045, -0.075, 0.02), 0.011, skin, segs=8, outline=0.003)
    H.box((0.054, 0.085, 0.003), (0.0, -0.13, 0.012), V.mat('Card', '#1d1d24', hi='#d9b86a', step=0.4, hi_step=0.7), outline=0.002)
    H.box((0.012, 0.016, 0.0035), (0.012, -0.15, 0.0135), V.glow('Chip', '#e9c46a', 1.2))
    arm = H.done()
    root = bpy.data.objects.new('ArmRoot', None)
    K._new(root)
    for o in arm:
        o.parent = root
    # локально рука смотрит в -Y; поворот на ~160° — тянется от гостя (справа-спереди) к терминалу
    root.rotation_euler = (math.radians(10), 0, math.radians(233))
    root.location = (1.3, 0.25, 1.15)
    root.keyframe_insert('location', frame=1)
    root.keyframe_insert('rotation_euler', frame=1)
    root.location = (0.8, 0.62, 1.255)
    root.rotation_euler = (math.radians(15), 0, math.radians(233))
    root.keyframe_insert('location', frame=int(nf * 0.4))
    root.keyframe_insert('rotation_euler', frame=int(nf * 0.4))
    root.location = (0.79, 0.625, 1.245)
    root.keyframe_insert('location', frame=int(nf * 0.5))
    root.location = (1.1, 0.4, 1.2)
    root.keyframe_insert('location', frame=nf)
    cam = K.camera((0.48, -0.05, 1.33), (0.78, 1.6, 1.42), lens=30)
    cam_path(cam, 1, nf, (0.48, -0.05, 1.33), (0.58, 0.18, 1.3), (0.78, 1.6, 1.42), (0.72, 1.6, 1.38), 30, 34)
    return None


def shot_3a(nf):
    import set_tolstogo as S
    S.sky_day()
    mm, chars = S.build(near=(-2, 16), f0=1, f1=nf)
    dog, legs = C.spitz2('Spitz', s=1.25)
    C.trot(dog, legs, 1, nf, speed=0.55, start=(6.6, 9.5), heading=0.0)
    lady = V.make_char('Lady', kind='female', top='fur', top_col='#f4efe6', top_col2='#e0d6c8', legs_col='#1f1f26',
                       hair='long', hair_col='#d9b06a', hair_hi='#fff0c0', iris=('#2a3a5a', '#6fa0d8'), lip='#c9404e',
                       boots=True, shoes_col='#e9e2d8', bag=('lux', '#8a1f2c'), h=1.7)
    V.walk(lady, 1, nf, speed=0.55, cycle=30, start=(7.9, 11.4), heading=0.0, z=0.15)
    V.blinks(lady, 1, nf, seed=4)
    leash = C.Batch('Leash')
    leash.seg((6.6, 9.3, 0.6), (7.35, 11.4, 1.0), 0.006, V.mat('LeashM', '#c9302a', step=0.4))
    lobs = leash.done()
    cam = K.camera((6.0, 4.6, 0.55), (7.0, 14.0, 2.3), lens=22)
    d = 0.55 * nf / 30
    cam_path(cam, 1, nf, (6.0, 4.6, 0.55), (6.05, 4.6 - d, 0.5), (7.0, 14.0, 2.3), (7.0, 14.0 - d, 2.2), 22, 22, ease=False)
    # поводок едет вместе: ключи
    for o in lobs:
        o.keyframe_insert('location', frame=1)
        o.location.y -= d
        o.keyframe_insert('location', frame=nf)
        K._lin(o)
    return None


def shot_3bh(nf):
    import set_tolstogo as S
    S.sky_day()
    mm, chars = S.build(near=(-2, 16), f0=1, f1=nf, crowd=False)
    hero = V.make_char('Hero')
    hero.rig.location = (6.6, 10.0, 0.15)
    hero.rig.rotation_euler = (0, 0, -0.15)
    shrug = {'upperarm.L': (-12, 0, -28), 'forearm.L': (-80, 0, 0), 'upperarm.R': (-12, 0, 28), 'forearm.R': (-80, 0, 0),
             'hand.L': (0, -60, 0), 'hand.R': (0, 60, 0), 'head': (0, 12, 0), 'neck': (0, 4, 0)}
    V.set_pose(hero, shrug, frame=1)
    V.expr_key(hero, 'sad', 1)
    cam = K.camera((6.2, 6.6, 0.9), (6.6, 10.0, 1.3), lens=28)
    return hero


def shot_4a(nf):
    import set_ostozhenka as S
    S.sky_day()
    XL = S.XL
    mm, chars = S.build(time='day', crowd=True, near=(2, 9), f0=1, f1=nf, gap=(0, 12),
                        lanes=[(XR_ := S.XR - 1.2, -1), (S.XR - 2.8, 1), (XL + 2.6, -1)])
    # интерьер агентства (x < XL), окно на x = XL
    B = C.Batch('Agency')
    wall = V.mat('AgWall', '#f2ece4', step=0.42)
    floorm = V.mat('AgFloor', '#8a7a6a', step=0.42, pattern=('checker', '#7a6a5a', 1.5))
    gold = C.gold_m()
    B.box((8, 12, 0.1), (XL - 4, 6, 0.1), floorm)
    B.box((8, 12, 0.2), (XL - 4, 6, 4.2), wall)
    B.box((0.3, 12, 4.2), (XL - 7.5, 6, 2.1), wall, outline=0.02)
    B.box((8, 0.3, 4.2), (XL - 4, 0.0, 2.1), wall, outline=0.02)
    B.box((8, 0.3, 4.2), (XL - 4, 12.0, 2.1), wall, outline=0.02)
    fr = V.mat('AgFrame', '#2a2630', step=0.4)
    B.box((0.25, 12, 0.6), (XL, 6, 0.4), fr, outline=0.01)
    B.box((0.25, 12, 0.8), (XL, 6, 3.8), fr, outline=0.01)
    for y in (0.3, 2.9, 6.4, 11.7):
        B.box((0.25, 0.16, 3.4), (XL, y, 2.1), fr, outline=0.008)
    # подвесные таблички с объявлениями (видны изнутри)
    card = V.mat('AgCard', '#fbf8f2', step=0.35)
    for i, (y, z, w) in enumerate(((2.4, 2.4, 0.9), (5.4, 2.7, 0.9), (6.9, 2.2, 0.9), (3.82, 1.28, 0.4))):
        hh = w * 1.33
        B.box((0.02, w, hh), (XL - 0.35, y, z), card, outline=0.004)
        B.box((0.025, w * 0.88, hh * 0.46), (XL - 0.36, y, z + hh * 0.2), V.mat('AgPhoto%d' % i, ['#9ab6d6', '#d6c29a', '#b6d6c2', '#d6a99a'][i], step=0.35))
        # домик на фото: стены, крыша, окна
        B.box((0.027, w * 0.4, hh * 0.18), (XL - 0.365, y, z + hh * 0.13), V.mat('AgHouse', '#f4efe6', step=0.35))
        B.box((0.028, w * 0.48, hh * 0.06), (XL - 0.366, y, z + hh * 0.25), V.mat('AgRoof', '#5a6a8a', step=0.35))
        for k in range(3):
            B.box((0.029, w * 0.06, hh * 0.06), (XL - 0.368, y - w * 0.12 + k * w * 0.12, z + hh * 0.14), mm['warm'])
        if i == 3:  # ближняя табличка стоит на стойке-ножке
            B.seg((XL - 0.33, y, 0.15), (XL - 0.33, y, z - hh / 2), 0.015, fr, segs=6)
            B.cyl(0.18, 0.03, (XL - 0.33, y, 0.15), fr, segs=12)
            continue
        B.seg((XL - 0.35, y - w * 0.44, z + hh / 2), (XL - 0.35, y - w * 0.44, 4.1), 0.004, fr, segs=4)
        B.seg((XL - 0.35, y + w * 0.44, z + hh / 2), (XL - 0.35, y + w * 0.44, 4.1), 0.004, fr, segs=4)
    # стол, макет дома, растение
    wood = V.mat('AgWood', '#3a2a22', step=0.42, hi='#8a6a4a')
    B.box((1.8, 0.9, 0.06), (XL - 3.2, 4.5, 0.78), wood, outline=0.008)
    B.box((0.1, 0.8, 0.75), (XL - 4.0, 4.5, 0.4), wood)
    B.box((0.1, 0.8, 0.75), (XL - 2.4, 4.5, 0.4), wood)
    B.box((0.4, 0.4, 0.5), (XL - 3.4, 4.4, 1.06), V.mat('Maket', '#f4f1ea', step=0.4), outline=0.006)
    B.box((0.3, 0.3, 0.3), (XL - 3.4, 4.4, 1.45), gold, outline=0.004)
    B.cyl(0.25, 0.5, (XL - 0.9, 9.8, 0.35), V.mat('Pot', '#2b2a30', step=0.4), outline=0.006)
    for k in range(9):
        a = k * 0.7
        B.sph(0.18, (XL - 0.9 + math.cos(a) * 0.2, 9.8 + math.sin(a) * 0.2, 0.8 + (k % 3) * 0.25), V.mat('Leaf', '#4a8a5a', shade='#2a5a3a', step=0.4), scale=(1, 1, 0.6), segs=10, rings=5, smooth=True, outline=0.004)
    B.done()
    # стекло с бликами
    glass = V.mat('AgGlass', '#cfe6ff', step=0.5, alpha=0.05, fog=False)
    gl = C.Batch('Glass')
    streak = V.mat('Streak', '#ffffff', emit=0.9, alpha=0.18, fog=False)
    for k, yy in enumerate((3.2, 5.6, 6.2)):
        gl.box((0.022, 0.18 + 0.12 * (k % 2), 4.0), (XL + 0.025, yy, 2.1), streak, rot=(0.5, 0, 0))
    gl.done()
    # текст ценника на ближней табличке
    C.text('360 000 000 ₽', 0.042, (XL - 0.37, 3.82, 1.15), V.mat('PriceRed', '#d8283a', step=0.2),
           rot=(math.pi / 2, 0, -math.pi / 2))
    C.text('ОСТОЖЕНКА · 120 м²', 0.026, (XL - 0.37, 3.82, 1.09), V.mat('Ink', '#2a1e1a', step=0.2),
           rot=(math.pi / 2, 0, -math.pi / 2))
    C.text('ПРОДАЁТСЯ', 0.026, (XL - 0.37, 3.82, 1.215), V.mat('InkG', '#2f5a45', step=0.2),
           rot=(math.pi / 2, 0, -math.pi / 2))
    # герой снаружи прижался к стеклу: лицом к -X
    hero = V.make_char('Hero')
    hero.rig.location = (XL + 0.44, 4.6, 0.15)
    hero.rig.rotation_euler = (0, 0, -math.pi / 2)
    press = {'upperarm.L': (-58, -32, 0), 'forearm.L': (-82, 0, 0), 'upperarm.R': (-58, 32, 0), 'forearm.R': (-82, 0, 0),
             'hand.L': (0, 0, 0), 'hand.R': (0, 0, 0), 'chest': (8, 0, 0), 'neck': (6, 0, 0), 'head': (4, 0, 0)}
    V.set_pose(hero, press, frame=1)
    look_l = dict(press)
    look_l['head'] = (4, 0, 8)
    look_r = dict(press)
    look_r['head'] = (4, 0, -8)
    V.set_pose(hero, look_l, frame=int(nf * 0.4))
    V.set_pose(hero, look_r, frame=int(nf * 0.75))
    V.expr_key(hero, 'shock', 1)
    V.expr_key(hero, 'rub', int(nf * 0.35))
    cam = K.camera((XL - 1.75, 3.45, 1.4), (XL + 0.4, 4.4, 1.5), lens=25)
    cam_path(cam, 1, nf, (XL - 1.75, 3.45, 1.4), (XL - 1.4, 3.6, 1.46), (XL + 0.4, 4.4, 1.5), (XL + 0.4, 4.42, 1.54), 25, 28)
    return hero


def shot_4c(nf):
    import set_ostozhenka as S
    S.sky_day()
    mm, chars = S.build(time='day', crowd=True, near=(8, 20), f0=1, f1=nf)
    XR = S.XR
    B = C.Batch('Mat')
    matm = V.mat('Doormat', '#7a5a3a', shade='#4a3424', step=0.4, pattern=('stripes', '#6a4a2e', 0.05, 'X'))
    B.box((0.9, 1.5, 0.04), (XR - 0.75, 14.0, 0.17), matm, outline=0.006)
    C.text('ДОБРО', 0.16, (XR - 0.8, 14.0, 0.195), V.mat('MatTxt', '#e9d6b0', step=0.3), rot=(0, 0, -math.pi / 2))
    tag = V.mat('Tag', '#fbf8f2', step=0.35)
    B.box((0.22, 0.4, 0.006), (XR - 1.0, 13.72, 0.2), tag, rot=(0, 0, -0.25), outline=0.003)
    B.cyl(0.012, 0.004, (XR - 1.0 + 0.07, 13.72 + 0.17, 0.205), V.mat('TagHole', '#c9302a', step=0.4), segs=8)
    B.seg((XR - 0.93, 13.89, 0.205), (XR - 0.8, 14.1, 0.2), 0.003, V.mat('TagStr', '#c9302a', step=0.4))
    B.done()
    C.text('3 000 000 ₽', 0.05, (XR - 1.03, 13.72, 0.206), V.mat('PriceRed', '#d8283a', step=0.2), rot=(0, 0, -0.25 - math.pi / 2), extrude=0.0)
    C.text('КОВРИК', 0.03, (XR - 0.95, 13.72, 0.206), V.mat('Ink', '#2a1e1a', step=0.2), rot=(0, 0, -0.25 - math.pi / 2), extrude=0.0)
    cam = K.camera((XR - 6.0, 12.8, 1.9), (XR, 14.0, 2.4), lens=22)
    cam_path(cam, 1, nf, (XR - 6.0, 12.8, 1.9), (XR - 1.55, 13.7, 1.5), (XR, 14.0, 2.4), (XR - 0.8, 13.8, 0.2), 22, 30)
    return None


def shot_5a(nf):
    import set_embankment as S
    S.sky_day()
    mm, chars = S.build(near=(2, 16), f0=1, f1=nf, lanes=[(-3.0, 1), (-2.0, -1), (2.45, 1)])
    hero = V.make_char('Hero')
    sp = 3.2
    y0 = 14.0
    V.walk(hero, 1, nf, speed=sp, cycle=18, start=(0.9, y0), heading=0.0, run=True, z=0.15)
    V.expr_key(hero, 'smile', 1)
    d = sp * nf / 30
    # камера пятится перед героем, чуть сбоку от дорожки, низко; за ним — мост и Москва-Сити
    cam = K.camera((0.15, y0 - 3.0, 1.05), (0.9, y0 + 6.0, 1.75), lens=28)
    cam_path(cam, 1, nf, (0.15, y0 - 3.0, 1.05), (0.2, y0 - 2.7 - d, 1.0), (0.9, y0 + 6.0, 1.75), (0.85, y0 + 6.0 - d, 1.7), 28, 30, ease=False)
    # бегуны на фоне
    import anime_crowd as CR
    rng = random.Random(8)
    for i, (x, y, dirn) in enumerate(((2.2, 24, -1), (-0.8, 36, 1), (2.0, 46, -1))):
        r = V.make_char('Run%d' % i, **CR.spec(rng, 'man'))
        V.walk(r, 1, nf, speed=2.8, cycle=18, start=(x, y), heading=math.pi if dirn > 0 else 0.0, run=True, z=0.15)
    return hero


def shot_6b(nf):
    import set_restaurant as S
    S.light_evening()
    mm = S.build()
    hero = V.make_char('Hero', rim=('#ffd9a8', 0.8))
    hero.rig.location = (0.0, 1.85, 0.0)
    sitp = dict(V.SIT)
    sitp['hips_loc'] = (0, -0.43, 0)
    sitp.update({'upperarm.L': (-50, 0, 18), 'forearm.L': (-60, 0, -10), 'upperarm.R': (-50, 0, -18),
                 'forearm.R': (-60, 0, 10)})
    V.set_pose(hero, sitp, frame=1)
    open_ = dict(sitp)
    open_.update({'upperarm.L': (-55, 0, 30), 'forearm.L': (-55, 0, -30), 'upperarm.R': (-55, 0, -30),
                  'forearm.R': (-55, 0, 30), 'head': (-6, 0, 0), 'chest': (-6, 0, 0)})
    V.set_pose(hero, open_, frame=int(nf * 0.3))
    V.expr_key(hero, 'normal', 1)
    V.expr_key(hero, 'shock', int(nf * 0.3))
    # стул
    B = C.Batch('Chair')
    wood = V.mat('RWood', '#7a4a32', shade='#4a2a1e', hi='#b07a52', step=0.4, hi_step=0.85, floodlit=True)
    B.box((0.5, 0.5, 0.06), (0, 1.95, 0.45), wood, outline=0.006)
    B.box((0.5, 0.06, 0.6), (0, 2.2, 0.78), wood, outline=0.006)
    for sx in (-0.2, 0.2):
        for sy in (1.75, 2.15):
            B.box((0.04, 0.04, 0.45), (sx, sy, 0.22), wood)
    # меню: две обложки, раскрывается
    B.done()
    menu = C.Batch('Menu')
    cov = V.mat('MenuCover', '#3a1f2a', hi='#d9b86a', step=0.4, hi_step=0.8, floodlit=True)
    menu.box((0.24, 0.008, 0.34), (-0.12, 0, 0), cov, outline=0.003)
    lpage = menu.done()[0]
    menu2 = C.Batch('Menu2')
    menu2.box((0.24, 0.008, 0.34), (0.12, 0, 0), cov, outline=0.003)
    rpage = menu2.done()[0]
    glowp = C.Batch('MenuGlow')
    glowp.box((0.42, 0.004, 0.28), (0, 0.012, 0), V.glow('MenuLight', '#ffe8b8', 1.1))
    gob = glowp.done()[0]
    piv = bpy.data.objects.new('MenuPivot', None)
    K._new(piv)
    piv.location = (0.0, 1.35, 1.02)
    piv.rotation_euler = (math.radians(-62), 0, 0)
    for o in (lpage, rpage, gob):
        o.parent = piv
    lpage.rotation_euler = (0, 0, math.radians(-85))
    rpage.rotation_euler = (0, 0, math.radians(85))
    lpage.keyframe_insert('rotation_euler', frame=1)
    rpage.keyframe_insert('rotation_euler', frame=1)
    lpage.rotation_euler = (0, 0, math.radians(-15))
    rpage.rotation_euler = (0, 0, math.radians(15))
    lpage.keyframe_insert('rotation_euler', frame=int(nf * 0.3))
    rpage.keyframe_insert('rotation_euler', frame=int(nf * 0.3))
    gob.scale = (0.01, 1, 1)
    gob.keyframe_insert('scale', frame=int(nf * 0.22))
    gob.scale = (1, 1, 1)
    gob.keyframe_insert('scale', frame=int(nf * 0.3))
    K.point((0, 1.2, 1.1), energy=0.1, col='#fff2c0', r=0.05)
    cam = K.camera((0.35, -0.6, 1.35), (0.0, 1.8, 1.3), lens=32)
    cam_path(cam, 1, nf, (0.4, -0.9, 1.3), (0.15, 0.25, 1.25), (0.0, 1.8, 1.25), (0.0, 1.85, 1.2), 30, 36)
    return hero


BUILD = {'H1': lambda nf: shot_night('H1', nf), '7': lambda nf: shot_night('7', nf), '1a': shot_1a, '2a': shot_2a,
         '2b': shot_2b, '3a': shot_3a, '3bh': shot_3bh, '4a': shot_4a, '4c': shot_4c, '5a': shot_5a, '6b': shot_6b}


def build(shot, scale=1.0, samples=16):
    V.reset()
    K.setup(int(1080 * scale), int(1920 * scale), samples=samples)
    nf = nframes(shot)
    sc = bpy.context.scene
    sc.frame_start, sc.frame_end = 1, nf
    hero = BUILD[shot](nf)
    return nf, hero


if __name__ == '__main__':
    argv = sys.argv[sys.argv.index('--') + 1:]
    shot, scale, step, outdir = argv[0], float(argv[1]), int(argv[2]), argv[3]
    nf, hero = build(shot, scale, samples=int(os.environ.get('KH_SAMPLES', '16')))
    sc = bpy.context.scene
    sc.frame_step = step
    od = os.path.join(outdir, shot)
    os.makedirs(od, exist_ok=True)
    sc.render.filepath = od + '/'
    if os.environ.get('KH_JPEG'):
        sc.render.image_settings.file_format = 'JPEG'
        sc.render.image_settings.quality = 93
    only = argv[4] if len(argv) > 4 else None
    if only == 'proj':
        if hero is not None:
            hero_proj(hero, sc, nf, os.path.join(outdir, f'proj_{shot}.json'))
        sys.exit(0)
    if only:
        for f in only.split(','):
            sc.frame_set(int(f))
            sc.render.filepath = od + f'/{int(f):04d}' + ('.jpg' if os.environ.get('KH_JPEG') else '.png')
            bpy.ops.render.render(write_still=True)
    else:
        bpy.ops.render.render(animation=True)
