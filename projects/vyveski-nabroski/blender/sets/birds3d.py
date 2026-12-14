"""Живые птицы для реалистичных сцен (14.12.2026, mike: «оживи птицами» для «Монреаля»).

Птица — тело (эллипсоид), голова, хвост-веер и крылья из двух частей (плечо → кисть), чтобы взмах был не плоской
«бабочкой», а с запаздыванием кончика крыла. Сидящая птица держит крылья сложенными вдоль тела, при взлёте раскрывает
их и часто машет, дальше машет реже и планирует. Полёт — сплайн Catmull–Rom по точкам (t, x, y, z): курс по скорости,
нос вверх при наборе высоты, крен в поворотах.

    rig = bird(coll, 'Pigeon0', kind='pigeon')
    fly(rig, [(0.0, P0), (2.6, P0), (2.9, P1), ...], take_off=2.6, seed=1)

Оси птицы: +Y вперёд, +X вправо, +Z вверх. Корень — пустышка с rotation_mode 'YXZ' (крен, тангаж, курс).
"""
import math
import random

import bpy
import bmesh
from mathutils import Vector as V

import lib

KINDS = {
    # size: body length scale (1.0 = pigeon ~0.32 m); colours: body, head, wing, wing tips
    'pigeon': dict(size=1.0, body='#7E848C', head='#5C6169', wing='#8C939B', tip='#3E4248', flap=6.5),
    'starling': dict(size=0.62, body='#2C2B30', head='#242328', wing='#302F35', tip='#1C1B20', flap=9.0),
    'gull': dict(size=1.35, body='#E8E8E4', head='#F2F2EE', wing='#C9CDD2', tip='#2A2B2E', flap=3.2),
}

_MATS = {}


def _mat(name, col):
    if name not in _MATS:
        _MATS[name] = lib.mat(name, col, rough=0.85, var=0.08, var_scale=60)
    return _MATS[name]


def _ellipsoid(name, r, c, m, coll, seg=14, rings=9):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=rings, radius=1.0)
    for v in bm.verts:
        v.co = V((v.co.x * r[0] + c[0], v.co.y * r[1] + c[1], v.co.z * r[2] + c[2]))
    return lib.mesh_from_bm(bm, name, m, smooth=True, coll=coll)


def _poly(name, pts, m, coll):
    bm = bmesh.new()
    vs = [bm.verts.new(p) for p in pts]
    bm.faces.new(vs)
    return lib.mesh_from_bm(bm, name, m, smooth=False, coll=coll)


def bird(coll, name, kind='pigeon'):
    """Builds one bird; returns dict(root, sh=[(hinge, sx)], wr=[(hinge, sx)], k=size)."""
    K = KINDS[kind]
    s = K['size']
    mb, mh = _mat(f'Bird_{kind}_body', K['body']), _mat(f'Bird_{kind}_head', K['head'])
    mw, mt = _mat(f'Bird_{kind}_wing', K['wing']), _mat(f'Bird_{kind}_tip', K['tip'])
    root = lib.empty(name, (0, 0, 0), coll=coll)
    root.rotation_mode = 'YXZ'
    parts = [
        _ellipsoid(name + 'Body', (0.075 * s, 0.15 * s, 0.07 * s), (0, 0, 0), mb, coll),
        _ellipsoid(name + 'Neck', (0.05 * s, 0.07 * s, 0.06 * s), (0, 0.11 * s, 0.035 * s), mh, coll),
        _ellipsoid(name + 'Head', (0.038 * s, 0.045 * s, 0.038 * s), (0, 0.155 * s, 0.07 * s), mh, coll, 10, 7),
        _ellipsoid(name + 'Beak', (0.008 * s, 0.022 * s, 0.008 * s), (0, 0.2 * s, 0.062 * s), mt, coll, 6, 4),
        _poly(name + 'Tail', [(-0.03 * s, -0.12 * s, 0.01 * s), (0.03 * s, -0.12 * s, 0.01 * s),
                              (0.055 * s, -0.27 * s, 0.0), (0.0, -0.285 * s, 0.0), (-0.055 * s, -0.27 * s, 0.0)], mt, coll),
    ]
    for p in parts:
        p.parent = root
    sh, wr = [], []
    for sx in (-1, 1):
        h = lib.empty(f'{name}Sh{sx}', (sx * 0.06 * s, 0.045 * s, 0.035 * s), coll=coll)
        h.parent = root
        inner = _poly(f'{name}WingIn{sx}', [(0, 0.06 * s, 0), (sx * 0.12 * s, 0.055 * s, 0), (sx * 0.12 * s, -0.075 * s, 0),
                                            (0, -0.095 * s, 0)], mw, coll)
        inner.parent = h
        w = lib.empty(f'{name}Wr{sx}', (sx * 0.12 * s, 0, 0), coll=coll)
        w.parent = h
        outer = _poly(f'{name}WingOut{sx}', [(0, 0.055 * s, 0), (sx * 0.09 * s, 0.035 * s, 0), (sx * 0.17 * s, -0.02 * s, 0),
                                             (sx * 0.15 * s, -0.06 * s, 0), (sx * 0.07 * s, -0.08 * s, 0),
                                             (0, -0.075 * s, 0)], mt, coll)
        outer.parent = w
        sh.append((h, sx))
        wr.append((w, sx))
    return dict(root=root, sh=sh, wr=wr, k=s, flap=K['flap'])


