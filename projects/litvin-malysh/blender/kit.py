"""Аниме-стиль в Blender 5.2 (Eevee): cel-заливка в 2-3 тона, контуры inverted hull, небо-градиент, облака,
персонажи, особняки, машины. Самодостаточный модуль (без lib.py), создан для khamovniki-anime 10.12.2026."""
import bpy, bmesh, math, random
from mathutils import Matrix, Euler
from mathutils import Vector

import os as _os
_FD = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'fonts')
FONT_PATH = next((p for p in (_os.path.join(_FD, 'DejaVuSans-Bold.ttf'), '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',
                              r'C:\Windows\Fonts\arialbd.ttf') if _os.path.exists(p)), None)
FONT_INTER = next((p for p in (_os.path.join(_FD, 'Inter-Bold.otf'), '/usr/share/fonts/opentype/inter/Inter-Bold.otf',
                               r'C:\Windows\Fonts\arialbd.ttf') if _os.path.exists(p)), None)
_font = None
_mats = {}
OUTLINE = None


def hexc(h, a=1.0):
    h = h.lstrip('#')
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    c = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return (*c, a)


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _mats.clear()
    global OUTLINE, _font
    OUTLINE = None
    _font = None


def setup(w=1080, h=1920, samples=16):
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_EEVEE'
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.render.resolution_percentage = 100
    sc.render.fps = 30
    sc.eevee.taa_render_samples = samples
    sc.view_settings.view_transform = 'Standard'
    sc.view_settings.look = 'None'
    sc.render.film_transparent = False
    sc.render.image_settings.file_format = 'PNG'
    try:
        sc.eevee.use_shadows = True
    except Exception:
        pass
    return sc


def sky(top='#2f78e0', mid='#7fb8f5', horizon='#e8f3ff', strength=1.0):
    w = bpy.data.worlds.new('Sky')
    bpy.context.scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    el = ramp.color_ramp.elements
    el[0].position, el[0].color = 0.0, hexc(horizon)
    el[1].position, el[1].color = 0.55, hexc(top)
    e = el.new(0.18); e.color = hexc(mid)
    bg = nt.nodes.new('ShaderNodeBackground')
    bg.inputs[1].default_value = strength
    out = nt.nodes.new('ShaderNodeOutputWorld')
    nt.links.new(tc.outputs['Generated'], sep.inputs[0])
    nt.links.new(sep.outputs['Z'], ramp.inputs[0])
    nt.links.new(ramp.outputs[0], bg.inputs[0])
    nt.links.new(bg.outputs[0], out.inputs[0])
    return w


def outline_mat():
    global OUTLINE
    if OUTLINE:
        return OUTLINE
    m = bpy.data.materials.new('Outline')
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    em = nt.nodes.new('ShaderNodeEmission')
    em.inputs[0].default_value = hexc('#1d1a2b')
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    nt.links.new(em.outputs[0], out.inputs[0])
    m.use_backface_culling = True
    m.use_backface_culling_shadow = True
    OUTLINE = m
    return m


def toon(name, col, shade=None, hi=None, steps=(0.42,), emit=0.0):
    """Cel-материал: светлый тон, тень (холоднее/темнее), опционально блик."""
    key = (name, col)
    if key in _mats:
        return _mats[key]
    base = hexc(col)
    if shade is None:
        shade_c = (base[0] * 0.52, base[1] * 0.56, base[2] * 0.78 + 0.02, 1)
    else:
        shade_c = hexc(shade)
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    em = nt.nodes.new('ShaderNodeEmission')
    if emit > 0:
        em.inputs[0].default_value = base
        em.inputs[1].default_value = emit
    else:
        dif = nt.nodes.new('ShaderNodeBsdfDiffuse')
        dif.inputs[0].default_value = (1, 1, 1, 1)
        s2r = nt.nodes.new('ShaderNodeShaderToRGB')
        bw = nt.nodes.new('ShaderNodeRGBToBW')
        ramp = nt.nodes.new('ShaderNodeValToRGB')
        ramp.color_ramp.interpolation = 'CONSTANT'
        el = ramp.color_ramp.elements
        el[0].position, el[0].color = 0.0, shade_c
        el[1].position, el[1].color = steps[0], base
        if hi:
            e = el.new(0.92); e.color = hexc(hi)
        nt.links.new(dif.outputs[0], s2r.inputs[0])
        nt.links.new(s2r.outputs[0], bw.inputs[0])
        nt.links.new(bw.outputs[0], ramp.inputs[0])
        nt.links.new(ramp.outputs[0], em.inputs[0])
    nt.links.new(em.outputs[0], out.inputs[0])
    _mats[key] = m
    return m


def flat(name, col, strength=1.0):
    return toon(name, col, emit=strength)


def _assign(ob, m, outline=True, thick=0.012):
    ob.data.materials.clear()
    ob.data.materials.append(m)
    if outline:
        ob.data.materials.append(outline_mat())
        mod = ob.modifiers.new('Outline', 'SOLIDIFY')
        mod.thickness = thick
        mod.offset = 1.0
        mod.use_flip_normals = True
        mod.use_rim = False
        mod.material_offset = 1
    return ob


def _coll():
    return bpy.context.scene.collection


def _new(ob):
    _coll().objects.link(ob)
    return ob


def _mk(name, bm, loc, rot, smooth=False):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    if smooth:
        me.shade_smooth()
    ob = bpy.data.objects.new(name, me)
    ob.location = loc
    if isinstance(rot, Euler) or len(rot) == 3:
        ob.rotation_euler = rot
    _new(ob)
    return ob


