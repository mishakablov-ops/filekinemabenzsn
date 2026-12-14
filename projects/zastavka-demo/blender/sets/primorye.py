"""Морская дорога на закате для заставки турагентства (14.12.2026: своя локация под каждую тематику).

Серпантин над морем: дорога вдоль обрыва (y -10..-3), отбойник, за ним на краю обрыва щит на столбах с подсветкой,
за щитом море до горизонта и солнце у воды. Слева холмы с кипарисами и пиниями, через залив мыс с маяком, у горизонта
горы в дымке, в море парусник, над водой чайки; по дороге уезжает кемпер. Камера: с обочины у отбойника (дорога ведёт
к щиту и солнцу) → кран вверх → прямо перед щитом, за ним море. Всё из кода. Оси: +y к морю, z вверх.
"""
import math
import random

import bpy
from mathutils import Matrix, Vector as V, noise

import lib
from borgo import Batch
import pcommon as pc

SEA_Z = -30.0
SUN = V((math.sin(math.radians(27.0)), math.cos(math.radians(27.0)), 0.044)).normalized()   # low over the sea, right of the sign
CAPE = V((-30.0, 120.0))        # the headland moved west and out to sea so the opening shot sees open water


def _em(name, col, s):
    return lib.emission_mat(name, col, s)[0]


