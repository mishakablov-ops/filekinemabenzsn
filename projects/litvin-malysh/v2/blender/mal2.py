"""«Сын Литвина» v2 (13.12.2026): герои на арматуре anime_v2 (как принятый khamovniki v2) и реквизит.
Малыш — make_char взрослого скелета + масштаб костей (голова больше, ноги короче, руки меньше), опускается на пол
по реальному низу подошв. Кепка, цепь, уши зайчика — меши на костях. Ничего не висит в воздухе: ground_off()."""
import math, random
import bpy, bmesh
from mathutils import Vector, Matrix, Euler
import anime_kit as K
import anime_v2 as V
import anime_city as C

EXPRS_B = V.EXPRS + ['talk', 'angry', 'yell', 'smirk', 'growl']
GI = V.GI


def gold():
    return V.mat('Gold', '#f6c445', shade='#b0781c', hi='#fff6c8', step=0.42, hi_step=0.8, floodlit=True)


# ---------------------------------------------------------------- пропорции ребёнка
def kidify(ch, head=1.85, leg=0.62, leg_w=1.2, arm=0.8, torso=0.74, arm_w=1.12):
    """Пропорции ребёнка: корпус короче (hips/spine по Y), голова больше, ноги короче и толще, руки меньше.
    Голова, плечи и бёдра не наследуют масштаб родителя (inherit_scale NONE) — без перекосов."""
    p = ch.rig.pose.bones
    bones = ch.rig.data.bones
    for n in ('head', 'upperarm.L', 'upperarm.R', 'thigh.L', 'thigh.R'):
        bones[n].inherit_scale = 'NONE'
    p['hips'].scale = (1.0, torso, 1.0)
    p['spine'].scale = (1.04, 0.9, 1.04)
    p['head'].scale = (head, head, head)
    for s in ('.L', '.R'):
        p['thigh' + s].scale = (leg_w, leg, leg_w)
        p['upperarm' + s].scale = (arm * arm_w, arm * 0.95, arm * arm_w)
    ch.kid = (head, leg, arm)
    ch.zoff = ground_off(ch)
    return ch


def ground_off(ch):
    """Насколько поднять корень, чтобы низ подошв встал на z=0 (в текущей позе)."""
    rig = ch.rig
    keep = rig.location.copy(), rig.rotation_euler.copy()
    rig.location = (0, 0, 0)
    rig.rotation_euler = (0, 0, 0)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    mz = 1e9
    for ob in rig.children:
        if ob.type != 'MESH' or not (ob.name.endswith('_soles') or ob.name.endswith('_shoes')):
            continue
        ev = ob.evaluated_get(dg)
        me = ev.to_mesh()
        mw = ob.matrix_world
        for v in me.vertices:
            mz = min(mz, (mw @ v.co).z)
        ev.to_mesh_clear()
    rig.location, rig.rotation_euler = keep
    return -mz if mz < 1e8 else 0.0


def place(ch, x, y, ground=0.0, heading=0.0):
    ch.rig.location = (x, y, ground + getattr(ch, 'zoff', 0.0))
    ch.rig.rotation_euler = (0, 0, heading)
    return ch


def sit_on(ch, seat_z, butt=0.075):
    """Опустить/поднять корень так, чтобы таз (голова кости hips) оказался на butt выше сиденья seat_z (мир)."""
    bpy.context.view_layer.update()
    hz = (ch.rig.matrix_world @ ch.rig.pose.bones['hips'].head).z
    ch.rig.location.z += seat_z + butt - hz
    return ch


def face_to(ch, target):
    """Повернуть корень лицом (−Y локально) к точке."""
    d = Vector(target) - ch.rig.location
    ch.rig.rotation_euler = (0, 0, math.atan2(d.x, -d.y))


# ---------------------------------------------------------------- меши на костях
def _bm():
    return V._new_bm()


def _head_c():
    P = V.proportions('male')
    return Vector((0, -0.004, P['head0'] + 0.09 * 1.13)), 0.1 * 1.13