def box(size, loc, m, rot=(0, 0, 0), outline=True, thick=0.012, name='Box', bevel=0.0):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Diagonal((*size, 1)))
    ob = _mk(name, bm, loc, rot)
    if bevel:
        b = ob.modifiers.new('Bevel', 'BEVEL'); b.width = bevel; b.segments = 2
    return _assign(ob, m, outline, thick)


def sphere(r, loc, m, scale=(1, 1, 1), outline=True, thick=0.012, segs=24, rings=12, name='Sph', rot=(0, 0, 0)):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=r,
                              matrix=Matrix.Diagonal((*scale, 1)))
    ob = _mk(name, bm, loc, rot, smooth=True)
    return _assign(ob, m, outline, thick)


def cyl(r, h, loc, m, rot=(0, 0, 0), r2=None, outline=True, thick=0.012, verts=20, name='Cyl'):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=verts, radius1=r, radius2=r if r2 is None else r2, depth=h)
    ob = _mk(name, bm, loc, rot, smooth=True)
    return _assign(ob, m, outline, thick)


def limb(a, b, r, m, r2=None, thick=0.008):
    a, b = Vector(a), Vector(b)
    d = b - a
    mid = (a + b) / 2
    ob = cyl(r, d.length, mid, m, r2=r2, thick=thick, verts=16)
    ob.rotation_mode = 'QUATERNION'
    ob.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d.normalized())
    j = sphere((r if r2 is None else max(r2, 0.002)) * 0.98, b, m, outline=False, segs=12, rings=8)
    j.parent = ob
    j.matrix_parent_inverse = Matrix.LocRotScale(mid, ob.rotation_quaternion, None).inverted()
    return ob


def text(body, size, loc, m, rot=(math.pi / 2, 0, 0), align='CENTER', extrude=0.01, outline=False, font=None):
    global _font
    if _font is None:
        _font = bpy.data.fonts.load(FONT_PATH)
    cu = bpy.data.curves.new('T', 'FONT')
    cu.body = body
    cu.font = bpy.data.fonts.load(font, check_existing=True) if font else _font
    cu.size = size
    cu.extrude = extrude
    cu.align_x = align
    cu.align_y = 'CENTER'
    ob = bpy.data.objects.new('Text', cu)
    ob.location = loc
    ob.rotation_euler = rot
    _new(ob)
    cu.materials.append(m)
    return ob


def sun(energy=4.0, rot=(math.radians(50), 0, math.radians(35)), col='#fff4e0', angle=0.5):
    d = bpy.data.lights.new('Sun', 'SUN')
    d.energy = energy
    d.color = hexc(col)[:3]
    d.angle = math.radians(angle)
    ob = bpy.data.objects.new('Sun', d)
    ob.rotation_euler = rot
    _new(ob)
    return ob


def point(loc, energy=200, col='#ffd9a0', r=0.2):
    d = bpy.data.lights.new('Pt', 'POINT')
    d.energy = energy
    d.color = hexc(col)[:3]
    d.shadow_soft_size = r
    ob = bpy.data.objects.new('Pt', d)
    ob.location = loc
    _new(ob)
    return ob


def camera(loc, target, lens=28):
    c = bpy.data.cameras.new('Cam')
    c.lens = lens
    c.clip_end = 2000
    ob = bpy.data.objects.new('Cam', c)
    ob.location = loc
    _new(ob)
    d = Vector(target) - Vector(loc)
    ob.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    bpy.context.scene.camera = ob
    return ob


# ---------- небо и облака ----------
def cloud(center, size=20, rng=None, seed=0):
    rng = rng or random.Random(seed)
    m = toon('Cloud', '#ffffff', shade='#b9cdf0', steps=(0.35,))
    cx, cy, cz = center
    for i in range(9):
        r = size * rng.uniform(0.25, 0.45)
        x = cx + rng.uniform(-size, size) * 0.9
        z = cz + rng.uniform(-0.1, 0.5) * size * 0.6 + (size * 0.25 if abs(x - cx) < size * 0.4 else 0)
        sphere(r, (x, cy + rng.uniform(-3, 3), z), m, scale=(1, 0.6, 0.8), outline=False, segs=20, rings=10)


# ---------- персонажи ----------
SKIN = '#ffe0c9'


