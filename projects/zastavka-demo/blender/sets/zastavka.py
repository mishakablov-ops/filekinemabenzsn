"""Демо-заставка для Kwork (06.12.2026): вечер, крыша дома в «Метрополисе», за ней башни в огнях.
Герой у края крыши, за ним вывеска канала: круглый медальон с «Гермесом» (аватарка канала) и буквы AIPOLLON.
Буквы загораются по одной с треском неона, герой оглядывается на вывеску, машет в камеру, камера отъезжает над двором.

Тайминг (с): 0.0 крупно герой, вывеска тёмная · 0.7 медальон вспыхивает · 1.1–2.5 буквы по одной (мигают и встают)
· 1.0–2.6 герой смотрит на вывеску · 3.0–4.6 машет · 3.2–7.0 камера отъезжает и поднимается над двором.
Время зажигания каждой лампы возвращается в res['events'] (для щелчков в звуке).
"""
import math
import os
import random

import bpy
import bmesh
from mathutils import Matrix, Vector as V

import lib
import pcommon as pc
import sila as S
import sila_hero as H

HERE = os.path.dirname(os.path.abspath(__file__))
# mike 06.12: «можешь поменять сам шрифт». Cinzel Black: римские капитель, как надписи на храмах, родня гравюре с
# Гермесом; неоновые вывески любят толстый штрих и широкую разрядку, чтобы свечение не слепляло буквы.
FONT_TAG = os.path.join(HERE, '..', 'assets', 'Montserrat-SemiBold.ttf')
TAGLINE = os.environ.get('ZASTAVKA_TAGLINE', 'AI VIDEO STUDIO')
FONTS = [os.path.join(HERE, '..', 'assets', 'Cinzel-Black.ttf'), os.path.join(HERE, '..', 'assets', 'Inter-Black.otf'), 'C:/Windows/Fonts/arialbd.ttf',
         '/usr/share/fonts/opentype/inter/Inter-Black.otf']
LOGO = [os.environ.get('ZASTAVKA_LOGO', ''), os.path.join(HERE, '..', 'assets', 'hermes.png'),
        os.path.join(HERE, '..', '..', '..', '..', 'kinema-extra', 'skills', 'reel-studio', 'engine', 'public', 'brand',
                     'aipollon-avatar-hermes.png')]
NAME = os.environ.get('ZASTAVKA_NAME', 'AIPOLLON')
NEON = '#FF9A52'          # warm orange of the covers, close to the gold of the engraving
F = lib.sec2f
# 14.12.2026 mike: «добавь для вывески анимацию профессиональную, а то по факту просто стенд». The sign now builds
# itself: each letter swings in like a door and lands with a spark burst, neon lines run out of the medallion along the
# panel, a white glint sweeps over the lockup on the close-up and everything pulses once at the end.
NEON_MATS = []                                   # every neon tube material: the final pulse keys them all
SPARKS = []                                      # (t, x, y, z) of each landing: a burst of sparks there
T_SWEEP = (5.75, 6.45)                           # the glint crosses the sign while the logo fills the frame
T_PULSE = 6.4                                    # everything flares once, the bulbs stop chasing and stay on


def _key1(owner, path, frame, value, interp='BEZIER', index=-1):
    """One keyframe with its own interpolation (lib.key_value re-sets every key of the datablock)."""
    if index >= 0:
        getattr(owner, path)[index] = value
        owner.keyframe_insert(path, index=index, frame=frame)
    else:
        setattr(owner, path, value)
        owner.keyframe_insert(path, frame=frame)
    full = owner.path_from_id(path) if hasattr(owner, 'path_from_id') and owner != owner.id_data else path
    ad = owner.id_data.animation_data
    for fc in ad.action.fcurves:
        if fc.data_path == full and (index < 0 or fc.array_index == index):
            for kp in fc.keyframe_points:
                if abs(kp.co.x - frame) < 0.5:
                    kp.interpolation = interp
                    if interp == 'BEZIER':
                        kp.handle_left_type = kp.handle_right_type = 'AUTO_CLAMPED'


def _glint(m, ref, x0, x1, strength, width=0.45):
    """A slanted white band of light that runs along the sign's x (in the frame of `ref`) during T_SWEEP: an extra
    emission added on top of the material, so the keyed neon strength stays as it is."""
    nt = m.node_tree
    out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
    if not out.inputs['Surface'].links:
        return
    src = out.inputs['Surface'].links[0].from_socket
    N = nt.nodes.new
    tc = N('ShaderNodeTexCoord')
    tc.object = ref
    sep = N('ShaderNodeSeparateXYZ')
    nt.links.new(tc.outputs['Object'], sep.inputs[0])
    val = N('ShaderNodeValue')
    _key1(val.outputs[0], 'default_value', 1, x0, 'CONSTANT')
    _key1(val.outputs[0], 'default_value', F(T_SWEEP[0]), x0, 'SINE')
    _key1(val.outputs[0], 'default_value', F(T_SWEEP[1]), x1, 'CONSTANT')

    def op(o, a, b):
        n = N('ShaderNodeMath')
        n.operation = o
        for i, v in enumerate((a, b)):
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            else:
                nt.links.new(v, n.inputs[i])
        return n.outputs[0]
    slant = op('MULTIPLY', sep.outputs['Z'], 0.5)
    d = op('SUBTRACT', sep.outputs['X'], op('ADD', val.outputs[0], slant))
    q = op('DIVIDE', d, width)
    g = op('EXPONENT', op('MULTIPLY', op('MULTIPLY', q, q), -1.0), 0.0)
    em = N('ShaderNodeEmission')
    em.inputs['Color'].default_value = (1.0, 0.97, 0.92, 1.0)
    nt.links.new(op('MULTIPLY', g, strength), em.inputs['Strength'])
    add = N('ShaderNodeAddShader')
    nt.links.new(src, add.inputs[0])
    nt.links.new(em.outputs[0], add.inputs[1])
    nt.links.new(add.outputs[0], out.inputs['Surface'])


STYLE = 'swing'                                  # shot["fx"]: swing / drop / glitch / slide / flap
PUFFS = []                                       # (t, x, y, z): steam puffs for the kitchen