def cap_mesh(ch, col='#16161c', col2='#f6c445', back=True, name='cap', yaw=38.0):
    """Кепка (козырёк назад по умолчанию) — меш на кости head. Возвращает объект."""
    hc, R = _head_c()
    bm, dl = _bm()
    rings = []
    for i in range(7):
        s = i / 6
        z = R * (0.13 + 1.0 * s)
        r = R * 1.21 * math.sqrt(max(0.0, 1 - (s * 0.985) ** 2.3)) + 0.003
        rings.append((hc + Vector((0, R * 0.04, z)), r, r * 1.05, {'head': 1}))
    V.loft_bm(rings, segs=22, cap0=False, cap1=True, bm=bm, groups=GI, dl=dl)
    sgn = 1 if back else -1
    # козырёк: плоская изогнутая пластина
    vs = []
    nu, nv = 9, 4
    for i in range(nu):
        a = math.radians(-62 + 124 * i / (nu - 1))
        row = []
        for j in range(nv):
            rr = R * (1.12 + 0.78 * j / (nv - 1))
            x = math.sin(a) * rr * (1 - 0.18 * j / (nv - 1))
            y = sgn * math.cos(a) * rr
            z = R * (0.16 - 0.06 * (j / (nv - 1)) ** 2) - abs(math.sin(a)) * R * 0.05
            ya = math.radians(yaw)
            x, y = x * math.cos(ya) - y * math.sin(ya), x * math.sin(ya) + y * math.cos(ya)
            v = bm.verts.new(hc + Vector((x, y + R * 0.04, z)))
            v[dl][GI['head']] = 1.0
            row.append(v)
        vs.append(row)
    for a_, b_ in zip(vs[:-1], vs[1:]):
        for j in range(nv - 1):
            f = (a_[j], b_[j], b_[j + 1], a_[j + 1]) if back else (a_[j], a_[j + 1], b_[j + 1], b_[j])
            bm.faces.new(f)
    ob = V._group_ob(ch.name + '_' + name, bm, ch.rig, GI, V._cm('Cap' + col, col, step=0.3, hi='#5a5a70', hi_step=0.86),
                     outline=0.006, subsurf=1, thick=0.008)
    # пуговка и золотой значок спереди тульи
    bm, dl = _bm()
    V.loft_bm([(hc + Vector((0, R * 0.04, R * 1.12)), R * 0.11, R * 0.11, {'head': 1}),
               (hc + Vector((0, R * 0.04, R * 1.2)), R * 0.09, R * 0.09, {'head': 1})], segs=10, bm=bm, groups=GI, dl=dl)
    fz = sgn
    c = hc + Vector((0, fz * R * 1.1, R * 0.62))
    V.loft_bm([(c, R * 0.2, R * 0.13, {'head': 1}), (c + Vector((0, fz * R * 0.06, 0)), R * 0.18, R * 0.11, {'head': 1})],
              segs=12, bm=bm, groups=GI, dl=dl, ref=Vector((1, 0, 0)))
    V._group_ob(ch.name + '_' + name + 'B', bm, ch.rig, GI, gold(), outline=0.004, subsurf=1)
    return ob


def _surface(ch, suffixes=('_top', '_hood', '_strings', '_neck')):
    """BVH поверхности одежды в координатах рига (в текущей позе)."""
    from mathutils.bvhtree import BVHTree
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    inv = ch.rig.matrix_world.inverted()
    verts, polys = [], []
    for ob in ch.rig.children:
        if ob.type != 'MESH' or not ob.name.endswith(suffixes):
            continue
        ev = ob.evaluated_get(dg)
        me = ev.to_mesh()
        mw = inv @ ob.matrix_world
        o = len(verts)
        verts += [mw @ v.co for v in me.vertices]
        polys += [tuple(i + o for i in pl.vertices) for pl in me.polygons]
        ev.to_mesh_clear()
    return BVHTree.FromPolygons(verts, polys)