def person(loc=(0, 0, 0), heading=0.0, top='#ff8a2a', legs='#2d3550', hair='#1f2238', girl=False, h=1.75,
           pose='stand', eyes='#3a2a1a', shoes='#f4f4f4', scale_head=1.18, expr='normal', name='P', hair_style='spiky',
           arms=None, bag=None, stride=None, beard=False, glasses=False, phone_hand=0):
    """Аниме-человек ~7 голов. Лицо смотрит в -Y (до поворота heading)."""
    root = bpy.data.objects.new(name, None)
    _new(root)
    s = h / 1.75
    objs = []
    msk = toon('Skin', SKIN, shade='#f0a98f', steps=(0.45,))
    mtop = top if not isinstance(top, str) else toon('Top' + top, top, steps=(0.22,))
    mleg = toon('Leg' + legs, legs if legs != 'skirt' else SKIN, steps=(0.22,))
    msh = toon('Shoe' + shoes, shoes)
    mhair = toon('Hair' + hair, hair)
    if stride is None:
        stride = 0.28 if pose == 'walk' else 0.0
    hipz = 0.92
    # ноги
    if pose == 'sit':
        for side in (-1, 1):
            hx = 0.1 * side
            hip, knee, ankle = (hx, 0, 0.5), (hx * 1.3, -0.44, 0.52), (hx * 1.3, -0.5, 0.1)
            objs.append(limb(hip, knee, 0.07, mleg))
            objs.append(limb(knee, ankle, 0.058, mleg, r2=0.05))
            objs.append(box((0.1, 0.24, 0.08), (ankle[0], ankle[1] - 0.06, 0.04), msh, bevel=0.03, thick=0.008))
    for side, sw in (() if pose == 'sit' else ((-1, stride), (1, -stride))):
        hx = 0.095 * side
        hip = (hx, 0, hipz)
        knee = (hx, -sw * 0.45, 0.5)
        ankle = (hx, -sw * 0.8 + (0.05 if sw < 0 else 0), 0.08 + (0.04 if sw < 0 else 0))
        if girl and legs == 'skirt':
            mleg_ = msk
        else:
            mleg_ = mleg
        objs.append(limb(hip, knee, 0.068, mleg_))
        objs.append(limb(knee, ankle, 0.058, mleg_, r2=0.05))
        objs.append(box((0.1, 0.24, 0.08), (ankle[0], ankle[1] - 0.06, ankle[2] - 0.03), msh, bevel=0.03, thick=0.008))
    nleg = len(objs)
    if girl and legs == 'skirt':
        objs.append(cyl(0.2, 0.36, (0, 0, 0.86), toon('Skirt' + str(top), top), r2=0.15))
    # торс
    objs.append(cyl(0.2, 0.5, (0, 0, 1.2), mtop, r2=0.165, thick=0.01))
    objs.append(sphere(0.2, (0, 0, 1.4), mtop, scale=(1.05, 0.7, 0.45), thick=0.01))
    objs.append(sphere(0.165, (0, 0, 0.96), toon('Leg' + legs, legs if legs != 'skirt' else top),
                       scale=(1.0, 0.75, 0.5), thick=0.01))
    for side in (-1, 1):
        objs.append(sphere(0.07, (0.2 * side, 0, 1.39), mtop, thick=0.008))
    objs.append(cyl(0.05, 0.1, (0, 0, 1.47), msk))
    # руки
    arms = arms or {}
    for side in (-1, 1):
        sh = (0.21 * side, 0, 1.4)
        a = arms.get(side)
        if a is None:
            sw = (-stride if side < 0 else stride) * 0.8
            el = (0.25 * side, -sw * 0.45 + 0.03, 1.13)
            wr = (0.25 * side, -sw * 1.05 - 0.13, 0.92)
        else:
            el, wr = a
        objs.append(limb(sh, el, 0.055, mtop))
        objs.append(limb(el, wr, 0.045, mtop, r2=0.04))
        objs.append(sphere(0.05, wr, msk, scale=(0.9, 0.8, 1.1), thick=0.006))
    # голова
    hr = 0.115 * scale_head
    hz = 1.64
    head = sphere(hr, (0, 0, hz), msk, scale=(0.95, 0.95, 1.05), thick=0.01)
    objs.append(head)
    # подбородок — аниме-клин
    objs.append(sphere(hr * 0.62, (0, -hr * 0.28, hz - hr * 0.55), msk, scale=(1.0, 0.9, 0.8), outline=False))
    # глаза (большие)
    mwhite = flat('EyeW', '#ffffff')
    miris = toon('Iris' + eyes, eyes, shade='#120c08')
    mpup = flat('Pupil', '#0d0a14')
    mlid = flat('Lash', '#1a1426')
    for side in (-1, 1):
        ex = 0.045 * side * scale_head
        ey = -hr * 0.9
        ez = hz - hr * 0.05
        if expr == 'shock':
            sc = (0.032, 0.01, 0.040)
        else:
            sc = (0.03, 0.01, 0.036)
        objs.append(sphere(1, (ex, ey, ez), mwhite, scale=sc, outline=False, segs=16, rings=8))
        if expr != 'shock':
            objs.append(sphere(1, (ex + 0.002 * side, ey - 0.004, ez - 0.004), miris,
                               scale=(0.021, 0.008, 0.027), outline=False, segs=16, rings=8))
            objs.append(sphere(1, (ex + 0.002 * side, ey - 0.007, ez - 0.006), mpup,
                               scale=(0.011, 0.006, 0.015), outline=False, segs=12, rings=6))
            objs.append(sphere(1, (ex - 0.007, ey - 0.011, ez + 0.01), mwhite,
                               scale=(0.007, 0.004, 0.008), outline=False, segs=10, rings=6))
        else:
            objs.append(sphere(1, (ex, ey - 0.006, ez), mpup,
                               scale=(0.006, 0.006, 0.008), outline=False, segs=10, rings=6))
        if expr == 'sad':
            objs.append(box((0.07 * scale_head, 0.012, 0.02), (ex, ey - 0.012, ez + 0.027), msk, outline=False))
        # верхнее веко/ресницы
        lz = ez + (0.016 if expr == 'sad' else 0.035)
        objs.append(box((0.07 * scale_head, 0.008, 0.009 if not girl else 0.013), (ex, ey - 0.014 if expr == 'sad' else ey - 0.003, lz),
                        mlid, rot=(0, -0.18 * side, 0), outline=False))
        # бровь
        br = 0.25 * side if expr in ('angry', 'serious') else (-0.15 * side if expr == 'shock' else (-0.35 * side if expr == 'sad' else 0))
        objs.append(box((0.05, 0.006, 0.008), (ex, ey + 0.002, ez + 0.068 + (0.015 if expr == 'shock' else 0)),
                        toon('Brow' + hair, hair), rot=(0, br, 0), outline=False))
    # рот
    mm = flat('Mouth', '#7a2b35')
    if expr == 'shock':
        objs.append(sphere(1, (0, -hr * (0.97 if beard else 0.84), hz - hr * 0.62), mm, scale=(0.022, 0.01, 0.03), outline=False))
    elif expr == 'smile':
        objs.append(sphere(1, (0, -hr * (0.97 if beard else 0.86), hz - hr * 0.6), mm, scale=(0.02, 0.006, 0.008), outline=False))
    else:
        objs.append(box((0.022, 0.004, 0.004), (0, -hr * (0.97 if beard else 0.88), hz - hr * 0.6), mm, outline=False))
    # румянец
    if girl or expr in ('shock', 'smile'):
        mb = flat('Blush', '#ff9e9e', 1.0)
        for side in (-1, 1):
            objs.append(sphere(1, (0.068 * side, -hr * 0.82, hz - hr * 0.32), mb, scale=(0.018, 0.004, 0.008),
                               outline=False))
    # волосы
    objs.append(sphere(hr * 1.06, (0, hr * 0.1, hz + hr * 0.12), mhair, scale=(1.0, 1.0, 0.95), thick=0.01))
    rng = random.Random(hash(name) & 0xffff)
    if hair_style == 'curly':
        objs.extend(curly_hair(hz, hr, mhair, rng))
    elif hair_style == 'spiky':
        dirs = [(-1.0, 0.1, 0.35), (-0.8, 0.5, 0.75), (-0.4, 0.6, 1.0), (0.0, 0.5, 1.1), (0.4, 0.6, 1.0),
                (0.8, 0.5, 0.75), (1.0, 0.1, 0.35), (-0.6, 1.0, 0.2), (0.0, 1.1, 0.3), (0.6, 1.0, 0.2),
                (-0.9, 0.6, -0.3), (0.9, 0.6, -0.3), (0.0, 1.0, -0.4)]
        c = Vector((0, hr * 0.15, hz + hr * 0.2))
        for dx, dy, dz in dirs:
            d = Vector((dx, dy, dz)).normalized()
            base = c + d * hr * 0.55
            tip = c + d * hr * rng.uniform(1.55, 1.85) + Vector((0, 0, hr * 0.15))
            objs.append(limb(base, tip, hr * 0.42, mhair, r2=0.003, thick=0.008))
        # чёлка
        for i, x in enumerate((-0.085, -0.04, 0.0, 0.04, 0.085)):
            b0 = Vector((x * scale_head * 0.8, -hr * 0.45, hz + hr * 0.95))
            t = Vector((x * scale_head * 1.25 + (0.012 if i % 2 else -0.01), -hr * 1.02, hz + hr * 0.2 - (i % 2) * 0.03))
            objs.append(limb(b0, t, hr * 0.28, mhair, r2=0.003, thick=0.006))
    else:  # long
        objs.append(sphere(hr * 1.08, (0, hr * 0.35, hz - hr * 0.75), mhair, scale=(1.0, 0.75, 1.75), thick=0.01))
        for i, x in enumerate((-0.075, -0.035, 0.005, 0.045, 0.08)):
            b = Vector((x * scale_head, -hr * 0.55, hz + hr * 0.8))
            t = Vector((x * scale_head * 1.1, -hr * 1.0, hz + hr * 0.2 - (i % 2) * 0.03))
            objs.append(limb(b, t, hr * 0.2, mhair, r2=0.003, thick=0.006))
        for side in (-1, 1):
            objs.append(limb((0.12 * side * scale_head, -0.02, hz), (0.13 * side * scale_head, -0.03, hz - 0.32),
                             hr * 0.32, mhair, r2=0.02))
    if beard:
        objs.extend(beard_mesh(hz, hr, mhair))
    if glasses:
        mg = toon('Shades', '#121218', hi='#6a7a9a', steps=(0.5,))
        for side in (-1, 1):
            objs.append(box((0.05, 0.012, 0.034), (0.045 * side * scale_head, -hr * 0.97, hz - hr * 0.02), mg, bevel=0.008, thick=0.004))
        objs.append(box((0.05, 0.01, 0.008), (0, -hr * 0.98, hz + hr * 0.07), mg, outline=False))
    if phone_hand:
        side = phone_hand
        a = (arms or {}).get(side)
        if a:
            wr = a[1]
            objs.append(box((0.045, 0.012, 0.09), (wr[0], wr[1] - 0.03, wr[2] + 0.05), toon('Phone', '#1a1a22'), bevel=0.006, thick=0.004))
    if bag:
        objs.append(box((0.26, 0.1, 0.22), (0.3, 0.02, 0.82), toon('Bag' + bag, bag), bevel=0.02))
    if pose == 'sit':
        for o in objs[nleg:]:
            o.location.z -= 0.42
    for o in objs:
        o.parent = root
    bpy.context.view_layer.update()
    root.scale = (s, s, s)
    root.location = loc
    root.rotation_euler = (0, 0, heading)
    return root