def _intro(ob, x, y, z, w, h, t_on, rng):
    """How one channel letter arrives, by STYLE; it is fully in place and lit at t_on.
    swing  - a door on its left edge swings shut, overshoots, sparks fly (studio, AIPOLLON)
    drop   - falls from above and lands with a squash-and-stretch, a puff of steam (kitchen)
    glitch - jumps around in broken frames, stretched and missing, then locks (games)
    slide  - shoots in from the right like a car, stretched by speed, brakes with sparks (auto)
    flap   - spins on its horizontal middle like a split-flap departure board (travel)"""
    R = math.radians
    if STYLE == 'swing':
        _key1(ob, 'rotation_euler', 1, R(-88), 'CONSTANT', index=2)
        _key1(ob, 'rotation_euler', F(t_on - 0.3), R(-88), 'QUAD', index=2)
        _key1(ob, 'rotation_euler', F(t_on), R(9), 'SINE', index=2)
        _key1(ob, 'rotation_euler', F(t_on + 0.09), R(-3), 'SINE', index=2)
        _key1(ob, 'rotation_euler', F(t_on + 0.18), 0.0, 'CONSTANT', index=2)
        SPARKS.append((t_on, x + w * 0.5, y - 0.2, z))
    elif STYLE == 'drop':
        hi = z + 2.6
        _key1(ob, 'scale', 1, (0, 0, 0), 'CONSTANT')
        _key1(ob, 'scale', F(t_on - 0.34) - 1, (0, 0, 0), 'CONSTANT')
        _key1(ob, 'scale', F(t_on - 0.34), (0.92, 1.12, 1.0), 'LINEAR')
        _key1(ob, 'scale', F(t_on), (1.22, 0.74, 1.0), 'SINE')            # squash on the hit
        _key1(ob, 'scale', F(t_on + 0.1), (0.94, 1.1, 1.0), 'SINE')       # stretch back up
        _key1(ob, 'scale', F(t_on + 0.2), (1.03, 0.97, 1.0), 'SINE')
        _key1(ob, 'scale', F(t_on + 0.3), (1, 1, 1), 'CONSTANT')
        ob.location.x -= w * 0.11                                         # the squash spreads both ways
        x0 = ob.location.x
        _key1(ob, 'location', F(t_on), x0, 'SINE', index=0)
        _key1(ob, 'location', F(t_on + 0.1), x0 + w * 0.14, 'SINE', index=0)
        _key1(ob, 'location', F(t_on + 0.3), x0 + w * 0.11, 'CONSTANT', index=0)
        _key1(ob, 'location', 1, hi, 'CONSTANT', index=2)
        _key1(ob, 'location', F(t_on - 0.34), hi, 'QUAD', index=2)        # gravity: quad ease-in
        _key1(ob, 'location', F(t_on), z, 'SINE', index=2)
        _key1(ob, 'location', F(t_on + 0.12), z + 0.16, 'SINE', index=2)  # a little hop
        _key1(ob, 'location', F(t_on + 0.24), z, 'CONSTANT', index=2)
        PUFFS.append((t_on, x + w * 0.5, y - 0.25, z))
    elif STYLE == 'glitch':
        f0, f1 = F(t_on - 0.42), F(t_on)
        lx, lz = ob.location.x, ob.location.z
        _key1(ob, 'scale', 1, (0, 0, 0), 'CONSTANT')
        f = f0
        while f < f1:
            on = rng.random() > 0.3
            sx = rng.uniform(0.5, 1.6) if on else 0.0
            _key1(ob, 'scale', f, (sx, rng.uniform(0.85, 1.15) if on else 0.0, 1.0), 'CONSTANT')
            _key1(ob, 'location', f, (lx + rng.uniform(-0.35, 0.35), y + rng.uniform(-0.3, 0.0),
                                      lz + rng.uniform(-0.18, 0.18)), 'CONSTANT')
            f += rng.choice((1, 2, 2, 3))
        _key1(ob, 'scale', f1, (1, 1, 1), 'CONSTANT')
        _key1(ob, 'location', f1, (lx, y, lz), 'CONSTANT')
        for tg in (5.15, 5.2 + rng.uniform(0.0, 0.12)):                  # an after-shock on the push-in
            g = F(tg)
            _key1(ob, 'location', g, (lx + rng.uniform(-0.2, 0.2), y, lz + rng.uniform(-0.08, 0.08)), 'CONSTANT')
            _key1(ob, 'scale', g, (rng.uniform(0.8, 1.3), 1.0, 1.0), 'CONSTANT')
            _key1(ob, 'location', g + 2, (lx, y, lz), 'CONSTANT')
            _key1(ob, 'scale', g + 2, (1, 1, 1), 'CONSTANT')
    elif STYLE == 'slide':
        lx = ob.location.x
        far = lx + 14.0
        _key1(ob, 'location', 1, far, 'CONSTANT', index=0)
        _key1(ob, 'location', F(t_on - 0.3), far, 'EXPO', index=0)       # fast in, hard brake
        _key1(ob, 'location', F(t_on), lx - 0.12, 'SINE', index=0)
        _key1(ob, 'location', F(t_on + 0.12), lx + 0.04, 'SINE', index=0)
        _key1(ob, 'location', F(t_on + 0.22), lx, 'CONSTANT', index=0)
        _key1(ob, 'scale', 1, (0, 0, 0), 'CONSTANT')
        _key1(ob, 'scale', F(t_on - 0.3) - 1, (0, 0, 0), 'CONSTANT')
        _key1(ob, 'scale', F(t_on - 0.3), (2.4, 0.9, 1.0), 'EXPO')       # stretched by speed
        _key1(ob, 'scale', F(t_on), (0.86, 1.06, 1.0), 'SINE')
        _key1(ob, 'scale', F(t_on + 0.14), (1, 1, 1), 'CONSTANT')
        _key1(ob, 'rotation_euler', F(t_on - 0.05), R(0), 'SINE', index=1)
        _key1(ob, 'rotation_euler', F(t_on + 0.06), R(-5), 'SINE', index=1)  # nose dips as it brakes
        _key1(ob, 'rotation_euler', F(t_on + 0.2), R(0), 'CONSTANT', index=1)
        SPARKS.append((t_on, x + 0.05, y - 0.2, z))
    elif STYLE == 'flap':
        piv = lib.empty('Flap', (x + w / 2, y - 0.06, z + h / 2), coll=ob.users_collection[0])
        bpy.context.view_layer.update()
        ob.parent = piv
        ob.matrix_parent_inverse = piv.matrix_world.inverted()
        turns = rng.choice((2, 3))
        a0 = -2 * math.pi * turns
        _key1(piv, 'rotation_euler', 1, a0, 'CONSTANT', index=0)
        _key1(piv, 'rotation_euler', F(t_on - 0.55), a0, 'CUBIC', index=0)
        _key1(piv, 'rotation_euler', F(t_on), R(8), 'SINE', index=0)
        _key1(piv, 'rotation_euler', F(t_on + 0.08), R(-3), 'SINE', index=0)
        _key1(piv, 'rotation_euler', F(t_on + 0.16), 0.0, 'CONSTANT', index=0)
        for k in range(turns * 2):                                       # the clack of each half turn
            FLAPS.append(round(t_on - 0.55 + 0.55 * (k + 1) / (turns * 2 + 0.5), 3))


FLAPS = []


