"""Набросок для коттеджного посёлка (14.12.2026, первый бизнес из Яндекс Карт: КП «Монреаль»). mike: «сделай все
очень реалистично, без мыла» — настоящее небо (HDRI Poly Haven), PBR-текстуры кирпича, штукатурки, черепицы, асфальта,
сканированные ели и трава (CC0, sets/ph.py), резкая картинка без сильной глубины резкости.

Въезд в посёлок на закате: кирпичная стела с тёмной панелью, на ней логотип клиента в объёме (контуры из их картинки,
tools/logo_shapes.py) и буквы названия с контурной подсветкой. Ворота, КПП, за воротами улица с двухэтажными домами
(коричневый кирпич + белая штукатурка, тёмные вальмовые крыши, кирпичные столбы забора с коваными секциями — как на их
фото), ели, фонари, газоны.

5 с: 0.0–1.7 ветер приносит кленовые листья, они ложатся в силуэт логотипа и он проявляется · 1.7–2.2 рисуется белая
крыша с окошком · 1.9–3.0 буквы загораются по одной · 2.6–4.4 ворота открываются, фонари на столбах зажигаются ·
камера: крупно логотип → вся стела → поднимается и смотрит в улицу через открытые ворота.

Локальные координаты: дорога вдоль +y (x = 0 — ось дороги), въезд y = 0, z = 0 — асфальт.
shot.brand: name, tagline, font, font_tag, logo_shapes (json), leaf (#цвет), panel (#цвет), metal (#цвет букв),
halo (#цвет подсветки); shot: hdri, hdri_rot (градусы), sun_E, sun_az (куда смотрит солнце, градусы от +x), haze.

v2 (14.12 вечер, mike): дома как на их фото (светло-коричневый кирпич, белый второй этаж, тёмно-коричневые крыши),
чистое небо с облаками (puresky, без пейзажа-картинки на фоне), 3D-лес и поле до горизонта, мягкая дымка вдаль и
мягкий тёплый свет («чтобы было приятно глазам»), самшит-шары и туи, газоны вдоль всей улицы, голуби на стеле
взлетают, когда открываются ворота, стайка скворцов над улицей. Машин и людей нет: они для платной версии.
"""
import json
import math
import os
import random

import bpy
import bmesh
from mathutils import Matrix, Vector as V

import lib
import pcommon as pc
import ph
import birds3d

F = lib.sec2f
HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, '..', 'assets')
ZASSETS = os.path.join(HERE, '..', '..', '..', 'zastavka-demo', 'blender', 'assets')


def _asset(name):
    for d in (ASSETS, ZASSETS):
        p = os.path.join(d, name)
        if os.path.exists(p):
            return os.path.abspath(p)
    return name


def key(owner, path, frame, value, interp='BEZIER', index=-1):
    """One keyframe with its own interpolation."""
    if index >= 0:
        getattr(owner, path)[index] = value
        owner.keyframe_insert(path, index=index, frame=frame)
    else:
        setattr(owner, path, value)
        owner.keyframe_insert(path, frame=frame)
    ad = owner.id_data.animation_data
    full = owner.path_from_id(path) if owner != owner.id_data else path
    for fc in ad.action.fcurves if hasattr(ad.action, 'fcurves') else []:
        if fc.data_path == full and (index < 0 or fc.array_index == index):
            for kp in fc.keyframe_points:
                if abs(kp.co.x - frame) < 0.5:
                    kp.interpolation = interp


# ----------------------------------------------------------------------------- materials (PBR, box-projected)
_PBR = {}


def pbr(name, tex, scale=1.0, tint=None, rough_mul=1.0, bump=1.0, res='2k', hue=0.5, val=1.0):
    """Principled with a Poly Haven texture set, projected by box mapping in object space: no UVs needed.
    scale: metres per texture tile."""
    if name in _PBR:
        return _PBR[name]
    maps = ph.texture(tex, res)
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    p = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord')
    mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (1 / scale, 1 / scale, 1 / scale)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])

    def img(path, non_color):
        n = nt.nodes.new('ShaderNodeTexImage')
        n.image = bpy.data.images.load(path, check_existing=True)
        if non_color:
            n.image.colorspace_settings.name = 'Non-Color'
        n.projection = 'BOX'
        n.projection_blend = 0.25
        nt.links.new(mp.outputs['Vector'], n.inputs['Vector'])
        return n
    d = img(maps['Diffuse'], False)
    col = d.outputs['Color']
    if tint or hue != 0.5 or val != 1.0:
        hs = nt.nodes.new('ShaderNodeHueSaturation')
        hs.inputs['Hue'].default_value = hue
        hs.inputs['Value'].default_value = val
        nt.links.new(col, hs.inputs['Color'])
        col = hs.outputs['Color']
        if tint:
            mx = nt.nodes.new('ShaderNodeMix')
            mx.data_type = 'RGBA'
            mx.blend_type = 'MULTIPLY'
            mx.inputs['Factor'].default_value = 1.0
            nt.links.new(col, mx.inputs['A'])
            mx.inputs['B'].default_value = lib.C(tint)
            col = mx.outputs['Result']
    nt.links.new(col, p.inputs['Base Color'])
    if 'Rough' in maps:
        r = img(maps['Rough'], True)
        if rough_mul != 1.0:
            mm = nt.nodes.new('ShaderNodeMath')
            mm.operation = 'MULTIPLY'
            mm.inputs[1].default_value = rough_mul
            nt.links.new(r.outputs['Color'], mm.inputs[0])
            nt.links.new(mm.outputs[0], p.inputs['Roughness'])
        else:
            nt.links.new(r.outputs['Color'], p.inputs['Roughness'])
    if 'nor_gl' in maps:
        n = img(maps['nor_gl'], True)
        nm = nt.nodes.new('ShaderNodeNormalMap')
        nm.inputs['Strength'].default_value = bump
        nt.links.new(n.outputs['Color'], nm.inputs['Color'])
        nt.links.new(nm.outputs['Normal'], p.inputs['Normal'])
    _PBR[name] = m
    return m


_M = {}


def mats():
    """v2: their brick is a light brown facing brick, upper floors and belts white, roofs dark brown (their photos)."""
    if _M:
        return _M
    _M.update(brick=pbr('Brick', 'brick_wall_003', scale=1.15, bump=0.7, val=1.0, tint='#FFF0DE', hue=0.515),
              stone=lib.mat('WhiteRender', '#ECE9E2', rough=0.82, var=0.06, var_scale=4.0, bump=0.12, bump_scale=60.0),
              roof=pbr('RoofTiles', 'grey_roof_01', scale=2.2, bump=0.8, val=0.75, tint='#7A5642'),
              frame=lib.mat('WinFrame', '#3A2B23', rough=0.4, metal=0.2),
              glass=lib.mat('Glass', '#1E2A33', rough=0.03, metal=0.0, spec=0.9),
              door=lib.mat('Door', '#3B2A20', rough=0.45),
              garage=lib.mat('GarageDoor', '#5A4536', rough=0.5, bump=0.1, bump_scale=10),
              iron=lib.mat('Iron', '#18191A', rough=0.45, metal=0.85),
              soffit=lib.mat('Soffit', '#3E2E25', rough=0.6))
    return _M


# ----------------------------------------------------------------------------- one mesh from many boxes
class Acc:
    """Collects boxes / quads into one mesh per material (thousands of fence bars must not be thousands of objects)."""

    def __init__(self):
        self.parts = {}

    def box(self, m, c, s, rz=0.0, bottom=False):
        cx, cy, cz = c
        sx, sy, sz = s
        z0 = cz if bottom else cz - sz / 2
        ca, sa = math.cos(rz), math.sin(rz)
        vs = []
        for dz in (0, sz):
            for dx, dy in ((-sx / 2, -sy / 2), (sx / 2, -sy / 2), (sx / 2, sy / 2), (-sx / 2, sy / 2)):
                vs.append((cx + dx * ca - dy * sa, cy + dx * sa + dy * ca, z0 + dz))
        fs = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
        self.parts.setdefault(m, []).append((vs, fs))

    def poly(self, m, vs, fs):
        self.parts.setdefault(m, []).append((vs, fs))

    def build(self, name, coll):
        out = []
        for m, items in self.parts.items():
            bm = bmesh.new()
            for vs, fs in items:
                bv = [bm.verts.new(v) for v in vs]
                for f in fs:
                    try:
                        bm.faces.new([bv[i] for i in f])
                    except ValueError:
                        pass
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            ob = lib.mesh_from_bm(bm, f'{name}_{m.name}', m, smooth=False, coll=coll)
            out.append(ob)
        self.parts = {}
        return out


