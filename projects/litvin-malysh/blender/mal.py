"""«Когда ты сын Литвина» (13.12.2026): малыш-персонаж, детская, кухня, садик, площадка, утренник.
Поверх kit.py (cel-заливка + контуры). Малыш — вымышленный мульт-персонаж, не копия реального ребёнка."""
import math, random
import bpy
from mathutils import Vector
import kit as K

SKIN = K.SKIN
GOLD = '#f5c542'


# ---------- малыш ----------
def baby(loc=(0, 0, 0), heading=0.0, expr='normal', arms=None, pose='stand', top='#1c1c24', cap=True, chain=True,
         name='Baby', costume=None, hold=None, legs='#2a2a36'):
    """Малыш ~0,85 м, голова крупная. Лицо в -Y. expr: normal|angry|smirk|shock|happy.
    arms: {side: (elbow, wrist)} в координатах корня. pose: stand|sit. costume: 'bunny' — костюм зайчика."""
    root = bpy.data.objects.new(name, None)
    K._new(root)
    obs = []
    msk = K.toon('BSkin', SKIN, shade='#f0a98f', steps=(0.45,))
    if costume == 'bunny':
        top = '#f4f2fa'
        legs = '#f4f2fa'
    mtop = K.toon('BTop' + top, top, hi='#5a5a70' if top == '#1c1c24' else None, steps=(0.3,))
    mleg = K.toon('BLeg' + legs, legs, steps=(0.3,))
    msh = K.toon('BShoe', '#f6f6f6', shade='#a8b0c8')
    sit = pose == 'sit'
    # ноги
    for side in (-1, 1):
        hx = 0.07 * side
        if sit:
            K_ = (hx, -0.2, 0.3)
            obs.append(K.limb((hx, 0, 0.3), K_, 0.06, mleg, r2=0.055))
            obs.append(K.limb(K_, (hx, -0.24, 0.12), 0.05, mleg, r2=0.045))
            obs.append(K.box((0.08, 0.14, 0.06), (hx, -0.28, 0.09), msh, bevel=0.025, thick=0.006))
        else:
            obs.append(K.limb((hx, 0, 0.34), (hx, 0, 0.07), 0.062, mleg, r2=0.052))
            obs.append(K.box((0.085, 0.15, 0.07), (hx, -0.03, 0.035), msh, bevel=0.025, thick=0.006))
    # пузико-торс (худи)
    obs.append(K.sphere(0.17, (0, 0, 0.47), mtop, scale=(1.0, 0.85, 1.1), thick=0.008))
    obs.append(K.cyl(0.11, 0.1, (0, 0.0, 0.6), mtop, r2=0.09, thick=0.006))
    if costume == 'bunny':
        obs.append(K.sphere(0.06, (0, 0.15, 0.36), K.toon('BunTail', '#ffffff'), thick=0.006))
        obs.append(K.sphere(0.09, (0, -0.13, 0.47), K.toon('BunBelly', '#ffd6e6'), scale=(1, 0.4, 1.1), thick=0.004))
    # руки
    arms = arms or {}
    for side in (-1, 1):
        sh = (0.15 * side, 0, 0.58)
        a = arms.get(side)
        if a is None:
            el, wr = (0.19 * side, -0.01, 0.46), (0.2 * side, -0.05, 0.35)
        else:
            el, wr = a
        obs.append(K.limb(sh, el, 0.048, mtop, r2=0.044))
        obs.append(K.limb(el, wr, 0.042, mtop, r2=0.038))
        obs.append(K.sphere(0.045, wr, msk, scale=(1, 0.9, 1.0), thick=0.005))
    # цепь
    if chain:
        mg = K.toon('Gold', GOLD, shade='#b07a10', hi='#fff2b0', steps=(0.45,))
        for i in range(13):
            a = math.pi * (0.15 + 0.7 * i / 12)
            x = 0.1 * math.cos(a)
            y = -0.06 - 0.06 * math.sin(a)
            z = 0.62 - 0.08 * math.sin(a)
            obs.append(K.sphere(0.014, (x, y, z), mg, outline=False, segs=8, rings=6))
        obs.append(K.box((0.045, 0.012, 0.05), (0, -0.13, 0.53), mg, bevel=0.008, thick=0.003))
    # голова
    hz = 0.83
    hr = 0.17
    obs.append(K.sphere(hr, (0, 0, hz), msk, scale=(1.0, 0.96, 1.0), thick=0.009))
    for side in (-1, 1):  # щёчки и уши
        obs.append(K.sphere(0.06, (0.085 * side, -0.115, hz - 0.06), msk, outline=False))
        obs.append(K.sphere(0.04, (0.168 * side, 0, hz - 0.01), msk, scale=(0.5, 0.8, 1.0), thick=0.005))
    # глаза
    mw = K.flat('EyeW', '#ffffff')
    mi = K.toon('BIris', '#4a2e1a', shade='#1a0c06')
    mp = K.flat('Pupil', '#0d0a14')
    mbrow = K.toon('BBrow', '#3a2a22')
    for side in (-1, 1):
        ex, ey, ez = 0.062 * side, -0.152, hz + 0.01
        if expr in ('angry', 'smirk'):
            sc = (0.032, 0.01, 0.026)
        else:
            sc = (0.032, 0.01, 0.04)
        obs.append(K.sphere(1, (ex, ey, ez), mw, scale=sc, outline=False, segs=16, rings=8))
        if expr == 'shock':
            obs.append(K.sphere(1, (ex, ey - 0.007, ez), mp, scale=(0.008, 0.005, 0.01), outline=False, segs=10, rings=6))
        else:
            k = 0.65 if expr in ('angry', 'smirk') else 1.0
            obs.append(K.sphere(1, (ex, ey - 0.005, ez - 0.002), mi, scale=(0.024, 0.008, 0.03 * k), outline=False,
                                segs=16, rings=8))
            obs.append(K.sphere(1, (ex, ey - 0.009, ez - 0.003), mp, scale=(0.012, 0.006, 0.016 * k), outline=False,
                                segs=12, rings=6))
            obs.append(K.sphere(1, (ex - 0.008, ey - 0.013, ez + 0.01 * k), mw, scale=(0.008, 0.004, 0.008),
                                outline=False, segs=10, rings=6))
        # брови: злые — домиком к переносице вниз
        if expr == 'angry':
            br, bz = 0.45 * side, ez + 0.035
        elif expr == 'smirk':
            br, bz = (0.3 * side if side < 0 else -0.15), ez + 0.04
        elif expr == 'shock':
            br, bz = -0.2 * side, ez + 0.07
        else:
            br, bz = -0.1 * side, ez + 0.058
        obs.append(K.box((0.05, 0.008, 0.012), (ex, ey + 0.004, bz), mbrow, rot=(0, br, 0), outline=False))
        if expr in ('angry', 'smirk'):  # верхнее веко прикрывает глаз
            obs.append(K.box((0.07, 0.01, 0.022), (ex, ey - 0.004, ez + 0.022), msk, rot=(0, br * 0.8, 0), outline=False))
    # нос-пуговка
    obs.append(K.sphere(0.018, (0, -0.168, hz - 0.035), K.toon('BNose', '#ffcfb5'), outline=False))
    # рот
    mm = K.flat('BMouth', '#7a2b35')
    mz = hz - 0.085
    if expr == 'angry':  # открытый крик-ворчание
        obs.append(K.sphere(1, (0, -0.152, mz), mm, scale=(0.03, 0.01, 0.02), outline=False))
        obs.append(K.box((0.034, 0.008, 0.007), (0, -0.16, mz + 0.012), K.flat('Teeth', '#ffffff'), outline=False))
    elif expr == 'shock':
        obs.append(K.sphere(1, (0, -0.152, mz), mm, scale=(0.02, 0.01, 0.028), outline=False))
    elif expr == 'smirk':
        obs.append(K.box((0.045, 0.006, 0.007), (0.01, -0.158, mz), mm, rot=(0, -0.25, 0), outline=False))
    elif expr == 'happy':
        obs.append(K.sphere(1, (0, -0.152, mz), mm, scale=(0.03, 0.008, 0.016), outline=False))
    else:
        obs.append(K.box((0.026, 0.005, 0.006), (0, -0.16, mz), mm, outline=False))
    mb = K.flat('Blush', '#ff9e9e', 1.0)
    for side in (-1, 1):
        obs.append(K.sphere(1, (0.095 * side, -0.142, hz - 0.045), mb, scale=(0.022, 0.004, 0.01), outline=False))
    # волосы — короткий «ёжик» сверху + кепка козырьком назад
    mh = K.toon('BHair', '#3a2a22')
    obs.append(K.sphere(hr * 1.02, (0, 0.015, hz + 0.02), mh, scale=(1.0, 1.0, 0.98), thick=0.008))
    obs.append(K.sphere(0.02, (0, -0.12, hz + 0.13), mh, outline=False))  # хохолок на лбу
    if costume == 'bunny':
        me = K.toon('BunEar', '#f4f2fa', shade='#b8b4d0')
        mpk = K.toon('BunEarIn', '#ffc2d8')
        obs.append(K.sphere(hr * 1.07, (0, 0.02, hz + 0.03), me, scale=(1, 1, 0.98), thick=0.008))
        for side in (-1, 1):
            obs.append(K.sphere(0.05, (0.07 * side, 0.0, hz + 0.27), me, scale=(0.8, 0.5, 2.4), rot=(0, 0.25 * side, 0), thick=0.006))
            obs.append(K.sphere(0.03, (0.07 * side + 0.002 * side, -0.02, hz + 0.27), mpk, scale=(0.7, 0.3, 2.2),
                                rot=(0, 0.25 * side, 0), outline=False))
        # лицо открыто: вырез — щёки поверх
        for side in (-1, 1):
            obs.append(K.sphere(0.06, (0.085 * side, -0.118, hz - 0.06), msk, outline=False))
    elif cap:
        mc = K.toon('Cap', '#141418', shade='#000000', hi='#6a6a80', steps=(0.4,))
        obs.append(K.sphere(hr * 1.06, (0, 0.01, hz + 0.045), mc, scale=(1.0, 1.0, 0.72), thick=0.008))
        obs.append(K.box((0.17, 0.14, 0.014), (0, 0.2, hz + 0.05), mc, rot=(-0.25, 0, 0), bevel=0.02, thick=0.005))
        obs.append(K.box((0.07, 0.012, 0.03), (0, -0.172, hz + 0.1), K.flat('CapLogo', GOLD, 1.0), outline=False))
    if hold == 'piggy':
        pig = K.toon('Piggy', '#ff9ec0', shade='#c46a8a', hi='#ffd6e6')
        w = arms.get(1, ((0, 0, 0), (0.12, -0.2, 0.5)))[1]
        obs.append(K.sphere(0.09, (w[0] - 0.1, w[1] - 0.04, w[2] + 0.02), pig, scale=(1.3, 1, 1), thick=0.006))
        obs.append(K.cyl(0.03, 0.04, (w[0] - 0.22, w[1] - 0.04, w[2] + 0.02), pig, rot=(0, math.pi / 2, 0), thick=0.004))
        obs.append(K.box((0.05, 0.01, 0.006), (w[0] - 0.1, w[1] - 0.04, w[2] + 0.11), K.flat('Slot', '#2a1a20'), outline=False))
    if sit:
        for o in obs:
            pass
    for o in obs:
        o.parent = root
    root.location = loc
    root.rotation_euler = (0, 0, heading)
    return root