def _puffs(coll, rng):
    """Steam from the kitchen letters as they land: soft white blobs that swell, rise and fade."""
    if not PUFFS:
        return
    for i, (t, x, y, z) in enumerate(PUFFS):
        for j in range(3):
            m = bpy.data.materials.new(f'Steam{i}_{j}')
            m.use_nodes = True
            b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
            b.inputs['Base Color'].default_value = (1, 1, 1, 1)
            b.inputs['Roughness'].default_value = 1.0
            b.inputs['Emission Color'].default_value = lib.C(NEON)
            b.inputs['Emission Strength'].default_value = 0.25
            m.surface_render_method = 'BLENDED'
            nt = m.node_tree                     # soft edges: alpha falls off towards the rim (a puff, not a ball)
            lw = nt.nodes.new('ShaderNodeLayerWeight')
            lw.inputs['Blend'].default_value = 0.5
            inv = nt.nodes.new('ShaderNodeMath')
            inv.operation = 'SUBTRACT'
            inv.inputs[0].default_value = 1.0
            nt.links.new(lw.outputs['Facing'], inv.inputs[1])
            sq = nt.nodes.new('ShaderNodeMath')
            sq.operation = 'POWER'
            sq.inputs[1].default_value = 3.0
            nt.links.new(inv.outputs[0], sq.inputs[0])
            val = nt.nodes.new('ShaderNodeValue')
            mul = nt.nodes.new('ShaderNodeMath')
            mul.operation = 'MULTIPLY'
            nt.links.new(sq.outputs[0], mul.inputs[0])
            nt.links.new(val.outputs[0], mul.inputs[1])
            nt.links.new(mul.outputs[0], b.inputs['Alpha'])
            a = val.outputs[0]
            life = rng.uniform(1.0, 1.6)
            _key1(a, 'default_value', 1, 0.0, 'CONSTANT')
            _key1(a, 'default_value', F(t) - 1, 0.0, 'CONSTANT')
            _key1(a, 'default_value', F(t) + 2, 0.32, 'SINE')
            _key1(a, 'default_value', F(t + life), 0.0, 'CONSTANT')
            p0 = V((x + rng.uniform(-0.4, 0.4), y - rng.uniform(0.0, 0.3), z + rng.uniform(0.0, 0.2)))
            ob = lib.sphere(0.32, tuple(p0), m, 24, 12, name='Steam', coll=coll)
            ob.visible_shadow = False
            _key1(ob, 'scale', 1, (0.4, 0.4, 0.4), 'CONSTANT')
            _key1(ob, 'scale', F(t), (0.4, 0.4, 0.4), 'SINE')
            k = rng.uniform(1.6, 2.4)
            _key1(ob, 'scale', F(t + life), (k, k * 0.8, k), 'CONSTANT')
            _key1(ob, 'location', F(t), tuple(p0), 'SINE')
            _key1(ob, 'location', F(t + life), tuple(p0 + V((rng.uniform(-0.4, 0.4), -0.2, rng.uniform(1.0, 1.6)))),
                  'CONSTANT')


def _sparks(coll, rng, n=9):
    """Hot sparks thrown from where each letter lands: tiny glowing beads on a ballistic arc that burn out."""
    if not SPARKS:
        return
    m, _ = lib.emission_mat('Spark', '#FFE2A6', 40.0)
    for t, x, y, z in SPARKS:
        for _ in range(n):
            v = V((rng.uniform(-1.8, 1.8), rng.uniform(-1.6, -0.4), rng.uniform(0.4, 2.8)))
            life = rng.uniform(0.35, 0.7)
            p0 = V((x + rng.uniform(-0.25, 0.25), y, z + rng.uniform(0.0, 0.15)))
            ob = lib.sphere(rng.uniform(0.012, 0.024), tuple(p0), m, 6, 4, scale=(1, 1, 1.8), name='Spark', coll=coll)
            ob.visible_shadow = False
            _key1(ob, 'scale', 1, (0, 0, 0), 'CONSTANT')
            _key1(ob, 'scale', F(t) - 1, (0, 0, 0), 'CONSTANT')
            _key1(ob, 'scale', F(t), (1, 1, 1), 'LINEAR')
            _key1(ob, 'scale', F(t + life), (0, 0, 0), 'CONSTANT')
            for k in range(7):
                tt = life * k / 6
                p = p0 + v * tt + V((0, 0, -4.9 * tt * tt))
                _key1(ob, 'location', F(t + tt), tuple(p), 'LINEAR')


def _trace(coll, pts, t0, t1, name):
    """A neon line that draws itself along pts between t0 and t1 (curve bevel grows from its start)."""
    cu = bpy.data.curves.new(name, 'CURVE')
    cu.dimensions = '3D'
    cu.bevel_depth = 0.03
    cu.bevel_resolution = 3
    cu.use_fill_caps = True
    cu.bevel_factor_mapping_end = 'SPLINE'
    sp = cu.splines.new('POLY')
    sp.points.add(len(pts) - 1)
    for p, q in zip(sp.points, pts):
        p.co = (q[0], q[1], q[2], 1.0)
    m, _ = _neon_mat(name + 'Mat', t0, 1, random.Random(len(name)))
    cu.materials.append(m)
    ob = bpy.data.objects.new(name, cu)
    coll.objects.link(ob)
    _key1(cu, 'bevel_factor_end', 1, 0.0, 'CONSTANT')
    _key1(cu, 'bevel_factor_end', F(t0), 0.0, 'SINE')
    _key1(cu, 'bevel_factor_end', F(t1), 1.0, 'CONSTANT')
    return ob


def _first(paths):
    for p in paths:
        if p and os.path.exists(p):
            return os.path.abspath(p)
    return None


def _neon_mat(name, t_on, flick, rng):
    """Dark tube by day, glowing when lit: emission strength keyed with a short neon flicker before it holds."""
    m = lib.mat(name, '#2B2A2E', rough=0.35, metal=0.3)
    b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs['Emission Color'].default_value = lib.C(NEON)
    s = b.inputs['Emission Strength']
    lib.key_value(s, 1, 0.0, 'CONSTANT')
    lib.key_value(s, F(t_on) - 1, 0.0, 'CONSTANT')
    t = t_on
    for k in range(flick):                       # on-off-on: the tube catches
        lib.key_value(s, F(t), rng.uniform(5.0, 9.0), 'CONSTANT')
        t += rng.uniform(0.05, 0.08)
        lib.key_value(s, F(t), rng.uniform(0.0, 0.8), 'CONSTANT')
        t += rng.uniform(0.04, 0.07)
    lib.key_value(s, F(t), 8.0, 'CONSTANT')
    NEON_MATS.append(m)
    return m, t


