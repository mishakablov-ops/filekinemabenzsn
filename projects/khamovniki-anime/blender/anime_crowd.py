"""Зимняя массовка Хамовников (v2, 12.12.2026): разные люди (пуховики, шубы, пальто, шапки, шарфы, сумки,
курьеры), идут в обе стороны с разной скоростью, часть стоит с телефоном/кофе."""
import math, random
from mathutils import Vector
import anime_v2 as V

HAIR = ['#1f1a22', '#3a2418', '#5a3624', '#8a5a34', '#d9b06a', '#2a2a36']
IRIS = [('#3b2412', '#c9853a'), ('#2a3a5a', '#6fa0d8'), ('#2a4a3a', '#6fbf8f'), ('#3a2a3a', '#a07ab8')]
EX = ['normal', 'blink', 'smile']


def spec(rng, role=None):
    role = role or rng.choice(['lady', 'lady', 'lady', 'man', 'man', 'girl', 'courier', 'man_coat'])
    hc = rng.choice(HAIR)
    if role == 'lady':
        top = rng.choice(['fur', 'long_puffer', 'coat', 'fur'])
        col = {'fur': rng.choice(['#f2ece2', '#8a6a52', '#2a2228', '#d9c2a6']),
               'long_puffer': rng.choice(['#f3efe6', '#1f1f26', '#c9b49a', '#8f9aa8']),
               'coat': rng.choice(['#c9a27a', '#2a2a32', '#e9dfcf', '#7a2f3a'])}[top]
        return dict(kind='female', top=top, top_col=col, top_col2=_d(col), legs_col=rng.choice(['#1f1f26', '#2b2b33', '#3a3030']),
                    hair=rng.choice(['long', 'bob', 'bun']), hair_col=hc, hair_hi=_l(hc), iris=rng.choice(IRIS),
                    lip=rng.choice(['#d9606e', '#b8404e', '#e08a8a']), boots=True, shoes_col=rng.choice(['#2a2024', '#5a3a2a', '#e9e2d8']),
                    scarf=rng.choice([None, '#c9a27a', '#e9dfcf', '#7a2f3a']),
                    bag=rng.choice([('lux', rng.choice(['#8a1f2c', '#1f1f24', '#e9d9c2', '#c9773a'])), ('shopper', '#f4efe6'), None]),
                    hat=rng.choice([None, None, 'beanie']), hat_col=rng.choice(['#e9e2d8', '#2a2a30', '#c9a27a']),
                    h=rng.uniform(1.6, 1.74), exprs=EX)
    if role == 'girl':
        col = rng.choice(['#ff9ec4', '#9ad0ff', '#c9b4ff', '#ffffff'])
        return dict(kind='female', top='puffer', top_col=col, top_col2=_d(col), legs_col='#2a2a36', hair='long',
                    hair_col=hc, hair_hi=_l(hc), iris=rng.choice(IRIS), boots=True, shoes_col='#f2f2f2',
                    hat='beanie', hat_col=rng.choice(['#ffffff', '#ff6a8a', '#3a3a4a']), scarf=rng.choice([None, '#ffffff']),
                    h=rng.uniform(1.55, 1.66), exprs=EX)
    if role == 'courier':
        return dict(kind='male', top='puffer', top_col='#ffcf2a', top_col2='#e0a81a', legs_col='#2a2a30', hair='short',
                    hair_col=hc, hair_hi=_l(hc), iris=IRIS[0], hat='beanie', hat_col='#2a2a30', shoes_col='#2a2a30',
                    bag=('courier', '#ffcf2a'), h=rng.uniform(1.7, 1.82), exprs=EX)
    if role == 'man_coat':
        col = rng.choice(['#2a2a32', '#5a5a66', '#c9a27a', '#1d2230'])
        return dict(kind='male', top='coat', top_col=col, top_col2=_d(col), legs_col=rng.choice(['#1f1f26', '#3a3a44']),
                    hair='short', hair_col=hc, hair_hi=_l(hc), iris=rng.choice(IRIS), shoes_col='#1f1a1a',
                    scarf=rng.choice(['#7a2f3a', '#c9c2b6', '#2f4a6a', None]), h=rng.uniform(1.75, 1.88),
                    bag=rng.choice([None, ('lux', '#2a1f1a')]), exprs=EX)
    col = rng.choice(['#1f1f26', '#2f3a4a', '#4a5a3a', '#e9e5dc', '#5a2a2a', '#2a4a7a'])
    return dict(kind='male', top='puffer', top_col=col, top_col2=_d(col), legs_col=rng.choice(['#2b3350', '#1f1f26', '#4a4a52']),
                hair='short', hair_col=hc, hair_hi=_l(hc), iris=rng.choice(IRIS), shoes_col=rng.choice(['#f2f2f2', '#1f1a1a']),
                hat=rng.choice([None, 'beanie', 'beanie']), hat_col=rng.choice(['#2a2a30', '#c9302a', '#e9e2d8']),
                h=rng.uniform(1.72, 1.86), exprs=EX)