ARMS_POINT = {1: ((0.2, -0.12, 0.6), (0.17, -0.3, 0.7))}                  # тычет пальцем в камеру
ARMS_UP = {-1: ((-0.22, -0.02, 0.66), (-0.26, -0.06, 0.82)), 1: ((0.22, -0.02, 0.66), (0.26, -0.06, 0.82))}
ARMS_SHRUG = {-1: ((-0.24, -0.04, 0.52), (-0.3, -0.14, 0.6)), 1: ((0.24, -0.04, 0.52), (0.3, -0.14, 0.6))}
ARMS_PIGGY = {-1: ((-0.2, -0.1, 0.5), (-0.1, -0.22, 0.52)), 1: ((0.2, -0.1, 0.5), (0.12, -0.22, 0.52))}
ARMS_PALM = {1: ((0.17, -0.16, 0.62), (0.06, -0.26, 0.8))}                  # ладонь закрывает камеру
ARMS_WHEEL = {-1: ((-0.15, -0.14, 0.5), (-0.08, -0.26, 0.5)), 1: ((0.15, -0.14, 0.5), (0.08, -0.26, 0.5))}
ARMS_GIVE = {1: ((0.22, -0.12, 0.52), (0.24, -0.3, 0.56))}


def kid(loc, heading=0.0, top='#ff8a2a', hair='#5a3a22', girl=False, expr='happy', name='Kid', arms=None, h=0.95):
    """Другие дети в садике — простые малыши без цепи и кепки."""
    r = baby(loc, heading, expr=expr, top=top, cap=False, chain=False, name=name, arms=arms, legs='#3a4a7a')
    r.scale = (h / 0.95,) * 3
    if girl:
        mh = K.toon('KHair' + hair, hair)
        for side in (-1, 1):
            K.sphere(0.05, (0.15 * side, 0.03, 0.88), mh, thick=0.005).parent = r
    return r