def curly_hair(hz, hr, m, rng):
    """Пышные кудри: шапка из шариков, лоб и лицо открыты."""
    out = []
    for i in range(80):
        th = rng.uniform(0, 2 * math.pi)
        ph = rng.uniform(-0.2, 1.35)
        d = Vector((math.cos(th) * math.cos(ph), math.sin(th) * math.cos(ph), math.sin(ph)))
        if d.y < -0.2 and d.z < 0.62:
            continue
        r = hr * rng.uniform(0.3, 0.42)
        c = Vector((0, hr * 0.12, hz + hr * 0.28)) + d * hr * 1.0
        out.append(sphere(r, c, m, outline=(i % 2 == 0), thick=0.006, segs=12, rings=8))
    out.append(sphere(hr * 1.05, (0, hr * 0.28, hz + hr * 0.32), m, scale=(1.0, 0.95, 0.9), thick=0.01))
    return out


def beard_mesh(hz, hr, m):
    """Густая борода по линии челюсти и усы; рот остаётся виден."""
    out = [sphere(hr * 0.56, (0, -hr * 0.52, hz - hr * 0.82), m, scale=(1.25, 0.8, 0.85), thick=0.008)]
    for side in (-1, 1):
        out.append(sphere(hr * 0.34, (0.085 * side, -hr * 0.45, hz - hr * 0.5), m, scale=(0.75, 0.75, 1.15), outline=False))
    out.append(box((0.06, 0.014, 0.014), (0, -hr * 0.98, hz - hr * 0.47), m, bevel=0.005, outline=False))
    return out


