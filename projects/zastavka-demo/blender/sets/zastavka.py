"""Демо-заставка для Kwork (06.12.2026): вечер, крыша пятиэтажки во дворе (sila_yard), город в огнях за ней.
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
from mathutils import Vector as V

import lib
import pcommon as pc
import sila as S
import sila_hero as H
import sila_yard as Y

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
    back = lib.mat('SignBack', '#24262A', rough=0.5, metal=0.5)
    lib.cyl(r + 0.16, 0.18, (center[0], center[1] + 0.1, center[2]), back, rot=(math.pi / 2, 0, 0), verts=64,
            name='LogoBack', coll=coll)
    return disc


def _letters(coll, x0, y, z, size, t0, step, rng):
    """One text object per letter so each tube can catch on its own; returns (objects, total width, times)."""
    font = _first(FONTS)
    obs, x, times = [], x0, []
    for i, ch in enumerate(NAME):
        t_on = t0 + i * step + rng.uniform(-0.03, 0.03)
        m, t_hold = _neon_mat(f'Neon{i}', t_on, rng.choice((1, 2)), rng)
        ob = lib.text_obj(ch, size=size, loc=(x, y, z), rot=(math.pi / 2, 0, 0), mat_=m, font=font, extrude=0.06,
                          align='LEFT', name=f'Letter{i}', coll=coll)
        ob.data.align_y = 'BOTTOM'
        bpy.context.view_layer.update()
        w = ob.dimensions.x
        x += w + size * 0.08
        obs.append(ob)
        times.append((t_on, t_hold))
    return obs, x - x0 - size * 0.08, times


def _evening_city(coll, rng, yb):
    """roof() puts unlit blocks and towers behind the roof; for the evening they get lit windows, more towers and the
    red lights on top, so the background is a city in lights and not a wall."""
    import pcity
    for o in [o for o in bpy.data.objects if o.name.startswith(('BackBlock', 'FarTower'))]:
        bpy.data.objects.remove(o, do_unlink=True)
    facs = pcity.facade_set(0.35, prefix='Ze')
    Y._block(coll, -40, -12, yb + 62, 12, 9, -1, facs[1][0], rng, 'BackBlockA', balconies=True)
    Y._block(coll, 14, 46, yb + 74, 12, 12, -1, facs[3][0], rng, 'BackBlockB', balconies=False)
    Y._block(coll, -90, -55, yb + 90, 12, 14, -1, facs[0][0], rng, 'BackBlockC', balconies=False)
    # blue hour: a deep blue sky over the orange band where the sun went down, less haze
    pc.day_sky((0.78, 0.62, 0.04), top='#121C44', horizon='#5A6194', below='#24253A', strength=0.8, glow='#FF8A4C',
               fog=0.0009, fog_col='#4A5078', glow_size=0.16, glow_strength=1.8)
    red, _ = lib.emission_mat('TowerRed', '#FF3B2A', 18.0)
    for k in range(34):
        x, y = rng.uniform(-380, 380), rng.uniform(260, 760)
        w, h = rng.uniform(22, 46), rng.uniform(60, 210)
        f = facs[rng.randrange(4)][0]
        lib.box((w, w * rng.uniform(0.7, 1.2), h), (x, y, 0), f, bevel=0.5, name='FarTower', coll=coll, origin='bottom')
        if h > 120:
            lib.sphere(0.9, (x, y, h + 1.5), red, 8, 6, name='TowerRedLight', coll=coll)


def build(shot, fps):
    dur = shot['dur']
    rng = random.Random(61)
    coll = lib.collection('Yard')
    sun_dir = (0.32, 0.94, 0.07)                # low sun behind the sign: the glow sits over the city, facades in shade
    Y.yard(coll, rng, dur, sun_dir=sun_dir, dusk=True)
    Y.roof(coll, rng)
    z = Y.ROOF_Z + 0.03
    yb = Y.YB
    _evening_city(coll, rng, yb)

    # ------------------------------------------------------------------ the sign: medallion + letters on a steel frame
    sign = lib.collection('Sign')
    size, r = 1.45, 1.05
    gap = 0.45
    y_sign = yb + 10.4
    zb = z + 2.9                                # above the exit hut and the aerials
    probe, w_txt, _ = _letters(sign, 0.0, y_sign, zb, size, 99.0, 0.0, rng)       # measure once
    for o in probe:
        bpy.data.objects.remove(o, do_unlink=True)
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

    # ------------------------------------------------------------------ the hero by the front parapet
    hp = V((0.9, yb + 2.4, z))
    cam0 = V((2.7, yb + 0.75, z + 1.05))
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
    # the wave: right arm up and out, the forearm swings
    for k, t in enumerate((3.25, 3.5, 3.75, 4.0, 4.25, 4.5)):
        fo = (150, 20) if k % 2 == 0 else (178, 10)
        H.key_pose(h, t, H.pose('stand', arm=((24, 4), (105, 25)), fore=((18, 16), fo), head=(0, -2, -6)))
    H.key_pose(h, 4.95, H.pose('stand', head=(0, -6, 0)))
    H.key_pose(h, dur, H.pose('stand', head=(0, -8, 0)))
    H.alive(h, 0.0, dur + 0.5, seed=7, gaze=(0.0, 0.05), spread=0.25, head=False,
            looks=[(1.05, 2.5, 0.55, 0.45)])

    # pigeons lift off the parapet as the camera pulls back, a few more over the yard
    pc.birds(coll, rng, 5, (hp.x + 2.5, yb + 0.3, z + 0.6), (2.5, -3.0, 1.6), dur + 0.5, spread=(1.5, 0.4, 0.3), size=0.32,
             col='#6E7178', name='Pigeon')

    # ------------------------------------------------------------------ camera: close on him -> back and up over the yard
    t0 = hp + V((-0.2, 0.6, 1.3))
    c1, t1 = V((2.3, yb + 0.1, z + 1.3)), V((0.3, yb + 5.0, z + 1.7))
    c2, t2 = V((1.0, yb - 4.8, z + 2.5)), V((0.0, yb + 6.5, z + 2.6))
    cam = lib.camera(tuple(cam0), tuple(t0), 26)
    lib.animate_camera(cam, [(0.0, tuple(cam0)), (2.8, tuple(c1)), (dur, tuple(c2))],
                       [(0.0, tuple(t0)), (2.8, tuple(t1)), (dur, tuple(t2))])
    cam.data.clip_start = 0.05
    cam.data.clip_end = 3000
    lib.bloom(0.45, 1.0, 7)
    return dict(fill=0.35, exposure=0.0, samples=48, events=events)
