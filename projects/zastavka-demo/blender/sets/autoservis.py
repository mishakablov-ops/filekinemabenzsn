"""Автосервис ночью для заставки авто-канала (14.12.2026: своя локация под каждую тематику).

Промзона после дождя: кирпичный бокс автосервиса (фасад y=0, x -8..8) с тремя воротами. Средние открыты: внутри
яркие LED-панели, машина на двухстоечном подъёмнике, красные инструментальные шкафы, стенд с ключами, стеллаж шин,
механик. Крайние ворота закрыты рольставнями, на одной трафарет «77». Над воротами полоса «ДИАГНОСТИКА · РЕМОНТ ·
ШИНОМОНТАЖ», выше вывеска. Перед боксом мокрый бетон с лужами, машина клиента с открытым капотом, эвакуатор,
стопки шин, бочки, конусы, натриевый фонарь, сетчатый забор; по бокам склад из кирпича и ряд гаражей,
вдали трубы с красными огнями и дома. Всё из кода. Оси: +y внутрь бокса, z вверх.
"""
import math
import random

import bpy
from mathutils import Matrix, Vector as V

import lib
import people2 as P2
from borgo import Batch
from neon_alley import wet_asphalt, steam


def _em(name, col, s):
    return lib.emission_mat(name, col, s)[0]