def _catmull(pts, t):
    """pts: [(t, V)], clamped Catmull–Rom by time."""
    if t <= pts[0][0]:
        return V(pts[0][1])
    if t >= pts[-1][0]:
        return V(pts[-1][1])
    for i in range(len(pts) - 1):
        if pts[i][0] <= t <= pts[i + 1][0]:
            break
    t0, p1 = pts[i]
    t1, p2 = pts[i + 1]
    p0 = V(pts[i - 1][1]) if i > 0 else V(p1) - (V(p2) - V(p1))
    p3 = V(pts[i + 2][1]) if i + 2 < len(pts) else V(p2) + (V(p2) - V(p1))
    u = (t - t0) / max(1e-6, t1 - t0)
    p0, p1, p2, p3 = V(p0), V(p1), V(p2), V(p3)
    return 0.5 * ((2 * p1) + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u + (-p0 + 3 * p1 - 3 * p2 + p3) * u ** 3)


def _ins(ob, path, f, val, idx):
    getattr(ob, path)[idx] = val
    ob.keyframe_insert(path, index=idx, frame=f)


def fly(rig, pts, dur, take_off=None, perch_yaw=0.0, seed=0, glide_after=1.2, fps=None):
    """Keys the bird every frame from 1 to dur: perched (wings folded) until take_off, then flying along pts.
    pts: [(t, (x, y, z))]; before take_off the bird sits at pts[0]."""
    fps = fps or lib.FPS
    rng = random.Random(seed)
    root = rig['root']
    f_end = int(round(dur * fps)) + 1
    ph = rng.uniform(0, 1)
    fr = rig['flap'] * rng.uniform(0.9, 1.1)
    pts = [(t, V(p)) for t, p in pts]
    prev_yaw = None
    yaw_c = perch_yaw
    eps = 1.0 / fps
    for f in range(1, f_end + 1):
        t = (f - 1) / fps
        if take_off is not None and t < take_off:
            # perched: tiny head-turns of the whole bird, wings folded
            loc = pts[0][1]
            yaw = perch_yaw + 0.1 * math.sin(2 * math.pi * 0.3 * t + ph * 6)
            pitch, roll = 0.08, 0.0
            fold, a = 1.0, 0.0
        else:
            tt = t - (take_off or 0.0)
            loc = _catmull(pts, t)
            vel = (_catmull(pts, t + eps) - _catmull(pts, t - eps)) / (2 * eps)
            hv = math.hypot(vel.x, vel.y)
            yaw_v = math.atan2(vel.y, vel.x) - math.pi / 2 if hv > 0.05 else (prev_yaw if prev_yaw is not None else perch_yaw)
            if prev_yaw is None:
                prev_yaw = perch_yaw if take_off is not None else yaw_v
            # unwrap and smooth the heading (a bird turns its body quickly but not instantly)
            d = (yaw_v - prev_yaw + math.pi) % (2 * math.pi) - math.pi
            yaw = prev_yaw + d * 0.35
            rate = (yaw - prev_yaw) * fps
            pitch = max(-0.5, min(0.9, math.atan2(vel.z, max(hv, 0.3)) * 0.8))
            roll = max(-0.7, min(0.7, -rate * 0.12))
            fold = max(0.0, 1.0 - tt / 0.12) if take_off is not None else 0.0
            # flapping: fast and big right after take-off, then calmer with glides
            if take_off is not None and tt < 0.9:
                amp, frq, glide = 1.05, fr * 1.15, False
            else:
                cyc = (tt - 0.9) % 1.1
                glide = tt > glide_after and cyc > 0.65
                amp, frq = 0.8, fr
            a = 0.12 + (0.0 if glide else amp * math.sin(2 * math.pi * frq * tt + ph * 6.28))
            if glide:
                a = 0.12 + 0.05 * math.sin(2 * math.pi * 1.5 * tt)
            a *= (1.0 - fold)
        prev_yaw = yaw if take_off is None or t >= take_off else None
        root.location = loc
        root.keyframe_insert('location', frame=f)
        root.rotation_euler = (pitch, roll, yaw)
        root.keyframe_insert('rotation_euler', frame=f)
        for (h, sx), (w, _) in zip(rig['sh'], rig['wr']):
            # flap about the body axis (+Y): right wing up = negative angle; folded: swept back about Z
            _ins(h, 'rotation_euler', f, -sx * a if fold < 1.0 else sx * 0.12, 1)
            _ins(h, 'rotation_euler', f, -sx * 1.32 * fold, 2)
            lag = 0.0 if fold >= 1.0 else -sx * 0.55 * (a - 0.12) * 0.8
            _ins(w, 'rotation_euler', f, lag, 1)
            _ins(w, 'rotation_euler', f, -sx * 0.25 * fold, 2)
    for ob in [root] + [h for h, _ in rig['sh']] + [w for w, _ in rig['wr']]:
        ad = ob.animation_data
        if ad and ad.action:
            for fc in ad.action.fcurves:             # lib.py gives 5.x layered actions an .fcurves view
                for kp in fc.keyframe_points:
                    kp.interpolation = 'LINEAR'
    return root
