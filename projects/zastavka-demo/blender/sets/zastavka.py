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
FONTS = [os.path.join(HERE, '..', 'assets', 'Inter-Black.otf'), 'C:/Windows/Fonts/arialbd.ttf',
         '/usr/share/fonts/opentype/inter/Inter-Black.otf']
LOGO = [os.environ.get('ZASTAVKA_LOGO', ''), os.path.join(HERE, '..', 'assets', 'hermes.png'),
        os.path.join(HERE, '..', '..', '..', '..', 'kinema-extra', 'skills', 'reel-studio', 'engine', 'public', 'brand',
                     'aipollon-avatar-hermes.png')]
NAME = os.environ.get('ZASTAVKA_NAME', 'AIPOLLON')
NEON = '#FF9A52'          # warm orange of the covers, close to the gold of the engraving
F = lib.sec2f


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
        bm_, em_ = lib.emission_mat(f'Bulb{g}', '#FFD79A', 0.0)
        s_ = em_.inputs['Strength']
        lib.key_value(s_, 1, 0.0, 'CONSTANT')
        t = t_on + 0.15
        k = 0
        while t < 12.0:
            lib.key_value(s_, F(t), 9.0 if (k + g) % 2 == 0 else 2.0, 'CONSTANT')
            t += 0.22
            k += 1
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
        x += w + size * 0.08
        obs += [ob, face]
        times.append((t_on, t_hold))
    return obs, x - x0 - size * 0.08, times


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


def build(shot, fps):
    dur = shot['dur']
    rng = random.Random(61)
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
             (dur, V((0.0, -4.6, 3.85)), sc_)]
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

    # ------------------------------------------------------------------ the sign: medallion + letters on a steel frame
    sign = lib.collection('Sign')
    size, r = 1.8, 1.35
    gap = 0.75
    y_sign = 10.4
    zb = z + 2.9                                # above the exit hut and the aerials
    probe, w_txt, _ = _letters(sign, 0.0, y_sign, zb, size, 99.0, 0.0, rng)       # measure once
    for ob in probe:
        bpy.data.objects.remove(ob, do_unlink=True)
    total = 2 * r + gap + w_txt
    xl = -total / 2
    t_logo = 0.7
    _logo_disc(sign, (xl + r, y_sign - 0.05, zb + size * 0.5), r, t_logo, rng)
    letters, _, times = _letters(sign, xl + 2 * r + gap, y_sign, zb + size * 0.5 - size * 0.36, size, 1.1, 0.18, rng)
    steel = lib.mat('SignSteel', '#3A3D42', rough=0.45, metal=0.7)
    for x in (xl + 0.6, 0.0, -xl - 0.6):
        lib.box((0.12, 0.12, zb - z + 0.2), (x, y_sign + 0.25, z), steel, bevel=0.01, name='SignLeg', coll=sign, origin='bottom')
        lib.box((0.1, 1.6, 0.1), (x, y_sign + 0.9, z + 1.2), steel, rot=(0.9, 0, 0), bevel=0.01, name='SignBrace', coll=sign)
    for zz in (zb + 0.15, zb + size * 0.95):
        lib.box((total + 0.6, 0.1, 0.1), (0.0, y_sign + 0.25, zz), steel, bevel=0.01, name='SignRail', coll=sign)
    # the sign lights the roof: a warm area light in front of it, keyed with the letters
    glow = lib.light('AREA', (0.0, y_sign - 1.2, zb + 0.6), rot=(math.radians(70), 0, 0), energy=0.0, color=NEON,
                     size=total, name='SignGlow')
    glow.data.shape = 'RECTANGLE'
    glow.data.size_y = 1.4
    n = len(times)
    glow.data.energy = 0.0
    glow.data.keyframe_insert('energy', frame=1)
    for i, (t_on, t_hold) in enumerate(times):
        glow.data.energy = 120.0 + 1600.0 * (i + 1) / n
        glow.data.keyframe_insert('energy', frame=F(t_hold))
    events = [round(t_logo, 3)] + [round(t, 3) for t, _ in times]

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
    return dict(fill=0.35, exposure=0.0, samples=48, events=events)