def adult(loc, heading=0.0, top='#ff8a2a', legs='#2d3550', hair='#1f2238', girl=False, phone=True, expr='smile',
          name='A', hair_style=None, h=1.72, pose='stand'):
    """Родственник/родитель с телефоном у лица (снимает)."""
    arms = {1: ((0.26, -0.2, 1.15), (0.12, -0.42, 1.42)), -1: ((-0.26, -0.2, 1.15), (-0.06, -0.42, 1.4))} if phone else None
    return K.person(loc, heading, top=top, legs=legs if not girl else 'skirt', hair=hair, girl=girl,
                    hair_style=hair_style or ('long' if girl else 'spiky'), expr=expr, name=name, arms=arms,
                    phone_hand=1 if phone else 0, h=h, pose=pose)


# ---------- мебель и игрушки ----------
def crib(loc, heading=0.0):
    root = bpy.data.objects.new('Crib', None)
    K._new(root)
    mw = K.toon('CribW', '#fbf6ec', shade='#c8bfd8', hi='#ffffff')
    obs = [K.box((1.3, 0.75, 0.12), (0, 0, 0.35), mw, bevel=0.02),
           K.box((1.2, 0.68, 0.12), (0, 0, 0.45), K.toon('Mattress', '#bfe0ff', shade='#7aa0d0'), bevel=0.04)]
    for sx in (-0.65, 0.65):
        obs.append(K.box((0.06, 0.78, 0.95), (sx, 0, 0.48), mw, bevel=0.02, thick=0.006))
    for sy in (-0.37, 0.37):
        obs.append(K.box((1.3, 0.05, 0.05), (0, sy, 0.9), mw, thick=0.005))
        for i in range(11):
            obs.append(K.cyl(0.014, 0.5, (-0.55 + i * 0.11, sy, 0.65), mw, outline=False, verts=8))
    for o in obs:
        o.parent = root
    root.location = loc
    root.rotation_euler = (0, 0, heading)
    return root


def toy_supercar(loc, heading=0.0, col='#f5c542', s=1.0, open_trunk=False, name='ToyCar', open_top=False):
    """Детский электромобиль-суперкар (без логотипов). Перед в +X."""
    root = bpy.data.objects.new(name, None)
    K._new(root)
    mb = K.toon('TCar' + col, col, shade='#b07a10' if col == GOLD else None, hi='#fff2c0', steps=(0.4,))
    mg = K.toon('TGlass', '#141a28', hi='#8fb2e0', steps=(0.55,))
    mw = K.toon('Tyre', '#151518')
    obs = [K.box((1.1, 0.6, 0.22), (0, 0, 0.22), mb, bevel=0.07, thick=0.01),
           K.box((0.2, 0.62, 0.05), (-0.5, 0, 0.4), mb, thick=0.006)]
    if open_top:   # открытый электромобиль: сиденье, руль, лобовое стекло
        obs.append(K.box((0.22, 0.42, 0.04), (-0.12, 0, 0.34), K.toon('CarSeat', '#1a1a22'), bevel=0.02, thick=0.004))
        obs.append(K.box((0.05, 0.42, 0.2), (-0.24, 0, 0.44), K.toon('CarSeat', '#1a1a22'), bevel=0.02, thick=0.004))
        obs.append(K.cyl(0.07, 0.015, (0.14, 0, 0.45), K.toon('Wheel', '#141418'), rot=(0, 1.2, 0), thick=0.004))
    else:
        obs.append(K.box((0.45, 0.5, 0.14), (-0.08, 0, 0.38), mg, bevel=0.06, thick=0.008))
    for sx in (-0.36, 0.36):
        for sy in (-0.3, 0.3):
            obs.append(K.cyl(0.11, 0.09, (sx, sy, 0.11), mw, rot=(math.pi / 2, 0, 0), thick=0.006))
    for sy in (-0.2, 0.2):
        obs.append(K.box((0.02, 0.12, 0.04), (0.55, sy, 0.26), K.flat('THead', '#e8f4ff', 2.0), outline=False))
    if open_trunk:  # «багажник» спереди открыт, внутри коробки с машинками
        obs.append(K.box((0.3, 0.5, 0.03), (0.32, 0, 0.5), mb, rot=(0, -1.0, 0), thick=0.005))
        for i in range(4):
            obs.append(K.box((0.1, 0.06, 0.05), (0.32 + (i % 2) * 0.1, -0.12 + i * 0.08, 0.36),
                             K.toon('MiniBox' + str(i), ['#e83a3a', '#3a8ae8', '#3ac86a', '#e8a03a'][i]), thick=0.003))
    for o in obs:
        o.parent = root
    root.location = loc
    root.rotation_euler = (0, 0, heading)
    root.scale = (s, s, s)
    return root


