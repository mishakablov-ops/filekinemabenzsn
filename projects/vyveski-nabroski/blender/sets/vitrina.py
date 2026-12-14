"""Набросок вывески бизнеса (14.12.2026, шаг 3 плана лидов): витрина первого этажа на улице «Метрополиса» с вывеской
клиента над входом. 5 секунд: улица живёт (прохожие, машины, витрины соседей), вывеска собирается своей анимацией
(буквы из zastavka.py: swing / drop / glitch / slide / flap, или световой короб с их логотипом), бегут неоновые линии,
по ней проходит блик, в конце всё вспыхивает. Камера своя у каждого (push / track / crane / arc).

Локальные координаты витрины: фасад в плоскости y = 0, улица в сторону -y, x вдоль улицы, z = 0 на тротуаре.
shot: kind (kofe / barber / cvety / auto / any), move, preset, site_seed, brand (как в zastavka: name, tagline, font,
neon, bulb, trim, logo, track) + sign: letters | box (box_img: картинка вывески для светового короба), awning,
wall (цвет фасада), blade (кронштейн-вывеска сбоку, true/false).
"""
import math
import os
import random

import bpy
from mathutils import Matrix, Vector as V

import lib
import pcommon as pc
import sila as S
import zastavka as Z

F = lib.sec2f
HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, '..', 'assets')
key = Z._key1


def _asset(name):
    if not name:
        return ''
    for d in (ASSETS, Z.ASSETS):
        p = os.path.join(d, name)
        if os.path.exists(p):
            return os.path.abspath(p)
    return name


# ----------------------------------------------------------------------------- where: a ground floor on a street
def _site(seed):
    """A street in «Метрополис» with one low brick/plaster building along ≥ 24 m of the wall line, away from crossings.
    Returns (origin on the wall line at kerb level, angle of local +y = into the building, building)."""
    import metro_spots as MS
    rng = random.Random(seed)
    rs = [r for r in MS.plan()['roads'] if r['kind'] == 'street']
    for _ in range(600):
        r = rng.choice(rs)
        _, _, (ux, uy), L = MS.along(r, 0, 0)
        u = rng.uniform(40, L - 40)
        if any(abs(u - c) < h + 22 for c, h in MS.crossings(r)):
            continue
        side = rng.choice((-1, 1))
        vw = side * (r['road'] / 2 + r['walk'])
        bs = [MS.building_at(*MS.along(r, u + du, vw + side * 1.5)[:2]) for du in (-12, -6, 0, 6, 12)]
        if not all(bs) or len({id(b) for b in bs}) != 1:
            continue
        b = bs[0]
        if not 14 <= b['h'] <= 60 or b['facade'] in ('curtain', 'glass'):
            continue
        d = 0.0
        for k in range(40):                      # the real wall line (lots can sit a little back)
            d = k * 0.25
            if MS.building_at(*MS.along(r, u, vw - side * 2 + side * d)[:2]):
                break
        x, y, _, _ = MS.along(r, u, vw - side * 2 + side * d)
        f = V((-uy * side, ux * side, 0.0))
        return V((x, y, 0.15)), math.atan2(-f.x, f.y), b
    raise SystemExit('no street front found')


def _clear_box(M, lo, hi):
    """Take the city's own street-front pieces out of our shop's box (local coords lo..hi): the merged facade detail
    (shop panels, awnings, ledges), street trees and parked cars go piece by piece (linked vertices), shop texts and
    kerb lamps as objects. Without this their shop windows showed through our glass."""
    import bmesh
    inv = M.inverted()
    inside = lambda p: all(lo[i] < p[i] < hi[i] for i in range(3))
    n = 0
    for name in ('MetroDetail', 'MetroTrees', 'MetroParked'):
        ob = bpy.data.objects.get(name)
        if ob is None or ob.type != 'MESH':
            continue
        L = inv @ ob.matrix_world
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        seed = [v for v in bm.verts if inside(L @ v.co)]
        gone, todo = set(seed), list(seed)
        while todo:
            v = todo.pop()
            for e in v.link_edges:
                w = e.other_vert(v)
                if w not in gone:
                    gone.add(w)
                    todo.append(w)
        if gone:
            bmesh.ops.delete(bm, geom=list(gone), context='VERTS')
            bm.to_mesh(ob.data)
            n += len(gone)
        bm.free()
    k = 0
    for ob in list(bpy.data.objects):
        if ob.name.startswith(('MetroShopText', 'MetroStreetLight')) and inside(inv @ ob.matrix_world.translation):
            bpy.data.objects.remove(ob, do_unlink=True)
            k += 1
    print(f'VITRINA cleared {n} city verts, {k} objects in front of the shop', flush=True)


# ----------------------------------------------------------------------------- materials
def _glass(name='ShopGlass'):
    m = lib.mat(name, '#0E1418', rough=0.04, metal=0.0, spec=0.9, alpha=0.22)
    m.surface_render_method = 'BLENDED'
    return m