def water_mat():
    m = bpy.data.materials.new('Sea')
    m.use_nodes = True
    nt = m.node_tree
    p = nt.nodes['Principled BSDF']
    p.inputs['Base Color'].default_value = lib.C('#0E3A4E')
    p.inputs['Roughness'].default_value = 0.06
    try:
        p.inputs['Specular IOR Level'].default_value = 1.0
    except Exception:
        pass
    tc = nt.nodes.new('ShaderNodeTexCoord')
    mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (0.25, 1.0, 1.0)        # waves stretched along the shore
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    nz = nt.nodes.new('ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value = 0.35
    nz.inputs['Detail'].default_value = 6.0
    nt.links.new(mp.outputs['Vector'], nz.inputs['Vector'])
    b = nt.nodes.new('ShaderNodeBump')
    b.inputs['Strength'].default_value = 0.35
    b.inputs['Distance'].default_value = 0.3
    nt.links.new(nz.outputs['Fac'], b.inputs['Height'])
    nt.links.new(b.outputs['Normal'], p.inputs['Normal'])
    return m


def ground_mat(name, a, b, scale=0.08, bump=0.4):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    p = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord')
    nz = nt.nodes.new('ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value = scale
    nz.inputs['Detail'].default_value = 8.0
    nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    r = nt.nodes.new('ShaderNodeValToRGB')
    r.color_ramp.elements[0].color = lib.C(a)
    r.color_ramp.elements[1].color = lib.C(b)
    nt.links.new(nz.outputs['Fac'], r.inputs['Fac'])
    nt.links.new(r.outputs['Color'], p.inputs['Base Color'])
    p.inputs['Roughness'].default_value = 0.92
    n2 = nt.nodes.new('ShaderNodeTexNoise')
    n2.inputs['Scale'].default_value = 3.0
    nt.links.new(tc.outputs['Object'], n2.inputs['Vector'])
    bb = nt.nodes.new('ShaderNodeBump')
    bb.inputs['Strength'].default_value = bump
    nt.links.new(n2.outputs['Fac'], bb.inputs['Height'])
    nt.links.new(bb.outputs['Normal'], p.inputs['Normal'])
    return m


def terrain(B, x0, x1, y0, y1, nx, ny, hf, m):
    vs, fs = [], []
    for j in range(ny + 1):
        for i in range(nx + 1):
            x = x0 + (x1 - x0) * i / nx
            y = y0 + (y1 - y0) * j / ny
            vs.append((x, y, hf(x, y)))
    for j in range(ny):
        for i in range(nx):
            a = j * (nx + 1) + i
            fs.append((a, a + 1, a + nx + 2, a + nx + 1))
    B.add(vs, fs, m)


def headland_h(x, y):
    x, y = x - CAPE.x, y - CAPE.y
    h = SEA_Z - 4.0
    for cx, cy, sx, sy, A in ((-200, 230, 110, 150, 150), (-360, 430, 150, 190, 190), (-115, 120, 45, 55, 70)):
        h += A * math.exp(-((x - cx) / sx) ** 2 - ((y - cy) / sy) ** 2)
    return h + 9.0 * noise.noise(V((x * 0.02, y * 0.02, 0.5)))


def hills_h(x, y):
    d = max(0.0, -y - 13.0)
    return min(d * 0.35, 4.0 + d * 0.22) + 6.0 * noise.noise(V((x * 0.015, y * 0.015, 1.5))) * min(1.0, d / 20.0) - 0.2


def far_h(x, y):
    return 260.0 * max(0.0, noise.noise(V((x * 0.0012, 3.0, 0.0))) + 0.55) + 120.0 * math.sin(x * 0.003) - 60.0


def cypress(B, m, bark, x, y, z, h, rng):
    B.cyl(0.12, h * 0.15, (x, y, z), bark, n=6)
    B.cyl(0.55 * h / 9, h * 0.92, (x, y, z + h * 0.08), m, n=10, r2=0.05)
    for k in range(5):
        zz = z + h * (0.2 + 0.14 * k)
        B.ball(0.6 * h / 9 * (1 - 0.15 * k), (x + rng.uniform(-0.1, 0.1), y + rng.uniform(-0.1, 0.1), zz), m,
               scale=(1, 1, 1.8), seg=8, rings=6)


def pine(B, greens, bark, x, y, z, h, rng):
    """Umbrella pine: a bent bare trunk and a wide flat crown."""
    lean = rng.uniform(-0.2, 0.2)
    top = V((x + lean * h, y + rng.uniform(-0.5, 0.5), z + h))
    B.seg((x, y, z), top, 0.25, bark, n=7)
    for k in range(3):
        a = rng.uniform(0, 2 * math.pi)
        B.seg(top - V((0, 0, 1.2)), top + V((2.2 * math.cos(a), 2.2 * math.sin(a), 0.4)), 0.1, bark, n=5)
    for j in range(60):
        a, r_ = rng.uniform(0, 2 * math.pi), math.sqrt(rng.random()) * h * 0.55
        B.ball(rng.uniform(0.7, 1.2), (top.x + r_ * math.cos(a), top.y + r_ * math.sin(a), top.z + rng.uniform(0.0, 0.9)),
               rng.choice(greens), scale=(1, 1, 0.45), seg=8, rings=5)


def sunset_sky(sun_dir):
    """Real sunset gradient by elevation (warm at the sea, pink band, violet, blue on top) + a wide warm glow and
    a tight one around the sun. World Generated = view direction (-1..1)."""
    w, nt, bg = lib.world_color('#000000', 1.0)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(tc.outputs['Generated'], sep.inputs[0])
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    cr = ramp.color_ramp
    stops = ((0.0, '#F7A46C'), (0.05, '#F2946E'), (0.13, '#D9868E'), (0.26, '#9A78A8'), (0.45, '#5A68A4'),
             (0.8, '#2C4478'))
    cr.elements[0].position, cr.elements[0].color = stops[0][0], lib.C(stops[0][1])
    cr.elements[1].position, cr.elements[1].color = stops[-1][0], lib.C(stops[-1][1])
    for pos, col in stops[1:-1]:
        cr.elements.new(pos).color = lib.C(col)
    nt.links.new(sep.outputs['Z'], ramp.inputs['Fac'])
    col = ramp.outputs['Color']
    dot = nt.nodes.new('ShaderNodeVectorMath')
    dot.operation = 'DOT_PRODUCT'
    nt.links.new(tc.outputs['Generated'], dot.inputs[0])
    dot.inputs[1].default_value = V(sun_dir).normalized()
    for lo, pw, c, k in ((0.45, 2.5, '#FF9A50', 1.1), (0.985, 3.0, '#FFE0A0', 5.0)):
        mr = nt.nodes.new('ShaderNodeMapRange')
        mr.inputs['From Min'].default_value = lo
        mr.inputs['From Max'].default_value = 1.0
        nt.links.new(dot.outputs['Value'], mr.inputs['Value'])
        pw_ = nt.nodes.new('ShaderNodeMath')
        pw_.operation = 'POWER'
        pw_.inputs[1].default_value = pw
        nt.links.new(mr.outputs['Result'], pw_.inputs[0])
        mix = nt.nodes.new('ShaderNodeMix')
        mix.data_type = 'RGBA'
        mix.blend_type = 'ADD'
        nt.links.new(pw_.outputs[0], mix.inputs['Factor'])
        nt.links.new(col, mix.inputs['A'])
        mix.inputs['B'].default_value = tuple(x * k for x in lib.C(c)[:3]) + (1,)
        col = mix.outputs['Result']
    nt.links.new(col, bg.inputs['Color'])
    return w


def shrub(B, greens, x, y, z, rng, n=6, r=0.5):
    for k in range(n):
        B.ball(rng.uniform(0.5, 1.0) * r, (x + rng.uniform(-r, r), y + rng.uniform(-r, r), z + rng.uniform(0.1, r)),
               rng.choice(greens), scale=(1, 1, 0.8), seg=7, rings=5)


def scene(coll, rng, font, shot, fps):
    dur = shot['dur']
    B = Batch('Coast')
    D = Batch('CoastDetail')
    sea = lib.plane((60000, 60000), (0, 29000, SEA_Z), water_mat(), name='Sea', coll=coll)
    grass = ground_mat('DryGrass', '#6E6A36', '#9A8A4E')
    rock = ground_mat('Scrub', '#4C5230', '#7A6A4C', scale=0.03, bump=0.6)
    lib.plane((700, 70), (-50, -32.5, 0.0), grass, name='Land', coll=coll)
    terrain(B, -700, 400, -260, -12, 110, 30, hills_h, grass)
    terrain(B, -590, -70, 40, 820, 70, 90, headland_h, rock)
    far = lib.mat('FarHills', '#6C6A8E', rough=1.0, emit='#B48FA8', emit_strength=0.35)
    terrain(B, -4500, 2500, 2600, 3400, 140, 4, lambda x, y: far_h(x, y) * (1.0 - abs(y - 3000) / 400) + SEA_Z, far)
    # cliff edge: rocks and shrubs along y 2..3.5 hide the land's straight border
    stone = lib.mat('CliffRock', '#8C7C64', rough=0.9, bump=0.5, bump_scale=3, var=0.3)
    greens = [lib.mat(f'MaquiGreen{i}', c, rough=0.8, var=0.25, var_scale=4, bump=0.6, bump_scale=10)
              for i, c in enumerate(('#4B5E2E', '#5F7036', '#3D4F2A', '#6E7A3E'))]
    for x in range(-200, 80, 3):
        if rng.random() < 0.55:
            shrub(D, greens, x + rng.uniform(-1, 1), 2.2 + rng.uniform(0, 1.2), 0.0, rng, n=5, r=rng.uniform(0.4, 0.9))
        if rng.random() < 0.25:
            D.ball(rng.uniform(0.5, 1.2), (x + rng.uniform(-1, 1), 2.8, 0.0), stone, scale=(1.3, 1, 0.7), seg=7, rings=5)
    # the road: asphalt with lines, a guard rail on the sea side
    asph = lib.mat('Asphalt', '#2B2B2E', rough=0.7, var=0.2, var_scale=2, bump=0.2, bump_scale=30)
    white = lib.mat('LinePaint', '#E8E6DE', rough=0.5)
    D.box((700, 7.0, 0.04), (-50, -6.5, 0.02), asph)
    for y in (-3.35, -9.65):
        D.box((700, 0.14, 0.005), (-50, y, 0.042), white)
    for x in range(-390, 290, 9):
        D.box((4.5, 0.14, 0.005), (x, -6.5, 0.042), white)
    steel = lib.mat('RailSteel', '#9EA4A8', rough=0.35, metal=0.9)
    for x in range(-300, 120, 2):
        D.box((0.1, 0.15, 0.75), (x, -2.4, 0.375), steel)
    D.box((420, 0.08, 0.32), (-90, -2.5, 0.6), steel)
    for x in range(-300, 120, 24):                                 # reflectors on the rail (none at the lens)
        if -8 < x < 30:
            continue
        D.box((0.05, 0.04, 0.08), (x, -2.56, 0.62), _em('Reflector', '#FF7A2A', 2.0))
    # gravel under the billboard, two floodlights pointing up at it
    D.box((10.0, 3.5, 0.05), (0.0, 0.2, 0.025), lib.mat('Gravel', '#8A8478', rough=0.95, bump=0.6, bump_scale=40))
    for x in (-2.6, 2.6):
        D.box((0.12, 0.12, 0.5), (x, -1.4, 0.25), steel)
        D.box((0.4, 0.3, 0.25), (x, -1.4, 0.62), steel, rx=-0.6)
        sp = lib.light('SPOT', (x, -1.5, 0.75), energy=600, color='#F4F1FF', spot=55, blend=0.4, size=0.15,
                       name='Floodlight')
        sp.rotation_euler = (V((x * 0.6, 0.4, 4.8)) - V((x, -1.5, 0.75))).to_track_quat('-Z', 'Y').to_euler()
    # vegetation on the land side and on the headland
    bark = lib.mat('Bark', '#4E3A2A', rough=0.8, var=0.3)
    cyp = lib.mat('Cypress', '#2E4026', rough=0.8, var=0.3, var_scale=5, bump=0.8, bump_scale=12)
    pines = [lib.mat(f'PineGreen{i}', c, rough=0.8, var=0.25, var_scale=4, bump=0.7, bump_scale=8)
             for i, c in enumerate(('#3E5A2C', '#4C6A33', '#35502A'))]
    for k in range(26):
        x = rng.uniform(-160, 60)
        y = rng.uniform(-60, -14)
        cypress(B, cyp, bark, x, y, hills_h(x, y), rng.uniform(8, 13), rng)
    for x, y in ((-24, -18), (-48, -24), (14, -20), (-80, -30), (30, -28)):
        pine(B, pines, bark, x, y, hills_h(x, y), rng.uniform(9, 12), rng)
    for k in range(140):
        x, y = rng.uniform(-200, 80), rng.uniform(-40, -11.5)
        shrub(D, greens, x, y, hills_h(x, y), rng, n=4, r=rng.uniform(0.5, 1.1))
    for k in range(60):
        x, y = rng.uniform(-450, -120), rng.uniform(180, 620)
        h = headland_h(x, y)
        if h > SEA_Z + 15:
            cypress(B, cyp, bark, x, y, h, rng.uniform(10, 16), rng)
    # wild flowers at the camera's start
    flowers = [lib.mat(f'WildFlower{i}', c, rough=0.6) for i, c in enumerate(('#F2C230', '#B25FD8', '#F4F0E6', '#E8743A'))]
    for k in range(180):
        x, y = rng.uniform(3.0, 12.0), rng.uniform(-2.95, -2.62)
        D.ball(rng.uniform(0.03, 0.06), (x, y, rng.uniform(0.15, 0.45)), rng.choice(flowers), seg=6, rings=4)
        D.seg((x, y, 0.0), (x, y, 0.3), 0.006, greens[0])
    # lighthouse on the cape, a sailboat, the sun's disc
    lx, ly = -112.0 + CAPE.x, 118.0 + CAPE.y
    lz = headland_h(lx, ly)
    B.cyl(2.2, 16.0, (lx, ly, lz), lib.mat('LighthouseWhite', '#EDEAE2', rough=0.6), n=16, r2=1.6)
    B.cyl(1.72, 2.5, (lx, ly, lz + 9.0), lib.mat('LighthouseRed', '#B8302A', rough=0.6), n=16)
    B.cyl(1.4, 1.6, (lx, ly, lz + 16.0), _em('LighthouseLamp', '#FFE6A8', 30.0), n=12)
    B.cyl(1.8, 1.2, (lx, ly, lz + 17.6), lib.mat('LighthouseRoof', '#2A2A2A', rough=0.5), n=12, r2=0.2)
    sail = lib.mat('Sail', '#F2EEE4', rough=0.7)
    for bx, by, s in ((-40.0, 520.0, 1.0), (60.0, 700.0, 1.3), (395.0, 809.0, 1.8), (-260.0, 900.0, 1.4)):
        B.box((7.0 * s, 2.2 * s, 1.2 * s), (bx, by, SEA_Z + 0.5 * s), lib.mat('Hull', '#FFFFFF', rough=0.4))
        B.add([(bx - 2.5 * s, by, SEA_Z + 1.2 * s), (bx + 2.6 * s, by, SEA_Z + 1.2 * s), (bx - 0.2 * s, by, SEA_Z + 11 * s)],
              [(0, 1, 2)], sail)
    sp_ = SUN * 9000.0
    sun_disc = lib.cyl(120.0, 1.0, tuple(sp_), _em('SunDisc', '#FFE7B0', 40.0), verts=48, name='SunDisc', coll=coll)
    sun_disc.rotation_mode = 'QUATERNION'
    sun_disc.rotation_quaternion = V((0, 0, 1)).rotation_difference(-SUN)
    sun_disc.visible_shadow = False
    B.build(coll)
    D.build(coll)
    # a camper van drives off towards the cape, gulls over the water
    van = lib.car((22.0, -8.1, 0.04), math.pi, color='#9CD3C4', coll=coll, rng=rng, kind='van', name='Camper')
    lib.drive(van, [(22.0, -8.1, 0.04), (-200.0, -8.1, 0.04)], t0=0.0, speed=13.0, accel=20.0)
    pc.birds(coll, rng, 6, (-6.0, 14.0, 6.0), (-1.2, 0.6, 0.3), dur + 0.5, spread=(6.0, 4.0, 2.0), size=0.35,
             col='#F2F2EE', name='Gull')
    # light: low sun over the sea behind the billboard, warm sky
    sunset_sky(SUN)
    sun = lib.light('SUN', (0, 0, 50), energy=3.2, color='#FFB46E', size=1.0, name='SunsetSun')
    sun.rotation_euler = (-SUN).to_track_quat('-Z', 'Y').to_euler()
    sky = lib.light('SUN', (0, 0, 50), energy=0.6, color='#9DB4E8', size=10.0, name='SkyFill', shadow=False)
    sky.rotation_euler = (math.radians(40), 0, math.radians(15))

    def cam(zc):
        P = [(0.0, V((12.8, -3.5, 1.0))), (2.8, V((8.0, -6.0, 2.4))), (4.8, V((3.0, -10.5, zc + 0.2))),
             (6.0, V((0.0, -10.0, zc + 0.8))), (dur, V((0.0, -9.6, zc + 0.8)))]
        T = [(0.0, V((-12.0, 2.5, 2.2))), (1.3, V((-4.0, 1.0, 3.6))), (2.8, V((-0.8, -0.5, zc - 0.4))),
             (4.8, V((0.1, 0.0, zc - 0.1))), (6.0, V((0.0, 0.0, zc - 0.2))), (dur, V((0.0, 0.0, zc - 0.2)))]
        L = [(0.0, V((20.0, 0, 0))), (1.0, V((20.0, 0, 0))), (2.8, V((28.0, 0, 0))), (4.8, V((28.0, 0, 0))),
             (6.0, V((32.0, 0, 0))), (dur, V((32.0, 0, 0)))]
        return P, T, L

    def focus(zc):
        sp = V((0.0, 0.0, zc))
        fl = V((9.4, -2.8, 0.35))
        return [(0.0, fl), (0.5, fl), (1.2, sp), (dur, sp)]

    return dict(scale=0.75, zb=4.4, y_face=0.0, mount='pole', z_floor=0.0, cam=cam, focus=focus,
                fstop=((0.0, 1.8), (1.2, 3.5), (4.8, 3.5), (6.0, 2.8)), glow=0.5, bloom=(0.35, 1.0, 7), fill=0.15,
                exposure=0.1, clip_end=30000.0, clip_start=0.05)