def mini_car(loc, col, rot=0.0):
    m = K.toon('Mini' + col, col, steps=(0.4,))
    r = K.box((0.16, 0.08, 0.05), (loc[0], loc[1], loc[2] + 0.035), m, rot=(0, 0, rot), bevel=0.02, thick=0.004)
    K.box((0.07, 0.07, 0.04), (loc[0] - 0.01, loc[1], loc[2] + 0.075), K.toon('MiniG', '#24344f'), rot=(0, 0, rot), outline=False)
    return r


def rattle(loc, s=1.0):
    mg = K.toon('Gold', GOLD, shade='#b07a10', hi='#fff2b0', steps=(0.45,))
    K.cyl(0.015 * s, 0.18 * s, (loc[0], loc[1], loc[2] + 0.09 * s), mg, thick=0.004)
    K.sphere(0.06 * s, (loc[0], loc[1], loc[2] + 0.2 * s), mg, thick=0.005)


def teddy(loc, col='#c8945a', s=1.0, heading=0.0):
    m = K.toon('Teddy' + col, col)
    x, y, z = loc
    K.sphere(0.12 * s, (x, y, z + 0.12 * s), m, scale=(1, 0.9, 1.1), thick=0.006)
    K.sphere(0.09 * s, (x, y, z + 0.3 * s), m, thick=0.006)
    for sd in (-1, 1):
        K.sphere(0.035 * s, (x + 0.07 * s * sd, y, z + 0.38 * s), m, thick=0.004)
        K.sphere(0.012 * s, (x + 0.03 * s * sd, y - 0.085 * s, z + 0.32 * s), K.flat('Pupil', '#0d0a14'), outline=False)


def blocks(center, n=8, seed=0):
    rng = random.Random(seed)
    cols = ['#e83a3a', '#3a8ae8', '#3ac86a', '#f5c542', '#b04ae8']
    for i in range(n):
        c = rng.choice(cols)
        x = center[0] + rng.uniform(-0.4, 0.4)
        y = center[1] + rng.uniform(-0.3, 0.3)
        K.box((0.1, 0.1, 0.1), (x, y, center[2] + 0.05), K.toon('Blk' + c, c), rot=(0, 0, rng.uniform(0, 1.5)), thick=0.004)


def balloons(loc, n=5, seed=0):
    rng = random.Random(seed)
    for i in range(n):
        c = rng.choice(['#ff5a7a', '#5ab0ff', '#ffd54a', '#7ae08a', '#c07aff'])
        p = (loc[0] + rng.uniform(-0.3, 0.3), loc[1] + rng.uniform(-0.15, 0.15), loc[2] + rng.uniform(0, 0.4))
        K.sphere(0.16, p, K.toon('Bal' + c, c, hi='#ffffff'), scale=(1, 1, 1.2), thick=0.006)
        K.limb((p[0], p[1], p[2] - 0.19), (loc[0], loc[1], loc[2] - 1.0), 0.003, K.flat('Str', '#888888'))


# ---------- детская (день, Дубай: вид на небоскрёбы) ----------
def skyline(y=12, x0=-25, x1=25, seed=0, night=False):
    rng = random.Random(seed)
    x = x0
    while x < x1:
        w = rng.uniform(4, 7)
        h = rng.uniform(25, 80)
        col = rng.choice(['#9fc3e6', '#b6d2ee', '#8fb2d8', '#c8dcef']) if not night else '#2a3466'
        K.glass_tower(x + w / 2, y + rng.uniform(0, 14), w=w, d=w, h=h, col=col)
        x += w + rng.uniform(1, 4)
    if not night:
        K.glass_tower(3, y + 30, w=6, d=6, h=160, col='#d6e6f6')   # высоченная игла на горизонте