def _logo_disc(coll, center, r, t_on, rng):
    """Round light box with the engraving, a glowing ring around it."""
    img_path = _first(LOGO)
    bm = bmesh.new()
    bmesh.ops.create_circle(bm, cap_ends=True, segments=64, radius=r)
    uv = bm.loops.layers.uv.new()
    for f in bm.faces:
        for lp in f.loops:
            co = lp.vert.co
            lp[uv].uv = (co.x / (2 * r) + 0.5, co.y / (2 * r) + 0.5)
    m = bpy.data.materials.new('LogoDisc')
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    em = nt.nodes.new('ShaderNodeEmission')
    if img_path:
        tex = nt.nodes.new('ShaderNodeTexImage')
        tex.image = bpy.data.images.load(img_path)
        nt.links.new(tex.outputs['Color'], em.inputs['Color'])
    else:
        em.inputs['Color'].default_value = lib.C('#C9A24A')
    nt.links.new(em.outputs[0], out.inputs['Surface'])
    s = em.inputs['Strength']
    lib.key_value(s, 1, 0.08, 'CONSTANT')
    lib.key_value(s, F(t_on), 2.2, 'CONSTANT')
    lib.key_value(s, F(t_on + 0.06), 0.3, 'CONSTANT')
    lib.key_value(s, F(t_on + 0.12), 2.6, 'BEZIER')
    lib.key_value(s, F(t_on + 0.6), 1.6, 'BEZIER')
    disc = lib.mesh_from_bm(bm, 'LogoDisc', m, loc=center, rot=(math.pi / 2, 0, 0), smooth=False, coll=coll)
    ring, _ = _neon_mat('LogoRing', t_on, 1, rng)
    bpy.ops.mesh.primitive_torus_add(major_radius=r + 0.09, minor_radius=0.07, major_segments=72, minor_segments=10,
                                     location=center, rotation=(math.pi / 2, 0, 0))
    tor = bpy.context.active_object
    tor.name = 'LogoRing'
    tor.data.materials.append(ring)
    for c in tor.users_collection:
        c.objects.unlink(tor)
    coll.objects.link(tor)
    bulbs = []
    for g in range(2):                           # two alternating groups: the chase after the medallion is on
        bm_, em_ = lib.emission_mat(f'Bulb{g}', BULB, 0.0)
        s_ = em_.inputs['Strength']
        lib.key_value(s_, 1, 0.0, 'CONSTANT')
        t = t_on + 0.15
        k = 0
        while t < T_PULSE:
            lib.key_value(s_, F(t), 9.0 if (k + g) % 2 == 0 else 2.0, 'CONSTANT')
            t += 0.22
            k += 1
        lib.key_value(s_, F(T_PULSE), 16.0, 'CONSTANT')
        lib.key_value(s_, F(T_PULSE + 0.35), 10.0, 'CONSTANT')
        bulbs.append(bm_)
    nb = 28
    for k in range(nb):
        an = 2 * math.pi * k / nb
        lib.sphere(0.055, (center[0] + math.cos(an) * (r + 0.3), center[1] - 0.06, center[2] + math.sin(an) * (r + 0.3)),
                   bulbs[k % 2], 10, 6, name='Bulb', coll=coll)
    back = lib.mat('SignBack', '#24262A', rough=0.5, metal=0.5)
    lib.cyl(r + 0.42, 0.18, (center[0], center[1] + 0.1, center[2]), back, rot=(math.pi / 2, 0, 0), verts=64,
            name='LogoBack', coll=coll)
    return disc


def _letters(coll, x0, y, z, size, t0, step, rng):
    """Channel letters, one per glyph so each can catch on its own: a deep dark-metal body (the returns) and a thin
    glowing face just in front of it, like a real shop sign. Returns (bodies, total width, times)."""
    font = _first(FONTS)
    body = lib.mat('LetterBody', '#1E1F24', rough=0.35, metal=0.8)
    obs, x, times = [], x0, []
    for i, ch in enumerate(NAME):
        t_on = t0 + i * step + rng.uniform(-0.03, 0.03)
        m, t_hold = _neon_mat(f'Neon{i}', t_on, rng.choice((1, 2)), rng)
        if ch == ' ':                            # a word gap: no letter, just room
            x += size * 0.32
            continue
        ob = lib.text_obj(ch, size=size, loc=(x, y, z), rot=(math.pi / 2, 0, 0), mat_=body, font=font, extrude=0.11,
                          align='LEFT', name=f'Letter{i}', coll=coll)
        ob.data.align_y = 'BOTTOM'
        ob.data.bevel_depth = 0.008
        face = lib.text_obj(ch, size=size, loc=(x, y - 0.125, z), rot=(math.pi / 2, 0, 0), mat_=m, font=font,
                            extrude=0.004, align='LEFT', name=f'LetterFace{i}', coll=coll)
        face.data.align_y = 'BOTTOM'
        face.data.offset = -0.012                # a hair inside the body's outline: the metal rim shows around the light
        bpy.context.view_layer.update()
        w = ob.dimensions.x
        if t0 < 50:                              # 14.12: each brand has its own way the letters arrive
            face.parent = ob
            face.matrix_parent_inverse = ob.matrix_world.inverted()
            _intro(ob, x, y, z, w, ob.dimensions.y, t_on, rng)
        x += w + size * TRACK
        obs += [ob, face]
        times.append((t_on, t_hold))
    return obs, x - x0 - size * TRACK, times


TRACK = 0.13                                     # wide letter spacing: the glow of one letter must not touch the next
BULB = '#FFD79A'
TRIM = '#9A7340'
ASSETS = os.path.join(HERE, '..', 'assets')


def _brand(shot):
    """06.12.2026: the same roof sign for other channels (портфолио кворка, 5 примеров): shot["brand"] sets the name,
    tagline, logo picture, fonts, neon/bulb/trim colours and the letter spacing. Without it: AIPOLLON with Hermes."""
    global NAME, TAGLINE, NEON, FONTS, FONT_TAG, LOGO, TRACK, BULB, TRIM, STYLE
    STYLE = shot.get('fx', 'swing')
    b = shot.get('brand') or {}
    A = lambda f: os.path.join(ASSETS, f)
    NAME = b.get('name', NAME)
    TAGLINE = b.get('tagline', TAGLINE)
    NEON = b.get('neon', NEON)
    BULB = b.get('bulb', BULB)
    TRIM = b.get('trim', TRIM)
    TRACK = b.get('track', TRACK)
    if b.get('font'):
        FONTS = [A(b['font'])] + FONTS
    if b.get('font_tag'):
        FONT_TAG = A(b['font_tag'])
    if b.get('logo'):
        LOGO = [A(b['logo'])] + LOGO


def _site(seed='zastavka'):
    """A roof in «Метрополис» (mike 06.12.2026: «ты же будешь в нашем городе делать?»): a mid-rise roof 28-70 m wide
    enough for the sign, near a tower cluster, with a clear look at the towers over the sign. Returns the roof point O
    (the hero stands 2.4 m in front of it), the look direction f and the building."""
    import metro_spots as MS
    import metro_plan as MP
    rng = random.Random(seed)
    p = MS.plan()
    lms = [l for l in MS.landmarks() if l[2] > 300]
    cand = [b for b in p['buildings'] if 28 < b['h'] < 70 and b['zone'] != 'borough' and MP.min_width(b['poly']) > 36]
    rng.shuffle(cand)
    for b in cand:
        c = MP.centroid(b['poly'])
        lm = min(lms, key=lambda l: math.hypot(l[0] - c[0], l[1] - c[1]))
        d = math.hypot(lm[0] - c[0], lm[1] - c[1])
        if not 500 < d < 1400:
            continue
        f = V((lm[0] - c[0], lm[1] - c[1], 0)).normalized()
        o = V((c[0], c[1], b['h'])) - f * 6.0
        ok = all(MS._inside(b['poly'], *(o + f * k + V((f.y, -f.x, 0)) * s)[:2]) for k in (-9, 0, 12) for s in (-9, 9))
        if ok and MS.clear([o.x, o.y, b['h'] + 3.0], [lm[0], lm[1], lm[2] * 0.5], 400):
            return o, f, b, lm
    raise SystemExit('no roof found')