def _stripes(name, a, b, n=10.0, axis='X'):
    """Awning canvas: two colours in stripes along local x."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    p = nt.nodes['Principled BSDF']
    p.inputs['Roughness'].default_value = 0.8
    tc = nt.nodes.new('ShaderNodeTexCoord')
    w = nt.nodes.new('ShaderNodeTexWave')
    w.bands_direction = axis
    w.inputs['Scale'].default_value = n
    w.inputs['Distortion'].default_value = 0.0
    nt.links.new(tc.outputs['Object'], w.inputs['Vector'])
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.interpolation = 'CONSTANT'
    ramp.color_ramp.elements[0].color = lib.C(a)
    ramp.color_ramp.elements[1].position = 0.5
    ramp.color_ramp.elements[1].color = lib.C(b)
    nt.links.new(w.outputs['Fac'], ramp.inputs[0])
    nt.links.new(ramp.outputs[0], p.inputs['Base Color'])
    return m


def _img_emit(name, path, strength=2.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    em = nt.nodes.new('ShaderNodeEmission')
    tex = nt.nodes.new('ShaderNodeTexImage')
    tex.image = bpy.data.images.load(path)
    tex.extension = 'CLIP'
    nt.links.new(tex.outputs['Color'], em.inputs['Color'])
    em.inputs['Strength'].default_value = strength
    nt.links.new(em.outputs[0], out.inputs['Surface'])
    return m, em


def _uv_plane(name, w, h, loc, m, coll):
    """A plane in the facade (x-z), facing -y, uv 0..1 over it."""
    ob = lib.plane((w, h), loc, m, rot=(math.pi / 2, 0, 0), name=name, coll=coll)
    me = ob.data
    if not me.uv_layers:
        me.uv_layers.new()
    uv = me.uv_layers.active
    for poly in me.polygons:
        for li in poly.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            uv.data[li].uv = (co.x / w + 0.5, co.y / h + 0.5)
    return ob


# ----------------------------------------------------------------------------- the shop front
W_SHOP = 13.0           # our ground floor insert, centred on x = 0
H_GF = 5.4              # its height: the city facade goes on above it
Z_SIGN = 4.05           # middle of the sign band


def _front(coll, kind, b, rng, dur):
    """Wall, pilasters, cornice, shop window with a lit interior, door, sill, step: the part every kind shares."""
    wallc = b.get('wall', {'kofe': '#3A2A22', 'barber': '#1D2226', 'cvety': '#E9E2D4', 'auto': '#5A5E63'}.get(kind, '#2C2F33'))
    wall = lib.mat('ShopWall', wallc, rough=0.7, var=0.08, var_scale=2.0, bump=0.08, bump_scale=30)
    trim = lib.mat('ShopTrim', b.get('frame', '#16181B'), rough=0.35, metal=0.7)
    stone = lib.mat('ShopPlinth', '#4B4845', rough=0.8, var=0.1, bump=0.1, bump_scale=18)
    hw = W_SHOP / 2
    # the wall slab with an opening: posts left and right, a beam over the window line, a plinth under it
    lib.box((1.2, 0.5, H_GF), (-hw + 0.6, 0.15, 0), wall, bevel=0.01, name='ShopPier', coll=coll, origin='bottom')
    lib.box((1.2, 0.5, H_GF), (hw - 0.6, 0.15, 0), wall, bevel=0.01, name='ShopPier', coll=coll, origin='bottom')
    lib.box((W_SHOP, 0.5, H_GF - 3.2), (0, 0.15, 3.2), wall, bevel=0.01, name='ShopBeam', coll=coll, origin='bottom')
    lib.box((W_SHOP + 0.3, 0.7, 0.22), (0, 0.05, H_GF), trim, bevel=0.02, name='ShopCornice', coll=coll, origin='bottom')
    lib.box((W_SHOP - 2.4, 0.42, 0.55), (0, 0.1, 0), stone, bevel=0.01, name='ShopPlinth', coll=coll, origin='bottom')
    # window (left) and door (right of centre), thin dark frames
    xw0, xw1 = -hw + 1.2, 2.6
    xd0, xd1 = 3.0, 4.4
    xr0 = 4.8
    glass = _glass()
    lib.box((xw1 - xw0, 0.03, 2.65), ((xw0 + xw1) / 2, 0.05, 0.55), glass, bevel=0, name='ShopWindow', coll=coll, origin='bottom')
    lib.box((xd1 - xd0, 0.03, 2.55), ((xd0 + xd1) / 2, 0.12, 0.05), glass, bevel=0, name='ShopDoorGlass', coll=coll, origin='bottom')
    lib.box((hw - 1.2 - xr0, 0.03, 2.65), ((xr0 + hw - 1.2) / 2, 0.05, 0.55), glass, bevel=0, name='ShopWindow2', coll=coll, origin='bottom')
    for x0, x1, z0 in ((xw0, xw1, 0.55), (xd0, xd1, 0.05), (xr0, hw - 1.2, 0.55)):
        for x in (x0, x1):
            lib.box((0.09, 0.12, 3.2 - z0), (x, 0.05, z0), trim, bevel=0.005, name='ShopMullion', coll=coll, origin='bottom')
        lib.box((x1 - x0, 0.12, 0.09), ((x0 + x1) / 2, 0.05, 3.15), trim, bevel=0.005, name='ShopTransom', coll=coll)
    for x in (xw0 + (xw1 - xw0) / 3, xw0 + 2 * (xw1 - xw0) / 3):
        lib.box((0.06, 0.1, 2.6), (x, 0.05, 0.55), trim, bevel=0.005, name='ShopMullion', coll=coll, origin='bottom')
    lib.box((0.05, 0.08, 0.7), (xd0 + 0.18, -0.02, 1.0), lib.mat('DoorHandle', '#C9B48A', rough=0.25, metal=1.0),
            bevel=0.01, name='DoorHandle', coll=coll, origin='bottom')
    lib.box((xd1 - xd0 + 0.6, 0.6, 0.12), ((xd0 + xd1) / 2, -0.3, -0.02), stone, bevel=0.02, name='ShopStep', coll=coll,
            origin='bottom')
    # interior: a warm room behind the glass (floor, back wall, ceiling lamps), filled by the kind
    room = lib.collection('ShopRoom')
    inner = lib.mat('ShopInner', b.get('inner', '#B98A62'), rough=0.6, var=0.12, var_scale=1.5)
    floor = lib.mat('ShopFloor', '#3B2B22', rough=0.45, var=0.15, var_scale=0.8)
    lib.box((W_SHOP - 2.4, 4.5, 0.05), (0, 2.4, 0.0), floor, bevel=0, name='RoomFloor', coll=room)
    lib.box((W_SHOP - 2.4, 0.1, 3.3), (0, 4.6, 0), inner, bevel=0, name='RoomBack', coll=room, origin='bottom')
    lib.box((W_SHOP - 2.4, 4.5, 0.1), (0, 2.4, 3.25), lib.mat('RoomCeil', '#2A2522', rough=0.8), bevel=0, name='RoomCeil',
            coll=room)
    for sx in (-1, 1):
        lib.box((0.1, 4.5, 3.3), (sx * (hw - 1.25), 2.4, 0), inner, bevel=0, name='RoomSide', coll=room, origin='bottom')
    warm = b.get('room_light', '#FFC98C')
    lib.light('AREA', (0, 2.2, 3.1), rot=(0, 0, 0), energy=900, color=warm, size=8.0, name='RoomLight', coll=room)
    return dict(win=(xw0, xw1), door=(xd0, xd1), win2=(xr0, hw - 1.2), wall=wall, trim=trim, room=room)


def _sign(coll, kind, b, rng, fr, dur):
    """The sign band over the window: channel letters (Z._letters with the brand's own arrival) or a light box with
    their sign picture. Returns the times the parts light up (for the sound) and the band size."""
    hw = W_SHOP / 2 - 1.0
    band = lib.mat('SignBand', b.get('band', '#0C0D10'), rough=0.6, metal=0.3)
    bh = 1.45
    lib.box((2 * hw, 0.22, bh), (0, -0.2, Z_SIGN), band, bevel=0.02, name='SignBand', coll=coll)
    bronze = lib.mat('SignBronze', Z.TRIM, rough=0.3, metal=1.0)
    for dz in (-bh / 2, bh / 2):
        lib.box((2 * hw + 0.08, 0.1, 0.06), (0, -0.33, Z_SIGN + dz), bronze, bevel=0.01, name='SignTrim', coll=coll)
    times = []
    t0 = 0.55
    y = -0.36
    if b.get('sign', 'letters') == 'box' and b.get('box_img'):
        img = _asset(b['box_img'])
        im = bpy.data.images.load(img)
        aspect = im.size[0] / max(1, im.size[1])
        bw = min(2 * hw - 0.5, (bh - 0.2) * aspect)
        bhh = bw / aspect
        m, em = _img_emit('SignBox', img, 0.0)
        s = em.inputs['Strength']
        lib.key_value(s, 1, 0.03, 'CONSTANT')
        t = t0
        for k in range(3):                       # the tubes behind the face catch: on-off-on
            lib.key_value(s, F(t), rng.uniform(1.4, 2.2), 'CONSTANT')
            t += rng.uniform(0.06, 0.1)
            lib.key_value(s, F(t), rng.uniform(0.05, 0.3), 'CONSTANT')
            t += rng.uniform(0.05, 0.12)
        lib.key_value(s, F(t), 1.6, 'BEZIER')
        lib.key_value(s, F(Z.T_PULSE - 0.05), 1.6, 'BEZIER')
        lib.key_value(s, F(Z.T_PULSE + 0.1), 3.2, 'BEZIER')
        lib.key_value(s, F(Z.T_PULSE + 0.5), 1.9, 'CONSTANT')
        face = _uv_plane('SignBoxFace', bw, bhh, (0, y - 0.02, Z_SIGN), m, coll)
        lib.box((bw + 0.1, 0.16, bhh + 0.1), (0, y + 0.07, Z_SIGN), lib.mat('BoxRim', '#1A1B1F', rough=0.3, metal=0.8),
                bevel=0.015, name='SignBoxRim', coll=coll)
        Z.NEON_MATS.append(m) if False else None
        times.append((t0, t))
        w_txt, x_left = bw, -bw / 2
        sweep = [m]
    else:
        size = b.get('size', 0.95)
        logo = Z._first(Z.LOGO) if b.get('logo') else None
        r = 0.62 if logo else 0.0
        gap = 0.45 if logo else 0.0
        probe, w_txt, _ = Z._letters(coll, 0.0, y, -40, size, 99.0, 0.0, rng)
        maxw = 2 * hw - 0.6 - (2 * r + gap)
        if w_txt > maxw:
            for ob in probe:
                bpy.data.objects.remove(ob, do_unlink=True)
            size *= maxw / w_txt
            probe, w_txt, _ = Z._letters(coll, 0.0, y, -40, size, 99.0, 0.0, rng)
        bpy.context.view_layer.update()
        hc = max(ob.dimensions.y for ob in probe)
        for ob in probe:
            bpy.data.objects.remove(ob, do_unlink=True)
        total = 2 * r + gap + w_txt
        x_left = -total / 2
        if logo:
            Z._logo_disc(coll, (x_left + r, y + 0.05, Z_SIGN), r, t0, rng)
            times.append((t0, t0 + 0.2))
            t0 += 0.35
        tag = b.get('tagline', '')
        zt = Z_SIGN - hc / 2 + (0.14 if tag else 0.0)
        step = min(0.16, 1.5 / max(1, len(Z.NAME)))
        _, _, tl = Z._letters(coll, x_left + 2 * r + gap, y, zt, size, t0, step, rng)
        times += tl
        if tag:
            ts = 0.2
            tm, th = Z._neon_mat('NeonTag', times[-1][1] + 0.2, 2, rng)
            ob = lib.text_obj(tag, size=ts, loc=(x_left + 2 * r + gap + w_txt / 2, y - 0.1, zt - 0.3), rot=(math.pi / 2, 0, 0),
                              mat_=tm, font=Z.FONT_TAG, extrude=0.008, align='CENTER', name='Tagline', coll=coll)
            ob.data.space_character = 1.6
            times.append((times[-1][1] + 0.2, th))
        w_txt = total
        sweep = list(Z.NEON_MATS)
    # neon lines run out along the band edges and meet in the middle
    t_tr = times[-1][1] + 0.08
    zt_, zb_ = Z_SIGN + bh / 2 + 0.1, Z_SIGN - bh / 2 - 0.1
    for zz, nm in ((zt_, 'TraceTop'), (zb_, 'TraceBot')):
        Z._trace(coll, [(-hw, -0.34, zz), (0.02, -0.34, zz)], t_tr, t_tr + 0.6, nm + 'L')
        Z._trace(coll, [(hw, -0.34, zz), (-0.02, -0.34, zz)], t_tr, t_tr + 0.6, nm + 'R')
    ref = lib.empty('SweepRef', (0.0, y, Z_SIGN), coll=coll)
    x0, x1 = -hw - 1.5, hw + 1.5
    for m in sweep:
        Z._glint(m, ref, x0, x1, 22.0 if m.name.startswith('Neon') else 3.0)
    for nm, k in (('LetterBody', 5.0), ('SignBronze', 9.0), ('LogoDisc', 1.1), ('SignBand', 0.5)):
        if nm in bpy.data.materials:
            Z._glint(bpy.data.materials[nm], ref, x0, x1, k)
    for m in Z.NEON_MATS:
        sk = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Emission Strength']
        key(sk, 'default_value', F(Z.T_PULSE - 0.05), 8.0, 'BEZIER')
        key(sk, 'default_value', F(Z.T_PULSE + 0.1), 17.0, 'BEZIER')
        key(sk, 'default_value', F(Z.T_PULSE + 0.5), 9.0, 'CONSTANT')
    Z._sparks(coll, rng)
    Z._puffs(coll, rng)
    # the sign washes the pavement and the people under it
    glow = lib.light('AREA', (0, -1.6, Z_SIGN - 0.9), rot=(math.radians(35), 0, 0), energy=0.0, color=Z.NEON,
                     size=2 * hw, name='SignGlow', coll=coll)
    glow.data.shape = 'RECTANGLE'
    glow.data.size_y = 1.0
    key(glow.data, 'energy', 1, 0.0, 'CONSTANT')
    for i, (_, th) in enumerate(times):
        key(glow.data, 'energy', F(th), 60.0 + 700.0 * (i + 1) / len(times), 'BEZIER')
    key(glow.data, 'energy', F(Z.T_PULSE + 0.1), 1500.0, 'BEZIER')
    key(glow.data, 'energy', F(Z.T_PULSE + 0.5), 850.0, 'CONSTANT')
    return times, t_tr


def _blade(coll, b, rng, x, dur, swing=False):
    """A round sign on a bracket, at right angles to the wall: seen from along the street. With the logo when there is
    one, else the first letter. swing: it hangs from chains and sways a little (cafés)."""
    iron = lib.mat('BladeIron', '#17181B', rough=0.4, metal=0.9)
    zc = 3.55
    lib.box((0.06, 1.25, 0.06), (x, -0.65, zc + 0.75), iron, bevel=0.01, name='BladeArm', coll=coll)
    lib.box((0.05, 0.05, 0.5), (x, -0.08, zc + 0.5), iron, bevel=0.01, name='BladeBrace', coll=coll)
    piv = lib.empty('BladePivot', (x, -0.8, zc + 0.72), coll=coll)
    r = 0.42
    disc = lib.cyl(r, 0.1, (x, -0.8, zc), lib.mat('BladeRim', '#121316', rough=0.3, metal=0.8), rot=(0, math.pi / 2, 0),
                   verts=48, name='BladeDisc', coll=coll)
    logo = Z._first(Z.LOGO) if b.get('logo') else None
    faces = []
    for sx in (-1, 1):
        if logo:
            m, em = _img_emit(f'BladeFace{sx}', logo, 0.0)
            s = em.inputs['Strength']
            lib.key_value(s, 1, 0.05, 'CONSTANT')
            lib.key_value(s, F(0.4), 1.8, 'BEZIER')
            f = lib.plane((2 * r * 0.86, 2 * r * 0.86), (x + sx * 0.052, -0.8, zc), m, rot=(math.pi / 2, 0, math.pi / 2),
                          name='BladeFace', coll=coll)
            f.data.uv_layers.new() if not f.data.uv_layers else None
        else:
            m, _ = Z._neon_mat(f'BladeNeon{sx}', 0.4, 1, rng)
            f = lib.text_obj(Z.NAME.strip()[:1], size=0.5, loc=(x + sx * 0.055, -0.8, zc), rot=(math.pi / 2, 0, math.pi / 2 * sx),
                             mat_=m, font=Z._first(Z.FONTS), extrude=0.01, align='CENTER', name='BladeLetter', coll=coll)
        faces.append(f)
    for ob in [disc] + faces:
        ob.parent = piv
        ob.matrix_parent_inverse = piv.matrix_world.inverted()
    if swing:
        for k in range(int(dur / 0.9) + 2):
            key(piv, 'rotation_euler', F(k * 0.9) + 1, math.radians(3.5 * (1 if k % 2 else -1)), 'SINE', index=1)
    return piv


# ----------------------------------------------------------------------------- what stands outside, by kind
def _people_sit(coll, rng, pts):
    """Low-poly people sitting at the café tables (lib.person, scaled seated)."""
    for x, y, hd in pts:
        p = lib.person((x, y, 0.0), heading=hd, height=0.78, rng=rng, coll=coll, name='Sitter')


def _kofe(coll, b, rng, dur, fr):
    wood = lib.mat('CafeWood', '#6B4A33', rough=0.55, var=0.2, var_scale=4)
    iron = lib.mat('CafeIron', '#1C1D20', rough=0.4, metal=0.85)
    # striped awning over the window
    aw = _stripes('Awning', b.get('awning', '#7A2E26'), '#F1E6D4', 7.0)
    lib.box((fr['win'][1] - fr['win'][0] + 0.6, 1.5, 0.05), ((fr['win'][0] + fr['win'][1]) / 2, -0.7, 3.12), aw,
            rot=(math.radians(-18), 0, 0), bevel=0, name='Awning', coll=coll)
    lib.box((fr['win'][1] - fr['win'][0] + 0.6, 0.03, 0.28), ((fr['win'][0] + fr['win'][1]) / 2, -1.42, 2.78), aw,
            bevel=0, name='AwningValance', coll=coll)
    # two bistro tables with chairs, cups that steam
    for i, x in enumerate((-4.2, -1.4)):
        lib.cyl(0.36, 0.03, (x, -1.25, 0.74), wood, verts=32, name='CafeTop', coll=coll)
        lib.cyl(0.03, 0.72, (x, -1.25, 0.0), iron, verts=8, name='CafeLeg', coll=coll, origin='bottom')
        lib.cyl(0.22, 0.02, (x, -1.25, 0.0), iron, verts=16, name='CafeFoot', coll=coll)
        for sx in (-1, 1):
            cx = x + sx * 0.62
            lib.box((0.42, 0.42, 0.04), (cx, -1.25, 0.46), wood, bevel=0.01, name='ChairSeat', coll=coll)
            lib.box((0.04, 0.42, 0.45), (cx + sx * 0.2, -1.25, 0.48), wood, bevel=0.01, name='ChairBack', coll=coll,
                    origin='bottom')
            for dx in (-0.17, 0.17):
                for dy in (-0.17, 0.17):
                    lib.cyl(0.015, 0.46, (cx + dx, -1.25 + dy, 0.0), iron, verts=6, name='ChairLeg', coll=coll,
                            origin='bottom')
        cup = lib.mat('Cup', '#F4F0EA', rough=0.3)
        lib.cyl(0.045, 0.09, (x + 0.12, -1.3, 0.76), cup, verts=16, name='Cup', coll=coll, origin='bottom')
        Z.PUFFS.append((0.3 + i * 0.9, x + 0.12, -1.3, 0.8))
    # A-frame chalk board by the door
    board = lib.mat('Chalk', '#1E2422', rough=0.9)
    for s in (-1, 1):
        lib.box((0.62, 0.04, 1.0), (fr['door'][1] + 0.8, -1.0 + s * 0.17, 0.48), board, rot=(s * math.radians(10), 0, 0),
                bevel=0.01, name='ABoard', coll=coll)
    chalk = lib.emission_mat('ChalkText', '#EDE6D6', 0.6)[0]
    for k, line in enumerate(b.get('board', ['КОФЕ', 'С СОБОЙ']) [:3]):
        lib.text_obj(line, size=0.1, loc=(fr['door'][1] + 0.8, -1.2, 0.78 - k * 0.15), rot=(math.radians(80), 0, 0),
                     mat_=chalk, font=Z.FONT_TAG, extrude=0.0, name='ChalkLine', coll=coll)
    # inside: counter, espresso machine, pendant lamps
    room = fr['room']
    lib.box((4.0, 0.7, 1.05), (-2.0, 3.2, 0.0), wood, bevel=0.02, name='Counter', coll=room, origin='bottom')
    steel = lib.mat('Espresso', '#B8BCC2', rough=0.2, metal=1.0)
    lib.box((0.8, 0.45, 0.45), (-2.6, 3.3, 1.05), steel, bevel=0.03, name='EspressoMachine', coll=room, origin='bottom')
    bulb = lib.emission_mat('Pendant', '#FFD29A', 12.0)[0]
    for x in (-4.0, -2.4, -0.8, 0.8):
        lib.cyl(0.005, 0.8, (x, 2.2, 2.45), iron, verts=4, name='PendantCord', coll=room, origin='bottom')
        lib.sphere(0.1, (x, 2.2, 2.4), bulb, 16, 8, name='PendantBulb', coll=room)
        lib.cyl(0.18, 0.16, (x, 2.2, 2.52), iron, r2=0.04, verts=24, name='PendantShade', coll=room)
    shelf = lib.mat('Shelf', '#2B1E17', rough=0.6)
    for z in (1.6, 2.1):
        lib.box((3.0, 0.3, 0.04), (-2.0, 4.45, z), shelf, bevel=0, name='Shelf', coll=room)
        for k in range(9):
            lib.cyl(0.05, 0.12, (-3.3 + k * 0.32, 4.45, z + 0.02), lib.mat('Jar%d' % (k % 3), ('#6E4A2E', '#E9E1D3', '#3E2A1E')[k % 3]),
                    verts=10, name='Jar', coll=room, origin='bottom')


def _barber(coll, b, rng, dur, fr):
    iron = lib.mat('BarberIron', '#121316', rough=0.3, metal=0.9)
    # the barber pole by the door: red-white-blue spiral that turns
    m = bpy.data.materials.new('BarberPole')
    m.use_nodes = True
    nt = m.node_tree
    p = nt.nodes['Principled BSDF']
    p.inputs['Roughness'].default_value = 0.15
    p.inputs['Emission Strength'].default_value = 1.2
    tc = nt.nodes.new('ShaderNodeTexCoord')
    mp = nt.nodes.new('ShaderNodeMapping')
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    w = nt.nodes.new('ShaderNodeTexWave')
    w.wave_type = 'BANDS'
    w.bands_direction = 'DIAGONAL'
    w.inputs['Scale'].default_value = 1.6
    nt.links.new(mp.outputs['Vector'], w.inputs['Vector'])
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.interpolation = 'CONSTANT'
    el = ramp.color_ramp.elements
    el[0].color = lib.C('#D7262E')
    el[1].position = 0.33
    el[1].color = lib.C('#F5F3EE')
    e3 = el.new(0.66)
    e3.color = lib.C('#1D4FB8')
    nt.links.new(w.outputs['Fac'], ramp.inputs[0])
    nt.links.new(ramp.outputs[0], p.inputs['Base Color'])
    nt.links.new(ramp.outputs[0], p.inputs['Emission Color'])
    lib.key_value(mp.inputs['Location'], 1, (0, 0, 0), 'LINEAR')
    mp.inputs['Location'].default_value = (0, 0, 1.6 * dur)
    mp.inputs['Location'].keyframe_insert('default_value', frame=F(dur) + 1)
    x = fr['door'][1] + 0.45
    pole = lib.cyl(0.12, 0.9, (x, -0.35, 2.0), m, verts=32, name='BarberPole', coll=coll, origin='bottom')
    glassm = _glass('PoleGlass')
    lib.cyl(0.14, 0.92, (x, -0.35, 1.99), glassm, verts=32, name='PoleGlass', coll=coll, origin='bottom')
    for z in (1.95, 2.92):
        lib.cyl(0.16, 0.08, (x, -0.35, z), iron, verts=24, name='PoleCap', coll=coll, origin='bottom')
    lib.box((0.05, 0.3, 0.05), (x, -0.15, 2.5), iron, bevel=0.01, name='PoleArm', coll=coll)
    lib.light('POINT', (x, -0.7, 2.45), energy=40, color='#FFFFFF', size=0.2, name='PoleLight', coll=coll)
    # bench outside, a dark awning bar with a slim lamp row
    wood = lib.mat('BenchWood', '#5A3B28', rough=0.55, var=0.2, var_scale=4)
    lib.box((1.8, 0.45, 0.06), (-3.0, -0.6, 0.45), wood, bevel=0.01, name='Bench', coll=coll)
    for dx in (-0.75, 0.75):
        lib.box((0.06, 0.4, 0.45), (-3.0 + dx, -0.6, 0.0), iron, bevel=0.01, name='BenchLeg', coll=coll, origin='bottom')
    lamp = lib.emission_mat('Gooseneck', '#FFE4BC', 9.0)[0]
    for k in range(5):
        xx = -4.6 + k * 2.3
        lib.box((0.03, 0.4, 0.03), (xx, -0.55, Z_SIGN + 0.95), iron, bevel=0.005, name='LampArm', coll=coll)
        lib.cyl(0.08, 0.1, (xx, -0.75, Z_SIGN + 0.88), iron, r2=0.03, verts=16, name='LampHood', coll=coll)
        lib.cyl(0.05, 0.01, (xx, -0.75, Z_SIGN + 0.83), lamp, verts=16, name='LampLens', coll=coll)
    # inside: two barber chairs, mirrors with bulb frames
    room = fr['room']
    leather = lib.mat('Leather', '#2A1A14', rough=0.35, coat=0.3)
    chrome = lib.mat('Chrome', '#C9CCD1', rough=0.15, metal=1.0)
    mir = lib.mat('Mirror', '#AFC0C8', rough=0.02, metal=1.0)
    bulbm = lib.emission_mat('MirrorBulb', '#FFE9C8', 10.0)[0]
    for x in (-3.8, -1.2):
        lib.cyl(0.25, 0.45, (x, 3.4, 0.0), chrome, verts=20, name='ChairBase', coll=room, origin='bottom')
        lib.box((0.6, 0.6, 0.16), (x, 3.4, 0.5), leather, bevel=0.05, name='ChairSeat', coll=room)
        lib.box((0.6, 0.14, 0.75), (x, 3.72, 0.55), leather, bevel=0.05, name='ChairBack', coll=room, origin='bottom')
        lib.box((0.9, 0.04, 1.2), (x, 4.52, 1.2), mir, bevel=0.01, name='Mirror', coll=room, origin='bottom')
        for k in range(6):
            lib.sphere(0.035, (x - 0.5, 4.48, 1.25 + k * 0.22), bulbm, 8, 6, name='MirrorBulb', coll=room)
            lib.sphere(0.035, (x + 0.5, 4.48, 1.25 + k * 0.22), bulbm, 8, 6, name='MirrorBulb', coll=room)


def _cvety(coll, b, rng, dur, fr):
    aw = _stripes('Awning', b.get('awning', '#2F5D3A'), '#F2EFE6', 8.0)
    lib.box((fr['win'][1] - fr['win'][0] + 0.6, 1.3, 0.05), ((fr['win'][0] + fr['win'][1]) / 2, -0.62, 3.12), aw,
            rot=(math.radians(-20), 0, 0), bevel=0, name='Awning', coll=coll)
    zinc = lib.mat('Bucket', '#8E969C', rough=0.35, metal=0.9)
    wood = lib.mat('StandWood', '#8B6A4A', rough=0.7, var=0.2, var_scale=4)
    cols = b.get('flowers', ['#E8466A', '#F7C744', '#F2F0EC', '#C23B6B', '#F08A3C', '#9C6BD6'])
    stems = lib.mat('Stem', '#3C6B2E', rough=0.7)
    petal = [lib.mat(f'Petal{i}', c, rough=0.55, sss=0.2) for i, c in enumerate(cols)]
    # a stepped stand of zinc buckets in front of the window
    x0, x1 = fr['win'][0] + 0.4, fr['win'][1] - 0.3
    for step, (yy, zz) in enumerate(((-0.55, 0.62), (-0.95, 0.32), (-1.35, 0.0))):
        lib.box((x1 - x0, 0.42, 0.05), ((x0 + x1) / 2, yy, zz), wood, bevel=0.01, name='StandStep', coll=coll, origin='bottom')
        for dx in (0.0, x1 - x0):
            lib.box((0.06, 0.42, zz + 0.05), (x0 + dx, yy, 0), wood, bevel=0.005, name='StandLeg', coll=coll, origin='bottom')
        n = int((x1 - x0) / 0.52)
        for k in range(n):
            x = x0 + 0.26 + k * 0.52
            z = zz + 0.05
            lib.cyl(0.17, 0.32, (x, yy, z), zinc, r2=0.21, verts=20, name='Bucket', coll=coll, origin='bottom')
            pm = rng.choice(petal)
            for j in range(rng.randint(7, 11)):
                a = rng.uniform(0, 2 * math.pi)
                rr = rng.uniform(0.0, 0.16)
                hx, hy = x + math.cos(a) * rr, yy + math.sin(a) * rr
                hz = z + rng.uniform(0.55, 0.85) - step * 0.05
                lib.cyl(0.008, hz - z, (hx, hy, z), stems, verts=4, name='Stem', coll=coll, origin='bottom')
                lib.sphere(rng.uniform(0.05, 0.08), (hx, hy, hz), pm, 10, 6, scale=(1, 1, 0.8), name='Bloom', coll=coll)
    # inside: green shelves, a hanging garland of lights
    room = fr['room']
    leaf = lib.mat('Leaf', '#2E6B34', rough=0.6, sss=0.1)
    for k in range(10):
        x = -5.0 + k * 1.0
        lib.sphere(rng.uniform(0.3, 0.5), (x, 4.1, rng.uniform(0.4, 1.6)), leaf, 12, 8, scale=(1, 0.7, 1.2), name='Plant', coll=room)
    bulb = lib.emission_mat('Garland', '#FFDFA8', 14.0)[0]
    for k in range(26):
        x = -5.0 + k * 0.4
        lib.sphere(0.03, (x, 1.0, 3.0 - 0.25 * math.sin(math.pi * (k % 13) / 12)), bulb, 8, 6, name='GarlandBulb', coll=room)


def _auto(coll, b, rng, dur, fr):
    """Auto service: the window becomes a garage bay whose roller door goes up as the sign lights; a car on a lift."""
    room = fr['room']
    for o in [o for o in bpy.data.objects if o.name.startswith(('ShopWindow', 'ShopMullion')) and o.location.x < fr['win'][1] + 0.1]:
        bpy.data.objects.remove(o, do_unlink=True)
    for o in [o for o in bpy.data.objects if o.name.startswith('ShopPlinth')]:
        bpy.data.objects.remove(o, do_unlink=True)
    x0, x1 = fr['win']
    door = lib.mat('RollerDoor', '#9EA4AA', rough=0.45, metal=0.7, bump=0.2, bump_scale=6)
    slats = lib.collection('Roller')
    piv = lib.empty('RollerRoot', ((x0 + x1) / 2, -0.02, 0.0), coll=coll)
    for k in range(13):
        s = lib.box((x1 - x0, 0.05, 0.24), ((x0 + x1) / 2, -0.02, 0.12 + k * 0.245), door, bevel=0.01, name='Slat', coll=slats,
                    origin='center')
        s.parent = piv
        s.matrix_parent_inverse = piv.matrix_world.inverted()
    key(piv, 'location', 1, 0.0, 'CONSTANT', index=2)
    key(piv, 'location', F(0.5), 0.0, 'SINE', index=2)
    key(piv, 'location', F(2.6), 2.55, 'SINE', index=2)
    key(piv, 'scale', 1, 1.0, 'CONSTANT', index=2)
    key(piv, 'scale', F(0.5), 1.0, 'SINE', index=2)
    key(piv, 'scale', F(2.6), 0.18, 'SINE', index=2)
    stripe = _stripes('Hazard', '#F2C230', '#151515', 14.0, 'DIAGONAL')
    lib.box((x1 - x0 + 0.2, 0.08, 0.12), ((x0 + x1) / 2, -0.06, 3.15), stripe, bevel=0, name='Hazard', coll=coll)
    # in the bay: a car on a two-post lift, tools on the wall, strip lights
    lift = lib.mat('Lift', '#C2382E', rough=0.4, metal=0.5)
    cx = (x0 + x1) / 2
    for dx in (-2.1, 2.1):
        lib.box((0.25, 0.25, 2.6), (cx + dx, 2.4, 0.0), lift, bevel=0.02, name='LiftPost', coll=room, origin='bottom')
    car = lib.car((cx - 1.9, 2.4, 0.0), heading=0.0, color=b.get('car', '#2B5DAA'), coll=room, rng=rng, name='BayCar')
    key(car, 'location', 1, 0.0, 'CONSTANT', index=2)
    key(car, 'location', F(1.2), 0.0, 'SINE', index=2)
    key(car, 'location', F(3.4), 0.55, 'SINE', index=2)
    strip = lib.emission_mat('StripLight', '#F2F7FF', 18.0)[0]
    for x in (cx - 2.4, cx, cx + 2.4):
        lib.box((1.6, 0.12, 0.04), (x, 2.4, 3.18), strip, bevel=0, name='StripLight', coll=room)
    board = lib.mat('ToolBoard', '#3B3F44', rough=0.6)
    lib.box((2.8, 0.04, 1.2), (cx + 2.6, 4.5, 1.2), board, bevel=0, name='ToolBoard', coll=room, origin='bottom')
    tool = lib.mat('Tool', '#C9CCD1', rough=0.25, metal=1.0)
    for k in range(10):
        lib.box((0.04, 0.03, rng.uniform(0.2, 0.4)), (cx + 1.4 + k * 0.25, 4.47, 1.6), tool, bevel=0, name='Tool', coll=room)
    # outside: a stack of tyres, an oil drum, a cone
    tyre = lib.mat('TyreStack', '#141414', rough=0.85)
    for k in range(4):
        lib.cyl(0.33, 0.22, (x1 + 0.9, -0.9, 0.11 + k * 0.23), tyre, verts=28, bevel=0.05, name='Tyre', coll=coll)
    lib.cyl(0.29, 0.88, (x0 - 0.2 + 0.5, -0.8, 0.0), lib.mat('Drum', '#2F5DA8', rough=0.4, metal=0.6), verts=24,
            name='Drum', coll=coll, origin='bottom')
    lib.cyl(0.18, 0.5, (x0 + 1.4, -1.6, 0.0), lib.mat('Cone', '#F06A1E', rough=0.5), r2=0.03, verts=16, name='Cone',
            coll=coll, origin='bottom')


def _generic(coll, b, rng, dur, fr):
    aw = _stripes('Awning', b.get('awning', '#20242A'), b.get('awning2', '#20242A'), 6.0)
    lib.box((W_SHOP - 2.4, 1.1, 0.05), (0, -0.52, 3.14), aw, rot=(math.radians(-12), 0, 0), bevel=0, name='Awning', coll=coll)
    planter = lib.mat('Planter', '#2D2F33', rough=0.6)
    leaf = lib.mat('Leaf', '#2E6B34', rough=0.6, sss=0.1)
    for x in (fr['door'][0] - 0.5, fr['door'][1] + 0.5):
        lib.box((0.5, 0.5, 0.6), (x, -0.6, 0), planter, bevel=0.02, name='Planter', coll=coll, origin='bottom')
        lib.sphere(0.4, (x, -0.6, 1.0), leaf, 14, 8, scale=(1, 1, 1.4), name='Shrub', coll=coll)


KINDS = dict(kofe=_kofe, barber=_barber, cvety=_cvety, auto=_auto, any=_generic)


# ----------------------------------------------------------------------------- the camera moves (local coordinates)
def _moves(kind, move, dur):
    s = (0.0, -0.36, Z_SIGN)
    end_c = V((0.0, -8.6, Z_SIGN - 0.35))         # the sign fills the frame at the end, from the kerb edge
    M = {
        # from across the sidewalk at an angle, slowly in and up to the sign
        'push': [(0.0, V((6.5, -6.2, 1.55)), V((-0.5, 0.0, 2.3)), 22.0),
                 (dur * 0.55, V((3.2, -7.0, 2.2)), V((0.0, 0.0, 3.2)), 24.0),
                 (dur, end_c, V(s), 30.0)],
        # along the sidewalk past the tables / props, then square to the sign
        'track': [(0.0, V((-9.5, -3.6, 1.6)), V((-3.5, 0.0, 1.9)), 20.0),
                  (dur * 0.5, V((-4.5, -6.0, 1.9)), V((-0.6, 0.0, 3.0)), 22.0),
                  (dur, end_c + V((0.6, 0.0, 0.0)), V(s), 30.0)],
        # low at the props, cranes up to the sign
        'crane': [(0.0, V((1.8, -4.0, 0.55)), V((-0.8, -1.0, 0.9)), 20.0),
                  (dur * 0.5, V((1.0, -6.0, 1.9)), V((0.0, 0.0, 2.6)), 22.0),
                  (dur, end_c, V(s), 30.0)],
        # an arc in front of the shop, right to left
        'arc': [(0.0, V((7.0, -4.2, 2.0)), V((1.0, 0.0, 2.6)), 20.0),
                (dur * 0.5, V((2.2, -7.6, 2.3)), V((0.0, 0.0, 3.3)), 22.0),
                (dur, end_c + V((-0.8, 0.0, 0.0)), V(s), 30.0)],
    }
    return M[move]


def build(shot, fps):
    dur = shot['dur']
    Z.T_SWEEP = (dur - 1.3, dur - 0.65)          # the glint crosses while the sign fills the frame
    Z.T_PULSE = dur - 0.75
    Z._brand(shot)
    b = shot.get('brand') or {}
    for k in ('logo',):
        if b.get(k):
            Z.LOGO = [_asset(b[k])] + Z.LOGO
    if b.get('font'):
        Z.FONTS = [_asset(b['font'])] + Z.FONTS
    if b.get('font_tag'):
        Z.FONT_TAG = _asset(b['font_tag'])
    kind = shot.get('kind', 'any')
    rng = random.Random(shot['id'])
    o, a, bld = _site(shot.get('site_seed', shot['id']))
    M = Matrix.Translation(o) @ Matrix.Rotation(a, 4, 'Z')
    print(f'VITRINA {shot["id"]} {kind} at ({o.x:.0f}, {o.y:.0f}) building h={bld["h"]:.0f} {bld["facade"]}', flush=True)
    mv = _moves(kind, shot.get('move', 'push'), dur)
    keys = [(t, M @ c, M @ g) for t, c, g, _ in mv]
    zone = [((tuple(M @ V((-W_SHOP / 2, -1.9, 0)))[:2]), (tuple(M @ V((W_SHOP / 2, -1.9, 0)))[:2]), 1.9)]
    S.city(shot, fps, cam=keys[0][1], target=keys[0][2], lens=mv[0][3], preset=shot.get('preset', 'dusk'), cam_keys=keys,
           keep=zone, detail_r=shot.get('detail_r', 220.0))
    cam = bpy.context.scene.camera
    cam.data.clip_start = 0.05
    for t, _, _, lens in mv:
        cam.data.lens = lens
        cam.data.keyframe_insert('lens', frame=F(t))
    d = cam.data.dof
    d.use_dof = True
    d.aperture_fstop = 8.0                       # mike 14.12: «без мыла» — фон резкий
    for t, c, g, _ in mv:
        d.focus_distance = (V((0.0, -0.4, 2.6 if t < dur * 0.4 else Z_SIGN)) - c).length
        d.keyframe_insert('focus_distance', frame=F(t))
    # parked cars right in front of the shop would block the lens
    S.clear_mesh_near('MetroParked', tuple(M @ V((0, -7.0, 0)))[:2], 9.0)
    _clear_box(M, (-W_SHOP / 2 - 1.5, -6.0, -0.6), (W_SHOP / 2 + 1.5, 3.0, 7.5))
    before = set(bpy.data.objects)
    site = lib.empty('Site', tuple(o), (0, 0, a))
    coll = lib.collection('Vitrina')
    fr = _front(coll, kind, b, rng, dur)
    KINDS.get(kind, _generic)(coll, b, rng, dur, fr)
    times, t_tr = _sign(coll, kind, b, rng, fr, dur)
    if b.get('blade', True):
        _blade(coll, b, rng, W_SHOP / 2 - 0.3, dur, swing=kind in ('kofe', 'cvety'))
    # a few people of our own walk past under the sign (the city's walkers keep off the shop strip)
    for k in range(shot.get('passers', 3)):
        dirn = 1 if k % 2 == 0 else -1
        yy = -2.4 - 0.7 * (k % 3)
        x0 = -dirn * rng.uniform(8, 14)
        p = lib.person((x0, yy, 0.0), heading=0.0 if dirn > 0 else math.pi, height=rng.uniform(0.95, 1.08), rng=rng,
                       coll=coll, bag=rng.random() < 0.4, name=f'Passer{k}')
        lib.move_root(p, [(x0, yy, 0.0), (x0 + dirn * 20.0, yy, 0.0)], t0=0.0, speed=rng.uniform(1.1, 1.4))
        lib.walk(p, phase=rng.random())
    for ob in set(bpy.data.objects) - before:
        if ob.parent is None and ob is not site:
            ob.parent = site
    events = [round(t, 3) for t, _ in times]
    fx = dict(style=Z.STYLE, land=[round(t, 3) for t, _ in times], sparks=[round(t, 3) for t, *_ in Z.SPARKS],
              steam=[round(t, 3) for t, *_ in Z.PUFFS], flaps=Z.FLAPS, trace=round(t_tr, 3), sweep=list(Z.T_SWEEP),
              pulse=Z.T_PULSE)
    return dict(fill=0.25, exposure=0.0, samples=48, events=events, fx=fx)