def nursery(seed=0, night=False):
    """Комната: стена с панорамным окном в +Y (y=2.4), пол z=0. Камера смотрит в +Y."""
    rng = random.Random(seed)
    if night:
        K.sky(top='#0c1030', mid='#1a1d4a', horizon='#5a3a70', strength=1.0)
    else:
        K.sky(top='#3a8ae0', mid='#8fc8f5', horizon='#fff0d8', strength=1.1)
    floor = K.toon('FloorN', '#e8d2b0', shade='#a8907a', hi='#fff0d8', steps=(0.4,))
    K.box((10, 10, 0.1), (0, 0, -0.05), floor, outline=False)
    wall = K.toon('WallN', '#cfe6f7' if not night else '#8a9ac8', shade='#8aa0c0', steps=(0.35,))
    # стена с окном: простенки + низ + верх
    K.box((10, 0.2, 0.5), (0, 2.5, 0.25), wall, thick=0.02)
    K.box((10, 0.2, 0.6), (0, 2.5, 3.1), wall, thick=0.02)
    for sx in (-3.8, 3.8):
        K.box((2.4, 0.2, 2.2), (sx, 2.5, 1.6), wall, thick=0.02)
    for k in range(5):
        K.box((0.08, 0.24, 2.2), (-2.6 + k * 1.3, 2.5, 1.6), K.toon('WinFrame', '#f4f4f0'), thick=0.006)
    K.box((10, 0.2, 3.4), (-4.5, 0, 1.7), wall, rot=(0, 0, math.pi / 2), thick=0.02)
    K.box((10, 0.2, 3.4), (4.5, 0, 1.7), wall, rot=(0, 0, math.pi / 2), thick=0.02)
    # город за окном
    skyline(y=40, seed=seed + 3, night=night)
    K.box((200, 200, 0.1), (0, 60, -25), K.toon('CityGround', '#d8c8a8' if not night else '#1a1a30'), outline=False)
    if night:
        for i in range(120):
            K.box((0.6, 0.1, 0.8), (rng.uniform(-25, 25), 39 + rng.uniform(0, 3), rng.uniform(-10, 60)),
                  K.flat('CityWin', rng.choice(['#ffd27a', '#ffe9b0', '#9fd0ff']), 2.0), outline=False)
    else:
        for i in range(4):
            K.cloud((rng.uniform(-40, 40), 120, rng.uniform(40, 70)), size=12, rng=rng)
    # шторы
    for sx in (-2.75, 2.75):
        K.box((0.6, 0.12, 2.7), (sx, 2.3, 1.75), K.toon('Curtain', '#f5c542' if not night else '#b08a30', shade='#c08a20'),
              bevel=0.04, thick=0.008)
    # мебель и игрушки
    crib((0, 1.4, 0))
    toy_supercar((-2.1, 0.6, 0), heading=-0.5, s=1.0)
    teddy((2.3, 1.8, 0.0), s=1.6)
    teddy((-3.6, 1.9, 0.0), col='#f0e0d0', s=1.3)
    shelf = K.toon('ShelfN', '#fbf6ec', hi='#ffffff')
    for k in range(3):
        K.box((1.4, 0.3, 0.04), (3.4, 2.25, 0.6 + k * 0.5), shelf, thick=0.005)
        for j in range(4):
            mini_car((2.85 + j * 0.35, 2.2, 0.62 + k * 0.5), rng.choice(['#e83a3a', '#3a8ae8', '#f5c542', '#141418', '#ffffff']))
    blocks((1.4, 0.3, 0.0), n=10, seed=seed)
    rattle((0.5, -0.1, 0.0), s=1.2)
    balloons((-3.2, 1.2, 1.9), n=6, seed=seed)
    K.cyl(1.5, 0.01, (0, 0.6, 0.005), K.toon('RugN', '#ffd6e6', shade='#d08aa8'), outline=False, verts=40)
    # мобиль над кроваткой
    for i in range(5):
        a = i / 5 * 6.28
        p = (0.3 * math.cos(a), 1.4 + 0.3 * math.sin(a), 1.75)
        K.sphere(0.06, p, K.toon('Mob' + str(i), ['#f5c542', '#ff5a7a', '#5ab0ff', '#7ae08a', '#c07aff'][i]), thick=0.004)
        K.limb((p[0], p[1], p[2] + 0.06), (0, 1.4, 2.1), 0.002, K.flat('Str', '#888888'))
    # постер на стене
    K.box((0.9, 0.05, 1.2), (-4.38, 0.4, 1.8), K.toon('PosterF', '#141418'), rot=(0, 0, math.pi / 2), thick=0.006)
    K.box((0.8, 0.06, 1.1), (-4.35, 0.4, 1.8), K.flat('Poster', '#f5c542', 1.0), rot=(0, 0, math.pi / 2), outline=False)
    if night:
        K.point((1.5, 0.5, 1.2), energy=120, col='#ffcf8a', r=0.4)   # ночник
        K.point((0, -2.5, 2.4), energy=120, col='#9ab0ff', r=1.2)
        K.sun(0.4, rot=(math.radians(55), 0, math.radians(20)), col='#9ab0ff')
    else:
        K.sun(3.0, rot=(math.radians(50), 0, math.radians(160)), col='#fff0d8')
        K.point((0, -2.0, 2.4), energy=250, col='#fff0e0', r=1.2)


def highchair(loc):
    mw = K.toon('HChair', '#fbf6ec', shade='#c8bfd8')
    x, y, z = loc
    for sx in (-0.22, 0.22):
        for sy in (-0.18, 0.22):
            K.cyl(0.025, 0.75, (x + sx, y + sy, 0.37), mw, thick=0.004, verts=8)
    K.box((0.5, 0.45, 0.06), (x, y + 0.02, 0.75), mw, bevel=0.02)
    K.box((0.5, 0.06, 0.5), (x, y + 0.24, 1.0), mw, bevel=0.02)
    K.box((0.62, 0.28, 0.04), (x, y - 0.3, 1.02), K.toon('Tray', '#bfe6ff', shade='#7aa8d0'), bevel=0.02)


def kitchen(seed=1):
    """Гостиная-кухня, день. Стульчик в центре (0,0.6), камера в -Y."""
    rng = random.Random(seed)
    K.sky(top='#3a8ae0', mid='#8fc8f5', horizon='#fff0d8', strength=1.1)
    K.box((12, 12, 0.1), (0, 0, -0.05), K.toon('FloorK', '#d8b890', shade='#9a7a5a', hi='#f2d8b0'), outline=False)
    wall = K.toon('WallK', '#f4ead8', shade='#b8a890', steps=(0.35,))
    K.box((12, 0.2, 3.4), (0, 3.2, 1.7), wall, thick=0.02)
    K.box((0.2, 12, 3.4), (-4.5, 0, 1.7), wall, thick=0.02)
    # кухонный гарнитур у задней стены
    for i in range(6):
        K.box((0.6, 0.6, 0.9), (-2.4 + i * 0.62, 2.8, 0.45), K.toon('Cab', '#ffffff', shade='#b8c0d8'), bevel=0.01, thick=0.005)
        K.box((0.6, 0.35, 0.7), (-2.4 + i * 0.62, 2.95, 2.1), K.toon('Cab', '#ffffff', shade='#b8c0d8'), bevel=0.01, thick=0.005)
    K.box((3.8, 0.64, 0.05), (-0.85, 2.8, 0.92), K.toon('Counter', '#3a3a44'), thick=0.004)
    K.box((0.7, 0.7, 1.9), (2.0, 2.8, 0.95), K.toon('Fridge', '#d8dde8', hi='#ffffff'), bevel=0.03, thick=0.006)
    # окно
    K.box((2.2, 0.1, 1.5), (-4.38, 0.5, 1.7), K.flat('WinSky', '#9fd0ff', 1.0), rot=(0, 0, math.pi / 2), outline=False)
    # фрукты, кружки
    for i in range(5):
        K.sphere(0.05, (-1.8 + i * 0.12, 2.75, 1.0), K.toon('Fruit' + str(i), rng.choice(['#ff5a3a', '#f5c542', '#7ae08a'])), thick=0.004)
    K.box((0.4, 0.2, 0.05), (0.6, 2.75, 1.4), K.toon('Shelf', '#a07a5a'), thick=0.004)
    balloons((2.8, 1.8, 2.0), n=4, seed=seed)
    highchair((0, 0.6, 0))
    K.sun(3.0, rot=(math.radians(50), 0, math.radians(-30)), col='#fff0d8')
    K.point((0, -2.0, 2.6), energy=300, col='#fff0e0', r=1.5)