def chain_mesh(ch, half_w=0.15, drop=0.2, link=0.019, pend=True):
    """Толстая золотая цепь поверх худи: U от плеч к груди, звенья лежат на поверхности (рейкаст спереди); кулон."""
    P = V.proportions('male')
    bvh = _surface(ch)
    zt = P['neck0'] - 0.005
    n = 34
    pts = []
    for k in range(n + 1):
        t = -math.pi / 2 + math.pi * k / n
        x = half_w * math.sin(t)
        z = zt - drop * (math.cos(t) ** 1.4)
        hit = bvh.ray_cast(Vector((x, -1.0, z)), Vector((0, 1, 0)))
        y = (hit[0].y if hit[0] is not None else -0.15) - link * 0.8
        pts.append(Vector((x, y, z)))
    bm, dl = _bm()
    for k in range(n):
        p, q = pts[k], pts[k + 1]
        d = q - p
        c_ = (p + q) / 2
        rx = link * (1.0 if k % 2 else 0.72)
        ref = Vector((0, 1, 0)) if k % 2 else Vector((0, 0, 1))
        V.loft_bm([(c_ - d * 0.48, rx, link * 0.55, {'chest': 1}), (c_ + d * 0.48, rx, link * 0.55, {'chest': 1})], segs=8,
                  bm=bm, groups=GI, dl=dl, ref=ref.cross(d.normalized()) if ref.cross(d.normalized()).length > 0.1 else Vector((1, 0, 0)))
    if pend:
        c = pts[n // 2] + Vector((0, 0, -0.05))
        hit = bvh.ray_cast(Vector((c.x, -1.0, c.z)), Vector((0, 1, 0)))
        cy = (hit[0].y if hit[0] is not None else c.y) - 0.012
        for (r_, dy) in ((0.05, 0.0), (0.036, -0.008)):
            V.loft_bm([(Vector((c.x, cy + 0.006 + dy, c.z)), r_, r_, {'chest': 1}),
                       (Vector((c.x, cy - 0.006 + dy, c.z)), r_, r_, {'chest': 1})], segs=20, bm=bm, groups=GI, dl=dl,
                      ref=Vector((1, 0, 0)))
    return V._group_ob(ch.name + '_chain', bm, ch.rig, GI, gold(), outline=0.004, subsurf=1)


def bunny_ears(ch, col='#fbf7f2', inner='#ffb3c6', name='ears'):
    """Ободок с ушами зайчика (меш на голове)."""
    hc, R = _head_c()
    bm, dl = _bm()
    bm2, dl2 = _bm()
    for s in (1, -1):
        base = hc + Vector((s * R * 0.45, R * 0.1, R * 1.02))
        d = Vector((s * 0.22, 0.12, 1)).normalized()
        rings = []
        for i in range(7):
            u = i / 6
            w = R * (0.2 + 0.18 * math.sin(math.pi * min(1, u * 1.1)))
            rings.append((base + d * R * 2.1 * u + Vector((0, 0, 0)) + Vector((s * 0.0, 0.0, 0)), w, w * 0.32, {'head': 1}))
        V.loft_bm(rings, segs=12, bm=bm, groups=GI, dl=dl, ref=Vector((1, 0, 0)))
        rings2 = [(c + Vector((0, -R * 0.05, 0)), rx * 0.6, ry * 0.5, w) for (c, rx, ry, w) in rings[1:-1]]
        V.loft_bm(rings2, segs=10, bm=bm2, groups=GI, dl=dl2, ref=Vector((1, 0, 0)))
    # ободок
    rings = []
    for i in range(11):
        a = math.radians(-80 + 160 * i / 10)
        rings.append((hc + Vector((math.sin(a) * R * 1.12, R * 0.1, math.cos(a) * R * 1.12 + R * 0.05)), R * 0.05, R * 0.05,
                      {'head': 1}))
    V.loft_bm(rings, segs=8, bm=bm, groups=GI, dl=dl)
    o1 = V._group_ob(ch.name + '_' + name, bm, ch.rig, GI, V._cm('Ear' + col, col, step=0.3, shade='#c8c8e0'), outline=0.006,
                     subsurf=1)
    o2 = V._group_ob(ch.name + '_' + name + 'In', bm2, ch.rig, GI, V._cm('EarIn' + inner, inner, step=0.3), outline=0,
                     subsurf=1)
    return [o1, o2]


def glasses_mesh(ch, col='#101014', lens='#2a2f44'):
    """Детские тёмные очки (на лбу/на глазах) — меш на голове."""
    hc, R = _head_c()
    bm, dl = _bm()
    for s in (1, -1):
        c = hc + Vector((s * R * 0.4, -R * 1.02, -R * 0.2))
        V.loft_bm([(c + Vector((0, 0.004, 0)), R * 0.3, R * 0.24, {'head': 1}), (c + Vector((0, -0.004, 0)), R * 0.3, R * 0.24, {'head': 1})],
                  segs=14, bm=bm, groups=GI, dl=dl, ref=Vector((1, 0, 0)))
    V.loft_bm([(hc + Vector((-R * 0.12, -R * 1.04, -R * 0.15)), R * 0.03, R * 0.03, {'head': 1}),
               (hc + Vector((R * 0.12, -R * 1.04, -R * 0.15)), R * 0.03, R * 0.03, {'head': 1})], segs=6, bm=bm, groups=GI, dl=dl)
    return V._group_ob(ch.name + '_glasses', bm, ch.rig, GI, V.mat('Shades', lens, hi='#9ab0ff', step=0.4, hi_step=0.7,
                                                                   floodlit=True), outline=0.005, subsurf=1)


# ---------------------------------------------------------------- герои
def malysh(name='Malysh', cap=True, chain=True, ears=False, glasses=False, rim=('#fff1d6', 0.9), outfit='hoodie'):
    """Сын Литвина: чёрное худи, джоггеры, белые кроссовки, кепка назад, толстая цепь. Рост ≈ 0.95 м."""
    ch = V.make_char(name, kind='male', h=1.08, top='hoodie', top_col='#1c1c24', top_col2='#2c2c36',
                     legs_col='#26262e', shoes_col='#f7f7f7', sole_col='#d9dbe4', hair='short', hair_col='#4a2e1e',
                     hair_hi='#8a5a3a', iris=('#3a2414', '#b9772f'), girth=1.32, rim=rim, exprs=EXPRS_B,
                     face_key='malysh_b12', blush=False)
    ch.cap = cap_mesh(ch) if cap else None
    ch.chain = chain_mesh(ch) if chain else None
    ch.ears = bunny_ears(ch) if ears else None
    ch.glasses = glasses_mesh(ch) if glasses else None
    kidify(ch)
    V.rest_pose(ch)
    return ch


KID_TOPS = ['#ff8fb0', '#7fc8ff', '#ffd25a', '#8fe08a', '#c79bff', '#ff9a5a', '#5ad0c0', '#ff6a6a']
KID_HAIR = ['#3a2418', '#1f1a22', '#8a5a34', '#d9b06a', '#5a3624']
KID_IRIS = [('#3b2412', '#c9853a'), ('#2a3a5a', '#6fa0d8'), ('#2a4a3a', '#6fbf8f')]


def kid(name, seed=0, girl=None, top_col=None, h=1.06, head=1.75, leg=0.64, exprs=None, rim=None, girth=1.2):
    rng = random.Random(seed)
    girl = rng.random() < 0.5 if girl is None else girl
    iris = KID_IRIS[seed % len(KID_IRIS)]
    hc = KID_HAIR[rng.randrange(len(KID_HAIR))]
    exprs = exprs or V.EXPRS
    ch = V.make_char(name, kind='female' if girl else 'male', h=h, top='hoodie' if rng.random() < 0.5 else 'shirt',
                     top_col=top_col or KID_TOPS[rng.randrange(len(KID_TOPS))], legs_col=rng.choice(['#3a4a7a', '#5a5a6a', '#7a3a5a', '#2a3a5a']),
                     shoes_col=rng.choice(['#f5f5f5', '#ff6a8a', '#5aa0ff', '#ffd25a']), hair=('bob' if girl and rng.random() < 0.6 else
                     ('bun' if girl else rng.choice(['short', 'spiky']))), hair_col=hc, iris=iris, girth=girth, rim=rim,
                     exprs=exprs, face_key=('kg' if girl else 'kb') + '_%d_%d' % (seed % len(KID_IRIS), len(exprs)),
                     blush=girl, skirt=(rng.choice(['#ff8fb0', '#c79bff', '#7fc8ff']) if girl and rng.random() < 0.5 else None))
    kidify(ch, head=head, leg=leg)
    V.rest_pose(ch)
    return ch


def bully(name='Bully', rim=None):
    """Старший задира: плотный, в полосатом свитере, ёжик."""
    ch = V.make_char(name, kind='male', h=1.3, top='shirt', top_col='#d8423a', top_col2='#f2efe8', legs_col='#3a4a6a',
                     shoes_col='#2a2a30', sole_col='#f2f2f2', hair='spiky', hair_col='#c9893a', hair_hi='#f0c070',
                     iris=('#2a3a5a', '#6fa0d8'), girth=1.45, rim=rim, exprs=EXPRS_B, face_key='bully_b12')
    kidify(ch, head=1.5, leg=0.72, leg_w=1.25, arm=0.88, torso=0.85)
    V.rest_pose(ch)
    return ch


def teacher(name='Teacher', rim=None):
    ch = V.make_char(name, kind='female', h=1.68, top='shirt', top_col='#7fb7a6', legs_col='#3a3a5a', shoes_col='#5a3a3a',
                     hair='bun', hair_col='#6a3a22', hair_hi='#a8673a', iris=('#2a4a3a', '#6fbf8f'), lip='#e0707a',
                     skirt='#5a6aa0', exprs=EXPRS_B, face_key='teacher_b12', rim=rim, apron='#fff2d6')
    ch.zoff = ground_off(ch)
    V.rest_pose(ch)
    return ch


def parent_adult(name, seed=0, rim=None, girl=None, exprs=None):
    """Родитель на утреннике (лёгкая одежда, Дубай)."""
    rng = random.Random(seed)
    girl = rng.random() < 0.6 if girl is None else girl
    hc = rng.choice(['#1f1a22', '#3a2418', '#5a3624', '#8a5a34', '#d9b06a', '#2a2a36'])
    iris = KID_IRIS[seed % len(KID_IRIS)]
    if girl:
        col = rng.choice(['#f6efe4', '#e8c9a8', '#ffd0dc', '#c9e0f4', '#1f1f26', '#e6d2ff', '#f2e2b8'])
        sp = dict(kind='female', top='shirt', top_col=col, legs_col=rng.choice(['#2a2a33', '#e9e2d6', '#4a3a5a']),
                  hair=rng.choice(['long', 'bob', 'bun', 'long']), hair_col=hc, hair_hi='#9a7a5a', iris=iris,
                  lip=rng.choice(['#d9606e', '#b8404e', '#e08a8a']), shoes_col=rng.choice(['#e9e2d8', '#2a2024', '#c9a27a']),
                  skirt=rng.choice([None, '#e9e2d6', '#3a3a4a', '#c97a8a']), h=rng.uniform(1.62, 1.72),
                  bag=rng.choice([None, ('lux', rng.choice(['#8a1f2c', '#1f1f24', '#e9d9c2']))]))
    else:
        col = rng.choice(['#f4f4f0', '#1f2433', '#d9c9a8', '#8aa0b8', '#2a2a30', '#ffffff'])
        sp = dict(kind='male', top='shirt', top_col=col, legs_col=rng.choice(['#1f1f26', '#3a3a44', '#d9cdb5']),
                  hair='short', hair_col=hc, hair_hi='#7a6a5a', iris=iris, shoes_col=rng.choice(['#f2f2f2', '#1f1a1a', '#6a4a32']),
                  h=rng.uniform(1.76, 1.88))
    sp.pop('bag', None)
    ch = V.make_char(name, rim=rim, exprs=exprs or ['normal', 'blink', 'smile', 'shock'],
                     face_key=('pa_f' if girl else 'pa_m') + '_%d' % (seed % len(KID_IRIS)), **sp)
    ch.zoff = ground_off(ch)
    ch.girl = girl
    return ch


# ---------------------------------------------------------------- прикрепить объект к кости
def attach(ob, ch, bone, offset=(0, 0, 0), rot=(0, 0, 0)):
    """Жёстко прикрепить объект к кости (следует за анимацией). offset/rot — в осях кости, метры мира."""
    bpy.context.view_layer.update()
    rig = ch.rig
    pbn = rig.pose.bones[bone]
    pm = rig.matrix_world @ pbn.matrix @ Matrix.Translation((0, pbn.bone.length, 0))
    loc, q, sc = pm.decompose()
    want = Matrix.LocRotScale(loc, q, Vector((1, 1, 1))) @ Matrix.LocRotScale(Vector(offset), Euler(rot).to_quaternion(),
                                                                             Vector((1, 1, 1)))
    ob.parent = rig
    ob.parent_type = 'BONE'
    ob.parent_bone = bone
    ob.matrix_parent_inverse = Matrix.Identity(4)
    ob.matrix_basis = pm.inverted() @ want
    return ob


def group(name, obs):
    root = bpy.data.objects.new(name, None)
    K._new(root)
    for o in obs:
        o.parent = root
    return root


# ---------------------------------------------------------------- реквизит
def phone(name='Phone', screen='#bfe3ff', glow_k=1.6, s=1.0, flash=True):
    """Телефон стоймя: экран к −Y, камера и вспышка к +Y."""
    B = C.Batch(name)
    B.box((0.075 * s, 0.009 * s, 0.155 * s), (0, 0, 0), V.mat('PhoneBody', '#1a1a22', hi='#6a6a8a', step=0.4, floodlit=True),
          outline=0.002)
    B.box((0.066 * s, 0.002 * s, 0.14 * s), (0, -0.0055 * s, 0), V.glow('Screen' + screen, screen, glow_k))
    B.box((0.02 * s, 0.002 * s, 0.02 * s), (0.02 * s, -0.0068 * s, 0.055 * s), V.glow('RecDot', '#ff2a3a', 2.4))
    B.cyl(0.012 * s, 0.004 * s, (-0.02 * s, 0.006 * s, 0.055 * s), V.mat('Lens', '#0a0a10', step=0.4, floodlit=True),
          rot=(math.pi / 2, 0, 0), segs=10)
    if flash:
        B.cyl(0.008 * s, 0.004 * s, (0.0, 0.006 * s, 0.06 * s), V.glow('Flash', '#fffbe8', 3.0), rot=(math.pi / 2, 0, 0), segs=8)
    obs = B.done()
    return group(name, obs)


def tablet(name='Tablet', screen='#9fd0ff'):
    B = C.Batch(name)
    B.box((0.24, 0.012, 0.17), (0, 0, 0), V.mat('TabBody', '#e8e8f0', step=0.4, floodlit=True), outline=0.003)
    B.box((0.22, 0.003, 0.15), (0, -0.0065, 0), V.glow('TabScr', screen, 1.5))
    return group(name, B.done())


def kid_car(name='KidCar', col='#ffd21f', top_open=True, trunk=None):
    """Детский электромобиль-суперкар (≈1.25 м): клин, крылья, фары, руль, сиденье. Капот −Y. Возвращает корень и
    словарь деталей (seat — точка сиденья, wheel — руль, trunk — крышка багажника)."""
    B = C.Batch(name)
    body = V.mat('KCar' + col, col, shade='#c07a10', hi='#fff6b0', step=0.42, hi_step=0.86, floodlit=True)
    blk = V.mat('KCarBlk', '#18181e', hi='#55556a', step=0.4, hi_step=0.85, floodlit=True)
    rimm = V.mat('KCarRim', '#c9ccd6', hi='#ffffff', step=0.4, hi_step=0.8, floodlit=True)
    glass = V.mat('KCarGl', '#9fd0f0', shade='#5a88b0', hi='#ffffff', step=0.45, hi_step=0.75, floodlit=True)
    L, W = 1.25, 0.66
    # корпус: низ + клиновидный нос + задние крылья
    B.loft([((0, -L / 2, 0.25), W * 0.38, 0.06), ((0, -L * 0.3, 0.27), W * 0.47, 0.11), ((0, 0.0, 0.3), W * 0.5, 0.14),
            ((0, L * 0.3, 0.32), W * 0.5, 0.15), ((0, L / 2, 0.31), W * 0.46, 0.12)], body, segs=16, outline=0.006,
           ref=Vector((1, 0, 0)))
    # открытый кокпит: тёмно-серая ванна, красное ковшовое сиденье со спинкой (без чёрных плит)
    inner = V.mat('KCarIn', '#34343f', hi='#6a6a80', step=0.4, hi_step=0.85, floodlit=True)
    seat = V.mat('KSeat', '#d42a3a', shade='#8a1622', hi='#ff8a8a', step=0.42, hi_step=0.86, floodlit=True)
    B.box((0.4, 0.42, 0.04), (0, 0.06, 0.445), inner)
    B.box((0.34, 0.32, 0.06), (0, 0.08, 0.47), seat, outline=0.003)
    B.loft([((0, 0.25, 0.47), 0.17, 0.05), ((0, 0.27, 0.6), 0.17, 0.055), ((0, 0.29, 0.72), 0.15, 0.05)], seat, segs=12,
           outline=0.004, ref=Vector((1, 0, 0)))
    for sx in (-1, 1):
        B.box((0.05, 0.3, 0.08), (sx * 0.16, 0.08, 0.52), seat)                      # боковины ковша
    # гоночные полосы по капоту и белые «жабры»
    stripe = V.mat('KStripe', '#ffffff', shade='#c8c8d8', step=0.4, floodlit=True)
    a = math.atan2(0.11, 0.45)
    for sx in (-0.055, 0.055):
        B.box((0.035, 0.47, 0.006), (sx, -0.375, 0.378), stripe, rot=(a, 0, 0))
    # лобовое: тонкая рама + светлое стекло
    B.box((0.44, 0.02, 0.11), (0, -0.17, 0.51), glass, rot=(math.radians(-50), 0, 0), outline=0.003)
    B.box((0.46, 0.025, 0.015), (0, -0.13, 0.555), blk, rot=(math.radians(-50), 0, 0))
    # колёса
    for sx in (-1, 1):
        for sy, r in ((-0.38, 0.14), (0.38, 0.16)):
            B.cyl(r, 0.11, (sx * (W / 2 + 0.01), sy, r), blk, rot=(0, math.pi / 2, 0), segs=18, outline=0.006)
            B.cyl(r * 0.6, 0.115, (sx * (W / 2 + 0.012), sy, r), rimm, rot=(0, math.pi / 2, 0), segs=12)
    # фары и стопы
    for sx in (-1, 1):
        B.box((0.13, 0.02, 0.035), (sx * 0.2, -L / 2 + 0.03, 0.3), V.glow('KHead', '#f2f8ff', 2.4), rot=(0, 0, sx * 0.25))
        B.box((0.13, 0.02, 0.035), (sx * 0.19, L / 2 - 0.01, 0.36), V.glow('KTail', '#ff3048', 2.0))
    # воздухозаборники, спойлер, номер
    for sx in (-1, 1):
        B.box((0.03, 0.2, 0.08), (sx * W * 0.5, 0.1, 0.34), blk)
    B.box((0.56, 0.12, 0.022), (0, L / 2 - 0.02, 0.52), body, outline=0.004)
    for sx in (-1, 1):
        B.box((0.03, 0.04, 0.1), (sx * 0.2, L / 2 - 0.02, 0.46), blk)
    B.box((0.2, 0.01, 0.06), (0, -L / 2 - 0.005, 0.22), V.mat('Plate', '#fbfbf2', step=0.4, floodlit=True), outline=0.002)
    obs = B.done()
    t = C.text('LV 001', 0.035, (0, -L / 2 - 0.012, 0.207), V.mat('PlateInk', '#1a1a22', step=0.3, floodlit=True), extrude=0.0)
    obs.append(t)
    root = group(name, obs)
    parts = {'seat': Vector((0, 0.1, 0.49)), 'wheel': Vector((0, -0.06, 0.57)), 'L': L}
    if trunk:
        # открывающаяся крышка багажника спереди (у суперкаров багажник в носу) — отдельный объект с шарниром
        Bt = C.Batch(name + 'Lid')
        Bt.box((0.5, 0.36, 0.03), (0, -0.18, 0), body, outline=0.005)
        lid = Bt.done()[0]
        piv = bpy.data.objects.new(name + 'LidPiv', None)
        K._new(piv)
        piv.parent = root
        piv.location = (0, -0.2, 0.42)
        lid.parent = piv
        parts['lid'] = piv
        Bb = C.Batch(name + 'Box')
        Bb.box((0.46, 0.34, 0.12), (0, -0.38, 0.36), blk)
        for o in Bb.done():
            o.parent = root
    return root, parts


def toy_moto(name='Moto', col='#ff4a6a', bow='#ff2a4a', seed=0):
    """Детский мотоцикл-каталка (≈0.8 м) с бантом. Перед −Y."""
    B = C.Batch(name)
    body = V.mat('Moto' + col, col, hi='#ffffff', step=0.42, hi_step=0.85, floodlit=True)
    blk = V.mat('MotoBlk', '#1a1a20', step=0.4, floodlit=True)
    chrome = V.mat('Chrome', '#cfd6e6', hi='#ffffff', step=0.4, hi_step=0.75, floodlit=True)
    for y in (-0.3, 0.3):
        B.cyl(0.14, 0.08, (0, y, 0.14), blk, rot=(0, math.pi / 2, 0), segs=16, outline=0.005)
        B.cyl(0.07, 0.085, (0, y, 0.14), chrome, rot=(0, math.pi / 2, 0), segs=10)
    B.loft([((0, -0.22, 0.32), 0.07, 0.08), ((0, -0.05, 0.36), 0.11, 0.1), ((0, 0.15, 0.34), 0.1, 0.08),
            ((0, 0.3, 0.3), 0.06, 0.06)], body, segs=12, outline=0.005)
    B.box((0.16, 0.24, 0.05), (0, 0.12, 0.43), V.mat('MotoSeat', '#2a1a14', step=0.4, floodlit=True), outline=0.003)
    B.seg((0, -0.3, 0.14), (0, -0.26, 0.5), 0.02, chrome)
    B.seg((-0.18, -0.26, 0.52), (0.18, -0.26, 0.52), 0.016, chrome)
    B.sph(0.05, (0, -0.31, 0.44), V.glow('MotoLamp', '#fff6d0', 2.4), scale=(1, 0.6, 1), segs=10)
    obs = B.done()
    root = group(name, obs)
    if bow:
        bw = V.mat('Bow' + bow, bow, hi='#ff9aa8', step=0.4, hi_step=0.8, floodlit=True)
        Bb = C.Batch(name + 'Bow')
        c = Vector((0, -0.02, 0.52))
        for s in (1, -1):
            Bb.sph(0.09, c + Vector((s * 0.08, 0, 0.02)), bw, scale=(1, 0.45, 0.7), segs=12, outline=0.004)
            Bb.seg(c, c + Vector((s * 0.06, 0.02, -0.14)), 0.025, bw, r2=0.01)
        Bb.sph(0.035, c, bw, segs=8, outline=0.003)
        for o in Bb.done():
            o.parent = root
        root['bow'] = True
    return root


def basket(name='Basket', col='#d9a066'):
    B = C.Batch(name)
    m = V.mat('Basket', col, shade='#9a6a3a', hi='#ffd9a0', step=0.4, hi_step=0.85,
              pattern=('checker', '#b88048', 40.0), floodlit=True)
    B.cyl(0.16, 0.12, (0, 0, 0.06), m, r2=0.19, segs=16, outline=0.004, caps=True)
    B.seg((-0.17, 0, 0.12), (0, 0, 0.3), 0.012, m)
    B.seg((0, 0, 0.3), (0.17, 0, 0.12), 0.012, m)
    # уже сданные телефоны
    for k, (x, y, r) in enumerate(((-0.05, 0.02, 0.3), (0.04, -0.03, -0.4), (0.0, 0.05, 1.2))):
        B.box((0.06, 0.01, 0.12), (x, y, 0.13), V.mat('PhoneBody', '#1a1a22', hi='#6a6a8a', step=0.4, floodlit=True),
              rot=(0.5, r, 0), outline=0.002)
    return group(name, B.done())