def _roof_props(coll, rng):
    """Our own roof top (local coords, z = 0 on the roof): tar slab over the real roof, the exit hut, brick vents,
    TV aerials, a dish, a water tank: the near clutter the camera passes."""
    tar = lib.mat('RoofTar', '#4C4B4A', rough=0.9, var=0.25, var_scale=0.6, bump=0.15, bump_scale=12)
    lib.box((22, 24, 0.25), (0, 3.0, -0.22), tar, bevel=0, name='RoofTar', coll=coll, origin='bottom')
    edge = lib.mat('Parapet', '#9C958A', rough=0.85)
    hut = lib.mat('RoofHut', '#B4AC9E', rough=0.85)
    lib.box((2.6, 2.4, 2.4), (-9.0, 4.5, 0), hut, bevel=0.03, name='RoofHut', coll=coll, origin='bottom')
    lib.box((2.9, 2.7, 0.15), (-9.0, 4.5, 2.4), edge, bevel=0.02, name='RoofHutTop', coll=coll, origin='bottom')
    lib.box((0.9, 0.06, 1.9), (-9.0, 3.28, 0), lib.mat('RoofDoor', '#5E6B73', rough=0.4, metal=0.4), bevel=0.01,
            name='RoofDoor', coll=coll, origin='bottom')
    lamp, _ = lib.emission_mat('RoofDoorLamp', '#FFD9A0', 6.0)
    lib.sphere(0.1, (-9.0, 3.2, 2.15), lamp, 12, 8, name='RoofDoorLamp', coll=coll)
    brick = lib.mat('VentBrick', '#4A4744', rough=0.85, var=0.2, var_scale=6)   # dark: nothing on the roof competes with the neon
    for x, y in ((-8.0, 2.5), (6.5, 8.0), (7.5, 2.0), (-7.0, 10.5)):
        lib.box((0.9, 0.9, 1.1), (x, y, 0), brick, bevel=0.02, name='Vent', coll=coll, origin='bottom')
        lib.box((1.1, 1.1, 0.08), (x, y, 1.1), edge, bevel=0.01, name='VentCap', coll=coll, origin='bottom')
    iron = lib.mat('Aerial', '#3A3D40', rough=0.4, metal=0.6)
    for x, y, hh in ((-11.0, 9.0, 3.2), (4.5, 5.5, 2.6), (8.5, 10.0, 3.6), (-8.5, 6.0, 2.9)):
        lib.cyl(0.03, hh, (x, y, 0), iron, verts=6, name='AerialPole', coll=coll, origin='bottom')
        for j in range(3):
            lib.box((1.2 - j * 0.3, 0.03, 0.03), (x, y, hh - 0.25 - j * 0.32), iron, rot=(0, 0, rng.uniform(-0.2, 0.2)),
                    bevel=0, name='AerialBar', coll=coll)
    lib.sphere(0.45, (-6.5, 1.0, 1.0), lib.mat('Dish', '#E8E6E1', rough=0.4), 16, 8, scale=(1, 0.35, 1), name='Dish', coll=coll)
    lib.cyl(0.03, 1.0, (-6.5, 1.2, 0), iron, verts=6, name='DishPole', coll=coll, origin='bottom')
    wood = lib.mat('TankWood', '#6B4A35', rough=0.8, var=0.2, var_scale=3)
    lib.cyl(1.4, 2.6, (11.0, 3.5, 1.6), wood, verts=24, name='WaterTank', coll=coll, origin='bottom')
    lib.cyl(1.5, 0.9, (11.0, 3.5, 4.2), wood, r2=0.1, verts=24, name='WaterTankRoof', coll=coll, origin='bottom')
    for dx, dy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        lib.box((0.1, 0.1, 1.6), (11.0 + dx * 0.9, 3.5 + dy * 0.9, 0), iron, bevel=0, name='TankLeg', coll=coll, origin='bottom')
    _roof_life(coll, rng, iron, edge)


def _catenary(a, b, sag, n):
    a, b = V(a), V(b)
    return [a.lerp(b, k / n) - V((0, 0, sag * 4 * (k / n) * (1 - k / n))) for k in range(n + 1)]