def kindergarten(seed=2):
    """Группа садика: яркие стены, шкафчики, ковёр. Камера в -Y."""
    rng = random.Random(seed)
    K.sky(top='#3a8ae0', mid='#8fc8f5', horizon='#fff0d8', strength=1.1)
    K.box((14, 14, 0.1), (0, 0, -0.05), K.toon('FloorKG', '#9ad8a8', shade='#5aa070'), outline=False)
    wall = K.toon('WallKG', '#ffe08a', shade='#c8a050', steps=(0.35,))
    K.box((14, 0.2, 3.2), (0, 3.4, 1.6), wall, thick=0.02)
    K.box((0.2, 14, 3.2), (-5, 0, 1.6), K.toon('WallKG2', '#ffb0c8', shade='#c07090'), thick=0.02)
    # шкафчики с картинками
    for i in range(8):
        c = ['#ff7a7a', '#7ab8ff', '#7ae08a', '#ffd54a', '#c07aff'][i % 5]
        K.box((0.5, 0.4, 1.3), (-3.6 + i * 0.55, 3.1, 0.65), K.toon('Lock' + c, c), bevel=0.02, thick=0.005)
        K.sphere(0.07, (-3.6 + i * 0.55, 2.89, 1.0), K.flat('LockPic' + str(i % 3), ['#ffffff', '#fff0b0', '#d0f0ff'][i % 3]), outline=False)
    # окна с солнцем
    for i in range(3):
        K.box((1.2, 0.1, 1.2), (-4.88, -2 + i * 2, 1.8), K.flat('WinSkyKG', '#9fd0ff', 1.0), rot=(0, 0, math.pi / 2), outline=False)
    # рисунки на стене
    for i in range(6):
        K.box((0.4, 0.03, 0.3), (0.9 + i * 0.5, 3.28, 2.1 + (i % 2) * 0.3), K.flat('Draw' + str(i % 4),
              ['#ffffff', '#fff6d8', '#e8f6ff', '#ffeef4'][i % 4]), thick=0.003)
    # гирлянда флажков
    for i in range(16):
        c = ['#ff5a5a', '#5ab0ff', '#ffd54a', '#7ae08a'][i % 4]
        K.box((0.2, 0.02, 0.22), (-3.8 + i * 0.5, 3.2, 2.75 - 0.15 * math.sin(i / 15 * math.pi)), K.toon('Flag' + c, c),
              rot=(0, math.pi / 4, 0), thick=0.003)
    # столики и стульчики
    for tx in (-3.0, 3.2):
        K.box((1.0, 0.7, 0.05), (tx, 1.6, 0.5), K.toon('KTable', '#ffd54a'), bevel=0.02, thick=0.005)
        for sx in (-0.4, 0.4):
            for sy in (-0.3, 0.3):
                K.cyl(0.02, 0.5, (tx + sx, 1.6 + sy, 0.25), K.toon('KLeg', '#5ab0ff'), outline=False, verts=6)
    blocks((2.6, 0.6, 0), n=12, seed=seed)
    teddy((-3.8, 2.4, 0), s=1.4)
    balloons((3.8, 2.6, 2.0), n=5, seed=seed + 1)
    K.cyl(2.2, 0.01, (0, 0.6, 0.005), K.toon('RugKG', '#5ab0ff', shade='#3a70c0'), outline=False, verts=40)
    K.sun(3.0, rot=(math.radians(50), 0, math.radians(-40)), col='#fff0d8')
    K.point((0, -2.5, 2.8), energy=350, col='#fff0e0', r=1.5)


