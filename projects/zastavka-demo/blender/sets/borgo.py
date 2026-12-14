"""Итальянский городок для заставки кухни (14.12.2026, mike: «кухню сделай в каком-нибудь европейском городке по типу
Испании или Италии»). Всё из кода, без скачанных моделей.

Площадь (x -11..14, y -16..0) в синий час: на северной стороне кафе (фасад y=0, x -5.5..5.5, вывеска над первым этажом),
терраса со столиками и людьми, фонтан, фонарь, платан. С северо-западного угла на запад уходит улочка (y -7..0) к церкви
с колокольней на закате: гирлянды поперёк улицы, бельё на верёвках, ставни, балконы с геранью, бугенвиллея, веспы.
Дома: штукатурка пастельных цветов, черепица, карнизы, водостоки, фонари на кронштейнах. Мостовая — брусчатка.

Локальные оси: +y — внутрь фасада кафе, z вверх, земля z=0. build_town() строит всё и свет, возвращает точки для камеры.
"""
import math
import random

import bpy
import bmesh
from mathutils import Matrix, Vector as V

import lib
import people2 as P2
import pcommon as pc

GF = 4.4                     # café ground floor height (the sign hangs above it)
FH = 3.4                     # upper floors
PAL = ['#E6D3AE', '#D9896A', '#E8CFA0', '#E7C27A', '#C9785A', '#EAD9B8', '#D7A08A', '#C8AE84', '#E4B9A0', '#D6B38C',
       '#E2B36A']                # 0 = the café: warm cream stucco
SHUT = ['#3F5E45', '#5C7F6B', '#6A4630', '#46636E', '#7A3A2C', '#4D6A54']


# ============================================================================ batched geometry (one mesh per group)
class Batch:
    """Thousands of small parts in one mesh: boxes, cylinders, low spheres, prisms; one material slot per material."""

    def __init__(self, name):
        self.name, self.V, self.F, self.MI, self.mats = name, [], [], [], []

    def _m(self, m):
        if m not in self.mats:
            self.mats.append(m)
        return self.mats.index(m)

    def add(self, verts, faces, m, M=None):
        i0 = len(self.V)
        if M is not None:
            verts = [tuple(M @ V(v)) for v in verts]
        self.V.extend(verts)
        self.F.extend(tuple(i0 + k for k in f) for f in faces)
        self.MI.extend([self._m(m)] * len(faces))

    def box(self, size, loc, m, M=None, rz=0.0, rx=0.0, ry=0.0):
        sx, sy, sz = (s / 2 for s in size)
        R = (Matrix.Translation(V(loc)) @ Matrix.Rotation(rz, 4, 'Z') @ Matrix.Rotation(ry, 4, 'Y')
             @ Matrix.Rotation(rx, 4, 'X'))
        vs = [tuple(R @ V((dx * sx, dy * sy, dz * sz))) for dx, dy, dz in
              ((-1, -1, -1), (1, -1, -1), (1, 1, -1), (-1, 1, -1), (-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1))]
        self.add(vs, [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], m, M)

    def cyl(self, r, h, loc, m, M=None, n=8, r2=None, rx=0.0, ry=0.0, rz=0.0):
        """Axis z from loc (bottom) up by h (rotated by rx/ry/rz about loc)."""
        r2 = r if r2 is None else r2
        R = (Matrix.Translation(V(loc)) @ Matrix.Rotation(rz, 4, 'Z') @ Matrix.Rotation(ry, 4, 'Y')
             @ Matrix.Rotation(rx, 4, 'X'))
        vs = []
        for z, rr in ((0.0, r), (h, r2)):
            for k in range(n):
                a = 2 * math.pi * (k + 0.5) / n
                vs.append(tuple(R @ V((rr * math.cos(a), rr * math.sin(a), z))))
        fs = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))]
        fs += [(k, (k + 1) % n, n + (k + 1) % n, n + k) for k in range(n)]
        self.add(vs, fs, m, M)

    def ball(self, r, loc, m, M=None, scale=(1, 1, 1), seg=6, rings=4):
        sx, sy, sz = scale
        cx, cy, cz = loc
        vs = [(cx, cy, cz - r * sz)]
        for i in range(1, rings):
            ph = -math.pi / 2 + math.pi * i / rings
            for k in range(seg):
                a = 2 * math.pi * k / seg
                vs.append((cx + r * sx * math.cos(ph) * math.cos(a), cy + r * sy * math.cos(ph) * math.sin(a),
                           cz + r * sz * math.sin(ph)))
        vs.append((cx, cy, cz + r * sz))
        top = len(vs) - 1
        fs = [(0, 1 + (k + 1) % seg, 1 + k) for k in range(seg)]
        for i in range(rings - 2):
            a0, b0 = 1 + i * seg, 1 + (i + 1) * seg
            fs += [(a0 + k, a0 + (k + 1) % seg, b0 + (k + 1) % seg, b0 + k) for k in range(seg)]
        last = 1 + (rings - 2) * seg
        fs += [(last + k, last + (k + 1) % seg, top) for k in range(seg)]
        self.add(vs, fs, m, M)

    def prism(self, pts, x0, x1, m, m_cap=None, M=None):
        """Polygon pts [(y, z)] (counter-clockwise seen from +x) extruded along x from x0 to x1."""
        n = len(pts)
        vs = [(x0, y, z) for y, z in pts] + [(x1, y, z) for y, z in pts]
        sides = [(k, n + k, n + (k + 1) % n, (k + 1) % n) for k in range(n)]
        self.add(vs, sides, m, M)
        self.add(vs, [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))], m_cap or m, M)

    def seg(self, a, b, r, m, M=None, n=4):
        """Thin rod from a to b (wires, rails)."""
        a, b = V(a), V(b)
        d = b - a
        q = V((0, 0, 1)).rotation_difference(d.normalized())
        R = Matrix.Translation(a) @ q.to_matrix().to_4x4()
        vs = []
        for z in (0.0, d.length):
            for k in range(n):
                t = 2 * math.pi * (k + 0.5) / n
                vs.append(tuple(R @ V((r * math.cos(t), r * math.sin(t), z))))
        fs = [(k, (k + 1) % n, n + (k + 1) % n, n + k) for k in range(n)]
        self.add(vs, fs, m, M)

    def build(self, coll=None, shadow=True):
        if not self.F:
            return None
        me = bpy.data.meshes.new(self.name)
        me.from_pydata(self.V, [], self.F)
        me.update()
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(me)
        bm.free()
        for m in self.mats:
            me.materials.append(m)
        me.polygons.foreach_set('material_index', self.MI)
        me.update()
        ob = bpy.data.objects.new(self.name, me)
        (coll or bpy.context.scene.collection).objects.link(ob)
        ob.visible_shadow = shadow
        return ob


def catenary(a, b, sag, n):
    a, b = V(a), V(b)
    return [a.lerp(b, k / n) - V((0, 0, sag * 4 * (k / n) * (1 - k / n))) for k in range(n + 1)]


