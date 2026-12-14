"""Неоновый переулок для заставки игрового канала (14.12.2026: своя локация под каждую тематику).

Ночь после дождя: мокрый асфальт с лужами отражает вывески, узкая улица (y -9..0) между домами в 4–7 этажей.
На стенах вертикальные неоновые вывески, кондиционеры, кабели поперёк улицы, бумажные фонарики, автоматы с
напитками, пар из люка, прохожие с зонтами. Клуб GAME ZONE: фасад y=0, x -6..6, вход в голубой неоновой рамке,
в окнах игровые автоматы, розовая подсветка под вывеской. Всё из кода. Оси: +y внутрь фасада клуба, z вверх.
"""
import math
import random

import bpy
from mathutils import Matrix, Vector as V

import lib
import people2 as P2
from borgo import Batch, catenary

NEONS = ['#36D6FF', '#FF4FD8', '#FFB23A', '#7CFF6B', '#FF4040', '#B57CFF', '#FFFFFF']
WORDS = ['BAR', '24H', 'PIXEL', 'RAMEN', 'КИБЕР', 'HOTEL', 'KARAOKE', 'СУШИ', 'RETRO', 'VR', 'NOODLE', 'LEVEL', 'CLUB',
         'АПТЕКА', 'ФОТО', 'TATTOO']


def _em(name, col, s):
    return lib.emission_mat(name, col, s)[0]


class Mats:
    def __init__(self):
        self.walls = [lib.mat(f'AlleyWall{i}', c, rough=0.8, bump=0.2, bump_scale=8, var=0.25, var_scale=1.2)
                      for i, c in enumerate(('#55575C', '#6E655A', '#4A4038', '#7D766A', '#3E4247', '#5F5048'))]
        self.tile = lib.mat('ClubTile', '#15161B', rough=0.25, spec=0.8, bump=0.15, bump_scale=30)
        self.glass = lib.mat('AlleyGlass', '#0E1116', rough=0.06, spec=0.9)
        self.lit = [_em(f'AlleyWin{i}', c, s) for i, (c, s) in
                    enumerate((('#FFB070', 0.9), ('#8FB0F0', 0.7), ('#E07AC0', 0.8), ('#FFD9A0', 1.2),
                              ('#7FE0D0', 0.6), ('#FF8A60', 0.7)))]
        self.blind = lib.mat('Blind', '#1A1B20', rough=0.7)
        self.lit_club = [_em(f'ClubWin{i}', c, st) for i, (c, st) in          # the facade right above the sign
                         enumerate((('#FFB070', 0.28), ('#8FB0F0', 0.22), ('#7FE0D0', 0.2), ('#FF8A60', 0.24)))]
        self.curtain = lib.mat('Curtain', '#3A2230', rough=0.9, emit='#FF9A70', emit_strength=0.08)
        self.lit_up = [_em(f'AlleyWinUp{i}', c, st) for i, (c, st) in        # upper floors: dimmer than shopfronts
                       enumerate((('#FFB070', 0.5), ('#8FB0F0', 0.4), ('#E07AC0', 0.45), ('#FFD9A0', 0.65),
                                  ('#7FE0D0', 0.35), ('#FF8A60', 0.4)))]
        self.frame = lib.mat('AlleyFrame', '#2A2C30', rough=0.5, metal=0.5)
        self.ac = lib.mat('ACUnit', '#B9BAB5', rough=0.5, bump=0.2, bump_scale=40)
        self.dark = lib.mat('AlleyDark', '#0C0C0E', rough=0.6)
        self.iron = lib.mat('AlleyIron', '#1B1C1F', rough=0.45, metal=0.8)
        self.cable = lib.mat('Cable', '#0A0A0A', rough=0.5)
        self.shutter = lib.mat('RollShutter', '#6B6E72', rough=0.45, metal=0.6, bump=0.6, bump_scale=6)
        self.pipe = lib.mat('AlleyPipe', '#4C4F52', rough=0.5, metal=0.5)
        self.neon = {c: _em('AlleyNeon' + c, c, 7.0) for c in NEONS}
        self.board = lib.mat('SignBoardBack', '#101114', rough=0.5)
        self.paper = _em('PaperLantern', '#FF5A2A', 4.5)
        self.curb = lib.mat('Curb', '#5E5F60', rough=0.85, bump=0.3, bump_scale=10)
        self.paint = lib.mat('RoadPaint', '#CFCFC8', rough=0.5)