def hip_roof(acc, m, x0, y0, x1, y1, z, pitch=0.5, over=0.6, rz=0.0, cx=0.0, cy=0.0):
    """A hip roof over the rectangle (local to a house), eaves `over` out, ridge along the longer side."""
    x0, y0, x1, y1 = x0 - over, y0 - over, x1 + over, y1 + over
    w, d = x1 - x0, y1 - y0
    h = min(w, d) / 2 * pitch
    if w >= d:
        r0, r1 = (x0 + d / 2, (y0 + y1) / 2), (x1 - d / 2, (y0 + y1) / 2)
    else:
        r0, r1 = ((x0 + x1) / 2, y0 + w / 2), ((x0 + x1) / 2, y1 - w / 2)
    ca, sa = math.cos(rz), math.sin(rz)
    T = lambda x, y, zz: (cx + x * ca - y * sa, cy + x * sa + y * ca, zz)
    t = 0.18                                     # roof slab thickness: a fascia under the eaves
    vs = [T(x0, y0, z), T(x1, y0, z), T(x1, y1, z), T(x0, y1, z), T(r0[0], r0[1], z + h), T(r1[0], r1[1], z + h),
          T(x0, y0, z - t), T(x1, y0, z - t), T(x1, y1, z - t), T(x0, y1, z - t)]
    if w >= d:
        fs = [(0, 1, 5, 4), (2, 3, 4, 5), (1, 2, 5), (3, 0, 4)]
    else:
        fs = [(1, 2, 5, 4), (3, 0, 4, 5), (0, 1, 4), (2, 3, 5)]
    fs += [(6, 7, 1, 0), (7, 8, 2, 1), (8, 9, 3, 2), (9, 6, 0, 3), (9, 8, 7, 6)]
    acc.poly(m, vs, fs)
    return h


# ----------------------------------------------------------------------------- scanned plants (collection instances)
_PLANTS = {}


def plant_coll(name, lod=1, res='1k'):
    """Appends the Poly Haven model's ready meshes of one level of detail (variants a/b/c, or the single tree) into
    hidden collections and returns them, for cheap instancing. 14.12: the geometry-nodes versions (millions of
    alpha needles each) made EEVEE crawl at ~60 s a frame on the PC; LOD1/LOD2 meshes look the same at our distances."""
    k = (name, lod)
    if k in _PLANTS:
        return _PLANTS[k]
    path = ph.model(name, res)
    with bpy.data.libraries.load(path) as (src, dst):
        names = [n for n in src.objects if n.startswith(name + '_') and n.endswith(f'_LOD{lod}')
                 and not any(w in n for w in ('twig', 'needle', 'leaves', 'branch', 'dead'))]
        dst.objects = names
    out = []
    for ob in dst.objects:
        if ob is None:
            continue
        coll = bpy.data.collections.new('PH_' + ob.name)
        bpy.context.scene.collection.children.link(coll)
        coll.objects.link(ob)
        ob.location = (0, 0, 0)
        ob.rotation_euler = (0, 0, 0)
        bpy.context.view_layer.layer_collection.children[coll.name].exclude = True
        out.append(coll)
    print(f'POSELOK plant {name} LOD{lod}: {[c.name for c in out]}', flush=True)
    _PLANTS[k] = out
    return out


def place(coll_src, loc, rz=0.0, s=1.0, coll=None, name='Plant'):
    if isinstance(coll_src, list):
        coll_src = random.Random(hash(tuple(round(c, 2) for c in loc))).choice(coll_src)
    e = bpy.data.objects.new(name, None)
    e.instance_type = 'COLLECTION'
    e.instance_collection = coll_src
    e.location = loc
    e.rotation_euler = (0, 0, rz)
    e.scale = (s, s, s)
    (coll or bpy.context.scene.collection).objects.link(e)
    return e


# ----------------------------------------------------------------------------- clipped garden shrubs (v2)
_SHRUB = {}


def _shrub_mesh(kind):
    """'box': a clipped boxwood ball; 'thuja': a dense column with a soft point. Lumpy, so it reads as foliage."""
    if kind in _SHRUB:
        return _SHRUB[kind]
    from mathutils import noise
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=4, radius=1.0)
    for v in bm.verts:
        c = v.co.copy()
        if kind == 'thuja':
            z = (c.z + 1) / 2                               # 0 at the foot, 1 at the tip
            r = 0.95 * (1 - z) ** 0.55 * (0.55 + 0.45 * min(1.0, z * 4))
            c = V((c.x / max(1e-3, math.hypot(c.x, c.y)) * r if math.hypot(c.x, c.y) > 1e-3 else 0.0,
                   c.y / max(1e-3, math.hypot(c.x, c.y)) * r if math.hypot(c.x, c.y) > 1e-3 else 0.0, z * 2.0))
            d = noise.noise(c * 3.2) * 0.09 + noise.noise(c * 11.0) * 0.03
        else:
            c.z = max(c.z * 0.92, -0.55)
            d = noise.noise(c * 2.6) * 0.07 + noise.noise(c * 9.0) * 0.035
        n = V((c.x, c.y, 0.0 if kind == 'thuja' else c.z))
        if n.length > 1e-4:
            c += n.normalized() * d
        v.co = c
    m = lib.mat('Boxwood' if kind == 'box' else 'Thuja', '#3D5C26' if kind == 'box' else '#2F4A23', rough=0.72,
                var=0.45, var_scale=9.0, bump=0.9, bump_scale=140.0, sss=0.04)
    ob = lib.mesh_from_bm(bm, 'Shrub_' + kind, m, smooth=True, coll=None)
    _SHRUB[kind] = ob.data
    if ob.users_collection:
        for c in ob.users_collection:
            c.objects.unlink(ob)
    return ob.data


def shrub(kind, loc, size, coll, rz=0.0, name=None):
    ob = bpy.data.objects.new(name or ('Box' if kind == 'box' else 'Thuja'), _shrub_mesh(kind))
    ob.location = loc
    ob.rotation_euler = (0, 0, rz)
    ob.scale = (size, size, size) if kind == 'box' else (size[0], size[0], size[1])
    coll.objects.link(ob)
    return ob


# ----------------------------------------------------------------------------- world: HDRI sky + matching sun
def sky(name, rot_deg=0.0, strength=1.0, sun_E=4.0, sun_az=None, sun_angle=0.6, sun_col=None):
    """sun_az (degrees from +x, counter-clockwise): turn the HDRI so that its sun stands there (overrides rot_deg)."""
    path = ph.hdri(name, '2k')
    w = bpy.data.worlds.new('PHWorld')
    bpy.context.scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputWorld')
    bg = nt.nodes.new('ShaderNodeBackground')
    env = nt.nodes.new('ShaderNodeTexEnvironment')
    img = bpy.data.images.load(path)
    env.image = img
    tc = nt.nodes.new('ShaderNodeTexCoord')
    mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Rotation'].default_value = (0, 0, math.radians(rot_deg))
    nt.links.new(tc.outputs['Generated'], mp.inputs['Vector'])
    nt.links.new(mp.outputs['Vector'], env.inputs['Vector'])
    cl = nt.nodes.new('ShaderNodeVectorMath')
    cl.operation = 'MINIMUM'
    cl.inputs[1].default_value = (25.0, 25.0, 25.0)
    nt.links.new(env.outputs['Color'], cl.inputs[0])
    nt.links.new(cl.outputs[0], bg.inputs['Color'])
    bg.inputs['Strength'].default_value = strength
    nt.links.new(bg.outputs[0], out.inputs['Surface'])
    # the sun: brightest pixel of the HDRI, turned like the sky, as a real sun lamp (crisp shadows)
    import numpy as np
    W, H = img.size
    px = np.empty(W * H * 4, dtype=np.float32)
    img.pixels.foreach_get(px)
    lum = px.reshape(H, W, 4)[:, :, :3].sum(axis=2)
    j, i = np.unravel_index(int(lum.argmax()), lum.shape)
    u, v = (i + 0.5) / W, (j + 0.5) / H          # Blender's equirect: u = atan2(dir.y, -dir.x) / 2pi + 0.5
    phi = (u - 0.5) * 2 * math.pi
    theta = (v - 0.5) * math.pi
    d = V((-math.cos(phi) * math.cos(theta), math.sin(phi) * math.cos(theta), math.sin(theta)))
    if sun_az is not None:
        rot_deg = sun_az - math.degrees(math.atan2(d.y, d.x))
        mp.inputs['Rotation'].default_value = (0, 0, math.radians(rot_deg))
    d = Matrix.Rotation(math.radians(rot_deg), 3, 'Z') @ d
    col = px.reshape(H, W, 4)[j, i, :3]
    col = col / max(col.max(), 1e-6)
    sun = pc.sun(tuple(d), energy=sun_E, color=tuple(col) + (1.0,), angle=sun_angle)
    sun.data.color = tuple(float(c) for c in (lib.C(sun_col)[:3] if sun_col else col))
    try:                                         # EEVEE would pull a second sun out of the HDRI: our lamp is the sun
        w.sun_threshold = 1000.0
    except Exception:
        pass
    print(f'POSELOK sun dir {tuple(round(x, 2) for x in d)} el={math.degrees(math.asin(max(-1, min(1, d.z)))):.1f}', flush=True)
    return d