def playground(seed=4, frames=(1, 120)):
    """Двор: площадка с песочницей в центре (0,0), дома по сторонам, машины, мамы с колясками."""
    rng = random.Random(seed)
    K.sky(top='#2f78e0', mid='#7fb8f5', horizon='#e8f3ff', strength=1.1)
    for i in range(5):
        K.cloud((rng.uniform(-60, 60), 140, rng.uniform(35, 55)), size=14, rng=rng)
    K.box((200, 200, 0.1), (0, 0, -0.05), K.toon('Grass', '#8ccf6a', shade='#4a8a4a', hi='#c4ec8a'), outline=False)
    K.box((14, 10, 0.04), (0, 0, 0.01), K.toon('Rubber', '#e86a5a', shade='#a84a4a'), outline=False)
    # песочница
    mwood = K.toon('Wood', '#c8945a', shade='#8a5a3a')
    K.box((3.2, 3.2, 0.12), (0, 0.5, 0.05), K.toon('Sand', '#f2d48a', shade='#c8a050', hi='#fff0b0'), outline=False)
    for (cx, cy, sx, sy) in ((0, -1.1, 3.4, 0.15), (0, 2.1, 3.4, 0.15), (-1.65, 0.5, 0.15, 3.4), (1.65, 0.5, 0.15, 3.4)):
        K.box((sx, sy, 0.25), (cx, cy, 0.12), mwood, thick=0.006)
    for i in range(4):
        K.sphere(0.25, (rng.uniform(-1, 1), rng.uniform(0, 1.5), 0.08), K.toon('SandPile', '#f2d48a', shade='#c8a050'),
                 scale=(1, 1, 0.4), outline=False)
    K.cyl(0.06, 0.25, (-0.9, 1.6, 0.2), K.toon('Bucket', '#ff5a5a'), r2=0.08, thick=0.004)
    # горка и качели
    K.box((0.8, 0.8, 1.6), (4.5, 3.5, 0.8), K.toon('SlideT', '#5ab0ff'), thick=0.008)
    K.box((0.7, 2.6, 0.06), (4.5, 1.6, 0.8), K.toon('Slide', '#ffd54a'), rot=(0.6, 0, 0), thick=0.006)
    for sx in (-4.5, -2.9):
        K.limb((sx, 3.0, 0), (sx, 3.0, 2.2), 0.05, K.toon('SwingP', '#e83a3a'))
    K.limb((-4.6, 3.0, 2.2), (-2.8, 3.0, 2.2), 0.05, K.toon('SwingP', '#e83a3a'))
    K.box((0.6, 0.25, 0.05), (-3.7, 3.0, 0.5), mwood, thick=0.004)
    # дома вокруг двора
    for i, (x0, y0, y1, col) in enumerate(((-9, -6, 6, '#f2d48a'), (-9, 7, 19, '#e8b8a8'))):
        K.mansion(x0, y0, y1, floors=6, col=col, face=1, seed=seed + i, ground=0.0)
    for i, (x0, y0, y1, col) in enumerate(((10, -6, 6, '#cfe0f2'), (10, 7, 19, '#f2e0c8'))):
        K.mansion(x0, y0, y1, floors=6, col=col, face=-1, seed=seed + 5 + i, ground=0.0)
    K.box((24, 12, 20), (0, 26, 10), K.toon('BackHouse', '#e8d0b8', shade='#a89080'), thick=0.03)
    for r in range(6):
        for c in range(9):
            K.box((1.2, 0.1, 1.5), (-9 + c * 2.25, 19.9, 2 + r * 3.0), K.toon('Glass', '#3d5f8f', shade='#263d63', hi='#cfe6ff', steps=(0.5,)),
                  outline=False)
    # парковка с машинами вдоль дальней стороны
    K.box((24, 5, 0.04), (0, 15, 0.02), K.toon('Asphalt', '#5b5f6e', shade='#3b3e4d'), outline=False)
    for i in range(6):
        col = rng.choice(['#e9edf3', '#141418', '#c8141e', '#3a6ac8', '#9aa0b0'])
        (K.gelik if i % 3 == 0 else K.sedan)((-9 + i * 3.6, 15, 0.0), heading=math.pi / 2, col=col, name='Car%d' % i)
    for i in range(6):
        K.tree((rng.choice([-7.0, 7.5]), -4 + i * 3.5, 0.0), h=5.5, seed=seed + i)
    # мамы с колясками и прохожие
    for i in range(3):
        x = -5 + i * 4.5
        K.person((x, 8.5, 0), heading=math.pi / 2 if i % 2 else -math.pi / 2, top=rng.choice(['#ff7eb6', '#7ab8ff', '#ffd54a']),
                 legs='skirt' if i != 1 else '#3a4a6a', girl=i != 1, hair_style='long' if i != 1 else 'spiky',
                 name='Mom%d' % i, expr='smile')
        st = K.toon('Stroller' + str(i), rng.choice(['#3a6ac8', '#e86a5a', '#3ac86a']))
        K.box((0.7, 0.5, 0.4), (x + (0.8 if i % 2 else -0.8), 8.5, 0.6), st, bevel=0.08, thick=0.006)
        for sx in (-0.25, 0.25):
            K.cyl(0.12, 0.05, (x + (0.8 if i % 2 else -0.8) + sx, 8.5, 0.15), K.toon('Tyre', '#151518'), rot=(math.pi / 2, 0, 0), thick=0.004)
    for i in range(3):
        K.walker((rng.uniform(-6, 6), 12.5, 0), heading=math.pi / 2 if i % 2 else -math.pi / 2, speed=1.3, frames=frames,
                 top=rng.choice(['#ff8a2a', '#3a6ac8', '#e83a3a']), name='W%d' % i)
    kids = [((-3, 4.5, 0), '#ff7a7a', True), ((3, 5, 0), '#7ae08a', False), ((-2.4, -2.5, 0), '#c07aff', True)]
    for j, (p, c, g) in enumerate(kids):
        kid(p, heading=rng.uniform(-0.6, 0.6), top=c, girl=g, name='PK%d' % j)
    K.sun(3.5, rot=(math.radians(50), 0, math.radians(150)), col='#fff4e0')