# ============================================================================ materials
def _nodes(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    return m, nt, nt.nodes['Principled BSDF']


def stucco(col, k):
    return lib.mat(f'Stucco{k}', col, rough=0.88, bump=0.18, bump_scale=5.0, var=0.22, var_scale=0.9)


def cobble_mat():
    """Sampietrini: stones ~0.22 m from a Voronoi, dark joints, per-stone tint, slight sheen for the lamps."""
    m, nt, p = _nodes('Cobbles')
    tc = nt.nodes.new('ShaderNodeTexCoord')
    mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (1.0, 1.35, 1.0)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    ve = nt.nodes.new('ShaderNodeTexVoronoi')
    ve.feature = 'DISTANCE_TO_EDGE'
    ve.inputs['Scale'].default_value = 4.6
    ve.inputs['Randomness'].default_value = 0.35
    vc = nt.nodes.new('ShaderNodeTexVoronoi')
    vc.inputs['Scale'].default_value = 4.6
    vc.inputs['Randomness'].default_value = 0.35
    for v in (ve, vc):
        nt.links.new(mp.outputs['Vector'], v.inputs['Vector'])
    joint = nt.nodes.new('ShaderNodeMapRange')
    joint.inputs['From Min'].default_value = 0.02
    joint.inputs['From Max'].default_value = 0.1
    nt.links.new(ve.outputs['Distance'], joint.inputs['Value'])
    tint = nt.nodes.new('ShaderNodeValToRGB')
    cr = tint.color_ramp
    cr.elements[0].color = lib.C('#4E4841')
    cr.elements[1].color = lib.C('#8A7E70')
    e = cr.elements.new(0.55)
    e.color = lib.C('#6C6258')
    sep = nt.nodes.new('ShaderNodeSeparateColor')
    nt.links.new(vc.outputs['Color'], sep.inputs['Color'])
    nt.links.new(sep.outputs['Red'], tint.inputs['Fac'])
    mix = nt.nodes.new('ShaderNodeMix')
    mix.data_type = 'RGBA'
    mix.inputs['A'].default_value = lib.C('#2A2622')
    nt.links.new(joint.outputs['Result'], mix.inputs['Factor'])
    nt.links.new(tint.outputs['Color'], mix.inputs['B'])
    nt.links.new(mix.outputs['Result'], p.inputs['Base Color'])
    rough = nt.nodes.new('ShaderNodeMapRange')
    rough.inputs['To Min'].default_value = 0.95
    rough.inputs['To Max'].default_value = 0.42
    nt.links.new(joint.outputs['Result'], rough.inputs['Value'])
    nt.links.new(rough.outputs['Result'], p.inputs['Roughness'])
    bump = nt.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.7
    bump.inputs['Distance'].default_value = 0.04
    nt.links.new(joint.outputs['Result'], bump.inputs['Height'])
    nt.links.new(bump.outputs['Normal'], p.inputs['Normal'])
    return m


def tile_mat():
    """Coppi roof: rows of tiles (waves across the slope) with colour noise."""
    m, nt, p = _nodes('RoofTiles')
    tc = nt.nodes.new('ShaderNodeTexCoord')
    w = nt.nodes.new('ShaderNodeTexWave')
    w.wave_type = 'BANDS'
    w.bands_direction = 'X'
    w.wave_profile = 'SIN'
    w.inputs['Scale'].default_value = 2.6
    w.inputs['Distortion'].default_value = 1.5
    nt.links.new(tc.outputs['Object'], w.inputs['Vector'])
    nz = nt.nodes.new('ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value = 1.6
    nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].color = lib.C('#7E3A26')
    ramp.color_ramp.elements[1].color = lib.C('#C0623F')
    nt.links.new(nz.outputs['Fac'], ramp.inputs['Fac'])
    mul = nt.nodes.new('ShaderNodeMix')
    mul.data_type = 'RGBA'
    mul.blend_type = 'MULTIPLY'
    mul.inputs['Factor'].default_value = 0.35
    nt.links.new(ramp.outputs['Color'], mul.inputs['A'])
    nt.links.new(w.outputs['Color'], mul.inputs['B'])
    nt.links.new(mul.outputs['Result'], p.inputs['Base Color'])
    p.inputs['Roughness'].default_value = 0.8
    b = nt.nodes.new('ShaderNodeBump')
    b.inputs['Strength'].default_value = 0.8
    b.inputs['Distance'].default_value = 0.05
    nt.links.new(w.outputs['Fac'], b.inputs['Height'])
    nt.links.new(b.outputs['Normal'], p.inputs['Normal'])
    return m


def shutter_mat(col, k):
    """Persiane: horizontal slats from a band texture along z."""
    m, nt, p = _nodes(f'Shutter{k}')
    tc = nt.nodes.new('ShaderNodeTexCoord')
    w = nt.nodes.new('ShaderNodeTexWave')
    w.wave_type = 'BANDS'
    w.bands_direction = 'Z'
    w.wave_profile = 'SAW'
    w.inputs['Scale'].default_value = 9.0
    nt.links.new(tc.outputs['Object'], w.inputs['Vector'])
    p.inputs['Base Color'].default_value = lib.C(col)
    p.inputs['Roughness'].default_value = 0.6
    b = nt.nodes.new('ShaderNodeBump')
    b.inputs['Strength'].default_value = 0.6
    b.inputs['Distance'].default_value = 0.01
    nt.links.new(w.outputs['Fac'], b.inputs['Height'])
    nt.links.new(b.outputs['Normal'], p.inputs['Normal'])
    return m


class Mats:
    def __init__(self):
        self.stucco = [stucco(c, i) for i, c in enumerate(PAL)]
        self.shut = [shutter_mat(c, i) for i, c in enumerate(SHUT)]
        self.stone = lib.mat('Travertine', '#D8CCB2', rough=0.8, bump=0.25, bump_scale=14, var=0.12)
        self.plinth = lib.mat('Plinth', '#8E8476', rough=0.9, bump=0.3, bump_scale=10, var=0.15)
        self.tiles = tile_mat()
        self.glass = lib.mat('WinDark', '#1B2128', rough=0.08, spec=0.9)
        self.lit = [lib.mat(f'WinLit{i}', '#000000', rough=0.3, emit=c, emit_strength=s)
                    for i, (c, s) in enumerate((('#FFC37A', 3.2), ('#FFD8A0', 2.4), ('#FFB060', 3.8), ('#B8CCFF', 1.6)))]
        self.curtain = lib.mat('Curtain', '#EFE4CF', rough=0.9)
        self.wood = lib.mat('DoorWood', '#4A3324', rough=0.7, bump=0.2, bump_scale=30)
        self.iron = lib.mat('Iron', '#1E1F21', rough=0.45, metal=0.8)
        self.pot = lib.mat('Terracotta', '#B4623E', rough=0.85, var=0.15)
        self.leaf = lib.mat('Leaf', '#3F6A34', rough=0.7, var=0.25, var_scale=8, bump=0.8, bump_scale=25)
        self.flowers = [lib.mat(f'Flower{i}', c, rough=0.6) for i, c in
                        enumerate(('#D7263D', '#F25C8C', '#FFFFFF', '#E0466E', '#F28C28'))]
        self.bougain = lib.mat('Bougainvillea', '#C2227A', rough=0.6, var=0.2, var_scale=6)
        self.pipe = lib.mat('Copper', '#6E5A47', rough=0.5, metal=0.6)
        self.bulb, _ = lib.emission_mat('FestoonBulb', '#FFC27A', 9.0)
        self.lantern, _ = lib.emission_mat('LanternGlass', '#FFB55E', 7.0)
        self.wire = lib.mat('Wire', '#121212', rough=0.6)
        self.cloth = [lib.mat(f'Cloth{i}', c, rough=0.9) for i, c in
                      enumerate(('#F2EEE6', '#3B6FB6', '#D94F3D', '#F2C14E', '#8FBF9F', '#E8E1F0'))]
        self.water = lib.mat('Water', '#16303A', rough=0.04, spec=1.0, bump=0.15, bump_scale=6)


# ============================================================================ a house of the town
def window(B, Mx, M, x, z, ww, wh, rng, sh, lit_p=0.35, balcony=False, flowers=False, closed_p=0.25):
    """A window on the facade plane y=0 (house frame Mx): glass, stone frame, sill, cornice, shutters, maybe a balcony."""
    lit = rng.random() < lit_p
    B.box((ww, 0.04, wh), (x, -0.01, z + wh / 2), rng.choice(M.lit[:3] if rng.random() < 0.85 else M.lit) if lit
          else M.glass, Mx)
    if lit:                                      # curtains tied to the sides: the room light shows between them
        for s in (-1, 1):
            B.box((ww * 0.28, 0.02, wh * 0.95), (x + s * ww * 0.36, -0.035, z + wh / 2), M.curtain, Mx)
    B.box((0.04, 0.05, wh), (x, -0.04, z + wh / 2), M.wood, Mx)                  # mullion
    B.box((ww, 0.05, 0.04), (x, -0.04, z + wh * 0.68), M.wood, Mx)              # transom
    for s in (-1, 1):                            # stone surround
        B.box((0.12, 0.08, wh + 0.12), (x + s * (ww / 2 + 0.06), -0.04, z + wh / 2), M.stone, Mx)
    B.box((ww + 0.36, 0.2, 0.07), (x, -0.1, z - 0.035), M.stone, Mx)             # sill
    B.box((ww + 0.4, 0.16, 0.16), (x, -0.07, z + wh + 0.1), M.stone, Mx)          # lintel
    B.box((ww + 0.52, 0.22, 0.05), (x, -0.1, z + wh + 0.2), M.stone, Mx)          # little cornice on it
    r = rng.random()
    if r < closed_p and not lit:                 # closed persiane
        for s in (-1, 1):
            B.box((ww / 2 - 0.01, 0.04, wh), (x + s * ww / 4, -0.07, z + wh / 2), sh, Mx)
    elif r < closed_p + 0.12:                    # one leaf half open
        B.box((ww / 2 - 0.01, 0.04, wh), (x - ww / 4, -0.07, z + wh / 2), sh, Mx)
        B.box((ww / 2, 0.04, wh), (x + ww / 2 + ww * 0.22, -0.2, z + wh / 2), sh, Mx, rz=0.9)
    else:                                        # open flat on the wall
        for s in (-1, 1):
            B.box((ww / 2, 0.04, wh), (x + s * (ww * 0.75 + 0.14), -0.03, z + wh / 2), sh, Mx)
    if balcony:
        bw, bd = ww + 0.9, 0.72
        B.box((bw, bd, 0.1), (x, -bd / 2, z - 0.06), M.stone, Mx)
        for s in (-1, 1):                        # stone consoles
            B.box((0.12, 0.45, 0.28), (x + s * (bw / 2 - 0.2), -0.22, z - 0.25), M.stone, Mx)
        top = z + 0.95
        B.box((bw, 0.04, 0.04), (x, -bd + 0.03, top), M.iron, Mx)
        for s in (-1, 1):
            B.box((0.04, bd, 0.04), (x + s * (bw / 2 - 0.02), -bd / 2, top), M.iron, Mx)
        nb = int(bw / 0.13)
        for k in range(nb + 1):
            xx = x - bw / 2 + 0.02 + k * (bw - 0.04) / nb
            B.box((0.018, 0.018, 0.95), (xx, -bd + 0.03, z + 0.47), M.iron, Mx)
        for s in (-1, 1):
            for k in range(1, 5):
                B.box((0.018, 0.018, 0.95), (x + s * (bw / 2 - 0.02), -bd * k / 5, z + 0.47), M.iron, Mx)
        for k in range(rng.randint(2, 4)):       # geraniums in pots, some hang over the rail
            px = x - bw / 2 + 0.25 + rng.random() * (bw - 0.5)
            py = -bd + 0.18 + rng.random() * 0.25
            B.cyl(0.11, 0.2, (px, py, z), M.pot, Mx, n=8, r2=0.14)
            fl = rng.choice(M.flowers)
            for j in range(7):
                B.ball(rng.uniform(0.06, 0.1), (px + rng.uniform(-0.16, 0.16), py + rng.uniform(-0.12, 0.12),
                                                z + 0.25 + rng.uniform(0, 0.18)), M.leaf, Mx)
            for j in range(6):
                B.ball(0.045, (px + rng.uniform(-0.17, 0.17), py + rng.uniform(-0.14, 0.1),
                               z + 0.3 + rng.uniform(0, 0.2)), fl, Mx)
        if rng.random() < 0.5:                   # trailing plant over the front
            for j in range(10):
                B.ball(0.07, (x + rng.uniform(-bw / 2, bw / 2), -bd - 0.04, top - rng.uniform(0.0, 0.7)), M.leaf, Mx)
    elif flowers:                                # a flower box on the sill
        B.box((ww + 0.1, 0.2, 0.18), (x, -0.2, z + 0.06), M.pot, Mx)
        fl = rng.choice(M.flowers)
        for j in range(9):
            B.ball(rng.uniform(0.05, 0.08), (x + rng.uniform(-ww / 2, ww / 2), -0.2 + rng.uniform(-0.06, 0.06),
                                            z + 0.2 + rng.uniform(0, 0.12)), M.leaf if j % 2 else fl, Mx)


def lantern(B, Mx, M, x, z, lights=None, M_world=None, energy=60.0):
    """Cast iron wall lantern on a curly arm."""
    B.box((0.05, 0.7, 0.05), (x, -0.35, z + 0.35), M.iron, Mx)
    B.seg((x, -0.05, z), (x, -0.55, z + 0.33), 0.018, M.iron, Mx)
    B.box((0.24, 0.24, 0.34), (x, -0.7, z + 0.08), M.lantern, Mx)
    for dx in (-0.12, 0.12):
        for dy in (-0.12, 0.12):
            B.box((0.025, 0.025, 0.36), (x + dx, -0.7 + dy, z + 0.08), M.iron, Mx)
    B.cyl(0.2, 0.16, (x, -0.7, z + 0.25), M.iron, Mx, n=4, r2=0.02, rz=math.pi / 4)
    B.cyl(0.03, 0.12, (x, -0.7, z + 0.34), M.iron, Mx, n=4)
    if lights is not None:
        lights.append((M_world @ V((x, -0.7, z + 0.05)), energy))


def house(B, Mx, M, x0, x1, floors, rng, ground='res', depth=10.0, lit_p=0.35, bal_p=0.25, gf=4.0, fh=FH,
          lights=None, M_world=None, skip_floor1=None, col=None, signs=None, flowers_p=0.35):
    """A house of the row in the row frame Mx (facade on y=0, body to +y). ground: res / shop / none."""
    w = x1 - x0
    xc = (x0 + x1) / 2
    H = gf + fh * (floors - 1)
    k_col = col if col is not None else rng.randrange(len(PAL))
    st = M.stucco[k_col]
    sh = M.shut[rng.randrange(len(SHUT))]
    B.box((w, depth, H), (xc, depth / 2, H / 2), st, Mx)
    B.box((w, 0.06, 0.75), (xc, -0.03, 0.375), M.plinth, Mx)
    for k in range(1, floors):                   # string courses
        B.box((w, 0.1, 0.13), (xc, -0.05, gf + fh * (k - 1)), M.stone, Mx)
    B.box((w + 0.06, 0.42, 0.26), (xc, -0.17, H - 0.13), M.stone, Mx)
    B.box((w + 0.06, 0.22, 0.1), (xc, -0.07, H - 0.33), M.stone, Mx)
    for k in range(int(w / 0.55)):              # rafter ends under the eave
        B.box((0.08, 0.5, 0.08), (x0 + 0.3 + k * 0.55, -0.32, H + 0.02), M.wood, Mx)
    rise = depth / 2 * math.tan(math.radians(20))
    B.prism([(0.0, H), (depth, H), (depth / 2, H + rise)], x0, x1, st, st, Mx)          # gable fill
    t = 0.2
    B.prism([(-0.6, H + 0.06), (depth / 2, H + rise + 0.1), (depth + 0.6, H + 0.06), (depth + 0.6, H + 0.06 + t),
             (depth / 2, H + rise + 0.1 + t), (-0.6, H + 0.06 + t)][::-1], x0 - 0.12, x1 + 0.12, M.tiles,
            M.tiles, Mx)
    if rng.random() < 0.7:                       # chimney
        cx = x0 + 0.8 + rng.random() * max(0.1, w - 1.6)
        B.box((0.55, 0.55, 1.6), (cx, depth * 0.3, H + rise * 0.6 + 0.6), st, Mx)
        B.box((0.75, 0.75, 0.1), (cx, depth * 0.3, H + rise * 0.6 + 1.45), M.tiles, Mx)
    if rng.random() < 0.35:                      # an old antenna
        ax = x0 + 1 + rng.random() * max(0.1, w - 2)
        B.box((0.03, 0.03, 2.2), (ax, depth * 0.45, H + rise * 0.9 + 1.0), M.iron, Mx)
        for k in range(3):
            B.box((0.9 - k * 0.2, 0.025, 0.025), (ax, depth * 0.45, H + rise * 0.9 + 1.4 + k * 0.3), M.iron, Mx)
    B.cyl(0.055, H + 0.1, (x1 - 0.15, -0.12, 0.0), M.pipe, Mx, n=6)                 # drainpipe
    B.box((w + 0.2, 0.18, 0.12), (xc, -0.7, H + 0.02), M.pipe, Mx)                    # gutter
    n = max(1, int((w - 0.6) / 2.2))
    xs = [x0 + w * (i + 0.5) / n for i in range(n)]
    for k in range(1, floors):
        z = gf + fh * (k - 1) + 0.8
        wh = 1.75 if k == 1 else 1.6
        for x in xs:
            if k == 1 and skip_floor1 and skip_floor1(x):
                continue
            window(B, Mx, M, x, z, 1.0, wh, rng, sh, lit_p=lit_p, balcony=rng.random() < (bal_p * (1.4 if k == 1 else 1)),
                   flowers=rng.random() < flowers_p)
    if ground == 'none':
        return dict(H=H, xs=xs, gf=gf)
    # ground floor: a door with a stone surround, windows with grilles or a shop front, a lantern
    xd = xs[rng.randrange(len(xs))] if len(xs) > 1 else xc + (w / 4 if rng.random() < 0.5 else -w / 4)
    B.box((1.2, 0.08, 2.5), (xd, -0.02, 1.25), M.wood, Mx)
    for s in (-1, 1):
        B.box((0.2, 0.12, 2.7), (xd + s * 0.7, -0.05, 1.35), M.stone, Mx)
    B.box((1.6, 0.14, 0.3), (xd, -0.06, 2.85), M.stone, Mx)
    B.box((0.05, 0.1, 0.05), (xd + 0.4, -0.1, 1.1), M.pipe, Mx)                        # brass knob
    for x in xs:
        if abs(x - xd) < 1.2:
            continue
        if ground == 'shop':
            sw = min(2.4, w / len(xs) - 0.5)
            B.box((sw, 0.04, 2.3), (x, -0.01, 1.55), rng.choice(M.lit[:3]), Mx)
            B.box((sw + 0.2, 0.12, 0.12), (x, -0.06, 2.75), M.wood, Mx)
            B.box((sw + 0.2, 0.12, 0.4), (x, -0.06, 0.4), M.wood, Mx)
            for s in (-1, 1):
                B.box((0.1, 0.12, 2.4), (x + s * (sw / 2 + 0.05), -0.06, 1.6), M.wood, Mx)
            if rng.random() < 0.6:               # a small awning over the shop window
                cl = rng.choice(M.cloth[1:4])
                B.box((sw + 0.3, 1.0, 0.04), (x, -0.45, 3.05), cl, Mx, rx=-0.42)
                B.box((sw + 0.3, 0.03, 0.22), (x, -0.92, 2.75), cl, Mx)
        else:
            B.box((0.9, 0.04, 1.3), (x, -0.01, 1.9), M.lit[1] if rng.random() < lit_p * 0.6 else M.glass, Mx)
            for s in (-1, 1):
                B.box((0.1, 0.1, 1.45), (x + s * 0.5, -0.04, 1.9), M.stone, Mx)
            B.box((1.15, 0.16, 0.08), (x, -0.08, 1.22), M.stone, Mx)
            for k in range(6):                   # iron grille
                B.box((0.02, 0.02, 1.3), (x - 0.4 + k * 0.16, -0.12, 1.9), M.iron, Mx)
            B.box((0.9, 0.02, 0.02), (x, -0.12, 2.2), M.iron, Mx)
    if rng.random() < 0.6:
        lantern(B, Mx, M, xd + (1.1 if rng.random() < 0.5 else -1.1), 3.1, lights, M_world)
    if rng.random() < 0.55:                      # potted plants by the door
        for s in (-1, 1):
            px = xd + s * 0.95
            B.cyl(0.2, 0.4, (px, -0.35, 0.0), M.pot, Mx, n=10, r2=0.26)
            for j in range(8):
                B.ball(rng.uniform(0.1, 0.16), (px + rng.uniform(-0.2, 0.2), -0.35 + rng.uniform(-0.2, 0.2),
                                               0.5 + rng.uniform(0, 0.45)), M.leaf, Mx)
    if rng.random() < 0.3:                       # bougainvillea up the wall
        bx = x0 + 0.6 if rng.random() < 0.5 else x1 - 0.6
        B.cyl(0.05, 3.5, (bx, -0.12, 0.0), M.wood, Mx, n=5)
        for j in range(45):
            zz = 1.2 + rng.random() * 3.6
            B.ball(rng.uniform(0.12, 0.22), (bx + rng.uniform(-0.8, 0.8) * (zz / 4.0), -0.15 - rng.random() * 0.15, zz),
                   M.bougain if rng.random() < 0.65 else M.leaf, Mx)
    return dict(H=H, xs=xs, gf=gf, xd=xd)


def row(B, M, origin, heading, x_from, x_to, rng, lights, ground='res', floors=(3, 4), widths=(5.0, 8.0), lit_p=0.35,
        bal_p=0.25, gf=(3.8, 4.4), shop_p=0.3, skip=None):
    """Houses side by side along +x of a frame at origin turned by heading (facade on its y=0, bodies to +y)."""
    Mx = Matrix.Translation(V(origin)) @ Matrix.Rotation(heading, 4, 'Z')
    x = x_from
    out = []
    while x < x_to - 1.0:
        w = min(rng.uniform(*widths), x_to - x)
        if x_to - (x + w) < 3.0:
            w = x_to - x
        if skip and skip(x, x + w):
            x += w
            continue
        g = 'shop' if (ground == 'res' and rng.random() < shop_p) else ground
        info = house(B, Mx, M, x, x + w, rng.randint(*floors), rng, ground=g, lit_p=lit_p, bal_p=bal_p,
                     gf=rng.uniform(*gf), lights=lights, M_world=Mx)
        out.append((x, x + w, info))
        x += w
    return Mx, out


# ============================================================================ the café front (ground floor, y<0)
def arch_opening(B, M, x, w, h_rect, inside, coll=None):
    """Arched opening: lit interior, dark green frame with mullions, travertine voussoirs."""
    r = w / 2
    green = M.frame
    B.box((w, 0.05, h_rect), (x, -0.005, h_rect / 2), inside)
    pts = [(math.cos(math.pi * k / 12) * r, math.sin(math.pi * k / 12) * r) for k in range(13)]
    B.add([(x + px, -0.005 - 0.025, h_rect + pz) for px, pz in pts] + [(x + px, -0.005 + 0.025, h_rect + pz)
                                                                      for px, pz in pts],
          [tuple(range(12, -1, -1)), tuple(range(13, 26))], inside)
    for s in (-1, 1):                            # jambs
        B.box((0.12, 0.12, h_rect), (x + s * (r - 0.06), -0.06, h_rect / 2), green)
    nm = 3 if w > 1.8 else 1
    for k in range(1, nm + 1):
        B.box((0.05, 0.08, h_rect + r * 0.9), (x - r + k * w / (nm + 1), -0.05, (h_rect + r * 0.9) / 2), green)
    B.box((w, 0.1, 0.07), (x, -0.06, h_rect), green)
    B.box((w, 0.1, 0.07), (x, -0.06, 1.0), green)
    for k in range(13):                          # arch ring of stones
        a = math.pi * k / 12
        B.box((0.42, 0.16, 0.2), (x + math.cos(a) * (r + 0.2), -0.08, h_rect + math.sin(a) * (r + 0.2)), M.stone,
              ry=-a)
    B.box((0.3, 0.18, 0.34), (x, -0.09, h_rect + r + 0.22), M.stone)              # keystone
    for s in (-1, 1):
        B.box((0.36, 0.16, h_rect), (x + s * (r + 0.18), -0.08, h_rect / 2), M.stone)


def trattoria(B, M, coll, rng, lights, font):
    """The café's ground floor: three arches (window, door, window), awnings, lanterns, terrace, menu, lemon trees."""
    M.frame = lib.mat('CafeFrame', '#2E4A36', rough=0.45, metal=0.1)
    inside = lib.mat('CafeInsideB', '#000000', emit='#FFB868', emit_strength=2.0)
    for x0, x1 in ((-5.5, -4.71), (-1.69, -1.21), (1.21, 1.69), (4.71, 5.5)):    # travertine piers between arches
        B.box((x1 - x0, 0.08, GF - 0.2), ((x0 + x1) / 2, -0.04, (GF - 0.2) / 2), M.stone)
    B.box((11.0, 0.08, 0.35), (0.0, -0.04, GF - 0.375), M.stone)                    # band under the sign
    for x in (-3.2, 3.2):                                                           # stone base under the windows
        B.box((2.3, 0.1, 0.5), (x, -0.06, 0.25), M.plinth)
    for x, w in ((-3.2, 2.3), (0.0, 1.7), (3.2, 2.3)):
        arch_opening(B, M, x, w, 2.55 if w > 2 else 2.45, inside)
    # interior hints behind the glass: hanging lamps, shelves with bottles, a counter
    lampm, _ = lib.emission_mat('CafeLampB', '#FFE0A8', 14.0)
    for x in (-3.9, -2.5, 2.5, 3.9):
        B.ball(0.12, (x, 0.35, 3.0), lampm)
        B.seg((x, 0.35, 3.1), (x, 0.35, 3.9), 0.008, M.wire)
    bott = [lib.mat(f'Bottle{i}', c, rough=0.2) for i, c in enumerate(('#2F5A2E', '#6A2A1E', '#C9A24A'))]
    for x0 in (-4.2, 2.2):
        for k in range(2):
            B.box((2.0, 0.25, 0.04), (x0 + 1.0, 0.6, 1.8 + k * 0.5), M.wood)
            for j in range(9):
                B.cyl(0.035, 0.3, (x0 + 0.15 + j * 0.21, 0.6, 1.82 + k * 0.5), rng.choice(bott), n=6, r2=0.02)
    B.box((1.6, 0.04, 2.25), (0.0, 0.6, 1.12), lib.mat('CafeBack', '#6B4A33', rough=0.7))
    # awnings over the arches: deep bordeaux with a cream edge
    aw = lib.mat('AwnGreen', '#1F3B2B', rough=0.85, var=0.1)
    cream = lib.mat('AwnCreamB', '#EDE1C6', rough=0.85)
    for x, w in ((-3.2, 2.9), (0.0, 2.2), (3.2, 2.9)):
        out, drop = 1.35, 0.55
        ang = math.atan2(drop, out)
        B.box((w, math.hypot(out, drop), 0.035), (x, -out / 2, 4.05 - drop / 2), aw, rx=ang)
        B.box((w, 0.03, 0.26), (x, -out - 0.01, 4.05 - drop - 0.13), aw)
        B.box((w, 0.035, 0.05), (x, -out - 0.02, 4.05 - drop - 0.27), cream)
        for s in (-1, 1):
            B.seg((x + s * (w / 2 - 0.05), -0.05, 3.55), (x + s * (w / 2 - 0.05), -out, 4.05 - drop), 0.012, M.iron)
    for x in (-1.45, 1.45):
        lantern(B, None, M, x, 3.0, lights, Matrix.Identity(4), energy=90.0)
    # the terrace: marble bistro tables, bentwood chairs, cups, people
    marble = lib.mat('Marble', '#ECE7DD', rough=0.25, var=0.08, var_scale=12)
    cup = lib.mat('CupB', '#F7F4EE', rough=0.25)
    wine = lib.mat('Wine', '#5A0F18', rough=0.1)
    tables = [(-3.7, -2.5), (-1.3, -2.3), (1.3, -2.55), (3.7, -2.35), (-2.5, -4.5), (0.1, -4.35), (2.6, -4.65),
              (-4.6, -6.0)]
    sitters = []
    rattan = lib.mat('Rattan', '#C29A5E', rough=0.8, bump=0.5, bump_scale=60)
    bent = lib.mat('Bentwood', '#5A3A24', rough=0.45)
    for i, (x, y) in enumerate(tables):
        B.cyl(0.36, 0.035, (x, y, 0.74), marble, n=20)
        B.cyl(0.03, 0.72, (x, y, 0.0), M.iron, n=8)
        B.cyl(0.22, 0.03, (x, y, 0.0), M.iron, n=12)
        B.cyl(0.04, 0.06, (x + 0.12, y + 0.05, 0.775), cup, n=10)
        B.cyl(0.07, 0.008, (x + 0.12, y + 0.05, 0.775), cup, n=12)
        if i % 3 == 0:
            B.cyl(0.03, 0.12, (x - 0.12, y - 0.05, 0.775), wine, n=8, r2=0.04)
        for s in (-1, 1):                        # bentwood chairs with rattan seats
            cx = x + s * 0.64
            B.cyl(0.21, 0.04, (cx, y, 0.44), rattan, n=14)
            for dy in (-0.15, 0.15):
                B.box((0.03, 0.03, 0.5), (cx + s * 0.19, y + dy, 0.7), bent)
            B.box((0.035, 0.36, 0.06), (cx + s * 0.2, y, 0.93), bent)
            B.box((0.025, 0.3, 0.03), (cx + s * 0.2, y, 0.72), bent)
            for dx in (-0.15, 0.15):
                for dy in (-0.15, 0.15):
                    B.cyl(0.014, 0.45, (cx + dx, y + dy, 0.0), bent, n=5, r2=0.012)
            if rng.random() < 0.62:
                sitters.append((cx, y, -math.pi / 2 if s > 0 else math.pi / 2))
    board = lib.mat('ChalkBoardB', '#1D2321', rough=0.9)
    chalk = lib.mat('ChalkB', '#F2EFE6', rough=0.9)
    for s_ in (-1, 1):                          # A-frame menu by the door
        B.box((0.62, 0.035, 0.95), (1.25, -1.05 + s_ * 0.13, 0.47), board, rx=s_ * 0.24)
    lib.text_obj('МЕНЮ', size=0.15, loc=(1.25, -1.215, 0.75), rot=(math.pi / 2 - 0.24, 0, 0), mat_=chalk,
                 extrude=0.002, font=font, name='MenuText', coll=coll)
    lib.text_obj('паста · пицца · кофе', size=0.065, loc=(1.25, -1.2, 0.56), rot=(math.pi / 2 - 0.24, 0, 0),
                 mat_=chalk, extrude=0.002, font=font, name='MenuText', coll=coll)
    lemon = lib.mat('Lemon', '#F2D22E', rough=0.5)
    for x in (-5.0, 5.0):                        # lemon trees in big pots at the corners
        B.cyl(0.32, 0.62, (x, -0.55, 0.0), M.pot, n=12, r2=0.4)
        B.cyl(0.05, 1.1, (x, -0.55, 0.6), M.wood, n=6)
        for j in range(30):
            a, r_ = rng.uniform(0, 2 * math.pi), rng.uniform(0, 0.55)
            B.ball(rng.uniform(0.14, 0.22), (x + r_ * math.cos(a), -0.55 + r_ * math.sin(a), 1.85 + rng.uniform(-0.35, 0.4)),
                   M.leaf, seg=10, rings=7)
        for j in range(9):
            a = rng.uniform(0, 2 * math.pi)
            B.ball(0.05, (x + 0.55 * math.cos(a), -0.55 + 0.55 * math.sin(a), 1.7 + rng.uniform(-0.3, 0.3)), lemon,
                   scale=(1, 1, 1.25))
    return sitters


# ============================================================================ the square and the street
def fountain(B, M, x, y):
    stone = M.stone
    B.cyl(2.0, 0.55, (x, y, 0.0), stone, n=8, rz=math.pi / 8)
    B.cyl(2.12, 0.1, (x, y, 0.55), stone, n=8, rz=math.pi / 8)
    B.cyl(1.82, 0.02, (x, y, 0.47), M.water, n=8, rz=math.pi / 8)
    B.cyl(0.3, 1.5, (x, y, 0.47), stone, n=10)
    B.cyl(0.75, 0.2, (x, y, 1.45), stone, n=14, r2=0.25)
    B.cyl(0.68, 0.02, (x, y, 1.62), M.water, n=14)
    B.cyl(0.14, 0.7, (x, y, 1.6), stone, n=8)
    B.ball(0.2, (x, y, 2.38), stone, seg=10, rings=6)
    for k in range(4):                           # thin jets from the bowl to the basin
        a = math.pi / 4 + k * math.pi / 2
        B.seg((x + 0.72 * math.cos(a), y + 0.72 * math.sin(a), 1.55), (x + 1.05 * math.cos(a), y + 1.05 * math.sin(a), 0.5),
              0.025, M.jet, n=5)


def plane_tree(B, M, x, y, rng, h=8.0):
    bark = lib.mat('PlaneBark', '#9A8F7A', rough=0.8, var=0.35, var_scale=2.5)
    B.cyl(0.32, h * 0.55, (x, y, 0.0), bark, n=10, r2=0.22)
    for k in range(4):
        a = k * math.pi / 2 + 0.4
        B.seg((x, y, h * 0.5), (x + 1.6 * math.cos(a), y + 1.6 * math.sin(a), h * 0.78), 0.12, bark, n=6)
    greens = [lib.mat(f'PlaneLeaf{i}', c, rough=0.75, var=0.25, var_scale=5, bump=0.9, bump_scale=14) for i, c in
              enumerate(('#56783A', '#6B8A43', '#47662F', '#7A9450'))]
    for j in range(320):                        # many small clumps on a dome: reads as foliage, not as balls
        a = rng.uniform(0, 2 * math.pi)
        r_ = 3.6 * math.sqrt(rng.uniform(0.15, 1.0))
        zz = h * 0.78 + 1.6 * math.sqrt(max(0.0, 1 - (r_ / 3.9) ** 2)) * rng.uniform(0.3, 1.0) + rng.uniform(-0.6, 0.4)
        B.ball(rng.uniform(0.3, 0.58), (x + r_ * math.cos(a), y + r_ * math.sin(a), zz), rng.choice(greens),
               scale=(1, 1, rng.uniform(0.7, 1.0)), seg=8, rings=6)


def lamp_post(B, M, x, y, lights):
    B.cyl(0.22, 0.5, (x, y, 0.0), M.iron, n=8, r2=0.14)
    B.cyl(0.08, 3.6, (x, y, 0.5), M.iron, n=8, r2=0.06)
    for s in (-1, 1):
        B.seg((x, y, 3.6), (x + s * 0.55, y, 4.0), 0.03, M.iron)
        B.box((0.26, 0.26, 0.4), (x + s * 0.55, y, 3.8), M.lantern)
        B.cyl(0.22, 0.18, (x + s * 0.55, y, 4.0), M.iron, n=4, r2=0.02, rz=math.pi / 4)
        lights.append((V((x + s * 0.55, y, 3.75)), 80.0))


def vespa(B, M, x, y, rz, col):
    Mx = Matrix.Translation(V((x, y, 0))) @ Matrix.Rotation(rz, 4, 'Z')
    body = lib.mat('Vespa' + col, col, rough=0.25, coat=0.6)
    B.ball(0.32, (0.0, -0.35, 0.5), body, Mx, scale=(0.95, 1.6, 0.85), seg=10, rings=6)
    B.box((0.32, 0.75, 0.06), (0.0, 0.25, 0.26), body, Mx)
    B.box((0.42, 0.08, 0.75), (0.0, 0.62, 0.62), body, Mx, rx=-0.2)
    B.ball(0.16, (0.0, 0.72, 0.35), body, Mx, scale=(0.9, 1.4, 0.8))
    B.box((0.25, 0.55, 0.09), (0.0, -0.35, 0.82), M.wood, Mx)
    for yy in (0.72, -0.48):
        B.cyl(0.19, 0.09, (-0.045, yy, 0.19), M.iron, Mx, n=12, ry=math.pi / 2)
    B.box((0.04, 0.04, 0.4), (0.0, 0.7, 0.95), M.iron, Mx)
    B.box((0.62, 0.05, 0.05), (0.0, 0.7, 1.15), M.iron, Mx)
    B.ball(0.07, (0.0, 0.76, 1.08), M.lantern, Mx)


def laundry(B, M, a, b, rng):
    pts = catenary(a, b, 0.35, 10)
    for p, q in zip(pts, pts[1:]):
        B.seg(p, q, 0.006, M.wire)
    for k in range(2, 9):
        if rng.random() < 0.75:
            p = pts[k]
            w, h = rng.uniform(0.35, 0.8), rng.uniform(0.4, 0.9)
            d = (pts[k + 1] - pts[k - 1]).normalized()
            rz = math.atan2(d.y, d.x)
            B.box((w, 0.02, h), (p.x, p.y, p.z - h / 2), rng.choice(M.cloth), rz=rz)


def festoon(B, M, a, b, sag, n):
    pts = catenary(a, b, sag, n)
    for p, q in zip(pts, pts[1:]):
        B.seg(p, q, 0.007, M.wire)
    for p in pts[1:-1]:
        B.ball(0.05, (p.x, p.y, p.z - 0.07), M.bulb, seg=6, rings=4)
    return pts


def church(B, M, x, y):
    """Closes the street's vista: a travertine front with a rose window, the campanile beside it."""
    st = M.stone
    B.box((10.0, 12.0, 16.0), (x - 5.0, y, 8.0), st)                              # nave front (faces +x)
    Mx = Matrix.Translation(V((x, y, 0))) @ Matrix.Rotation(math.pi / 2, 4, 'Z')   # local +y = -x (into the nave)
    B.prism([(0.0, 16.0), (10.0, 16.0), (5.0, 19.5)], -6.2, 6.2, st, st, Mx)        # pediment over the front
    B.box((12.6, 0.4, 0.35), (0.0, -0.2, 16.1), st, Mx)
    rose, _ = lib.emission_mat('RoseWindow', '#FFB866', 2.5)
    B.cyl(1.5, 0.1, (0.0, -0.05, 11.5), rose, Mx, n=16, rx=-math.pi / 2)
    B.cyl(1.75, 0.18, (0.0, -0.02, 11.5), st, Mx, n=16, rx=-math.pi / 2)
    B.box((2.4, 0.1, 4.2), (0.0, -0.04, 2.1), M.wood, Mx)                           # portal
    B.box((3.4, 0.3, 0.6), (0.0, -0.15, 4.5), st, Mx)
    for s in (-1, 1):
        for k in (2.2, 4.8):
            B.box((0.5, 0.35, 15.6), (s * k, -0.17, 7.8), st, Mx)                  # pilasters
    for k in range(4):                           # steps
        B.box((7.0, 0.5, 0.18), (0.0, -0.25 - 0.5 * (3 - k), 0.09 + 0.18 * k), st, Mx)
    # campanile to the right of the front (north), taller than everything
    tx, ty = x - 2.0, y + 9.0
    brick = lib.mat('TowerBrick', '#B8865E', rough=0.85, bump=0.3, bump_scale=18, var=0.18)
    B.box((5.0, 5.0, 26.0), (tx - 2.5, ty, 13.0), brick)
    for zc in (8.0, 16.0, 25.6):
        B.box((5.4, 5.4, 0.4), (tx - 2.5, ty, zc), st)
    B.box((4.6, 4.6, 6.0), (tx - 2.5, ty, 29.0), brick)
    dark = lib.mat('Belfry', '#120E0C', rough=1.0)
    bell = lib.mat('Bell', '#8A6A3A', rough=0.35, metal=0.9)
    for k in range(4):
        a = k * math.pi / 2
        c, s = math.cos(a), math.sin(a)
        for j in (-0.9, 0.9):
            B.box((0.9, 0.2, 3.4) if k % 2 == 0 else (0.2, 0.9, 3.4),
                  (tx - 2.5 + c * 2.25 - s * j, ty + s * 2.25 + c * j, 28.8), dark)
    B.ball(0.55, (tx - 2.5, ty, 28.9), bell, scale=(1, 1, 1.2))
    B.box((5.2, 5.2, 0.35), (tx - 2.5, ty, 32.1), st)
    B.cyl(3.5, 4.5, (tx - 2.5, ty, 32.2), M.tiles, n=4, r2=0.05, rz=math.pi / 4)
    B.box((0.08, 0.08, 1.6), (tx - 2.5, ty, 37.2), M.iron)
    B.box((0.7, 0.08, 0.08), (tx - 2.5, ty, 37.6), M.iron)
    clock = lib.mat('ClockFace', '#F2EBDC', rough=0.5, emit='#FFE9C0', emit_strength=0.6)
    B.cyl(1.2, 0.06, (tx, ty, 21.0), clock, n=20, ry=math.pi / 2)
    B.box((0.06, 0.06, 0.9), (tx + 0.08, ty, 21.3), M.iron)
    B.box((0.06, 0.7, 0.06), (tx + 0.08, ty - 0.25, 21.0), M.iron)


# ============================================================================ light
def sky_and_light(lights):
    """Blue hour, the sunset glow at the end of the street (west), warm practical lights everywhere."""
    west = V((-1.0, 0.08, 0.04)).normalized()
    lib.world_gradient('#1C2858', '#7E7CA6', '#2B2836', strength=1.0, sun_glow=(west, '#FF9A5C', 0.45, 2.5))
    sun = lib.light('SUN', (0, 0, 50), energy=1.2, color='#FF9A60', size=2.0, name='LowSun')
    sun.rotation_euler = (-west + V((0, 0, 0.06))).to_track_quat('-Z', 'Y').to_euler()
    sky = lib.light('SUN', (0, 0, 60), energy=0.35, color='#8FA4DC', size=20.0, name='SkyFill', shadow=False)
    sky.rotation_euler = (math.radians(25), 0, math.radians(200))
    for p, e in lights:                          # real lights only near the square, shadows only close by
        if p.x < -36.0:
            continue
        lt = lib.light('POINT', tuple(p), energy=e, color='#FFB467', size=0.12, name='Lantern',
                       shadow=(V((p.x, p.y)) - V((0.0, -4.0))).length < 16.0)


def build_town(coll, rng, font, cam_zone):
    """Everything but the sign and the camera. Returns the terrace sitters' seats and a list of walkers' paths."""
    M = Mats()
    M.jet = lib.mat('Jet', '#CFE6F0', rough=0.05, alpha=0.35)
    lights = []
    ground = lib.plane((260, 140), (-50, -5, 0), cobble_mat(), name='Cobbles', coll=coll)
    B = Batch('Town')                            # houses
    D = Batch('TownDetail')                      # small things: no shadows needed from most
    # north side: the café house in the middle, the row continues east to the corner and west down the street
    Mc = Matrix.Identity(4)
    house(B, Mc, M, -5.5, 5.5, 4, rng, ground='none', gf=GF, lit_p=0.5, bal_p=0.3, lights=lights, M_world=Mc,
          skip_floor1=lambda x: True, col=0, flowers_p=0.8)
    for x in (-4.25, 4.25):                      # two big lanterns either side of the sign
        lantern(B, None, M, x, 5.55, lights, Matrix.Identity(4), energy=70.0)
    row(B, M, (0, 0, 0), 0.0, 5.5, 14.0, rng, lights, ground='shop', floors=(3, 4), shop_p=1.0)
    rng_w = random.Random(5)
    row(B, M, (0, 0, 0), 0.0, -76.0, -5.5, rng_w, lights, floors=(3, 4), widths=(5.0, 7.5), shop_p=0.35)
    # south side of the street (faces +y, i.e. heading pi: its local +x runs to -x)
    row(B, M, (-11.0, -7.0, 0), math.pi, 0.0, 65.0, random.Random(9), lights, floors=(3, 4), widths=(5.0, 7.5),
        shop_p=0.3)
    # the square's west side (faces +x), south side (faces +y), east side (faces -x) with a lane to the east
    row(B, M, (-11.0, -16.0, 0), math.pi / 2, 0.0, 9.0, random.Random(12), lights, floors=(3, 4))
    row(B, M, (14.0, -16.0, 0), math.pi, 0.0, 25.0, random.Random(14), lights, floors=(3, 4), shop_p=0.4)
    row(B, M, (14.0, 0.0, 0), -math.pi / 2, 0.0, 16.0, random.Random(16), lights, floors=(3, 4),
        skip=lambda a, b: a < 9.5 and b > 6.5)
    church(B, M, -76.0, -3.5)
    sitters = trattoria(D, M, coll, rng, lights, font)
    fountain(D, M, -5.5, -9.5)
    plane_tree(D, M, -8.6, -13.2, rng)
    lamp_post(D, M, -8.6, -4.6, lights)
    for i, (x, y, rz, c) in enumerate(((-17.0, -6.1, 0.15, '#9CCFB8'), (-23.5, -0.9, math.pi + 0.1, '#C8322C'),
                                       (-34.0, -6.0, -0.1, '#F1E3C2'), (10.5, -1.0, math.pi / 2 + 0.2, '#7FB3D5'))):
        vespa(D, M, x, y, rz, c)
    for k in range(8):                           # stone bollards along the square's west edge
        D.cyl(0.16, 0.7, (-10.6, -7.6 - k * 1.1, 0.0), M.stone, n=8, r2=0.12)
    # garlands across the street, zig-zag, and over the terrace to a pole
    for i, x in enumerate((-13.5, -18.5, -24.0, -30.0, -37.0, -45.0, -54.0, -64.0)):
        festoon(D, M, (x, -0.25, 5.2 + 0.2 * (i % 2)), (x - 3.0, -6.75, 5.4), 0.5, 18)
    D.cyl(0.05, 4.2, (-6.4, -6.6, 0.0), M.iron, n=6)
    for a in ((-5.3, -0.25, 4.3), (-2.0, -0.25, 4.3)):
        festoon(D, M, a, (-6.4, -6.6, 4.1), 0.45, 16)
    festoon(D, M, (-11.0, -6.9, 4.6), (-6.4, -6.6, 4.1), 0.35, 12)
    # washing lines high across the street
    for x in (-15.5, -21.0, -28.0, -41.0, -50.0):
        laundry(D, M, (x, -0.2, 8.4 + rng.random()), (x - 0.6, -6.8, 8.6 + rng.random()), rng)
    # shop signs of the street: pharmacy cross, tabacchi, bakery, ice cream
    green, _ = lib.emission_mat('PharmaGreen', '#29E05A', 9.0)
    for dx, dz, w, h in ((0, 0, 0.6, 0.18), (0, 0, 0.18, 0.6)):
        D.box((w, 0.08, h), (-14.2 + dx, -0.85, 4.4 + dz), green)
    D.box((0.05, 0.85, 0.05), (-14.2, -0.42, 4.4), M.iron)
    tab, _ = lib.emission_mat('TabacchiBlue', '#4D7BFF', 5.0)
    D.box((0.06, 0.6, 0.6), (-26.0, -6.3, 3.6), tab)
    for txt, loc, rot, col in (('FARMACIA', (-14.2, -0.06, 3.55), (math.pi / 2, 0, 0), '#F4F1E6'),
                               ('PANIFICIO', (-20.5, -6.95, 3.4), (math.pi / 2, 0, math.pi), '#F4E2B8'),
                               ('GELATERIA', (9.7, -0.06, 3.45), (math.pi / 2, 0, 0), '#FFE7F0'),
                               ('T', (-26.0, -6.62, 3.6), (math.pi / 2, 0, math.pi), '#FFFFFF')):
        m, _ = lib.emission_mat('SignTxt' + txt, col, 2.5)
        t = lib.text_obj(txt, size=0.34 if txt != 'T' else 0.42, loc=loc, rot=rot, mat_=m, font=font, extrude=0.01,
                         name='ShopSign', coll=coll)
    B.build(coll)
    D.build(coll)
    sky_and_light(lights)
    return sitters, M


def people(coll, rng, sitters, dur, fps):
    """Sitters at the tables, walkers in the street and across the square, a couple at the fountain, a waiter."""
    for k, (x, y, hd) in enumerate(sitters):
        p = P2.person((x, y, 0.0), hd, height=rng.uniform(0.95, 1.04), rng=rng, coll=coll, name=f'Sitter{k}')
        P2.sit(p, rng)
    walks = [((-48.0, -2.2), (-12.0, -1.6), 0.0), ((-13.0, -5.2), (-46.0, -5.6), 0.0), ((-30.0, -3.8), (-60.0, -4.0), 0.0),
             ((-60.0, -2.8), (-26.0, -2.6), 0.0), ((-9.5, -13.5), (8.0, -14.0), 0.0), ((-38.0, -1.2), (-20.0, -1.0), 0.0),
             ((-9.0, -7.6), (6.0, -7.8), 0.0)]
    for k, (a, b, t0) in enumerate(walks):
        h = rng.uniform(0.93, 1.05)
        sp = rng.uniform(1.0, 1.35)
        p = P2.person((a[0], a[1], 0.0), 0, height=h, rng=rng, coll=coll, bag=rng.random() < 0.3, name=f'Walker{k}')
        P2.walk(p, speed=sp, phase=rng.random(), height=h, fps=fps)
        lib.move_root(p, [(a[0], a[1], 0.0), (b[0], b[1], 0.0)], t0=t0, speed=sp)
    for k, (x, y, hd) in enumerate(((-7.6, -8.3, -2.2), (-7.0, -7.6, 2.5), (-0.6, -1.1, 0.0))):
        p = P2.person((x, y, 0.0), hd, height=rng.uniform(0.95, 1.05), rng=rng, coll=coll, name=f'Stander{k}')
        P2.stand(p, rng)
    pc.birds(coll, rng, 7, (-5.0, -9.0, 1.3), (1.2, 2.2, 1.1), dur + 0.5, spread=(1.2, 1.0, 0.4), size=0.2,
             col='#6E7178', name='Pigeon')


def table_still_life(coll, at, rng):
    """The foreground table at the camera: espresso cup on a saucer, a cornetto on a plate, sugar, a little vase."""
    x, y = at
    marble = lib.mat('Marble', '#ECE7DD', rough=0.25, var=0.08, var_scale=12)
    iron = lib.mat('Iron', '#1E1F21', rough=0.45, metal=0.8)
    lib.cyl(0.4, 0.035, (x, y, 0.74), marble, verts=48, bevel=0.01, name='FgTable', coll=coll, origin='bottom')
    lib.cyl(0.03, 0.72, (x, y, 0.0), iron, verts=12, name='FgTableLeg', coll=coll, origin='bottom')
    cup = lib.mat('CupB', '#F7F4EE', rough=0.25)
    crema = lib.mat('Crema', '#9A6236', rough=0.3, var=0.2, var_scale=40)
    lib.cyl(0.075, 0.008, (x + 0.05, y - 0.05, 0.775), cup, verts=40, bevel=0.003, name='Saucer', coll=coll,
            origin='bottom')
    lib.cyl(0.037, 0.055, (x + 0.05, y - 0.05, 0.783), cup, verts=40, r2=0.043, bevel=0.003, name='Espresso', coll=coll,
            origin='bottom')
    lib.cyl(0.038, 0.002, (x + 0.05, y - 0.05, 0.838), crema, verts=40, name='EspressoCrema', coll=coll, origin='bottom')
    h = lib.cyl(0.018, 0.012, (x + 0.095, y - 0.05, 0.815), cup, verts=16, rot=(math.pi / 2, 0, 0), name='CupHandle',
                coll=coll)
    plate = lib.mat('PlateB', '#FBF9F4', rough=0.2)
    lib.cyl(0.11, 0.012, (x - 0.12, y + 0.06, 0.775), plate, verts=48, bevel=0.004, name='Plate', coll=coll,
            origin='bottom')
    pastry = lib.mat('Cornetto', '#C8843E', rough=0.55, var=0.25, var_scale=30)
    for k in range(7):                           # a crescent of puffs
        a = math.pi * (0.15 + 0.7 * k / 6)
        r = 0.028 + 0.012 * math.sin(math.pi * k / 6)
        lib.sphere(r, (x - 0.12 + 0.06 * math.cos(a), y + 0.06 + 0.06 * math.sin(a) - 0.03, 0.79), pastry, 16, 10,
                   scale=(1.0, 1.0, 0.75), name='Cornetto', coll=coll)
    for ob in [o for o in coll.objects if o.name.startswith('Cornetto')]:
        ob.location.z = 0.787 + 0.02
    sugar = lib.mat('SugarPack', '#E9D9B8', rough=0.8)
    lib.box((0.05, 0.03, 0.006), (x + 0.15, y + 0.04, 0.778), sugar, rot=(0, 0, 0.4), bevel=0.001, name='Sugar',
            coll=coll)
    glass = lib.mat('VaseGlass', '#BFD8D8', rough=0.05, alpha=0.4)
    lib.cyl(0.025, 0.12, (x - 0.02, y + 0.2, 0.775), glass, verts=20, name='Vase', coll=coll, origin='bottom')
    stem = lib.mat('Stem', '#3E6B35', rough=0.6)
    lib.cyl(0.003, 0.16, (x - 0.02, y + 0.2, 0.83), stem, verts=6, name='Stem', coll=coll, origin='bottom')
    lib.sphere(0.03, (x - 0.02, y + 0.2, 0.995), lib.mat('Rose', '#C8213A', rough=0.5), 14, 8, name='Rose', coll=coll)


def scene(coll, rng, font, shot, fps):
    """Set API for zastavka._build_set (see there)."""
    dur = shot['dur']
    sitters, _ = build_town(coll, rng, font, None)
    people(coll, random.Random(23), sitters, dur, fps)
    fg = (7.78, -5.78)                           # the table in front of the lens
    table_still_life(coll, fg, rng)
    cup = V((fg[0] + 0.05, fg[1] - 0.05, 0.82))

    def cam(zc):
        P = [(0.0, V((8.6, -6.3, 1.0))), (2.8, V((7.0, -7.6, 2.6))), (4.8, V((3.0, -10.3, zc - 0.8))),
             (6.0, V((0.0, -9.3, zc))), (dur, V((0.0, -8.9, zc)))]
        T = [(0.0, V((-3.1, -3.8, 3.0))), (1.3, V((-1.8, -2.6, 4.2))), (2.8, V((-0.8, -1.0, 5.2))),
             (4.8, V((0.2, 0.0, zc - 0.1))), (6.0, V((0.0, 0.0, zc))), (dur, V((0.0, 0.0, zc)))]
        L = [(0.0, V((20.0, 0, 0))), (1.0, V((20.0, 0, 0))), (2.8, V((30.0, 0, 0))), (4.8, V((30.0, 0, 0))),
             (6.0, V((34.0, 0, 0))), (dur, V((34.0, 0, 0)))]
        return P, T, L

    def focus(zc):                               # rack focus: the cup, then the sign
        sp = V((0.0, -0.45, zc))
        return [(0.0, cup), (0.4, cup), (1.05, sp), (dur, sp)]

    return dict(scale=0.6, zb=GF + 1.0, y_face=-0.45, mount='wall', cam=cam, focus=focus,
                fstop=((0.0, 1.4), (0.4, 1.4), (1.1, 2.8), (4.8, 2.8), (6.0, 2.0)), glow=0.12, bloom=(0.3, 1.1, 6),
                fill=0.12, exposure=0.5)