# ----------------------------------------------------------------------------- the logo in 3D
def _prism(pts, depth, name, m, coll, loc, rot=(math.pi / 2, 0, 0), scale=1.0):
    """A flat shape (pts in metres, x right, y up) extruded `depth` towards -y of the wall (front face at y = 0)."""
    bm = bmesh.new()
    vs = [bm.verts.new((x * scale, y * scale, 0.0)) for x, y in pts]
    f = bm.faces.new(vs)
    bmesh.ops.triangulate(bm, faces=[f]) if False else None
    ext = bmesh.ops.extrude_face_region(bm, geom=[f])
    for v in [e for e in ext['geom'] if isinstance(e, bmesh.types.BMVert)]:
        v.co.z += depth
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = lib.mesh_from_bm(bm, name, m, loc=loc, rot=rot, smooth=False, coll=coll)
    lib.add_bevel(ob, min(0.006, depth * 0.3), segs=2)
    return ob


def _inside(pts, x, y):
    n, c = len(pts), False
    for i in range(n):
        (x1, y1), (x2, y2) = pts[i], pts[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
            c = not c
    return c


def logo(coll, shapes, center, size, b, rng, t_leaf=(0.15, 1.55), t_house=(1.7, 2.2)):
    """center: (x, y_wall_front, z) of the logo; size: its height in metres. The leaf is assembled from small maple
    leaves blown in by the wind, then the solid leaf appears; then the white roof and the window draw on."""
    cx, yw, cz = center
    red = [s for s in shapes['shapes']['red'] if not s['hole']]
    white = [s for s in shapes['shapes']['white'] if not s['hole']]
    leaf_pts = red[0]['pts']
    # the solid leaf: deep red lacquered acrylic, a little self-lit at dusk; fades in over the small ones
    leaf_m = lib.mat('LogoLeaf', b.get('leaf', '#8C2634'), rough=0.25, coat=0.6, emit=b.get('leaf', '#8C2634'),
                     emit_strength=0.0, alpha=1.0)
    leaf_m.surface_render_method = 'DITHERED'
    pr = next(n for n in leaf_m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    a_in = pr.inputs['Alpha']
    t_fill = t_leaf[1] + 0.05
    key(a_in, 'default_value', 1, 0.0, 'CONSTANT')
    key(a_in, 'default_value', F(t_fill), 0.0, 'SINE')
    key(a_in, 'default_value', F(t_fill + 0.35), 1.0, 'CONSTANT')
    es = pr.inputs['Emission Strength']
    key(es, 'default_value', F(t_fill), 0.0, 'SINE')
    key(es, 'default_value', F(t_fill + 0.2), 2.2, 'SINE')
    key(es, 'default_value', F(t_fill + 0.7), 0.35, 'CONSTANT')
    _prism(leaf_pts, 0.04, 'LogoLeaf', leaf_m, coll, (cx, yw, cz), scale=size)
    # small maple leaves (the same silhouette, 6-9 cm) ride the wind in and settle onto the shape
    cols = ['#B5301F', '#D2552A', '#E08A2E', '#9E2420', '#C7402A']
    mats = []
    for i, c in enumerate(cols):
        m = lib.mat(f'FlyLeaf{i}', c, rough=0.55, sss=0.15)
        m.surface_render_method = 'DITHERED'
        p_ = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        key(p_.inputs['Alpha'], 'default_value', 1, 1.0, 'CONSTANT')
        key(p_.inputs['Alpha'], 'default_value', F(t_fill + 0.12), 1.0, 'SINE')
        key(p_.inputs['Alpha'], 'default_value', F(t_fill + 0.32), 0.0, 'CONSTANT')
        mats.append(m)
    me_cache = {}
    targets = []
    xs = [p[0] for p in leaf_pts]
    ys = [p[1] for p in leaf_pts]
    step = 0.055
    y = min(ys) + step / 2
    while y < max(ys):
        x = min(xs) + step / 2 + (step / 2 if int(y / step) % 2 else 0)
        while x < max(xs):
            if _inside(leaf_pts, x, y):
                targets.append((x, y))
            x += step
        y += step
    rng.shuffle(targets)
    targets = targets[:150]
    n = len(targets)
    for k, (tx, ty) in enumerate(targets):
        s = rng.uniform(0.07, 0.1) / 1.0
        m = mats[k % len(mats)]
        if m.name not in me_cache:
            bm = bmesh.new()
            vs = [bm.verts.new((x, y, 0.0)) for x, y in leaf_pts]
            bm.faces.new(vs)
            me = bpy.data.meshes.new('FlyLeafMesh' + m.name)
            bm.to_mesh(me)
            me.materials.append(m)
            me_cache[m.name] = me
        ob = bpy.data.objects.new('FlyLeaf', me_cache[m.name])
        coll.objects.link(ob)
        ob.visible_shadow = True
        dest = V((cx + tx * size, yw - 0.045 - rng.uniform(0, 0.01), cz + ty * size))
        t_end = t_leaf[0] + (t_leaf[1] - t_leaf[0]) * (0.35 + 0.65 * k / max(1, n - 1)) + rng.uniform(-0.08, 0.08)
        t_start = t_end - rng.uniform(0.9, 1.3)
        # the wind blows from the right and a little from the front: a curling path with tumbling; leaves that would
        # start before the clip are already on their way at the first frame
        p0 = dest + V((rng.uniform(2.2, 5.5), rng.uniform(-2.2, -0.8), rng.uniform(-0.5, 1.4)))
        mid = (p0 + dest) / 2 + V((0, rng.uniform(-1.2, -0.4), rng.uniform(0.3, 1.0)))
        steps = 8
        spin = rng.uniform(2.5, 5.0) * rng.choice((-1, 1))
        for j in range(steps + 1):
            u = j / steps
            uu = 1 - (1 - u) ** 2.2                  # slows down as it lands
            p = (1 - uu) ** 2 * p0 + 2 * (1 - uu) * uu * mid + uu * uu * dest
            p += V((0, 0, 0.08 * math.sin(u * 9 + k))) * (1 - u)
            t = t_start + (t_end - t_start) * u
            key(ob, 'location', F(t), tuple(p), 'LINEAR')
            rx = math.pi / 2 + (1 - uu) * spin * 1.3
            ry = (1 - uu) * spin
            rz = (1 - uu) * spin * 0.7 + rng.uniform(-0.6, 0.6) * (1 - u) + (rng.uniform(-0.5, 0.5) if j == steps else 0)
            key(ob, 'rotation_euler', F(t), (rx, ry, rz), 'LINEAR')
            sc = s * (0.4 + 0.6 * min(1.0, u * 3))
            key(ob, 'scale', F(t), (sc, sc, sc), 'LINEAR')
        if t_start > 0.05:
            key(ob, 'scale', 1, (0, 0, 0), 'CONSTANT')
            key(ob, 'scale', F(t_start) - 1, (0, 0, 0), 'CONSTANT')
    # the white roof and the window: pure white enamel that switches on with a soft glow
    wm = lib.mat('LogoWhite', '#F4F2EE', rough=0.3, emit='#FFF6E8', emit_strength=0.0)
    pw = next(n_ for n_ in wm.node_tree.nodes if n_.type == 'BSDF_PRINCIPLED')
    key(pw.inputs['Emission Strength'], 'default_value', 1, 0.0, 'CONSTANT')
    key(pw.inputs['Emission Strength'], 'default_value', F(t_house[1]), 0.0, 'SINE')
    key(pw.inputs['Emission Strength'], 'default_value', F(t_house[1] + 0.25), 1.6, 'SINE')
    key(pw.inputs['Emission Strength'], 'default_value', F(t_house[1] + 0.8), 0.6, 'CONSTANT')
    white = sorted(white, key=lambda s: -s['area'])
    for i, s in enumerate(white):
        ob = _prism(s['pts'], 0.035, f'LogoWhite{i}', wm, coll, (cx, yw - 0.005, cz), scale=size)
        # roof: grows from the ridge out; window panes pop one by one
        t0 = t_house[0] + (0 if i == 0 else 0.25 + 0.07 * i)
        if i == 0:
            xs_ = [p[0] for p in s['pts']]
            ys_ = [p[1] for p in s['pts']]
            ridge = (sum(xs_) / len(xs_), max(ys_))
            piv = lib.empty('RoofPivot', (cx + ridge[0] * size, yw, cz + ridge[1] * size), coll=coll)
            bpy.context.view_layer.update()
            ob.parent = piv
            ob.matrix_parent_inverse = piv.matrix_world.inverted()
            key(piv, 'scale', 1, (0.0, 0.0, 0.0), 'CONSTANT')
            key(piv, 'scale', F(t0), (0.0, 0.0, 0.0), 'BACK')
            key(piv, 'scale', F(t0 + 0.4), (1.0, 1.0, 1.0), 'CONSTANT')
        else:
            key(ob, 'scale', 1, (0, 0, 0), 'CONSTANT')
            mid = V((sum(p[0] for p in s['pts']) / len(s['pts']), 0, sum(p[1] for p in s['pts']) / len(s['pts'])))
            ob.data.transform(Matrix.Translation(-V((mid.x * size, mid.z * size, 0))))
            ob.location = (cx + mid.x * size, yw - 0.005, cz + mid.z * size)
            key(ob, 'scale', F(t0), (0, 0, 0), 'BACK')
            key(ob, 'scale', F(t0 + 0.18), (1, 1, 1), 'CONSTANT')
    return t_fill


def letters(coll, text, x0, yw, zb, size, font, metal, halo, t0, step, rng, track=0.35, name='L', glow=1.0):
    """Raised metal letters on stand-offs with a halo of light on the stone behind them (reverse channel letters, the
    standard for premium entrance signs). Each lights with a short catch. Returns (width, times)."""
    body = lib.mat(name + 'Metal', metal, rough=0.28, metal=1.0)
    hm, hem = lib.emission_mat(name + 'Halo', halo, 0.0)
    hm.surface_render_method = 'BLENDED'
    x = x0
    times = []
    objs = []
    for i, ch in enumerate(text):
        if ch == ' ':
            x += size * 0.45
            continue
        ob = lib.text_obj(ch, size=size, loc=(x, yw - 0.06, zb), rot=(math.pi / 2, 0, 0), mat_=body, font=font,
                          extrude=0.018, align='LEFT', name=f'{name}{i}', coll=coll)
        ob.data.align_y = 'BOTTOM'
        ob.data.bevel_depth = 0.0 if ch in 'ДЦЩ' else 0.003     # the bevel spikes out of Д's sharp feet
        bpy.context.view_layer.update()
        w = ob.dimensions.x
        minx = min((ob.matrix_world @ V(c)).x for c in ob.bound_box)
        ob.location.x += x - minx
        # the halo: the letter's own outline, grown, glowing on the stone just behind
        h = lib.text_obj(ch, size=size, loc=(ob.location.x, yw - 0.004, zb), rot=(math.pi / 2, 0, 0), font=font, extrude=0.0,
                         align='LEFT', name=f'{name}Halo{i}', coll=coll)
        h.data.align_y = 'BOTTOM'
        h.data.offset = 0.0 if ch in 'ДЦЩ' else size * 0.018       # the grown outline spikes at Д's feet
        m, em = lib.emission_mat(f'{name}Halo{i}', halo, 0.0)
        h.data.materials.append(m)
        s = em.inputs['Strength']
        t = t0 + i * step + rng.uniform(-0.02, 0.02)
        lib.key_value(s, 1, 0.0, 'CONSTANT')
        lib.key_value(s, F(t), 0.0, 'CONSTANT')
        lib.key_value(s, F(t + 0.04), 5.0 * glow, 'CONSTANT')
        lib.key_value(s, F(t + 0.09), 0.5 * glow, 'CONSTANT')
        lib.key_value(s, F(t + 0.14), 4.0 * glow, 'BEZIER')
        lib.key_value(s, F(t + 0.5), 2.0 * glow, 'CONSTANT')
        times.append(t)
        objs.append(ob)
        x += w + size * track * 0.3
    return x - x0 - size * track * 0.3, times


# ----------------------------------------------------------------------------- the entrance
def entrance(coll, b, rng, shapes, dur):
    M = mats()
    brick, stone = M['brick'], M['stone']
    panel = lib.mat('Panel', b.get('panel', '#1B2228'), rough=0.42, metal=0.0, coat=0.25, var=0.06, var_scale=40)
    A = Acc()
    # the stele: a long brick wall to the left of the road, stone plinth and cap, the dark panel in the middle
    xs0, xs1 = -15.2, -5.0
    yw, th, hw = -1.2, 0.7, 2.7
    A.box(brick, ((xs0 + xs1) / 2, yw + th / 2, 0.0), (xs1 - xs0, th, hw), bottom=True)
    A.box(stone, ((xs0 + xs1) / 2, yw + th / 2, 0.0), (xs1 - xs0 + 0.12, th + 0.12, 0.35), bottom=True)
    A.box(stone, ((xs0 + xs1) / 2, yw + th / 2, hw), (xs1 - xs0 + 0.2, th + 0.2, 0.16), bottom=True)
    for x in (xs0 + 0.35, xs1 - 0.35):                       # end piers, a little taller
        A.box(brick, (x, yw + th / 2, 0.0), (0.8, th + 0.16, hw + 0.45), bottom=True)
        A.box(stone, (x, yw + th / 2, hw + 0.45), (0.92, th + 0.28, 0.14), bottom=True)
    pxc, pzc, pw_, ph_ = (xs0 + xs1) / 2, 1.55, 8.4, 1.9
    A.box(panel, (pxc, yw - 0.03, pzc), (pw_, 0.1, ph_))
    A.box(stone, (pxc, yw - 0.02, pzc - ph_ / 2 - 0.05), (pw_ + 0.2, 0.14, 0.1))
    A.box(stone, (pxc, yw - 0.02, pzc + ph_ / 2 + 0.05), (pw_ + 0.2, 0.14, 0.1))
    # gate piers at the road, with lanterns on top; guard house on the right
    gx = 4.3
    lan_m, lan_e = lib.emission_mat('Lantern', '#FFD9A0', 0.0)
    frame_m = lib.mat('Iron', '#141516', rough=0.45, metal=0.85)
    for sx in (-1, 1):
        A.box(brick, (sx * gx, 0.0, 0.0), (0.75, 0.75, 2.9), bottom=True)
        A.box(stone, (sx * gx, 0.0, 2.9), (0.9, 0.9, 0.14), bottom=True)
        A.box(frame_m, (sx * gx, 0.0, 3.04), (0.34, 0.34, 0.05), bottom=True)
        A.box(lan_m, (sx * gx, 0.0, 3.09), (0.26, 0.26, 0.42), bottom=True)
        A.box(frame_m, (sx * gx, 0.0, 3.51), (0.38, 0.38, 0.06), bottom=True)
        lt = lib.light('POINT', (sx * gx, -0.3, 3.3), energy=0.0, color='#FFCF8E', size=0.15, name='LanternLight',
                       coll=coll)
        key(lt.data, 'energy', 1, 0.0, 'CONSTANT')
        key(lt.data, 'energy', F(3.0), 0.0, 'CONSTANT')
        key(lt.data, 'energy', F(3.15), 160.0, 'BEZIER')
    lib.key_value(lan_e.inputs['Strength'], 1, 0.15, 'CONSTANT')          # v2 daylight: a warm glow, not a white box
    lib.key_value(lan_e.inputs['Strength'], F(3.0), 0.15, 'CONSTANT')
    lib.key_value(lan_e.inputs['Strength'], F(3.06), 1.6, 'CONSTANT')
    lib.key_value(lan_e.inputs['Strength'], F(3.1), 0.5, 'CONSTANT')
    lib.key_value(lan_e.inputs['Strength'], F(3.18), 1.3, 'CONSTANT')
    # short brick wall to the right too, with the guard house
    A.box(brick, (8.2, 0.35, 0.0), (7.0, 0.5, 1.4), bottom=True)
    A.box(stone, (8.2, 0.35, 1.4), (7.1, 0.62, 0.12), bottom=True)
    gh = (7.6, 3.6)                                          # guard house centre
    A.box(brick, (gh[0], gh[1], 0.0), (3.2, 3.6, 2.9), bottom=True)
    A.box(stone, (gh[0], gh[1], 2.9), (3.3, 3.7, 0.2), bottom=True)
    roof_m = M['roof']
    hip_roof(A, roof_m, -1.6, -1.8, 1.6, 1.8, 3.1, pitch=0.55, over=0.5, cx=gh[0], cy=gh[1])
    glass = lib.mat('Glass', '#1A2329', rough=0.03, metal=0.0, spec=0.9)
    lit = lib.emission_mat('GuardLit', '#FFE2C0', 0.5)[0]
    A.box(frame_m, (gh[0] - 1.61, gh[1], 1.5), (0.06, 2.2, 1.3))
    A.box(lit, (gh[0] - 1.58, gh[1], 1.5), (0.02, 2.0, 1.15))
    A.box(frame_m, (gh[0], gh[1] - 1.81, 1.5), (2.0, 0.06, 1.3))
    A.box(glass, (gh[0], gh[1] - 1.83, 1.5), (1.8, 0.02, 1.12))
    A.build('Entrance', coll)
    # the swing gates: two leaves of vertical bars with a curved top rail, hinged at the piers, open inwards
    leaves = []
    for sx in (-1, 1):
        piv = lib.empty('GateHinge', (sx * (gx - 0.38), 0.0, 0.0), coll=coll)
        G = Acc()
        L = gx - 0.38
        nb = 26
        for k in range(nb + 1):
            u = k / nb
            x = -sx * u * L
            top = 1.95 + 0.45 * math.sin(u * math.pi / 2)          # the top rail rises to the middle
            G.box(frame_m, (x, 0.0, 0.12), (0.025, 0.025, top - 0.12), bottom=True)
            G.box(frame_m, (x, 0.0, top), (0.05, 0.05, 0.1), bottom=True)       # spear tips
        for z in (0.12, 0.6, 1.75):
            G.box(frame_m, (-sx * L / 2, 0.0, z), (L, 0.05, 0.06))
        for ob in G.build('Gate', coll):
            ob.parent = piv
        open_a = sx * math.radians(-84)
        key(piv, 'rotation_euler', 1, 0.0, 'CONSTANT', index=2)
        key(piv, 'rotation_euler', F(2.6), 0.0, 'SINE', index=2)
        key(piv, 'rotation_euler', F(4.3), -open_a, 'SINE', index=2)
        leaves.append(piv)
    # the sign on the panel: logo left, the name and the tagline right
    size_logo = 1.45
    lx = pxc - pw_ / 2 + 0.95
    t_fill = logo(coll, shapes, (lx, yw - 0.08, pzc), size_logo, b, rng)
    font = _asset(b.get('font', 'Montserrat-SemiBold.ttf'))
    font_tag = _asset(b.get('font_tag', 'Montserrat-SemiBold.ttf'))
    metal = b.get('metal', '#D8C39A')
    halo = b.get('halo', '#FFE2B8')
    name = b.get('name', 'МОНРЕАЛЬ')
    x_txt = lx + size_logo * 0.62
    w_avail = pxc + pw_ / 2 - 0.4 - x_txt
    s = 0.62
    probe = lib.text_obj(name, size=s, font=font, align='LEFT', name='Probe', coll=coll)
    probe.data.space_character = 1.25
    bpy.context.view_layer.update()
    s *= min(1.0, w_avail / (probe.dimensions.x * 1.06))
    bpy.data.objects.remove(probe, do_unlink=True)
    wname, tl = letters(coll, name, x_txt, yw - 0.08, pzc + 0.02, s, font, metal, halo, 1.95, 0.11, rng, name='Name')
    tag = b.get('tagline', 'КОТТЕДЖНЫЙ ПОСЁЛОК')
    st = s * 0.32
    tt, tl2 = letters(coll, tag, x_txt + 0.02, yw - 0.08, pzc - 0.42, st, font_tag, metal, halo, tl[-1] + 0.15, 0.025, rng,
                      track=1.2, name='Tag', glow=0.45)
    # a thin brass line between them, drawn left to right
    ln = lib.box((wname, 0.02, 0.012), (x_txt + wname / 2, yw - 0.12, pzc - 0.12), lib.mat('Brass', metal, rough=0.25,
                 metal=1.0), bevel=0, name='Rule', coll=coll)
    ln.data.transform(Matrix.Translation(V((wname / 2, 0, 0))))
    ln.location.x = x_txt
    key(ln, 'scale', 1, (0, 1, 1), 'CONSTANT')
    ln.hide_render = True                        # a zero-width box still renders as a dot until it is drawn
    ln.keyframe_insert('hide_render', frame=1)
    ln.hide_render = False
    ln.keyframe_insert('hide_render', frame=F(tl[-1]))
    key(ln, 'scale', F(tl[-1]), (0, 1, 1), 'SINE')
    key(ln, 'scale', F(tl[-1] + 0.5), (1, 1, 1), 'CONSTANT')
    # young firs frame the stele and the gate piers (in their photos: conifers along every fence)
    fir = plant_coll('fir_sapling_medium', 0)
    for x, y, sc in ((xs0 - 0.9, yw - 0.2, 0.26), (xs1 + 0.9, yw - 0.1, 0.22), (gx + 1.3, -0.9, 0.2), (12.4, -0.6, 0.27)):
        place(fir, (x, y, 0.0), rng.uniform(0, 6.28), sc, coll, 'StelaFir')
    # v2: a mulched bed with clipped boxwood balls along the foot of the stele (as at their fences)
    mulch = lib.mat('Mulch', '#3B2B20', rough=0.95, var=0.35, var_scale=25, bump=0.8, bump_scale=60)
    lib.plane((xs1 - xs0, 1.15), ((xs0 + xs1) / 2, yw - 0.58, 0.035), mulch, name='Bed', coll=coll)
    nb = 8
    for k in range(nb):
        x = xs0 + 0.75 + k * (xs1 - xs0 - 1.5) / (nb - 1)
        r_ = rng.uniform(0.27, 0.31)
        shrub('box', (x + rng.uniform(-0.08, 0.08), yw - 0.55, r_ * 0.5), r_, coll, rng.uniform(0, 6.28))
    # uplights in the ground wash the brick wall
    for x in (xs0 + 1.2, xs0 + 3.6, xs1 - 3.6, xs1 - 1.2):
        u_ = lib.light('SPOT', (x, yw - 0.45, 0.05), rot=(math.radians(12), 0, 0), energy=0.0, color='#FFD09A',
                       spot=55, blend=0.6, size=0.05, name='Uplight', coll=coll)
        key(u_.data, 'energy', 1, 0.0, 'CONSTANT')
        key(u_.data, 'energy', F(1.85), 0.0, 'SINE')
        key(u_.data, 'energy', F(2.3), 120.0, 'CONSTANT')
    return dict(stele=(pxc, yw, pzc), t_fill=t_fill, letters=tl + tl2, gate=(2.6, 4.3), lanterns=3.06, gx=gx)


# ----------------------------------------------------------------------------- the street inside
def house(A, M, x, y, face, rng, lit_m):
    """Two-storey brick house with white plaster details and a dark hip roof, plus a one-storey wing. face: +1 front
    looks to +x, -1 to -x (towards the road)."""
    W, D = rng.uniform(10.0, 12.5), rng.uniform(8.5, 10.0)
    g1, g2 = 3.3, 3.0
    rz = 0.0
    # in house coords: front at local x = face * D/2 ... build axis-aligned with the front facing the road
    cx, cy = x, y
    fx = face
    xa, xb = cx - D / 2, cx + D / 2
    ya, yb = cy - W / 2, cy + W / 2
    A.box(M['brick'], (cx, cy, 0.0), (D, W, g1 + g2), bottom=True)
    A.box(M['stone'], (cx, cy, 0.0), (D + 0.08, W + 0.08, 0.55), bottom=True)
    A.box(M['stone'], (cx, cy, g1 - 0.05), (D + 0.16, W + 0.16, 0.28), bottom=True)       # white belt course
    A.box(M['stone'], (cx, cy, g1 + g2 - 0.3), (D + 0.12, W + 0.12, 0.3), bottom=True)    # frieze under the eaves
    # v2 (their photos): the upper floor is white render between brick corner piers, the ground floor brick
    pier = 0.75
    A.box(M['stone'], (cx, cy, g1 + 0.23), (D + 0.05, W - 2 * pier, g2 - 0.53), bottom=True)
    A.box(M['stone'], (cx, cy, g1 + 0.23), (D - 2 * pier, W + 0.05, g2 - 0.53), bottom=True)
    A.box(M['soffit'], (cx, cy, g1 + g2 - 0.02), (D + 1.3, W + 1.3, 0.04), bottom=True)          # dark soffit under the eaves
    hip_roof(A, M['roof'], xa, ya, xb, yb, g1 + g2, pitch=0.55, over=0.75)
    # windows on the front: 4 bays, two floors; white plaster surrounds upstairs
    xf = cx + fx * (D / 2 + 0.01)
    nb = 4
    for k in range(nb):
        wy = ya + W * (k + 0.5) / nb
        for fl, (z0, hh, ww) in enumerate(((0.95, 1.75, 1.3), (g1 + 0.6, 1.6, 1.2))):
            if fl == 0 and k == 1:
                # the front door under a small porch
                A.box(M['door'], (xf, wy, 0.55), (0.12, 1.2, 2.25), bottom=True)
                A.box(M['stone'], (xf + fx * 0.9, wy, 0.0), (1.8, 2.6, 0.5), bottom=True)
                for dy in (-1.05, 1.05):
                    A.box(M['stone'], (xf + fx * 1.55, wy + dy, 0.5), (0.26, 0.26, 2.6), bottom=True)
                hip_roof(A, M['roof'], -0.95, -1.35, 0.95, 1.35, 3.1, pitch=0.45, over=0.15, cx=xf + fx * 0.9, cy=wy)
                continue
            if fl == 0:
                A.box(M['stone'], (xf, wy, z0 - 0.12), (0.1, ww + 0.3, 0.12), bottom=True)          # white sill
            A.box(M['frame'], (xf + fx * 0.02, wy, z0), (0.12, ww, hh), bottom=True)
            gm = M['glass']                      # v2: daylight, no lit windows
            A.box(gm, (xf + fx * 0.07, wy, z0 + 0.06), (0.03, ww - 0.12, hh - 0.12), bottom=True)
            A.box(M['frame'], (xf + fx * 0.09, wy, z0), (0.04, 0.05, hh), bottom=True)
            A.box(M['stone'], (xf + fx * 0.1, wy, z0 - 0.08), (0.2, ww + 0.2, 0.08), bottom=True)
    # side windows (the camera sees one side down the street)
    for sy, sgn in ((ya - 0.01, -1), (yb + 0.01, 1)):
        for k in range(2):
            wx = xa + D * (k + 0.5) / 2
            for z0 in (1.0, g1 + 0.6):
                A.box(M['frame'], (wx, sy, z0), (1.1, 0.12, 1.5), bottom=True)
                A.box(M['glass'], (wx, sy + sgn * 0.05, z0 + 0.06), (0.98, 0.03, 1.38), bottom=True)
    # chimney
    A.box(M['brick'], (cx - fx * D * 0.2, cy + W * 0.25, g1 + g2), (0.7, 0.9, 3.0), bottom=True)
    A.box(M['stone'], (cx - fx * D * 0.2, cy + W * 0.25, g1 + g2 + 3.0), (0.85, 1.05, 0.12), bottom=True)
    # the one-storey wing (garage) on one side
    sw = rng.choice((-1, 1))
    wy0 = (yb if sw > 0 else ya)
    wW, wD = rng.uniform(5.0, 6.2), D * 0.8
    wc = (cx - fx * (D - wD) / 2, wy0 + sw * wW / 2)
    A.box(M['brick'], (wc[0], wc[1], 0.0), (wD, wW, 3.0), bottom=True)
    A.box(M['stone'], (wc[0], wc[1], 2.75), (wD + 0.1, wW + 0.1, 0.25), bottom=True)
    hip_roof(A, M['roof'], -wD / 2, -wW / 2, wD / 2, wW / 2, 3.0, pitch=0.5, over=0.6, cx=wc[0], cy=wc[1])
    A.box(M['garage'], (wc[0] + fx * (wD / 2 + 0.01), wc[1], 0.0), (0.1, wW - 1.2, 2.4), bottom=True)


def fence(A, M, x, y0, y1, gaps=()):
    """Brick piers every ~3 m on a brick plinth, wrought-iron bar sections between (as in their photos)."""
    n = max(1, int(round((y1 - y0) / 3.0)))
    step = (y1 - y0) / n
    for k in range(n + 1):
        y = y0 + k * step
        A.box(M['brick'], (x, y, 0.0), (0.48, 0.48, 2.05), bottom=True)
        A.box(M['stone'], (x, y, 2.05), (0.58, 0.58, 0.1), bottom=True)
        if k == n:
            break
        ym = y + step / 2
        if any(g0 <= ym <= g1 for g0, g1 in gaps):
            continue
        A.box(M['brick'], (x, ym, 0.0), (0.3, step - 0.48, 0.55), bottom=True)
        A.box(M['stone'], (x, ym, 0.55), (0.36, step - 0.48, 0.06), bottom=True)
        for z in (0.68, 1.8):
            A.box(M['iron'], (x, ym, z), (0.04, step - 0.48, 0.04))
        nbar = int((step - 0.48) / 0.13)
        for j in range(nbar):
            yy = y + 0.24 + (j + 0.5) * (step - 0.48) / nbar
            A.box(M['iron'], (x, yy, 0.61), (0.022, 0.022, 1.32), bottom=True)


def street(coll, rng, dur, cam_xy):
    """The settlement street behind the gate: road, kerbs, lawns, fences, houses, lamps, firs and a forest."""
    M = mats()
    lit = M['glass']
    asphalt = pbr('Asphalt', 'asphalt_02', scale=4.0, bump=0.6, val=0.8)
    paving = pbr('Paving', 'rectangular_paving', scale=2.0, bump=0.7, val=0.85)
    grass = ground_mat('Lawn', ('#3F5E22', '#5C7E2E', '#6E8E38'), stripes=True)
    curb = lib.mat('Curb', '#9C9A95', rough=0.8, var=0.1, bump=0.1, bump_scale=20)
    A = Acc()
    L0, L1 = -60.0, 170.0
    A.box(asphalt, (0, (L0 + L1) / 2, -0.1), (7.0, L1 - L0, 0.1), bottom=True)
    for sx in (-1, 1):
        A.box(curb, (sx * 3.6, (L0 + L1) / 2, -0.1), (0.2, L1 - L0, 0.25), bottom=True)
        A.box(grass, (sx * 40.0, (L0 + L1) / 2, -0.12), (72.6, L1 - L0, 0.14), bottom=True)
    A.box(paving, (5.2, 70.0, -0.06), (1.8, 140.0, 0.12), bottom=True)                    # sidewalk on the right
    A.box(paving, (0.0, -1.6, -0.06), (30.0, 2.2, 0.06), bottom=True) if False else None
    # lots: fences at x = ±9.5 from y = 6, houses behind them, gates in the fences in front of each house
    for sx in (-1, 1):
        ys = []
        y = 14.0 + (6.0 if sx > 0 else 0.0)
        while y < L1 - 15:
            ys.append(y)
            y += rng.uniform(26.0, 30.0)
        gaps = [(yy - 1.6, yy + 1.6) for yy in ys]
        fence(A, M, sx * 9.5, 6.0, L1 - 10, gaps=[(g0 + 5, g1 + 5) for g0, g1 in gaps])
        for yy in ys:
            house(A, M, sx * 19.0, yy, -sx, rng, lit)
            A.box(paving, (sx * 6.8, yy + 5, -0.05), (5.4, 3.0, 0.08), bottom=True)                # driveway
    A.build('Street', coll)
    # street lamps: slim grey poles with a long arm, lit
    pole = lib.mat('Pole', '#8E9296', rough=0.35, metal=0.8)
    head = lib.emission_mat('LampHead', '#FFE0B0', 0.0)
    for y in range(8, 160, 32):
        for sx in (-1,):
            x = sx * 4.4
            lib.cyl(0.07, 8.0, (x, y, 0), pole, verts=12, r2=0.05, name='LampPole', coll=coll, origin='bottom')
            lib.box((1.2, 0.08, 0.08), (x + 0.6, y, 7.95), pole, bevel=0.01, name='LampArm', coll=coll)
            lib.box((0.55, 0.22, 0.08), (x + 1.15, y, 7.9), pole, bevel=0.02, name='LampHead', coll=coll)
            lib.box((0.45, 0.16, 0.01), (x + 1.15, y, 7.855), head[0], bevel=0, name='LampLens', coll=coll)
            # v2: daylight, the lamps stay off
    # plants: firs along the fences (inside the lots), small trees on the verges, a forest wall at the far end
    fir = plant_coll('fir_sapling_medium', 1)
    tree = plant_coll('tree_small_02', 1)
    big = plant_coll('fir_tree_01', 2)
    for sx in (-1, 1):
        y = 8.0
        while y < L1 - 12:
            place(fir, (sx * rng.uniform(10.6, 11.4), y, 0.0), rng.uniform(0, 6.28), rng.uniform(0.3, 0.42), coll, 'Fir')
            y += rng.uniform(2.6, 4.0)
        y = 12.0
        while y < L1 - 20:
            place(tree, (sx * rng.uniform(6.8, 8.6), y, 0.0), rng.uniform(0, 6.28), rng.uniform(0.9, 1.25), coll, 'Tree')
            y += rng.uniform(16, 24)
    # v2: clipped boxwood balls and thuja columns inside the lots along the fences (their photos)
    for sx in (-1, 1):
        y = 8.0
        while y < L1 - 14:
            if rng.random() < 0.55:
                r_ = rng.uniform(0.3, 0.45)
                shrub('box', (sx * rng.uniform(10.0, 10.3), y, r_ * 0.5), r_, coll, rng.uniform(0, 6.28))
            else:
                h = rng.uniform(1.9, 2.8)
                shrub('thuja', (sx * rng.uniform(10.2, 10.6), y, 0.0), (rng.uniform(0.38, 0.48), h / 2), coll,
                      rng.uniform(0, 6.28))
            y += rng.uniform(1.6, 2.6)
    # v2: no landscape photo behind (mike: «не png картинка»): a real field to the horizon and forests all around
    field = ground_mat('Field', ('#4E6A2C', '#6C8338', '#7F8E44'), stripes=False, scale=0.02)
    lib.plane((4000.0, 4000.0), (0.0, 0.0, -0.16), field, name='Field', coll=coll)
    tree_far = tree                              # tree_small_02 has LOD0/LOD1 only
    for k in range(90):                          # the forest behind the settlement, in depth
        place(big, (rng.uniform(-110, 110), L1 + rng.uniform(6, 120), 0.0), rng.uniform(0, 6.28), rng.uniform(0.9, 1.6),
              coll, 'Forest')
    for k in range(40):
        place(tree_far, (rng.uniform(-100, 100), L1 + rng.uniform(0, 30), 0.0), rng.uniform(0, 6.28),
              rng.uniform(1.4, 2.2), coll, 'ForestEdge')
    for sx in (-1, 1):                           # belts left and right of the settlement
        for k in range(55):
            place(big, (sx * rng.uniform(78, 170), rng.uniform(-80, L1 + 60), 0.0), rng.uniform(0, 6.28),
                  rng.uniform(0.9, 1.5), coll, 'Forest')
    for k in range(24):                          # and around the entrance, outside
        side = rng.choice((-1, 1))
        place(big, (side * rng.uniform(24, 70), rng.uniform(-70, -6), 0.0), rng.uniform(0, 6.28), rng.uniform(0.8, 1.3),
              coll, 'Forest')
    # mown lawn in strands where the camera is close, and on the verges inside the gate (the rest is the lawn shader)
    rects = [(-20.0, -12.0, -3.75, -2.35), (-4.8, -1.75, -3.75, 4.0), (3.75, -16.0, 12.0, -0.2),
             (6.15, 5.6, 9.2, 21.5), (-9.2, 4.0, -3.75, 16.0)]   # around the sidewalk, guard house and drives
    lawn(coll, rects, rng)


def ground_mat(name, cols, stripes=True, scale=0.12):
    """v2: lawn/field without hair: three greens mixed by large and small noise, mowing stripes along the road, a fine
    blade bump; reads as grass from a distance instead of a flat green plane."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    p = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord')
    n1 = nt.nodes.new('ShaderNodeTexNoise')
    n1.inputs['Scale'].default_value = scale
    n1.inputs['Detail'].default_value = 6.0
    n2 = nt.nodes.new('ShaderNodeTexNoise')
    n2.inputs['Scale'].default_value = scale * 25
    n2.inputs['Detail'].default_value = 4.0
    for n in (n1, n2):
        nt.links.new(tc.outputs['Object'], n.inputs['Vector'])
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    el = ramp.color_ramp.elements
    el[0].position, el[0].color = 0.3, lib.C(cols[0])
    el[1].position, el[1].color = 0.7, lib.C(cols[2])
    e = el.new(0.5)
    e.color = lib.C(cols[1])
    mx = nt.nodes.new('ShaderNodeMath')
    mx.operation = 'MULTIPLY_ADD'
    mx.inputs[1].default_value = 0.35
    nt.links.new(n2.outputs['Fac'], mx.inputs[0])
    nt.links.new(n1.outputs['Fac'], mx.inputs[2])
    ad = nt.nodes.new('ShaderNodeMath')
    ad.operation = 'SUBTRACT'
    ad.inputs[1].default_value = 0.17
    nt.links.new(mx.outputs[0], ad.inputs[0])
    nt.links.new(ad.outputs[0], ramp.inputs[0])
    col = ramp.outputs['Color']
    if stripes:                                  # mown stripes 1.6 m wide along y
        sep = nt.nodes.new('ShaderNodeSeparateXYZ')
        nt.links.new(tc.outputs['Object'], sep.inputs[0])
        sw = nt.nodes.new('ShaderNodeMath')
        sw.operation = 'SINE'
        mul = nt.nodes.new('ShaderNodeMath')
        mul.operation = 'MULTIPLY'
        mul.inputs[1].default_value = math.pi / 1.6
        nt.links.new(sep.outputs['X'], mul.inputs[0])
        nt.links.new(mul.outputs[0], sw.inputs[0])
        hs = nt.nodes.new('ShaderNodeHueSaturation')
        mv = nt.nodes.new('ShaderNodeMath')
        mv.operation = 'MULTIPLY_ADD'
        mv.inputs[1].default_value = 0.07
        mv.inputs[2].default_value = 1.0
        nt.links.new(sw.outputs[0], mv.inputs[0])
        nt.links.new(mv.outputs[0], hs.inputs['Value'])
        nt.links.new(col, hs.inputs['Color'])
        col = hs.outputs['Color']
    nt.links.new(col, p.inputs['Base Color'])
    p.inputs['Roughness'].default_value = 0.88
    try:
        p.inputs['Specular IOR Level'].default_value = 0.25
    except KeyError:
        pass
    n3 = nt.nodes.new('ShaderNodeTexNoise')
    n3.inputs['Scale'].default_value = 90.0
    n3.inputs['Detail'].default_value = 2.0
    nt.links.new(tc.outputs['Object'], n3.inputs['Vector'])
    bp = nt.nodes.new('ShaderNodeBump')
    bp.inputs['Strength'].default_value = 0.45
    nt.links.new(n3.outputs['Fac'], bp.inputs['Height'])
    nt.links.new(bp.outputs['Normal'], p.inputs['Normal'])
    return m


def lawn_mat():
    m = bpy.data.materials.new('LawnBlades')
    m.use_nodes = True
    nt = m.node_tree
    p = nt.nodes['Principled BSDF']
    hi = nt.nodes.new('ShaderNodeHairInfo')
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    el = ramp.color_ramp.elements
    el[0].color = lib.C('#3E5F22')
    el[1].color = lib.C('#7E9A3A')
    e = el.new(0.5)
    e.color = lib.C('#5A7E2C')
    nt.links.new(hi.outputs['Random'], ramp.inputs[0])
    tip = nt.nodes.new('ShaderNodeMix')                    # lighter, a touch yellow at the tips
    tip.data_type = 'RGBA'
    nt.links.new(hi.outputs['Intercept'], tip.inputs['Factor'])
    nt.links.new(ramp.outputs[0], tip.inputs['A'])
    tip.inputs['B'].default_value = lib.C('#A3B456')
    mul = nt.nodes.new('ShaderNodeMix')
    mul.data_type = 'RGBA'
    mul.inputs['Factor'].default_value = 0.35
    nt.links.new(ramp.outputs[0], mul.inputs['A'])
    nt.links.new(tip.outputs['Result'], mul.inputs['B'])
    nt.links.new(mul.outputs['Result'], p.inputs['Base Color'])
    p.inputs['Roughness'].default_value = 0.55
    p.inputs['Subsurface Weight'].default_value = 0.15
    return m


def lawn(coll, rects, rng, per_m2=300, children=7, length=0.075):
    """Hair grass on planes over the lawn rectangles (x0, y0, x1, y1): ~4500 blades per m², 2–3 mm thick, random
    lean: reads as a real mown lawn up close, without heavy geometry."""
    m = lawn_mat()
    base = lib.mat('LawnSoil', '#3D4A22', rough=0.9, var=0.3, var_scale=0.8)
    for k, (x0, y0, x1, y1) in enumerate(rects):
        w, h = x1 - x0, y1 - y0
        ob = lib.plane((w, h), ((x0 + x1) / 2, (y0 + y1) / 2, 0.02), base, name=f'Lawn{k}', subdiv=max(1, int(max(w, h))),
                       coll=coll)
        ob.data.materials.append(m)
        mod = ob.modifiers.new('Grass', 'PARTICLE_SYSTEM')
        ps = ob.particle_systems[-1]
        ps.seed = k
        st = ps.settings
        st.type = 'HAIR'
        st.count = int(w * h * per_m2)
        st.use_advanced_hair = True
        st.emit_from = 'FACE'
        st.use_even_distribution = True
        st.distribution = 'RAND'
        st.material_slot = 'LawnBlades'
        st.child_type = 'INTERPOLATED'
        st.child_percent = 2
        st.rendered_child_count = children
        st.child_radius = 0.05
        st.child_length = 1.0
        st.child_length_threshold = 0.3
        st.roughness_1 = 0.02
        st.roughness_2 = 0.03
        st.roughness_endpoint = 0.02
        st.normal_factor = length / 4           # hair length = 4 x the emit velocity (Blender hair)
        st.factor_random = length * 0.3 / 4     # random lean
        st.brownian_factor = 0.0
        st.use_rotations = True
        st.rotation_factor_random = 0.25
        st.root_radius = 1.0
        st.tip_radius = 0.0
        st.radius_scale = 0.0034
        st.display_step = 2
        st.render_step = 3
    print(f'POSELOK lawn {sum((r[2] - r[0]) * (r[3] - r[1]) for r in rects):.0f} m2', flush=True)


# ----------------------------------------------------------------------------- v2: birds and the soft air
def birds(coll, rng, dur, ent):
    """Pigeons sit on the stele cap; the gate motor startles them (2.6 s) and they fly up over the gate into the
    settlement, ahead of the camera. A loose flock of starlings crosses the street later. Returns take-off times."""
    pxc, yw, pzc = ent['stele']
    t_gate = ent['gate'][0]
    cap_z = 2.86 + 0.07
    out = []
    for i, (x, dt) in enumerate(((-13.5, 0.02), (-12.6, 0.12), (-9.2, 0.07), (-7.1, 0.2))):
        r = random.Random(i * 31 + 7)
        P0 = V((x + r.uniform(-0.15, 0.15), yw + 0.3 + r.uniform(-0.1, 0.1), cap_z))
        t0 = t_gate + dt
        pts = [(0.0, P0), (t0, P0),
               (t0 + 0.28, P0 + V((r.uniform(-0.3, 0.3), -0.55, 0.75))),
               (t0 + 0.85, V((P0.x + 2.2 + r.uniform(-0.8, 0.8), yw - 0.2 + r.uniform(-0.6, 0.6), 4.6 + r.uniform(-0.4, 0.4)))),
               (t0 + 1.6, V((-3.0 + r.uniform(-2, 2), 11.0 + r.uniform(-2, 2), 7.2 + r.uniform(-0.8, 0.8)))),
               (t0 + 2.6, V((r.uniform(-5, 5), 38.0 + r.uniform(-5, 5), 11.0 + r.uniform(-1.5, 1.5))))]
        rig = birds3d.bird(coll, f'Pigeon{i}', 'pigeon')
        birds3d.fly(rig, pts, dur, take_off=t0, perch_yaw=math.pi + r.uniform(-0.7, 0.7), seed=i)
        out.append(t0)
    for i in range(11):                           # starlings across the street, far ahead
        r = random.Random(100 + i)
        o = V((r.uniform(-3, 3), r.uniform(-4, 4), r.uniform(-1.2, 1.2)))
        t0 = 2.4 + r.uniform(-0.15, 0.15)
        pts = [(0.0, V((66.0, 26.0, 12.0)) + o * 0.8), (t0, V((30.0, 34.0, 13.0)) + o),
               (t0 + 1.2, V((10.0, 40.0, 15.5)) + o * 1.2), (t0 + 2.4, V((-12.0, 44.0, 14.0)) + o * 1.4),
               (t0 + 3.6, V((-34.0, 52.0, 16.0)) + o * 1.5)]
        rig = birds3d.bird(coll, f'Starling{i}', 'starling')
        birds3d.fly(rig, pts, dur, take_off=None, seed=100 + i)
    return out


def haze(amount, col, look=None):
    """Soft aerial perspective: the mist pass mixes far things toward a pale sky colour (the sky itself untouched),
    and a gentle bloom. mike 14.12: «мягкую атмосферу, чтобы было приятно глазам»."""
    sc = bpy.context.scene
    w = sc.world
    w.mist_settings.start = 18.0
    w.mist_settings.depth = 320.0
    w.mist_settings.falloff = 'QUADRATIC'
    sc.view_layers[0].use_pass_mist = True
    nt = lib._compositor_tree(sc)
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    rl = nt.nodes.new('CompositorNodeRLayers')
    out = lib._comp_out(nt)
    lt = nt.nodes.new('ShaderNodeMath')            # the sky has mist 1.0: keep it out of the haze
    lt.operation = 'LESS_THAN'
    lt.inputs[1].default_value = 0.999
    nt.links.new(rl.outputs['Mist'], lt.inputs[0])
    fac = nt.nodes.new('ShaderNodeMath')
    fac.operation = 'MULTIPLY'
    nt.links.new(rl.outputs['Mist'], fac.inputs[0])
    nt.links.new(lt.outputs[0], fac.inputs[1])
    fac2 = nt.nodes.new('ShaderNodeMath')
    fac2.operation = 'MULTIPLY'
    fac2.inputs[1].default_value = amount
    nt.links.new(fac.outputs[0], fac2.inputs[0])
    rgb = nt.nodes.new('CompositorNodeRGB')
    rgb.outputs[0].default_value = lib.C(col)
    mx = nt.nodes.new('ShaderNodeMix')
    mx.data_type = 'RGBA'
    nt.links.new(fac2.outputs[0], mx.inputs['Factor'])
    nt.links.new(rl.outputs['Image'], mx.inputs[6])
    nt.links.new(rgb.outputs[0], mx.inputs[7])
    g = nt.nodes.new('CompositorNodeGlare')
    for k, v in (('Type', 'Bloom'), ('Quality', 'High'), ('Threshold', 1.2), ('Strength', 0.25), ('Size', 0.6)):
        if k in g.inputs:
            try:
                g.inputs[k].default_value = v
            except Exception:
                pass
    nt.links.new(mx.outputs[2], g.inputs['Image'])
    nt.links.new(g.outputs['Image'], out.inputs['Image'])
    if look:
        try:
            sc.view_settings.look = look
        except Exception as e:
            print('POSELOK look', look, e, flush=True)


# ----------------------------------------------------------------------------- build
def build(shot, fps):
    dur = shot['dur']
    b = shot.get('brand') or {}
    rng = random.Random(shot['id'])
    shapes = json.load(open(_asset(b.get('logo_shapes', 'monreal/logo_shapes.json')), encoding='utf-8'))
    sky(shot.get('hdri', 'evening_road_01'), shot.get('hdri_rot', 0.0), shot.get('sky_E', 1.0), shot.get('sun_E', 3.5),
        sun_az=shot.get('sun_az'), sun_angle=shot.get('sun_angle', 0.6), sun_col=shot.get('sun_col'))
    coll = lib.collection('Poselok')
    ent = entrance(coll, b, rng, shapes, dur)
    pxc, yw, pzc = ent['stele']
    # camera (local = world here): close on the logo -> the whole stele -> up, looking down the street through the gate
    ks = [(0.0, V((pxc - 2.6, -4.6, 1.35)), V((pxc - 3.3, yw, 1.55)), 40.0),
          (1.6, V((pxc - 1.6, -6.6, 1.45)), V((pxc - 1.9, yw, 1.55)), 36.0),
          (2.9, V((pxc + 0.8, -10.5, 1.7)), V((pxc + 1.6, yw + 2.0, 1.7)), 30.0),
          (dur, V((pxc + 4.4, -15.5, 4.2)), V((pxc + 6.6, 14.0, 1.6)), 26.0)]
    cam = lib.camera(tuple(ks[0][1]), tuple(ks[0][2]), ks[0][3])
    bpy.context.scene.camera = cam
    lib.animate_camera(cam, [(t, c) for t, c, _, _ in ks], [(t, g) for t, _, g, _ in ks])
    for t, _, _, lens in ks:
        cam.data.lens = lens
        cam.data.keyframe_insert('lens', frame=F(t))
    cam.data.clip_start = 0.05
    cam.data.clip_end = 3000
    cam.data.dof.use_dof = False                 # mike 14.12: «без мыла»
    bpy.context.scene.render.motion_blur_shutter = 0.18   # and no smeared frames when the camera moves
    street(coll, rng, dur, (pxc, -8.0))
    tb = birds(coll, rng, dur, ent)
    if shot.get('haze', 0):
        haze(shot['haze'], shot.get('haze_col', '#D6DEE6'), shot.get('look'))
    events = [round(ent['t_fill'], 3)] + [round(t, 3) for t in ent['letters']]
    fx = dict(style='leaves', land=[round(t, 3) for t in ent['letters']], leaves=[0.15, ent['t_fill']],
              gate=list(ent['gate']), lanterns=ent['lanterns'], pulse=None, birds=[round(t, 3) for t in tb])
    return dict(fill=0.0, exposure=0.0, samples=32, events=events, fx=fx)