def brick_mat(name='Brick', col='#7A3B2A'):
    """Brick wall: Blender's brick texture for courses and mortar, bump in the joints."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    p = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord')
    mp = nt.nodes.new('ShaderNodeMapping')
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(mp.outputs['Vector'], sep.inputs[0])
    add = nt.nodes.new('ShaderNodeMath')                    # bricks run along x and y: use x + y as the run
    add.operation = 'ADD'
    nt.links.new(sep.outputs['X'], add.inputs[0])
    nt.links.new(sep.outputs['Y'], add.inputs[1])
    comb = nt.nodes.new('ShaderNodeCombineXYZ')
    nt.links.new(add.outputs[0], comb.inputs['X'])
    nt.links.new(sep.outputs['Z'], comb.inputs['Y'])
    br = nt.nodes.new('ShaderNodeTexBrick')
    br.inputs['Scale'].default_value = 1.0
    br.inputs['Brick Width'].default_value = 0.25
    br.inputs['Row Height'].default_value = 0.075
    br.inputs['Mortar Size'].default_value = 0.012
    br.inputs['Color1'].default_value = lib.C(col)
    br.inputs['Color2'].default_value = lib.C('#5E2C20')
    br.inputs['Mortar'].default_value = lib.C('#8C857A')
    nt.links.new(comb.outputs[0], br.inputs['Vector'])
    nt.links.new(br.outputs['Color'], p.inputs['Base Color'])
    p.inputs['Roughness'].default_value = 0.85
    b = nt.nodes.new('ShaderNodeBump')
    b.inputs['Strength'].default_value = 0.6
    b.inputs['Distance'].default_value = 0.01
    nt.links.new(br.outputs['Fac'], b.inputs['Height'])
    nt.links.new(b.outputs['Normal'], p.inputs['Normal'])
    return m


class Mats:
    def __init__(self):
        self.brick = brick_mat()
        self.brick2 = brick_mat('BrickDark', '#5A3326')
        self.concrete = lib.mat('Concrete', '#8A8782', rough=0.85, bump=0.25, bump_scale=6, var=0.25, var_scale=1.5)
        self.corr = lib.mat('Corrugated', '#7D8790', rough=0.45, metal=0.7, bump=0.7, bump_scale=4)
        self.shutter = lib.mat('ServiceShutter', '#A7ABAF', rough=0.4, metal=0.7, bump=0.6, bump_scale=5)
        self.steel = lib.mat('ServiceSteel', '#2E3136', rough=0.45, metal=0.7)
        self.blue = lib.mat('LiftBlue', '#1F5FB8', rough=0.4, metal=0.3)
        self.red = lib.mat('CabinetRed', '#C21F24', rough=0.35, metal=0.3)
        self.yellow = lib.mat('SafetyYellow', '#E8B517', rough=0.5)
        self.black = lib.mat('ServiceBlack', '#111214', rough=0.5)
        self.tyre = lib.mat('TyreRubber', '#121212', rough=0.75, bump=0.4, bump_scale=60)
        self.floor = lib.mat('ShopFloor', '#5C5F63', rough=0.3, var=0.25, var_scale=2)
        self.led = _em('LEDPanel', '#F4F8FF', 9.0)
        self.glass = lib.mat('ServiceGlass', '#151A20', rough=0.06, spec=0.9)
        self.lit = _em('ServiceWin', '#FFD7A0', 2.2)
        self.sodium = _em('Sodium', '#FFA040', 12.0)
        self.white = lib.mat('PaintWhite', '#E6E6E0', rough=0.6)


def lifted_car(coll, B, M, x, y, rng):
    """Two-post lift with a car raised to waist height: posts, arms, the car, its wheels off the ground."""
    for sx in (-1.65, 1.65):
        B.box((0.32, 0.32, 3.9), (x + sx, y, 1.95), M.blue)
        B.box((0.5, 0.5, 0.08), (x + sx, y, 0.04), M.blue)
        B.box((0.36, 0.36, 0.25), (x + sx, y, 1.25), M.steel)
        for sy in (-1, 1):
            B.box((1.0, 0.12, 0.08), (x + sx * 0.7, y + sy * 0.5, 1.2), M.steel, rz=sy * sx * 0.35)
    B.box((3.6, 0.2, 0.2), (x, y, 3.95), M.blue)
    car = lib.car((x, y, 1.2), math.pi / 2, color='#C9C6C0', coll=coll, rng=rng, lights=False, name='LiftCar')
    return car


def service(B, M, coll, font, rng, lights):
    """The service building with three bays; the middle one open and lit."""
    H = 7.6
    # walls around the open bay; the bay interior is a room 8 m deep
    B.box((5.6, 12.0, H), (-5.2, 6.0, H / 2), M.brick)          # left block (bay 1 is a shutter on its face)
    B.box((5.6, 12.0, H), (5.2, 6.0, H / 2), M.brick)           # right block
    B.box((4.8, 12.0, H - 4.3), (0.0, 6.0, 4.3 + (H - 4.3) / 2), M.brick)    # over the open bay
    B.box((4.8, 0.3, 4.3), (0.0, 11.85, 2.15), M.concrete)      # back wall of the bay
    B.box((4.8, 8.0, 0.02), (0.0, 4.0, 0.01), M.floor)          # bay floor
    B.box((16.4, 0.5, 0.5), (0.0, -0.1, H - 0.25), M.concrete)  # parapet cap
    for x in (-5.2, 5.2):                                       # closed bays: rolling shutters in steel frames
        B.box((3.8, 0.08, 4.0), (x, -0.04, 2.0), M.shutter)
        B.box((4.1, 0.4, 0.5), (x, -0.2, 4.25), M.shutter)
        for s in (-1, 1):
            B.box((0.14, 0.14, 4.2), (x + s * 1.97, -0.07, 2.1), M.steel)
    for s in (-1, 1):                                           # open bay frame + hazard stripes on the posts
        B.box((0.25, 0.25, 4.3), (s * 2.42, -0.1, 2.15), M.steel)
        for k in range(8):
            B.box((0.27, 0.27, 0.25), (s * 2.42, -0.1, 0.15 + k * 0.5), M.yellow if k % 2 == 0 else M.black)
    B.box((5.0, 0.6, 0.5), (0.0, -0.05, 4.55), M.shutter)        # rolled-up shutter drum
    B.box((16.4, 0.12, 0.6), (0.0, -0.12, 5.1), M.black)        # services band
    lib.text_obj('ДИАГНОСТИКА  ·  РЕМОНТ  ·  ШИНОМОНТАЖ', size=0.3, loc=(0.0, -0.19, 5.08), rot=(math.pi / 2, 0, 0),
                 mat_=_em('BandTxt', '#F2F4F8', 3.0), font=font, extrude=0.005, name='BandTxt', coll=coll)
    lib.text_obj('77', size=1.5, loc=(-5.2, -0.09, 2.1), rot=(math.pi / 2, 0, 0), mat_=M.white, font=font, extrude=0.003,
                 name='Stencil77', coll=coll)
    # the bay inside: LED panels, lift with a car, tool cabinets, pegboard, tyre rack, a compressor
    for k in range(3):
        B.box((1.2, 0.6, 0.04), (0.0, 1.8 + k * 3.0, 4.26), M.led)
    lifted_car(coll, B, M, 0.0, 6.0, rng)
    for k in range(3):
        B.box((0.7, 0.5, 1.0), (-1.4 + k * 0.75, 11.4, 0.5), M.red)
        for j in range(4):
            B.box((0.66, 0.02, 0.02), (-1.4 + k * 0.75, 11.14, 0.2 + j * 0.22), M.steel)
    B.box((2.6, 0.05, 1.2), (0.0, 11.68, 1.9), lib.mat('Pegboard', '#5A5248', rough=0.8))
    for j in range(14):
        B.box((0.03, 0.02, rng.uniform(0.2, 0.4)), (-1.1 + j * 0.17, 11.64, 1.9), M.steel)
    for k in range(6):
        B.cyl(0.33, 0.22, (2.1, 9.0 + k * 0.45, 0.4), M.tyre, n=16, rx=math.pi / 2)
    B.cyl(0.25, 0.9, (-2.0, 9.6, 0.0), M.red, n=12)
    B.cyl(0.05, 1.4, (-2.0, 9.6, 0.9), M.black, n=6)
    lights += [(V((0.0, 3.0, 4.0)), '#F4F8FF', 700.0), (V((0.0, 8.0, 4.0)), '#F4F8FF', 500.0)]
    # wall lamps over the closed bays, a window with a light in the office
    for x in (-5.2, 5.2):
        B.box((0.5, 0.35, 0.12), (x, -0.3, 4.75), M.steel)
        B.box((0.42, 0.3, 0.03), (x, -0.3, 4.68), _em('WallLamp', '#F0F4FF', 8.0))
        lights.append((V((x, -0.9, 4.4)), '#E8F0FF', 120.0))
    B.box((1.4, 0.04, 1.0), (7.0, -0.02, 6.2), M.lit)
    return 5.95


def yard(B, M, coll, font, rng, lights):
    # concrete apron in front of the bays, the road beyond, curbs
    B.box((40.0, 0.3, 0.15), (0.0, -14.0, 0.075), M.concrete)
    for k in range(9):                                          # expansion joints of the apron
        B.box((0.03, 13.0, 0.004), (-16 + k * 4.0, -6.5, 0.002), M.black)
    # client's car with the bonnet open, a tow truck, tyre stacks, barrels, cones
    c = lib.car((5.4, -4.2, 0.0), math.pi / 2 + 0.12, color='#2B4C7E', coll=coll, rng=rng, name='ClientCar')
    hood = lib.box((1.5, 1.6, 0.04), (0, 0, 0), lib.mat('CarPaint#2B4C7E', '#2B4C7E'), name='Hood', coll=coll)
    hood.parent = c
    hood.location = (1.55, 0.0, 1.45)
    hood.rotation_euler = (0, -1.05, 0)
    tow = lib.car((-11.5, -6.5, 0.0), math.pi / 2 - 0.25, color='#E8E4D8', coll=coll, rng=rng, kind='van', name='TowTruck')
    for k, (x, y, n) in enumerate(((8.6, -1.4, 4), (9.3, -2.0, 3), (-8.6, -1.2, 5), (-9.4, -1.9, 2), (3.4, -1.0, 3))):
        for j in range(n):
            B.cyl(0.33, 0.24, (x + rng.uniform(-0.03, 0.03), y, j * 0.24), M.tyre, n=18)
            B.cyl(0.19, 0.245, (x, y, j * 0.24), M.black, n=12)
    for x, y, col in ((-3.4, -0.7, '#1F4FA0'), (-3.95, -0.9, '#B22222'), (7.6, -0.6, '#1F4FA0')):
        B.cyl(0.3, 0.9, (x, y, 0.0), lib.mat('Barrel' + col, col, rough=0.45, metal=0.4), n=16)
        for zz in (0.3, 0.6):
            B.cyl(0.31, 0.03, (x, y, zz), M.steel, n=16)
    for x, y in ((2.8, -2.8), (-2.8, -2.6), (1.2, -6.4)):
        B.cyl(0.18, 0.7, (x, y, 0.0), lib.mat('Cone', '#FF5A14', rough=0.5), n=12, r2=0.03)
        B.cyl(0.13, 0.08, (x, y, 0.35), M.white, n=12)
        B.box((0.4, 0.4, 0.04), (x, y, 0.02), lib.mat('Cone', '#FF5A14'))
    # a sodium street lamp at the corner, a chain-link fence along the sides
    for x in (-13.5, 13.5):
        B.cyl(0.09, 7.5, (x, -10.5, 0.0), M.steel, n=8)
        B.box((1.4, 0.12, 0.1), (x - math.copysign(0.7, x), -10.5, 7.45), M.steel)
        B.box((0.6, 0.3, 0.15), (x - math.copysign(1.3, x), -10.5, 7.35), M.sodium)
        lights.append((V((x - math.copysign(1.3, x), -10.5, 7.1)), '#FF9A3C', 600.0))
    for x0, x1 in ((-20.0, -8.6), (8.6, 20.0)):
        for k in range(int((x1 - x0) / 2.5) + 1):
            B.cyl(0.035, 2.2, (x0 + k * 2.5, -12.0, 0.0), M.steel, n=6)
        for zz in (0.1, 1.1, 2.15):
            B.box((x1 - x0, 0.03, 0.03), ((x0 + x1) / 2, -12.0, zz), M.steel)
        fence = lib.mat('ChainLink', '#8E969E', rough=0.4, metal=0.8, alpha=0.25)
        B.box((x1 - x0, 0.01, 2.05), ((x0 + x1) / 2, -12.0, 1.1), fence)
    # neighbours: a brick warehouse on the left, a row of steel garages on the right
    B.box((14.0, 14.0, 10.0), (-15.2, 7.0, 5.0), M.brick2)
    for k in range(4):
        B.box((1.6, 0.05, 2.0), (-20.5 + k * 3.4, -0.02, 7.0), M.lit if rng.random() < 0.4 else M.glass)
    B.box((4.0, 0.08, 4.5), (-15.0, -0.04, 2.25), M.shutter)
    for k in range(5):
        x = 10.6 + k * 3.3
        B.box((3.2, 6.0, 3.2), (x, 3.0, 1.6), M.corr)
        B.box((2.6, 0.06, 2.5), (x, -0.03, 1.25), lib.mat(f'GarageDoor{k % 3}', ('#3D5A4C', '#6B3A2E', '#4C5560')[k % 3],
                                                           rough=0.5, metal=0.5))
    # background: blocks of flats with lit windows, two chimneys with red lights
    from pcommon import facade
    for k, (x, y, w, h) in enumerate(((-60, 120, 40, 45), (-10, 140, 30, 60), (40, 110, 50, 36), (95, 150, 40, 54))):
        m = facade(f'Flats{k}', lit=0.35)
        m = m[0] if isinstance(m, tuple) else m
        B.box((w, 14, h), (x, y, h / 2), m)
    for x, y, h in ((-35, 90, 70), (70, 100, 85)):
        B.cyl(2.2, h, (x, y, 0.0), M.concrete, n=16, r2=1.6)
        for zz in (h * 0.5, h - 1.0):
            B.ball(0.5, (x, y - 2.0, zz), _em('ChimneyRed', '#FF2020', 15.0))


def scene(coll, rng, font, shot, fps):
    dur = shot['dur']
    M = Mats()
    font_r = font.replace('Montserrat-SemiBold.ttf', 'RussoOne-Regular.ttf')
    lights = []
    lib.plane((300, 300), (0, 120, 0.0), wet_asphalt(), name='WetConcrete', coll=coll)
    B = Batch('Service')
    D = Batch('ServiceDetail')
    GF = service(B, M, coll, font_r, rng, lights)
    yard(D, M, coll, font_r, rng, lights)
    B.build(coll)
    D.build(coll)
    steam(coll, (-6.5, -9.0), dur, rng, n=8)
    rp = random.Random(41)
    mech = P2.person((1.2, 4.4, 0.0), math.pi + 0.3, height=1.0, rng=rp, coll=coll, name='Mechanic')
    P2.stand(mech, rp)
    p = P2.person((4.0, -2.3, 0.0), math.pi / 2, height=0.98, rng=rp, coll=coll, name='Client')
    P2.stand(p, rp)
    w = P2.person((-18.0, -13.0, 0.0), 0, height=1.0, rng=rp, coll=coll, name='Walker0')
    P2.walk(w, speed=1.2, phase=0.3, height=1.0, fps=fps)
    lib.move_root(w, [(-18.0, -13.0, 0.0), (-4.0, -13.0, 0.0)], t0=0.0, speed=1.2)
    lib.world_gradient('#05060A', '#2A1F1A', '#0B0A0A', strength=1.0)
    moon = lib.light('SUN', (0, 0, 50), energy=0.1, color='#8FA4DC', size=2.0, name='MoonFill', shadow=False)
    moon.rotation_euler = (math.radians(35), 0, math.radians(200))
    for p_, col, e in lights:
        lib.light('POINT', tuple(p_), energy=e, color=col, size=0.25, name='ServiceLight', shadow=False)

    def cam(zc):
        P = [(0.0, V((8.2, -8.6, 0.6))), (2.8, V((5.6, -9.6, 2.0))), (4.8, V((2.0, -10.4, zc - 0.6))),
             (6.0, V((0.0, -9.6, zc))), (dur, V((0.0, -9.2, zc)))]
        T = [(0.0, V((-1.0, 2.0, 2.0))), (1.3, V((-0.8, 0.5, 3.6))), (2.8, V((-0.3, -0.3, zc - 0.5))),
             (4.8, V((0.1, 0.0, zc - 0.1))), (6.0, V((0.0, 0.0, zc))), (dur, V((0.0, 0.0, zc)))]
        L = [(0.0, V((22.0, 0, 0))), (1.0, V((22.0, 0, 0))), (2.8, V((28.0, 0, 0))), (4.8, V((28.0, 0, 0))),
             (6.0, V((34.0, 0, 0))), (dur, V((34.0, 0, 0)))]
        return P, T, L

    def focus(zc):
        sp = V((0.0, -0.45, zc))
        bay = V((0.0, 4.0, 1.6))
        return [(0.0, bay), (0.6, bay), (1.3, sp), (dur, sp)]

    return dict(scale=0.6, zb=GF, y_face=-0.45, mount='wall', cam=cam, focus=focus,
                fstop=((0.0, 2.2), (1.3, 2.8), (4.8, 2.8), (6.0, 2.2)), glow=0.25, bloom=(0.4, 1.0, 7), fill=0.1,
                exposure=0.7)