def _roof_life(coll, rng, iron, edge):
    """mike 06.12: «сделай побольше деталей на крыше». A lived-in roof: puddles after the rain that mirror the neon,
    a lit skylight, air-con units with a pipe run, festoon lights on poles, a corner to sit, crates, a ladder, plants.
    Everything in the middle stays low (under 1.2 m) so nothing covers the sign."""
    # puddles: irregular, mirror-like, on the tar in front of the sign
    water = lib.mat('Puddle', '#08090B', rough=0.03, spec=0.8)
    for (x, y, rx, ry) in ((-1.6, 5.2, 1.5, 0.8), (2.6, 7.4, 1.1, 0.55), (-3.8, 8.6, 0.9, 0.5), (0.6, 0.6, 0.8, 0.45),
                           (4.6, 3.8, 0.7, 0.4), (-0.4, 9.0, 1.3, 0.5)):
        bm = bmesh.new()
        ph = rng.uniform(0, 6.28)
        vs = []
        for k in range(28):
            an = 2 * math.pi * k / 28
            w = 1 + 0.18 * math.sin(3 * an + ph) + 0.1 * math.sin(5 * an + 2 * ph)
            vs.append(bm.verts.new((math.cos(an) * rx * w, math.sin(an) * ry * w, 0)))
        bm.faces.new(vs)
        lib.mesh_from_bm(bm, 'Puddle', water, loc=(x, y, 0.006), rot=(0, 0, rng.uniform(-0.4, 0.4)), smooth=False,
                         coll=coll)
    # skylight with a warm room under it
    glass = lib.mat('SkyGlass', '#3C4650', rough=0.15, metal=0.3)
    room, _ = lib.emission_mat('SkyRoom', '#E8A060', 0.7)
    lib.box((1.6, 1.1, 0.25), (-4.4, 3.4, 0), edge, bevel=0.02, name='SkylightCurb', coll=coll, origin='bottom')
    lib.box((1.4, 0.9, 0.02), (-4.4, 3.4, 0.24), room, bevel=0, name='SkylightRoom', coll=coll, origin='bottom')
    lib.box((1.5, 1.0, 0.03), (-4.4, 3.4, 0.42), glass, rot=(0.25, 0, 0), bevel=0.005, name='SkylightGlass', coll=coll)
    for dx in (-0.5, 0.0, 0.5):
        lib.box((0.03, 1.02, 0.03), (-4.4 + dx, 3.4, 0.45), iron, rot=(0.25, 0, 0), bevel=0, name='SkylightBar', coll=coll)
    # air-con units + the pipe run along the roof to the hut
    ac = lib.mat('ACUnit', '#878B90', rough=0.45, metal=0.5, var=0.1, var_scale=4)
    dark = lib.mat('ACFan', '#202226', rough=0.5, metal=0.4)
    for (x, y, rot) in ((7.6, 7.2, 0.0), (5.4, 8.6, 0.1), (-6.2, 8.4, -0.05)):
        lib.box((1.8, 1.1, 1.0), (x, y, 0), ac, rot=(0, 0, rot), bevel=0.03, name='ACUnit', coll=coll, origin='bottom')
        lib.cyl(0.42, 0.04, (x - 0.35, y, 1.0), dark, verts=24, name='ACFan', coll=coll, origin='bottom')
        lib.cyl(0.42, 0.04, (x + 0.45, y, 1.0), dark, verts=24, name='ACFan', coll=coll, origin='bottom')
        for k in range(5):
            lib.box((1.75, 0.02, 0.02), (x, y - 0.56, 0.2 + k * 0.16), dark, rot=(0, 0, rot), bevel=0, name='ACGrill',
                    coll=coll)
    pipe = lib.mat('Pipe', '#6F747A', rough=0.4, metal=0.7)
    lib.cyl(0.07, 13.0, (-7.0, 7.6, 0.32), pipe, rot=(0, math.pi / 2, 0), verts=12, name='PipeRun', coll=coll,
            origin='bottom')
    for k in range(9):
        xx = -6.5 + k * 1.5
        lib.box((0.12, 0.3, 0.25), (xx, 7.6, 0), iron, bevel=0.01, name='PipeSupport', coll=coll, origin='bottom')
    # festoon lights on wooden poles at both sides (bokeh behind the hero)
    pole = lib.mat('Pole', '#4B3A2C', rough=0.8)
    bulb, _ = lib.emission_mat('Festoon', '#FFC685', 7.0)
    wire = lib.mat('Wire', '#151515', rough=0.6)
    poles = [(-4.8, -1.8, 2.7), (5.4, -2.6, 2.7), (-4.6, 6.2, 2.6), (8.6, 4.6, 2.6)]
    for (x, y, hh) in poles:
        lib.cyl(0.05, hh, (x, y, 0), pole, verts=8, name='FestoonPole', coll=coll, origin='bottom')
        lib.cyl(0.25, 0.12, (x, y, 0), lib.mat('PoleBase', '#5A5A5A', rough=0.9), verts=12, name='PoleBase',
                coll=coll, origin='bottom')
    runs = [((-7.7, 3.4, 2.3), (-4.8, -1.8, 2.65)), ((-4.8, -1.8, 2.65), (-4.6, 6.2, 2.55)),
            ((5.4, -2.6, 2.65), (8.6, 4.6, 2.55)), ((8.6, 4.6, 2.55), (11.0, 3.5, 4.0))]
    for a, b in runs:
        n = max(6, int((V(b) - V(a)).length / 0.45))
        pts = _catenary(a, b, 0.35, n)
        lib.curve_poly('FestoonWire', [[tuple(p) for p in pts]], bevel=0.006, mat_=wire, coll=coll)
        for p in pts[1:-1]:
            lib.sphere(0.045, tuple(p - V((0, 0, 0.07))), bulb, 8, 6, name='FestoonBulb', coll=coll)
    # a corner to sit: two folding chairs, a small table, a lantern, plants in pots
    seat = lib.mat('Chair', '#2F5D62', rough=0.5, metal=0.3)
    wood = lib.mat('Crate', '#8A6A48', rough=0.85, var=0.25, var_scale=5)
    for (x, y, h) in ((6.2, 0.4, 0.6), (7.6, 1.2, -2.3)):
        lib.box((0.45, 0.45, 0.04), (x, y, 0.45), seat, rot=(0, 0, h), bevel=0.01, name='ChairSeat', coll=coll)
        bx, by = x - math.sin(h) * 0.22, y + math.cos(h) * 0.22
        lib.box((0.45, 0.04, 0.45), (bx, by, 0.7), seat, rot=(0.12, 0, h), bevel=0.01, name='ChairBack', coll=coll)
        for dx, dy in ((-0.19, -0.19), (0.19, -0.19), (-0.19, 0.19), (0.19, 0.19)):
            lib.cyl(0.015, 0.45, (x + dx, y + dy, 0), iron, verts=6, name='ChairLeg', coll=coll, origin='bottom')
    lib.cyl(0.32, 0.03, (6.9, 1.0, 0.6), wood, verts=24, name='Table', coll=coll, origin='bottom')
    lib.cyl(0.03, 0.6, (6.9, 1.0, 0), iron, verts=8, name='TableLeg', coll=coll, origin='bottom')
    lant, _ = lib.emission_mat('Lantern', '#FFB766', 9.0)
    lib.cyl(0.07, 0.18, (6.95, 0.95, 0.63), lant, verts=12, name='Lantern', coll=coll, origin='bottom')
    lib.light('POINT', (6.95, 0.95, 0.9), energy=25, color='#FFB766', size=0.05, name='LanternLight')
    pot = lib.mat('Pot', '#7A4A36', rough=0.8)
    leaf = lib.mat('Leaf', '#2F4A2A', rough=0.7, var=0.3, var_scale=10)
    for (x, y, sc) in ((5.2, -0.6, 1.0), (8.6, 0.0, 1.3), (-3.0, -1.2, 0.9), (-6.0, 1.0, 1.1), (9.8, 8.0, 1.0)):
        lib.cyl(0.25 * sc, 0.45 * sc, (x, y, 0), pot, r2=0.2 * sc, verts=16, name='Pot', coll=coll, origin='bottom')
        for k in range(3):
            lib.sphere(0.28 * sc, (x + rng.uniform(-0.12, 0.12) * sc, y + rng.uniform(-0.12, 0.12) * sc,
                                   (0.6 + k * 0.18) * sc), leaf, 10, 8, scale=(1, 1, 0.85), name='Bush', coll=coll)
    # crates and a pallet by the hut, a ladder up its side, a cable reel, a bucket
    for (x, y, zz, rz) in ((-7.4, 2.0, 0, 0.1), (-7.4, 2.0, 0.6, -0.15), (-6.7, 2.3, 0, 0.3)):
        lib.box((0.6, 0.6, 0.6), (x, y, zz), wood, rot=(0, 0, rz), bevel=0.02, name='Crate', coll=coll, origin='bottom')
    lib.box((1.2, 1.0, 0.14), (-6.9, 0.6, 0), wood, rot=(0, 0, -0.2), bevel=0.01, name='Pallet', coll=coll,
            origin='bottom')
    for sx in (-0.22, 0.22):
        lib.box((0.05, 0.05, 2.5), (-10.35, 4.5 + sx, 0), iron, rot=(0, 0.12, 0), bevel=0, name='LadderRail', coll=coll,
                origin='bottom')
    for k in range(8):
        lib.box((0.04, 0.44, 0.04), (-10.35 + 0.035 * k, 4.5, 0.25 + k * 0.3), iron, bevel=0, name='LadderRung',
                coll=coll)
    lib.cyl(0.35, 0.3, (3.8, -0.8, 0.35), wood, rot=(math.pi / 2, 0, 0.6), verts=20, name='CableReel', coll=coll)
    lib.cyl(0.14, 0.3, (-2.2, 0.2, 0), lib.mat('Bucket', '#B8452F', rough=0.5), r2=0.17, verts=16, name='Bucket',
            coll=coll, origin='bottom')