def plaid(name='Plaid', base='#dfe6f2', band='#2f55a4', cross='#14254f', k=7.0, steps=0.3):
    """Клетчатая ткань (координаты объекта) с cel-светом."""
    if name in _mats:
        return _mats[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    N = nt.nodes.new
    L = nt.links.new
    out = N('ShaderNodeOutputMaterial'); em = N('ShaderNodeEmission')
    tc = N('ShaderNodeTexCoord'); sep = N('ShaderNodeSeparateXYZ')
    L(tc.outputs['Object'], sep.inputs[0])
    def band_of(sock):
        mul = N('ShaderNodeMath'); mul.operation = 'MULTIPLY'; mul.inputs[1].default_value = k
        fr = N('ShaderNodeMath'); fr.operation = 'FRACT'
        lt = N('ShaderNodeMath'); lt.operation = 'LESS_THAN'; lt.inputs[1].default_value = 0.34
        L(sock, mul.inputs[0]); L(mul.outputs[0], fr.inputs[0]); L(fr.outputs[0], lt.inputs[0])
        return lt.outputs[0]
    a = band_of(sep.outputs['Z'])
    add = N('ShaderNodeMath'); add.operation = 'ADD'
    sx = N('ShaderNodeMath'); sx.operation = 'ADD'
    L(sep.outputs['X'], sx.inputs[0]); L(sep.outputs['Y'], sx.inputs[1])
    b = band_of(sx.outputs[0])
    L(a, add.inputs[0]); L(b, add.inputs[1])
    rp = N('ShaderNodeValToRGB'); rp.color_ramp.interpolation = 'CONSTANT'
    el = rp.color_ramp.elements
    el[0].position, el[0].color = 0.0, hexc(base)
    el[1].position, el[1].color = 0.9, hexc(cross)
    e = el.new(0.45); e.color = hexc(band)
    mr = N('ShaderNodeMath'); mr.operation = 'MULTIPLY'; mr.inputs[1].default_value = 0.5
    L(add.outputs[0], mr.inputs[0]); L(mr.outputs[0], rp.inputs[0])
    dif = N('ShaderNodeBsdfDiffuse'); s2r = N('ShaderNodeShaderToRGB'); bw = N('ShaderNodeRGBToBW')
    lr = N('ShaderNodeValToRGB'); lr.color_ramp.interpolation = 'CONSTANT'
    le = lr.color_ramp.elements
    le[0].position, le[0].color = 0.0, (0.55, 0.58, 0.75, 1)
    le[1].position, le[1].color = steps, (1, 1, 1, 1)
    L(dif.outputs[0], s2r.inputs[0]); L(s2r.outputs[0], bw.inputs[0]); L(bw.outputs[0], lr.inputs[0])
    mix = N('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'
    mix.inputs['Factor'].default_value = 1.0
    L(rp.outputs[0], mix.inputs['A']); L(lr.outputs[0], mix.inputs['B'])
    L(mix.outputs['Result'], em.inputs[0]); L(em.outputs[0], out.inputs[0])
    _mats[name] = m
    return m


# ---------- город ----------
def mansion(x0, y0, y1, floors=3, col='#f2d48a', face=1, trim='#fbf6ec', shop=None, seed=0, depth=10, fh=3.6,
            ground=0.15):
    """Особняк фасадом к +X (face=1) или -X (face=-1). x0 — линия фасада."""
    rng = random.Random(seed)
    w = y1 - y0
    H = floors * fh + 0.6
    mw = toon('Wall' + col, col)
    mt = toon('Trim' + trim, trim)
    mg = toon('Glass', '#3d5f8f', shade='#263d63', hi='#cfe6ff', steps=(0.5,))
    cx = x0 - face * depth / 2
    box((depth, w, H), (cx, (y0 + y1) / 2, ground + H / 2), mw, thick=0.03)
    # карниз
    box((0.5, w + 0.3, 0.35), (x0 + face * 0.1, (y0 + y1) / 2, ground + H), mt, thick=0.02)
    box((0.3, w + 0.1, 0.18), (x0 + face * 0.05, (y0 + y1) / 2, ground + fh + 0.2), mt, thick=0.015)
    # крыша (жесть)
    box((depth + 0.4, w + 0.4, 0.5), (cx, (y0 + y1) / 2, ground + H + 0.42), toon('Roof', '#6c8a7a'), thick=0.02)
    n = max(2, int(w / 2.4))
    step = w / n
    for f in range(floors):
        z = ground + f * fh + fh * 0.55
        for i in range(n):
            y = y0 + step * (i + 0.5)
            if f == 0 and shop:
                continue
            box((0.12, 1.25, 1.9), (x0 + face * 0.02, y, z), mt, thick=0.01)
            box((0.14, 1.0, 1.65), (x0 + face * 0.03, y, z), mg, outline=False)
            box((0.14, 0.06, 1.65), (x0 + face * 0.04, y, z), mt, outline=False)
            if f >= 1:
                box((0.3, 1.45, 0.12), (x0 + face * 0.12, y, z + 1.15), mt, thick=0.008)  # сандрик
                box((0.25, 1.35, 0.1), (x0 + face * 0.1, y, z - 1.0), mt, thick=0.008)
    # пилястры
    for i in range(n + 1):
        y = y0 + step * i
        box((0.18, 0.3, H - fh), (x0 + face * 0.06, y, ground + fh + (H - fh) / 2), mt, thick=0.01)
    if shop:
        name, sign_col, awning = shop
        box((0.2, w - 0.6, 2.6), (x0 + face * 0.05, (y0 + y1) / 2, ground + 1.5), mg, outline=False)
        for k in range(int(w / 2.5) + 1):
            box((0.25, 0.12, 2.8), (x0 + face * 0.1, y0 + 0.3 + k * (w - 0.6) / max(1, int(w / 2.5)),
                                    ground + 1.45), mt, thick=0.008)
        # вывеска
        box((0.15, w * 0.7, 0.6), (x0 + face * 0.15, (y0 + y1) / 2, ground + 3.25), toon('Sign' + sign_col, sign_col),
            thick=0.01)
        text(name, 0.42, (x0 + face * 0.25, (y0 + y1) / 2, ground + 3.25), flat('SignTxt', '#ffffff', 1.0),
             rot=(math.pi / 2, 0, math.pi / 2 * face))
        if awning:
            box((1.4, w * 0.8, 0.08), (x0 + face * 0.7, (y0 + y1) / 2, ground + 2.75), toon('Awn' + awning, awning),
                rot=(0, -0.35 * face, 0), thick=0.01)
    return H


def glass_tower(x, y, w=14, d=14, h=60, col='#9fc3e6'):
    m = toon('Tower' + col, col, shade='#5d7fae', hi='#e8f6ff', steps=(0.45,))
    box((w, d, h), (x, y, h / 2), m, thick=0.05)
    mt = toon('TowerRib', '#dfe9f3')
    for k in range(int(h / 3.5)):
        box((w + 0.2, d + 0.2, 0.25), (x, y, 3.5 * (k + 1)), mt, outline=False)


def tree(loc, h=6.5, seed=0):
    rng = random.Random(seed)
    x, y, z = loc
    cyl(0.16, h * 0.55, (x, y, z + h * 0.27), toon('Bark', '#6b4b3a'), thick=0.01, verts=10)
    ml = toon('Leaf', '#7cc35e', shade='#3d7a4a', hi='#c4ec8a', steps=(0.45,))
    for i in range(7):
        r = rng.uniform(0.9, 1.5)
        sphere(r, (x + rng.uniform(-1, 1), y + rng.uniform(-1, 1), z + h * 0.62 + rng.uniform(-0.3, 1.4)), ml,
               scale=(1, 1, 0.85), thick=0.02, segs=14, rings=8)
    box((1.3, 1.3, 0.05), (x, y, z + 0.02), toon('Grate', '#4a4a52'), outline=False)


def lamp(loc, face=1):
    x, y, z = loc
    m = toon('LampPole', '#2c3140')
    cyl(0.07, 5.2, (x, y, z + 2.6), m, thick=0.01, verts=10)
    box((0.9, 0.08, 0.08), (x + face * 0.4, y, z + 5.1), m, thick=0.008)
    box((0.35, 0.3, 0.15), (x + face * 0.85, y, z + 5.0), flat('LampGlass', '#fff3c8', 1.0), thick=0.008)


def gelik(loc, heading=0.0, col='#141418', name='G'):
    """Угловатый внедорожник (без логотипов)."""
    root = bpy.data.objects.new(name, None)
    _new(root)
    mb = toon('Car' + col, col, shade='#000000' if col == '#141418' else None,
              hi='#7d8aa8' if col == '#141418' else '#ffffff', steps=(0.4,))
    mg = toon('CarGlass', '#24344f', shade='#121a2a', hi='#9fc4ef', steps=(0.55,))
    mw = toon('Tyre', '#1b1b1f')
    mr = toon('Rim', '#b8bcc6')
    ch = flat('Chrome', '#e8eef7', 1.0)
    obs = []
    obs.append(box((4.7, 1.9, 1.0), (0, 0, 0.85), mb, bevel=0.06, thick=0.02))
    obs.append(box((3.0, 1.8, 0.85), (-0.35, 0, 1.75), mb, bevel=0.05, thick=0.02))
    obs.append(box((2.85, 1.84, 0.6), (-0.35, 0, 1.78), mg, outline=False))
    obs.append(box((0.08, 1.6, 0.55), (1.18, 0, 1.78), mg, outline=False))
    obs.append(box((0.1, 1.7, 0.35), (2.36, 0, 0.95), ch, outline=False))
    for sy in (-0.7, 0.7):
        obs.append(sphere(0.13, (2.36, sy, 1.0), flat('HeadL', '#fffbe8', 1.5), outline=False))
    for sx in (-1.55, 1.5):
        for sy in (-0.95, 0.95):
            obs.append(cyl(0.42, 0.32, (sx, sy, 0.42), mw, rot=(math.pi / 2, 0, 0), thick=0.01))
            obs.append(cyl(0.24, 0.34, (sx, sy, 0.42), mr, rot=(math.pi / 2, 0, 0), outline=False))
    obs.append(cyl(0.4, 0.25, (-2.45, 0, 1.15), mw, rot=(0, math.pi / 2, 0)))  # запаска
    for o in obs:
        o.parent = root
    root.location = loc
    root.rotation_euler = (0, 0, heading)
    return root


def sedan(loc, heading=0.0, col='#e9edf3', name='S'):
    root = bpy.data.objects.new(name, None)
    _new(root)
    mb = toon('Car' + col, col, hi='#ffffff', steps=(0.4,))
    mg = toon('CarGlass', '#24344f', shade='#121a2a', hi='#9fc4ef', steps=(0.55,))
    mw = toon('Tyre', '#1b1b1f')
    obs = [box((4.9, 1.85, 0.75), (0, 0, 0.7), mb, bevel=0.15, thick=0.02),
           box((2.6, 1.7, 0.6), (-0.3, 0, 1.3), mg, bevel=0.2, thick=0.02)]
    for sx in (-1.6, 1.55):
        for sy in (-0.9, 0.9):
            obs.append(cyl(0.36, 0.28, (sx, sy, 0.36), mw, rot=(math.pi / 2, 0, 0), thick=0.01))
    for o in obs:
        o.parent = root
    root.location = loc
    root.rotation_euler = (0, 0, heading)
    return root


def street(y0=-40, y1=140, side_l=-3.0, curb=1.6, road_w=9.0, ground=0.15):
    """Тротуар слева (x от side_l до curb), дорога, тротуар справа."""
    ma = toon('Asphalt', '#5b5f6e', shade='#3b3e4d', steps=(0.4,))
    ms = toon('Tile', '#c9c3bb', shade='#8f8c97', steps=(0.4,))
    mc = toon('Curb', '#e2ded6')
    mid = (y0 + y1) / 2
    L = y1 - y0
    box((road_w, L, 0.1), (curb + road_w / 2, mid, -0.05), ma, outline=False)
    box((curb - side_l + 20, L, ground), (side_l - 10 + (curb - side_l + 20) / 2 - 10, mid, ground / 2), ms,
        outline=False)
    box((0.25, L, ground + 0.02), (curb - 0.12, mid, (ground + 0.02) / 2), mc, thick=0.01)
    xr = curb + road_w
    box((30, L, ground), (xr + 15, mid, ground / 2), ms, outline=False)
    box((0.25, L, ground + 0.02), (xr + 0.12, mid, (ground + 0.02) / 2), mc, thick=0.01)
    # разметка
    mline = flat('Mark', '#f2f2f2', 0.9)
    for k in range(int(L / 6)):
        box((0.15, 3.0, 0.02), (curb + road_w / 2, y0 + k * 6, 0.01), mline, outline=False)
    # плитка — швы
    mj = toon('TileJ', '#b3ada6')
    for k in range(int(L / 1.2)):
        box((curb - side_l, 0.03, 0.01), ((side_l + curb) / 2, y0 + k * 1.2, ground + 0.003), mj, outline=False)
    return xr


def spitz(loc, heading=0.0, fur='#f2a04a', coat='#ff7eb6', name='Dog'):
    """Шпиц в пуховике, морда в -Y."""
    root = bpy.data.objects.new(name, None)
    _new(root)
    mf = toon('Fur' + fur, fur, shade='#c46a2a', hi='#ffd49a')
    mc = toon('Coat' + coat, coat, shade='#c4508a', hi='#ffd0ea', steps=(0.3,))
    mk = flat('Nose', '#1a1420')
    obs = []
    obs.append(sphere(0.17, (0, 0.05, 0.28), mf, scale=(1, 1.3, 0.9), thick=0.008))
    for k in range(5):  # стёганые сегменты пуховика
        obs.append(sphere(0.165, (0, -0.1 + k * 0.075, 0.31), mc, scale=(1.2, 0.4, 1.05), thick=0.006))
    obs.append(sphere(0.12, (0, -0.15, 0.4), mc, scale=(1.3, 0.8, 0.7), thick=0.006))  # воротник-капюшон
    obs.append(box((0.06, 0.02, 0.03), (0.1, -0.13, 0.3), toon('Logo', '#ffffff'), outline=False))
    # голова с гривой
    obs.append(sphere(0.15, (0, -0.2, 0.45), mf, scale=(1.15, 1, 1.0), thick=0.008))
    obs.append(sphere(0.12, (0, -0.24, 0.5), mf, thick=0.008))
    obs.append(sphere(0.05, (0, -0.35, 0.47), mf, scale=(1, 1.2, 0.9), thick=0.006))
    obs.append(sphere(0.018, (0, -0.415, 0.48), mk, outline=False))
    for sd in (-1, 1):
        obs.append(sphere(0.022, (0.05 * sd, -0.335, 0.55), flat('DogEye', '#120c14'), outline=False))
        obs.append(sphere(0.007, (0.045 * sd, -0.352, 0.557), flat('EyeW', '#ffffff'), outline=False))
        obs.append(cyl(0.04, 0.09, (0.065 * sd, -0.24, 0.64), mf, r2=0.004, rot=(0, 0.3 * sd, 0), thick=0.006))
        for fy in (-0.07, 0.17):
            obs.append(cyl(0.04, 0.16, (0.085 * sd, fy, 0.08), mf, thick=0.006))
            obs.append(sphere(0.042, (0.085 * sd, fy - 0.01, 0.02), mf, scale=(1, 1.2, 0.6), outline=False))
    obs.append(sphere(0.11, (0, 0.24, 0.48), mf, scale=(0.8, 1.0, 1.1), thick=0.008))  # хвост-бублик
    obs.append(sphere(0.012, (0, -0.38, 0.43), flat('Mouth', '#7a2b35'), outline=False))
    for o in obs:
        o.parent = root
    root.location = loc
    root.rotation_euler = (0, 0, heading)
    return root


def receipts(center, n=40, spread=(3, 2, 3), seed=0):
    """Падающие чеки: белые полоски с серыми строками, наклонены по-разному."""
    rng = random.Random(seed)
    mp = toon('Receipt', '#fbfaf5', shade='#b8bed0', steps=(0.3,))
    ml = flat('RLine', '#9aa0b0', 1.0)
    cx, cy, cz = center
    out = []
    for i in range(n):
        loc = (cx + rng.uniform(-1, 1) * spread[0], cy + rng.uniform(-1, 1) * spread[1], cz + rng.uniform(-1, 1) * spread[2])
        rot = (rng.uniform(0, 3), rng.uniform(0, 3), rng.uniform(0, 3))
        b = box((0.08, 0.004, 0.16), loc, mp, rot=rot, thick=0.003)
        out.append(b)
    return out


# ---------- анимация ----------
def key_cam(cam, frame, loc, target, lens=None):
    from mathutils import Vector
    cam.location = loc
    d = Vector(target) - Vector(loc)
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    cam.keyframe_insert('location', frame=frame)
    cam.keyframe_insert('rotation_euler', frame=frame)
    if lens:
        cam.data.lens = lens
        cam.data.keyframe_insert('lens', frame=frame)


def walker(loc, heading, speed, frames, step_frames=8, **kw):
    """Прохожий в ограниченной аниме-анимации: две позы шага сменяются каждые step_frames кадров,
    корень едет со скоростью speed (м/с) по направлению взгляда."""
    fps = bpy.context.scene.render.fps
    mover = bpy.data.objects.new('Walker', None)
    _new(mover)
    st = kw.pop('stride', 0.26)
    nm = kw.pop('name', 'W')
    pa = person((0, 0, 0), 0.0, pose='walk', stride=st, name=nm + 'a', **kw)
    pb = person((0, 0, 0), 0.0, pose='walk', stride=-st, name=nm + 'b', **kw)
    for p in (pa, pb):
        p.parent = mover
    mover.rotation_euler = (0, 0, heading)
    d = Vector((math.sin(heading), -math.cos(heading), 0))
    f0, f1 = frames
    for f in (f0, f1):
        mover.location = Vector(loc) + d * speed * (f - f0) / fps
        mover.keyframe_insert('location', frame=f)
    _lin(mover)
    s = pa.scale.copy()
    for k, f in enumerate(range(f0, f1 + 1, step_frames)):
        a = (k % 2 == 0)
        pa.scale = s if a else (0.0001, 0.0001, 0.0001)
        pb.scale = (0.0001, 0.0001, 0.0001) if a else s
        pa.keyframe_insert('scale', frame=f)
        pb.keyframe_insert('scale', frame=f)
    _const(pa); _const(pb)
    return mover


def _iter_fcurves(ob):
    ad = ob.animation_data
    if not ad or not ad.action:
        return []
    act = ad.action
    if hasattr(act, 'fcurves') and len(getattr(act, 'fcurves', [])):
        return list(act.fcurves)
    out = []
    for layer in getattr(act, 'layers', []):
        for strip in layer.strips:
            for cb in strip.channelbags:
                out.extend(cb.fcurves)
    return out


def _lin(ob):
    for fc in _iter_fcurves(ob):
        for kp in fc.keyframe_points:
            kp.interpolation = 'LINEAR'


def _const(ob):
    for fc in _iter_fcurves(ob):
        for kp in fc.keyframe_points:
            kp.interpolation = 'CONSTANT'


def fall(objs, f0, f1, speed=0.9, seed=0):
    """Чеки падают и кувыркаются (линейно)."""
    rng = random.Random(seed)
    fps = bpy.context.scene.render.fps
    T = (f1 - f0) / fps
    for o in objs:
        z0 = o.location.z
        r0 = o.rotation_euler.copy()
        o.keyframe_insert('location', frame=f0)
        o.keyframe_insert('rotation_euler', frame=f0)
        o.location.z = z0 - speed * T * rng.uniform(0.7, 1.3)
        o.location.x += rng.uniform(-0.3, 0.3) * T
        o.rotation_euler = (r0.x + rng.uniform(-3, 3) * T, r0.y + rng.uniform(-3, 3) * T, r0.z + rng.uniform(-2, 2) * T)
        o.keyframe_insert('location', frame=f1)
        o.keyframe_insert('rotation_euler', frame=f1)
        _lin(o)