def matinee_hall(seed=6):
    """Актовый зал садика: сцена у +Y (y≈2..4), ряд родителей с телефонами у -Y."""
    rng = random.Random(seed)
    K.sky(top='#3a2a6a', mid='#5a4aa0', horizon='#ffb0c8', strength=0.8)
    K.box((16, 16, 0.1), (0, 0, -0.05), K.toon('Parq', '#c88a5a', shade='#8a5a3a', hi='#e8b080'), outline=False)
    wall = K.toon('WallHall', '#a8d8ff', shade='#6a90c0', steps=(0.35,))
    K.box((16, 0.2, 4.0), (0, 4.6, 2.0), wall, thick=0.02)
    K.box((0.2, 16, 4.0), (-6, 0, 2.0), wall, thick=0.02)
    K.box((0.2, 16, 4.0), (6, 0, 2.0), wall, thick=0.02)
    # сцена-подиум и занавес
    K.box((9, 2.6, 0.3), (0, 3.2, 0.15), K.toon('Stage', '#a0603a', shade='#6a3a2a'), thick=0.01)
    for sx in (-4.0, 4.0):
        K.box((1.4, 0.3, 3.6), (sx, 4.3, 2.0), K.toon('Curtain2', '#c8143a', shade='#6a0a20', hi='#ff6a8a'), bevel=0.05, thick=0.01)
    K.box((9.5, 0.3, 0.6), (0, 4.3, 3.7), K.toon('Curtain2', '#c8143a', shade='#6a0a20', hi='#ff6a8a'), bevel=0.05, thick=0.01)
    # ёлка
    mt = K.toon('Fir', '#2a9a5a', shade='#1a5a3a', hi='#7ae08a')
    for k in range(4):
        K.cyl(0.9 - k * 0.2, 0.7, (1.9, 3.8, 0.6 + k * 0.5), mt, r2=0.15, thick=0.008)
    K.sphere(0.12, (1.9, 3.8, 2.6), K.flat('Star', GOLD, 2.0), outline=False)
    for i in range(18):
        a = rng.uniform(0, 6.28); k = rng.uniform(0, 1)
        K.sphere(0.05, (1.9 + (0.85 - 0.6 * k) * math.cos(a), 3.8 + (0.85 - 0.6 * k) * math.sin(a), 0.5 + k * 1.8),
                 K.flat('Orn' + str(i % 4), ['#ff3a3a', '#ffd54a', '#5ab0ff', '#ffffff'][i % 4], 1.5), outline=False)
    # надпись и снежинки
    K.text('С НОВЫМ ГОДОМ!', 0.35, (0, 4.45, 3.1), K.flat('HallTxt', '#ffffff', 1.0), rot=(math.pi / 2, 0, 0))
    for i in range(14):
        K.sphere(0.08, (rng.uniform(-5.5, 5.5), 4.45, rng.uniform(1.0, 3.4)), K.flat('Snowf', '#ffffff', 1.0),
                 scale=(1, 0.2, 1), outline=False)
    # другие дети-снежинки и зайчики на сцене
    cols = ['#ffffff', '#ffd6e6', '#cfe6ff', '#fff0b0']
    for j, (x, y) in enumerate(((-1.2, 3.1), (-0.75, 3.7), (0.25, 3.7), (0.6, 3.1))):
        kid((x, y, 0.3), heading=rng.uniform(-0.3, 0.3), top=cols[j % 4], girl=j % 2 == 0, name='SK%d' % j)
    # воспитательница
    K.person((-3.4, 2.5, 0.3), heading=0.4, top='#7a4ac8', legs='skirt', girl=True, hair_style='long', name='Teacher', expr='smile')
    K.point((0, 1.0, 3.6), energy=500, col='#fff0e0', r=1.0)
    K.point((-2.5, 2.5, 3.0), energy=200, col='#ffb0d0', r=1.0)
    K.point((2.5, 2.5, 3.0), energy=200, col='#b0d0ff', r=1.0)
    K.sun(1.0, rot=(math.radians(50), 0, math.radians(20)), col='#fff0d8')


def parents_row(y=-1.5, n=7, seed=0, phones=True, x0=-4.5, dx=1.5):
    """Ряд родителей спиной к камере (смотрят в +Y на сцену), телефоны подняты, экраны светятся."""
    rng = random.Random(seed)
    out = []
    for i in range(n):
        g = i % 2 == 0
        p = K.person((x0 + i * dx + rng.uniform(-0.2, 0.2), y + rng.uniform(-0.2, 0.2), 0), heading=math.pi,
                     top=rng.choice(['#ff8a2a', '#3a6ac8', '#e83a3a', '#7a4ac8', '#2a9a5a', '#f2a0c0']),
                     legs='skirt' if g else '#2d3550', girl=g, hair_style='long' if g else 'spiky',
                     hair=rng.choice(['#2a1a10', '#6a4a2a', '#d8b060', '#1f2238']), name='Par%d' % i,
                     arms={1: ((0.26, -0.2, 1.3), (0.08, -0.44, 1.6)), -1: ((-0.26, -0.2, 1.3), (-0.04, -0.44, 1.58))},
                     h=rng.uniform(1.62, 1.85))
        # телефон с ярким экраном (в локальных координатах корня, перед лицом)
        ph = K.box((0.1, 0.012, 0.17), (0.02, -0.47, 1.7), K.toon('PhoneBody', '#1a1a22'), bevel=0.01, thick=0.004)
        ph.parent = p
        sc = K.box((0.085, 0.004, 0.15), (0.02, -0.479, 1.7), K.flat('PhoneScr', '#cfe6ff', 2.5), outline=False)
        sc.parent = p
        out.append(p)
    return out


def tablet(loc, rot=(0, 0, 0), screen='#ff5a7a'):
    K.box((0.32, 0.015, 0.22), loc, K.toon('Tab', '#1a1a22'), rot=rot, bevel=0.015, thick=0.004)
    K.box((0.29, 0.004, 0.19), (loc[0], loc[1] - 0.009, loc[2]), K.flat('TabScr', screen, 2.0), rot=rot, outline=False)


def toy_moto(loc, heading=0.0, col='#e83a3a', name='Moto'):
    """Детский мотоцикл-каталка, перед в +X."""
    root = bpy.data.objects.new(name, None)
    K._new(root)
    mb = K.toon('Moto' + col, col, hi='#ffc0c0', steps=(0.4,))
    mw = K.toon('Tyre', '#151518')
    obs = [K.box((0.42, 0.14, 0.12), (0, 0, 0.22), mb, bevel=0.04, thick=0.006),
           K.box((0.16, 0.12, 0.05), (-0.06, 0, 0.3), K.toon('Seat', '#1a1a22'), bevel=0.02, thick=0.004),
           K.limb((0.18, 0, 0.24), (0.22, 0, 0.4), 0.015, K.toon('Chrome2', '#c0c6d2')),
           K.limb((0.22, -0.12, 0.4), (0.22, 0.12, 0.4), 0.012, K.toon('Chrome2', '#c0c6d2'))]
    for sx in (-0.2, 0.22):
        obs.append(K.cyl(0.09, 0.05, (sx, 0, 0.09), mw, rot=(math.pi / 2, 0, 0), thick=0.005))
    obs.append(K.box((0.02, 0.06, 0.04), (0.26, 0, 0.3), K.flat('MHead', '#e8f4ff', 2.0), outline=False))
    for o in obs:
        o.parent = root
    root.location = loc
    root.rotation_euler = (0, 0, heading)
    return root


def bow(loc, col='#ff3a6a', s=1.0):
    """Подарочный бант на мотоцикле."""
    m = K.toon('Bow' + col, col)
    for sd in (-1, 1):
        K.sphere(0.05 * s, (loc[0] + 0.05 * s * sd, loc[1], loc[2]), m, scale=(1.2, 0.5, 0.8), thick=0.004)
    K.sphere(0.025 * s, loc, m, thick=0.004)