def wet_asphalt():
    """Dark asphalt after rain: puddles (mirror-smooth) where a noise is low, rough grain elsewhere."""
    m = bpy.data.materials.new('WetAsphalt')
    m.use_nodes = True
    nt = m.node_tree
    p = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord')
    nz = nt.nodes.new('ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value = 0.18
    nz.inputs['Detail'].default_value = 3.0
    nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    pud = nt.nodes.new('ShaderNodeMapRange')
    pud.inputs['From Min'].default_value = 0.45
    pud.inputs['From Max'].default_value = 0.52
    nt.links.new(nz.outputs['Fac'], pud.inputs['Value'])          # 0 = puddle, 1 = wet asphalt
    rough = nt.nodes.new('ShaderNodeMapRange')
    rough.inputs['To Min'].default_value = 0.02
    rough.inputs['To Max'].default_value = 0.38
    nt.links.new(pud.outputs['Result'], rough.inputs['Value'])
    nt.links.new(rough.outputs['Result'], p.inputs['Roughness'])
    grain = nt.nodes.new('ShaderNodeTexNoise')
    grain.inputs['Scale'].default_value = 60.0
    nt.links.new(tc.outputs['Object'], grain.inputs['Vector'])
    col = nt.nodes.new('ShaderNodeValToRGB')
    col.color_ramp.elements[0].color = lib.C('#0B0B0D')
    col.color_ramp.elements[1].color = lib.C('#2A2A2D')
    nt.links.new(grain.outputs['Fac'], col.inputs['Fac'])
    mix = nt.nodes.new('ShaderNodeMix')
    mix.data_type = 'RGBA'
    mix.inputs['A'].default_value = lib.C('#060607')
    nt.links.new(pud.outputs['Result'], mix.inputs['Factor'])
    nt.links.new(col.outputs['Color'], mix.inputs['B'])
    nt.links.new(mix.outputs['Result'], p.inputs['Base Color'])
    b = nt.nodes.new('ShaderNodeBump')
    b.inputs['Strength'].default_value = 0.25
    b.inputs['Distance'].default_value = 0.01
    gm = nt.nodes.new('ShaderNodeMath')
    gm.operation = 'MULTIPLY'
    nt.links.new(grain.outputs['Fac'], gm.inputs[0])
    nt.links.new(pud.outputs['Result'], gm.inputs[1])
    nt.links.new(gm.outputs[0], b.inputs['Height'])
    nt.links.new(b.outputs['Normal'], p.inputs['Normal'])
    try:
        p.inputs['Specular IOR Level'].default_value = 0.8
    except Exception:
        pass
    return m


def vsign(B, M, coll, font, Mx, x, z, rng, h=None, word=None, lights=None, light_p=0.3):
    """Vertical neon sign board sticking out of the wall (seen from along the street), letters on both faces."""
    word = word or rng.choice(WORDS)
    n = len(word)
    h = h or max(1.6, 0.5 * n + 0.4)
    col = rng.choice(NEONS[:6])
    B.box((0.16, 0.7, h), (x, -0.55, z + h / 2), M.board, Mx)
    B.box((0.18, 0.74, 0.05), (x, -0.55, z + h), M.neon[col], Mx)
    B.box((0.18, 0.74, 0.05), (x, -0.55, z), M.neon[col], Mx)
    for dz in (0.3, h - 0.3):
        B.box((0.06, 0.25, 0.06), (x, -0.12, z + dz), M.iron, Mx)
    tm = M.neon.get('T' + col) or _em('AlleyLetter' + col, col, 9.0)
    M.neon['T' + col] = tm
    for side in (-1, 1):
        for k, ch in enumerate(word):
            p = Mx @ V((x + side * 0.09, -0.55, z + h - 0.45 - k * (h - 0.4) / n))
            rot = (math.pi / 2, 0, (Mx.to_euler().z + side * math.pi / 2))
            lib.text_obj(ch, size=0.36, loc=tuple(p), rot=rot, mat_=tm, font=font, extrude=0.008, name='VSignTxt',
                         coll=coll)
    if lights is not None and rng.random() < light_p:
        lights.append((Mx @ V((x, -1.2, z + h / 2)), col, 60.0))


def ac_unit(B, M, Mx, x, z):
    Mx = Mx or Matrix.Identity(4)
    B.box((0.82, 0.32, 0.56), (x, -0.18, z), M.ac, Mx)
    B.cyl(0.2, 0.02, (x - 0.12, -0.345, z), M.dark, Mx, n=14, rx=math.pi / 2)
    B.box((0.25, 0.3, 0.04), (x, -0.15, z - 0.3), M.iron, Mx)
    B.seg(Mx @ V((x + 0.35, -0.2, z - 0.28)), Mx @ V((x + 0.35, -0.05, 0.4)), 0.012, M.pipe)


def tower(B, M, coll, font, Mx, x0, x1, floors, rng, lights, gf=4.2, fh=3.15, depth=12.0, shop=True):
    w = x1 - x0
    xc = (x0 + x1) / 2
    H = gf + fh * (floors - 1)
    wall = rng.choice(M.walls)
    B.box((w, depth, H), (xc, depth / 2, H / 2), wall, Mx)
    B.box((w + 0.1, 0.3, 0.4), (xc, -0.1, H - 0.2), M.frame, Mx)                       # parapet cap
    for k in range(rng.randint(0, 2)):                                                 # rooftop water tanks / boxes
        B.box((1.6, 1.6, 1.4), (x0 + 1 + rng.random() * max(0.1, w - 2), depth * 0.5, H + 0.7), M.ac, Mx)
    n = max(1, int(w / 1.9))
    xs = [x0 + w * (i + 0.5) / n for i in range(n)]
    for k in range(1, floors):
        z = gf + fh * (k - 1) + 0.9
        for x in xs:
            lit = rng.random() < 0.45
            B.box((1.15, 0.04, 1.45), (x, -0.01, z + 0.72), rng.choice(M.lit_up) if lit else M.glass, Mx)
            B.box((1.3, 0.1, 0.08), (x, -0.05, z), M.frame, Mx)
            B.box((1.3, 0.1, 0.08), (x, -0.05, z + 1.48), M.frame, Mx)
            if lit and rng.random() < 0.5:                                             # blinds half down
                B.box((1.15, 0.02, 0.6), (x, -0.03, z + 1.15), M.ac, Mx)
            r = rng.random()
            if r < 0.3:
                ac_unit(B, M, Mx, x + rng.uniform(-0.3, 0.3), z - 0.5)
            elif r < 0.42:                                                             # small balcony cage
                B.box((1.5, 0.7, 0.08), (x, -0.35, z - 0.05), M.iron, Mx)
                for j in range(9):
                    B.box((0.02, 0.02, 1.0), (x - 0.72 + j * 0.18, -0.69, z + 0.45), M.iron, Mx)
                B.box((1.5, 0.03, 0.03), (x, -0.69, z + 0.95), M.iron, Mx)
    B.cyl(0.06, H, (x1 - 0.2, -0.12, 0.0), M.pipe, Mx, n=6)
    for k in range(rng.randint(1, 2)):                                                 # vertical neon signs
        vsign(B, M, coll, font, Mx, x0 + 0.6 + rng.random() * max(0.1, w - 1.2), gf + 0.4 + rng.random() * 3.0, rng,
              lights=lights)
    if not shop:
        return H
    # ground floor: a lit shop front with a sign box, or a closed rolling shutter
    if rng.random() < 0.7:
        col = rng.choice(NEONS)
        B.box((w - 1.2, 0.04, 2.6), (xc, -0.01, 1.6), rng.choice(M.lit), Mx)
        B.box((w - 1.0, 0.12, 0.1), (xc, -0.06, 2.95), M.frame, Mx)
        B.box((w - 1.0, 0.45, 0.8), (xc, -0.25, 3.5), M.board, Mx)
        B.box((w - 1.0, 0.05, 0.05), (xc, -0.49, 3.12), M.neon[col], Mx)
        word = rng.choice(WORDS)
        p = Mx @ V((xc, -0.49, 3.5))
        lib.text_obj(word, size=0.42, loc=tuple(p), rot=(math.pi / 2, 0, Mx.to_euler().z), mat_=_em('ShopTxt' + col, col, 6.0),
                     font=font, extrude=0.01, name='ShopTxt', coll=coll)
        if rng.random() < 0.5:
            lights.append((Mx @ V((xc, -1.4, 3.0)), col, 45.0))
    else:
        B.box((w - 1.0, 0.1, 3.1), (xc, -0.05, 1.55), M.shutter, Mx)
        B.box((w - 0.8, 0.4, 0.45), (xc, -0.2, 3.3), M.shutter, Mx)


def street_row(B, M, coll, font, origin, heading, x_from, x_to, rng, lights, skip=None):
    Mx = Matrix.Translation(V(origin)) @ Matrix.Rotation(heading, 4, 'Z')
    x = x_from
    while x < x_to - 1.0:
        w = min(rng.uniform(5.0, 8.5), x_to - x)
        if x_to - (x + w) < 3.0:
            w = x_to - x
        if not (skip and skip(x, x + w)):
            tower(B, M, coll, font, Mx, x, x + w, rng.randint(4, 7), rng, lights)
        x += w
    return Mx


def vending(B, M, x, y, rz, rng):
    Mx = Matrix.Translation(V((x, y, 0))) @ Matrix.Rotation(rz, 4, 'Z')
    body = lib.mat('Vend' + str(rng.randint(0, 2)), rng.choice(('#C8202A', '#E8E8E8', '#1E5AA8')), rough=0.35)
    B.box((1.0, 0.8, 1.85), (0, 0.4, 0.925), body, Mx)
    B.box((0.86, 0.04, 1.05), (0, -0.01, 1.2), _em('VendLight', '#EAF4FF', 3.0), Mx)
    cols = [lib.mat(f'Can{i}', c, rough=0.3) for i, c in enumerate(('#D7263D', '#1E88E5', '#43A047', '#FDD835', '#FB8C00'))]
    for r in range(4):
        for c in range(6):
            B.box((0.08, 0.04, 0.16), (-0.33 + c * 0.13, -0.04, 0.82 + r * 0.25), rng.choice(cols), Mx)
    B.box((0.5, 0.06, 0.18), (0, -0.03, 0.35), M.dark, Mx)


def steam(coll, at, dur, rng, n=12):
    """Soft puffs out of a manhole: rise, grow and fade (keys may start before frame 1: the shot opens mid-flow)."""
    fps = lib.FPS
    for i in range(n):
        t0 = -1.5 + i * (dur + 1.5) / n
        m = lib.mat(f'Steam{i}', '#C9CCD6', rough=1.0, alpha=0.3)
        bsdf = m.node_tree.nodes['Principled BSDF']
        ob = lib.sphere(0.5, (at[0], at[1], 0.2), m, 12, 8, name='Steam', coll=coll)
        ob.visible_shadow = False
        dx, dy = rng.uniform(-0.2, 0.2), rng.uniform(-0.2, 0.2)
        for t, z, sc, a in ((t0, 0.15, 0.25, 0.0), (t0 + 0.6, 0.7, 0.6, 0.28), (t0 + 2.6, 2.6, 1.4, 0.12),
                            (t0 + 3.6, 3.4, 1.8, 0.0)):
            f = 1 + int(round(t * fps))
            ob.location = (at[0] + dx + 0.3 * (z / 3.4), at[1] + dy, z)
            ob.scale = (sc, sc, sc * 0.8)
            ob.keyframe_insert('location', frame=f)
            ob.keyframe_insert('scale', frame=f)
            bsdf.inputs['Alpha'].default_value = a
            bsdf.inputs['Alpha'].keyframe_insert('default_value', frame=f)


def club(B, M, coll, font, rng, lights):
    """GAME ZONE: black glossy tiles, cyan neon door frame, arcade cabinets glowing in the windows, pink strip."""
    GF = 4.4
    B.box((12.0, 12.0, 14.0), (0.0, 6.0, 7.0), M.walls[4])
    B.box((12.0, 0.06, 7.6), (0.0, -0.03, 3.8), M.tile)
    for k in range(3):                                                                 # upper windows, blue light
        z = 8.0 + k * 3.1
        for x in (-4.2, -1.4, 1.4, 4.2):
            lit = rng.random() < 0.55
            B.box((1.6, 0.04, 1.6), (x, -0.05, z), rng.choice(M.lit_club) if lit else M.glass)
            r2 = random.Random(int(x * 100 + z * 7))                                     # own rng: the sign keeps its timing
            for dx, dz, w_, h_ in ((0, 0.82, 1.76, 0.1), (-0.84, 0, 0.1, 1.74), (0.84, 0, 0.1, 1.74),
                                   (0, 0.25, 1.6, 0.06), (0, 0, 0.06, 1.6)):              # frame, transom and mullion
                B.box((w_, 0.1, h_), (x + dx, -0.1, z + dz), M.frame)
            if lit:                                                                  # half-drawn blinds or curtains
                drop = rng.uniform(0.3, 1.1)
                if r2.random() < 0.5:
                    for j in range(int(drop / 0.11)):
                        B.box((1.6, 0.03, 0.06), (x, -0.08, z + 0.78 - j * 0.11), M.blind)
                else:
                    for sx in (-1, 1):
                        B.box((r2.uniform(0.3, 0.45), 0.03, 1.56), (x + sx * 0.6, -0.08, z), M.curtain)
                if r2.random() < 0.4:                                                # a plant on the sill
                    B.box((0.22, 0.2, 0.18), (x + r2.uniform(-0.5, 0.5), -0.12, z - 0.7), M.frame)
            B.box((1.76, 0.12, 0.08), (x, -0.08, z - 0.84), M.frame)
            if rng.random() < 0.35:
                ac_unit(B, M, None, x + 0.4, z - 1.2)
    cyan, pink, purple = M.neon['#36D6FF'], M.neon['#FF4FD8'], M.neon['#B57CFF']
    inside = _em('ClubInside', '#5A2FD8', 2.2)
    B.box((2.0, 0.04, 2.8), (0.0, -0.065, 1.4), lib.mat('ClubDoorGlass', '#121428', rough=0.05, spec=0.9))
    B.box((0.04, 0.05, 2.7), (0.0, -0.09, 1.35), M.frame)
    for x0, x1 in ((-1.1, -1.0), (1.0, 1.1)):
        B.box((x1 - x0, 0.06, 3.0), ((x0 + x1) / 2, -0.1, 1.5), cyan)
    B.box((2.2, 0.06, 0.1), (0.0, -0.1, 3.0), cyan)
    for xs in (-3.5, 3.5):
        B.box((3.6, 0.04, 2.8), (xs, -0.065, 2.0), inside)
        for k in range(4):                                                             # arcade cabinets
            cx = xs - 1.35 + k * 0.9
            B.box((0.7, 0.05, 1.8), (cx, -0.09, 1.5), M.dark)
            B.box((0.5, 0.03, 0.42), (cx, -0.12, 1.9), _em(f'Screen{k}', rng.choice(NEONS[:6]), 5.0))
            B.box((0.6, 0.03, 0.15), (cx, -0.12, 2.35), _em(f'Marquee{k}', rng.choice(NEONS[:6]), 7.0))
        B.box((3.8, 0.1, 0.1), (xs, -0.1, 0.55), M.frame)
        B.box((3.8, 0.1, 0.1), (xs, -0.1, 3.45), M.frame)
    B.box((12.0, 0.08, 0.07), (0.0, -0.12, GF - 0.05), pink)                           # pink strip under the sign
    B.box((12.0, 0.25, 0.12), (0.0, -0.15, GF - 0.18), M.frame)
    for txt, x, z, col in (('PC · PS5 · VR', -3.5, 3.15, '#36D6FF'), ('24/7', 3.5, 3.15, '#FF4FD8')):
        lib.text_obj(txt, size=0.24, loc=(x, -0.12, z), rot=(math.pi / 2, 0, 0), mat_=_em('ClubTxt' + col, col, 8.0),
                     font=font, extrude=0.008, name='ClubTxt', coll=coll)
    lights += [(V((0.0, -1.2, 2.6)), '#36D6FF', 90.0), (V((-3.5, -1.5, 2.2)), '#7A4CFF', 70.0),
               (V((3.5, -1.5, 2.2)), '#7A4CFF', 70.0), (V((0.0, -0.8, GF - 0.3)), '#FF4FD8', 60.0)]
    return GF


def scene(coll, rng, font, shot, fps):
    dur = shot['dur']
    M = Mats()
    font_g = font.replace('Montserrat-SemiBold.ttf', 'Audiowide-Regular.ttf')
    lights = []
    road = lib.plane((260, 9.0), (-10, -4.5, 0.0), wet_asphalt(), name='WetRoad', coll=coll)
    B = Batch('Alley')
    D = Batch('AlleyDetail')
    for y0, y1 in ((-9.0, -7.9), (-1.1, 0.0)):                                         # sidewalks and curbs
        D.box((260, y1 - y0, 0.12), (-10, (y0 + y1) / 2, 0.06), M.curb)
    for y in (-7.6, -1.4):                                                             # painted edge lines
        D.box((260, 0.12, 0.005), (-10, y, 0.003), M.paint)
    for x in range(-60, 45, 6):                                                        # dashed centre
        D.box((3.0, 0.12, 0.005), (x, -4.5, 0.003), M.paint)
    GF = club(B, M, coll, font_g, rng, lights)
    street_row(B, M, coll, font, (0, 0, 0), 0.0, -75.0, -6.0, random.Random(31), lights)
    street_row(B, M, coll, font, (0, 0, 0), 0.0, 6.0, 48.0, random.Random(32), lights)
    street_row(B, M, coll, font, (48.0, -9.0, 0), math.pi, 0.0, 123.0, random.Random(33), lights)
    # the street's far end: a big lit screen on a building across
    Me = Matrix.Translation(V((-76.0, -4.5, 0))) @ Matrix.Rotation(math.pi / 2, 4, 'Z')
    tower(B, M, coll, font, Me, -9.0, 9.0, 9, random.Random(34), lights)
    B.box((10.0, 0.1, 6.0), (-75.7, -4.5, 16.0), _em('BigScreen', '#5B7CFF', 3.0), rz=math.pi / 2)
    # cables over the street, paper lanterns on one of them
    r2 = random.Random(35)
    for x in range(-58, 40, 5):
        a = V((x + r2.uniform(-1, 1), -0.2, r2.uniform(5.5, 9.5)))
        b = V((x + r2.uniform(-2.5, 2.5), -8.8, r2.uniform(5.5, 9.5)))
        pts = catenary(a, b, r2.uniform(0.3, 0.9), 10)
        for p, q in zip(pts, pts[1:]):
            D.seg(p, q, 0.012, M.cable)
    for xl in (-14.0, 13.0):
        pts = catenary((xl, -0.3, 5.4), (xl - 1.0, -8.7, 5.4), 0.7, 12)
        for p, q in zip(pts, pts[1:]):
            D.seg(p, q, 0.01, M.cable)
        for p in pts[1:-1]:
            D.ball(0.22, (p.x, p.y, p.z - 0.35), M.paper, scale=(1, 1, 1.3), seg=10, rings=7)
            D.cyl(0.12, 0.06, (p.x, p.y, p.z - 0.1), M.dark, n=8)
        lights.append((V((xl - 0.5, -4.5, 4.6)), '#FF6A30', 80.0))
    # street furniture
    for x, y, rz in ((8.6, -8.3, math.pi), (9.7, -8.3, math.pi), (-9.0, -0.7, 0.0)):
        vending(D, M, x, y, rz, rng)
        lights.append((V((x, y + (0.9 if rz else -0.9), 1.2)), '#DDEBFF', 35.0))
    bag = lib.mat('TrashBag', '#0A0A0B', rough=0.15, spec=0.9)
    for x, y in ((11.5, -8.5), (11.9, -8.2), (-7.6, -0.6), (-20.0, -8.4), (-20.5, -8.5)):
        D.ball(0.38, (x, y, 0.3), bag, scale=(1, 1, 0.8), seg=10, rings=7)
    D.cyl(0.35, 0.03, (4.5, -4.8, 0.0), M.iron, n=20)
    steam(coll, (4.5, -4.8), dur, rng)
    B.build(coll)
    D.build(coll)
    # people: walkers along the street, some under umbrellas
    rp = random.Random(37)
    umb_cols = ['#1A1A1C', '#E8E8EA', '#C8202A', '#2C5BA8']
    for k, (a, b) in enumerate((((-40.0, -2.0), (-8.0, -2.2)), ((-6.0, -6.8), (-40.0, -6.6)), ((-25.0, -3.5), (-55.0, -3.2)),
                                ((-55.0, -5.6), (-25.0, -5.8)), ((-3.0, -8.4), (14.0, -8.4)), ((-30.0, -1.0), (-12.0, -1.0)))):
        h = rp.uniform(0.93, 1.05)
        sp = rp.uniform(1.0, 1.35)
        zz = 0.12 if (a[1] < -7.9 or a[1] > -1.1) else 0.0
        p = P2.person((a[0], a[1], zz), 0, height=h, rng=rp, coll=coll, bag=rp.random() < 0.3, name=f'Walker{k}')
        P2.walk(p, speed=sp, phase=rp.random(), height=h, fps=fps)
        lib.move_root(p, [(a[0], a[1], zz), (b[0], b[1], zz)], t0=0.0, speed=sp)
        if k % 2 == 0:
            um = lib.mat('Umbrella' + str(k), rp.choice(umb_cols), rough=0.4)
            c = lib.cyl(0.55, 0.28, (0, 0, 1.95), um, verts=10, r2=0.03, name='Umbrella', coll=coll, origin='bottom')
            st = lib.cyl(0.012, 0.75, (0.12, 0, 1.3), M.iron, verts=6, name='UmbrellaStick', coll=coll, origin='bottom')
            c.parent = st.parent = p['root']
    for k, (x, y, hd) in enumerate(((-4.6, -1.6, 0.4), (-5.2, -1.9, -2.6), (7.0, -1.4, 0.2))):
        p = P2.person((x, y, 0.0), hd, height=rp.uniform(0.95, 1.05), rng=rp, coll=coll, name=f'Stander{k}')
        P2.stand(p, rp)
    # light: night sky with a city glow, coloured practical lights
    lib.world_gradient('#04050A', '#1E1830', '#0A0A0E', strength=1.0)
    moon = lib.light('SUN', (0, 0, 50), energy=0.08, color='#8FA4DC', size=2.0, name='MoonFill', shadow=False)
    moon.rotation_euler = (math.radians(30), 0, math.radians(160))
    for p, col, e in lights:
        if p.x < -45:
            continue
        lib.light('POINT', tuple(p), energy=e, color=col, size=0.2, name='NeonLight',
                  shadow=False)

    def cam(zc):
        P = [(0.0, V((10.5, -6.9, 0.45))), (2.8, V((7.2, -7.4, 2.2))), (4.8, V((2.4, -7.9, zc - 0.6))),
             (6.0, V((0.0, -7.3, zc))), (dur, V((0.0, -7.0, zc)))]
        T = [(0.0, V((-6.0, -3.6, 2.0))), (1.3, V((-2.6, -1.6, 3.8))), (2.8, V((-0.6, -0.6, zc - 0.4))),
             (4.8, V((0.1, 0.0, zc - 0.1))), (6.0, V((0.0, 0.0, zc))), (dur, V((0.0, 0.0, zc)))]
        L = [(0.0, V((18.0, 0, 0))), (1.0, V((18.0, 0, 0))), (2.8, V((26.0, 0, 0))), (4.8, V((26.0, 0, 0))),
             (6.0, V((30.0, 0, 0))), (dur, V((30.0, 0, 0)))]
        return P, T, L

    def focus(zc):
        sp = V((0.0, -0.45, zc))
        st = V((4.5, -4.8, 1.0))
        return [(0.0, st), (0.5, st), (1.2, sp), (dur, sp)]

    return dict(scale=0.6, zb=GF + 1.0, y_face=-0.45, mount='wall', cam=cam, focus=focus,
                fstop=((0.0, 2.0), (1.2, 2.8), (4.8, 2.8), (6.0, 2.2)), glow=0.25, bloom=(0.5, 1.0, 7), fill=0.08,
                exposure=0.9)