def build(shot, fps):
    dur = shot['dur']
    rng = random.Random(61)
    _brand(shot)
    o, f, bld, lm = _site(shot.get('site_seed', 'zastavka'))
    a = math.atan2(-f.x, f.y)                    # local +y = f (towards the towers)
    M = Matrix.Translation(o) @ Matrix.Rotation(a, 4, 'Z')
    print(f'ZASTAVKA roof h={bld["h"]:.0f} at ({o.x:.0f}, {o.y:.0f}) towards ({lm[0]:.0f}, {lm[1]:.0f}) {lm[2]:.0f} m',
          flush=True)

    # ------------------------------------------------------------------ camera (local): close on him -> back and up
    hp = V((0.9, 2.4, 0.0))
    cam0 = V((2.7, 0.75, 1.05))
    sc_ = V((0.0, 10.4, 3.85))                   # middle of the sign
    t0 = hp + V((-0.2, 0.6, 1.3))
    shots = [(0.0, cam0, t0),
             (2.5, V((3.3, -1.5, 1.55)), V((0.0, 10.4, 3.3))),          # up from his face to the sign as it lights
             (4.3, V((2.4, -0.9, 1.5)), V((0.4, 8.0, 2.6))),           # he waves in front of it
             (6.0, V((0.0, -6.0, 3.85)), sc_),                         # the logo fills the frame (40 mm), held
             (dur, V((0.0, -5.6, 3.85)), sc_)]
    keys = [(t, M @ c, M @ g) for t, c, g in shots]
    S.city(shot, fps, cam=M @ cam0, target=M @ t0, lens=26, preset=shot.get('preset', 'dusk'), cam_keys=keys,
           detail_r=0.0, walkers=False)
    cam = bpy.context.scene.camera or next(ob for ob in bpy.data.objects if ob.type == 'CAMERA')
    cam.data.clip_start = 0.05
    d = cam.data.dof                             # the city goes soft, the hero and then the logo stay sharp
    d.use_dof = True
    for t, fs in ((0.0, 0.7), (4.3, 0.7), (5.6, 0.25)):     # very shallow on the logo: the towers melt into bokeh
        d.aperture_fstop = fs
        d.keyframe_insert('aperture_fstop', frame=F(t))
    for t, lens in ((0.0, 26.0), (4.3, 26.0), (6.0, 40.0)):    # longer lens on the logo: the city compresses and goes soft
        cam.data.lens = lens
        cam.data.keyframe_insert('lens', frame=F(t))
    for t, c, g in shots:
        foc = (hp + V((0, 0, 1.2)) - c).length if t < 4.5 else (sc_ - c).length
        d.focus_distance = foc
        d.keyframe_insert('focus_distance', frame=F(t))

    before = set(bpy.data.objects)
    site = lib.empty('Site', tuple(o), (0, 0, a))
    coll = lib.collection('Roof')
    _roof_props(coll, rng)
    z = 0.03

    # ------------------------------------------------------------------ the sign: medallion + lockup on a backer panel
    # Как делают вывески-логотипы: знак слева, имя крупно с разрядкой, под ним мелкий дескриптор другим шрифтом,
    # всё на тёмной подложке с тонкой бронзовой рамкой (рамка повторяет золото гравюры), лампы-«маркиза» по кругу.
    sign = lib.collection('Sign')
    size, r = 1.55, 1.35
    gap = 0.7
    y_sign = 10.4
    zb = z + 2.9                                # above the exit hut and the aerials
    zc = zb + size * 0.5                        # the medallion centre: the lockup is centred on it
    probe, w_txt, _ = _letters(sign, 0.0, y_sign, zb, size, 99.0, 0.0, rng)       # measure once
    max_w = (shot.get('brand') or {}).get('max_w', 9.8)
    if w_txt > max_w:                            # a longer name gets smaller letters: the sign keeps its width
        for ob in probe:
            bpy.data.objects.remove(ob, do_unlink=True)
        size *= max_w / w_txt
        probe, w_txt, _ = _letters(sign, 0.0, y_sign, zb, size, 99.0, 0.0, rng)
    print(f'ZASTAVKA sign "{NAME}" size={size:.2f} width={w_txt:.2f}', flush=True)
    bpy.context.view_layer.update()
    hc = max(ob.dimensions.y for ob in probe)    # cap height (text is rotated: its height is local y)
    for ob in probe:
        bpy.data.objects.remove(ob, do_unlink=True)
    ts = 0.34                                    # tagline size
    tag_ob = lib.text_obj(TAGLINE, size=ts, loc=(0, 0, -50), rot=(math.pi / 2, 0, 0), font=FONT_TAG, name='TagProbe',
                          coll=sign)
    tag_ob.data.space_character = 1.9            # wide tracking on the small line, the classic lockup
    bpy.context.view_layer.update()
    wt, ht = tag_ob.dimensions.x, tag_ob.dimensions.y
    bpy.data.objects.remove(tag_ob, do_unlink=True)
    g2 = 0.32
    stack = hc + g2 + ht
    total = 2 * r + gap + w_txt
    xl = -total / 2
    xt = xl + 2 * r + gap                        # left edge of the name
    t_logo = 0.7
    _logo_disc(sign, (xl + r, y_sign - 0.05, zc), r, t_logo, rng)
    z_name = zc - stack / 2 + ht + g2
    letters, _, times = _letters(sign, xt, y_sign, z_name, size, 1.1, 0.18, rng)
    # the descriptor: thin flat neon under the name, lit last, with a short tube either side
    t_tag = times[-1][1] + 0.25
    tag_m, tag_hold = _neon_mat('NeonTag', t_tag, 2, rng)
    xm = xt + w_txt / 2
    z_tag = zc - stack / 2
    tag = lib.text_obj(TAGLINE, size=ts, loc=(xm, y_sign - 0.14, z_tag), rot=(math.pi / 2, 0, 0), mat_=tag_m,
                       font=FONT_TAG, extrude=0.01, align='CENTER', name='Tagline', coll=sign)
    tag.data.align_y = 'BOTTOM'
    tag.data.space_character = 1.9
    tube_l = (w_txt - wt) / 2 - 0.35
    if tube_l > 0.2:
        for sgn in (-1, 1):
            xc = xm + sgn * (wt / 2 + 0.2 + tube_l / 2)
            lib.cyl(0.022, tube_l, (xc, y_sign - 0.14, z_tag + ht * 0.5), tag_m, rot=(0, math.pi / 2, 0), verts=10,
                    name='TagTube', coll=sign)
    times.append((t_tag, tag_hold))
    # backer panel + bronze frame behind the name
    pw, ph = w_txt + 0.9, stack + 0.8
    pz = zc
    px = xm
    panel = lib.mat('SignPanel', '#0D0E11', rough=0.75, metal=0.2, bump=0.1, bump_scale=40)   # near black: the letters pop
    lib.box((pw, 0.18, ph), (px, y_sign + 0.2, pz), panel, bevel=0.02, name='SignPanel', coll=sign)
    bronze = lib.mat('SignBronze', TRIM, rough=0.3, metal=1.0)
    for dz in (-ph / 2, ph / 2):
        lib.box((pw + 0.08, 0.1, 0.07), (px, y_sign + 0.08, pz + dz), bronze, bevel=0.01, name='SignTrim', coll=sign)
    for dx in (-pw / 2, pw / 2):
        lib.box((0.07, 0.1, ph + 0.08), (px + dx, y_sign + 0.08, pz), bronze, bevel=0.01, name='SignTrim', coll=sign)
    for dx in (-pw / 2 + 0.18, pw / 2 - 0.18):   # bolt heads in the corners
        for dz in (-ph / 2 + 0.18, ph / 2 - 0.18):
            lib.cyl(0.035, 0.04, (px + dx, y_sign + 0.1, pz + dz), bronze, rot=(math.pi / 2, 0, 0), verts=10,
                    name='SignBolt', coll=sign)
    steel = lib.mat('SignSteel', '#3A3D42', rough=0.45, metal=0.7)
    zlow = min(pz - ph / 2, zc - r - 0.42)
    for x in (xl + 0.6, xl + 2 * r + gap * 0.5, -xl - 0.6):
        lib.box((0.12, 0.12, zlow - z + 0.3), (x, y_sign + 0.4, z), steel, bevel=0.01, name='SignLeg', coll=sign,
                origin='bottom')
        lib.box((0.1, 1.6, 0.1), (x, y_sign + 1.05, z + 1.2), steel, rot=(0.9, 0, 0), bevel=0.01, name='SignBrace',
                coll=sign)
    for zz in (pz - ph / 2 + 0.3, pz + ph / 2 - 0.3):
        lib.box((total + 0.6, 0.1, 0.1), (0.0, y_sign + 0.4, zz), steel, bevel=0.01, name='SignRail', coll=sign)
    # catwalk under the sign, like on real roof signs (the electrician walks it to change the bulbs)
    grate = lib.mat('Catwalk', '#2E3034', rough=0.6, metal=0.6)
    lib.box((total + 0.4, 0.7, 0.05), (0.0, y_sign + 0.1, zlow - 0.35), grate, bevel=0.005, name='Catwalk', coll=sign)
    for k in range(int((total + 0.4) / 1.2) + 1):
        xx = -total / 2 - 0.2 + k * 1.2
        lib.cyl(0.015, 0.9, (xx, y_sign - 0.22, zlow - 0.33), steel, verts=6, name='CatwalkPost', coll=sign,
                origin='bottom')
    lib.box((total + 0.4, 0.03, 0.03), (0.0, y_sign - 0.22, zlow + 0.55), steel, bevel=0, name='CatwalkRail', coll=sign)
    for x in (-total / 2 + 0.5, total / 2 - 0.5):          # small spot lamps under the catwalk wash the panel
        lib.cyl(0.07, 0.18, (x, y_sign - 0.5, zlow - 0.3), steel, rot=(0.7, 0, 0), verts=12, name='SignSpot', coll=sign)
    # 14.12: neon lines run out of the medallion along the top and the bottom of the panel and meet on the right
    t_tr = times[-1][1] + 0.1
    xa, xr = px - pw / 2 + 0.05, px + pw / 2 + 0.13
    zt, zbt = pz + ph / 2 + 0.13, pz - ph / 2 - 0.13
    yt = y_sign - 0.03
    _trace(sign, [(xa, yt, zt), (xr, yt, zt), (xr, yt, pz + 0.02)], t_tr, t_tr + 0.8, 'TraceTop')
    _trace(sign, [(xa, yt, zbt), (xr, yt, zbt), (xr, yt, pz - 0.02)], t_tr, t_tr + 0.8, 'TraceBot')
    # the glint on the close-up: over the neon faces, the metal letter bodies, the bronze frame and the medallion
    ref = lib.empty('SweepRef', (0.0, y_sign, zc), coll=sign)
    x0, x1 = -total / 2 - 1.5, total / 2 + 1.5
    for m in list(NEON_MATS):
        _glint(m, ref, x0, x1, 22.0)
    for nm, k in (('LetterBody', 5.0), ('SignBronze', 9.0), ('LogoDisc', 1.1), ('SignPanel', 0.6)):
        if nm in bpy.data.materials:
            _glint(bpy.data.materials[nm], ref, x0, x1, k)
    for m in NEON_MATS:                          # the final flare of every tube
        sk = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Emission Strength']
        _key1(sk, 'default_value', F(T_PULSE - 0.05), 8.0, 'BEZIER')
        _key1(sk, 'default_value', F(T_PULSE + 0.1), 17.0, 'BEZIER')
        _key1(sk, 'default_value', F(T_PULSE + 0.55), 9.0, 'CONSTANT')
    _sparks(sign, rng)
    _puffs(sign, rng)
    # the sign lights the roof: a warm area light in front of it, keyed with the letters
    glow = lib.light('AREA', (0.0, y_sign - 2.2, zb - 0.6), rot=(math.radians(28), 0, 0), energy=0.0, color=NEON,
                     size=total, name='SignGlow')
    glow.data.shape = 'RECTANGLE'
    glow.data.size_y = 1.4
    n = len(times)
    glow.data.energy = 0.0
    glow.data.keyframe_insert('energy', frame=1)
    for i, (t_on, t_hold) in enumerate(times):
        glow.data.energy = 120.0 + 1600.0 * (i + 1) / n
        glow.data.keyframe_insert('energy', frame=F(t_hold))
    for t, e in ((T_PULSE - 0.05, 1720.0), (T_PULSE + 0.1, 3200.0), (T_PULSE + 0.55, 1900.0)):
        glow.data.energy = e
        glow.data.keyframe_insert('energy', frame=F(t))
    events = [round(t_logo, 3)] + [round(t, 3) for t, _ in times]
    fx = dict(style=STYLE, land=[round(t, 3) for t, _ in times[:-1]], sparks=[round(t, 3) for t, *_ in SPARKS],
              steam=[round(t, 3) for t, *_ in PUFFS], flaps=FLAPS, trace=round(t_tr, 3), sweep=list(T_SWEEP),
              pulse=T_PULSE)

    # ------------------------------------------------------------------ the hero near the front of the roof
    h = H.load(coll, tuple(hp), S.face(hp, cam0))
    head_face = S.face(hp, cam0)
    H.key_root(h, 0.0, heading=head_face)
    H.key_root(h, 0.95, heading=head_face)
    H.key_root(h, 1.45, heading=head_face + math.radians(70))
    H.key_root(h, 2.55, heading=head_face + math.radians(70))
    H.key_root(h, 3.0, heading=head_face)
    H.key_pose(h, 0.0, H.pose('stand', head=(0, 4, 0)))
    H.key_pose(h, 0.95, H.pose('stand', head=(0, 2, 0)))
    H.key_pose(h, 1.45, H.pose('stand', head=(55, -14, 0)))      # looks back and up at the letters
    H.key_pose(h, 2.55, H.pose('stand', head=(60, -16, 0)))
    H.key_pose(h, 3.0, H.pose('stand', head=(0, -2, 0)))
    for k, t in enumerate((3.25, 3.5, 3.75, 4.0, 4.25, 4.5)):        # the wave: right arm up, the forearm swings
        fo = (150, 20) if k % 2 == 0 else (178, 10)
        H.key_pose(h, t, H.pose('stand', arm=((24, 4), (105, 25)), fore=((18, 16), fo), head=(0, -2, -6)))
    H.key_pose(h, 4.95, H.pose('stand', head=(0, -6, 0)))
    H.key_pose(h, dur, H.pose('stand', head=(0, -8, 0)))
    H.alive(h, 0.0, dur + 0.5, seed=7, gaze=(0.0, 0.05), spread=0.25, head=False,
            looks=[(1.05, 2.5, 0.55, 0.45)])
    pc.birds(coll, rng, 5, (hp.x + 2.5, -1.0, z + 0.6), (2.5, -3.0, 1.6), dur + 0.5, spread=(1.5, 0.4, 0.3), size=0.32,
             col='#6E7178', name='Pigeon')

    for ob in set(bpy.data.objects) - before:    # everything of the roof lives in the site's frame
        if ob.parent is None and ob is not site:
            ob.parent = site
    return dict(fill=0.35, exposure=0.0, samples=48, events=events, fx=fx)