def _d(h, k=0.82):
    h = h.lstrip('#')
    return '#%02x%02x%02x' % tuple(int(int(h[i:i + 2], 16) * k) for i in (0, 2, 4))


def _l(h):
    h = h.lstrip('#')
    return '#%02x%02x%02x' % tuple(min(255, int(int(h[i:i + 2], 16) * 1.6 + 30)) for i in (0, 2, 4))


def walkers(lanes, f0, f1, seed=0, density=0.12, y_range=(-10, 120), avoid=None, roles=None, z=0.15, near=None):
    """lanes: [(x, direction(+1 — идут к +Y, -1 — к -Y)), ...]. Возвращает список Char.
    density — людей на метр полосы. near: (y_min, y_max) — без людей ближе (чтобы не врезались в камеру)."""
    rng = random.Random(seed)
    out = []
    i = 0
    for x, d in lanes:
        y = y_range[0] + rng.uniform(0, 3)
        while y < y_range[1]:
            sp = rng.uniform(1.2, 1.5)
            if near and near[0] < y < near[1]:
                y += 4
                continue
            sp_spec = spec(rng, rng.choice(roles) if roles else None)
            ch = V.make_char(f'W{seed}_{i}', outline=0.006, **sp_spec)
            heading = math.pi if d > 0 else 0.0
            # стартуем так, чтобы к середине плана человек был около y
            y_start = y - d * sp * (f1 - f0) / 60.0
            V.walk(ch, f0, f1, speed=sp, cycle=int(rng.uniform(22, 26)), phase=rng.randint(0, 20),
                   start=(x + rng.uniform(-0.35, 0.35), y_start), heading=heading, z=z)
            V.blinks(ch, f0, f1, seed=i)
            out.append(ch)
            i += 1
            y += rng.uniform(1.0, 2.0) / density
    return out


def standers(spots, seed=0, z=0.15, f0=1, f1=120):
    """spots: [(x, y, heading, pose)] pose: 'phone' | 'coffee' | 'talk'."""
    rng = random.Random(seed)
    out = []
    for i, (x, y, hd, pose) in enumerate(spots):
        ch = V.make_char(f'S{seed}_{i}', outline=0.006, **spec(rng))
        ch.rig.location = (x, y, z)
        ch.rig.rotation_euler = (0, 0, hd)
        if pose in ('phone', 'coffee'):
            V.set_pose(ch, {'upperarm.R': (-30, 0, -8), 'forearm.R': (-85, 0, 10), 'head': (14, 0, 0)} if pose == 'phone'
                       else {'upperarm.L': (-20, 0, 8), 'forearm.L': (-80, 0, -12)})
        elif pose == 'talk':
            V.set_pose(ch, {'upperarm.L': (-15, 0, 12), 'forearm.L': (-60, 0, -20), 'head': (-4, 0, 10)})
        V.blinks(ch, f0, f1, base='smile' if pose == 'talk' else 'normal', seed=i + 50)
        out.append(ch)
    return out
