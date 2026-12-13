"""Планы «Когда ты сын Литвина». Запуск: blender -b --python shots.py -- <shot> <out_dir> [still|anim] [scale]
Каждый план строит свою сцену. Тайминг — TL ниже (длительность плана, когда начинается реплика, интервалы речи)."""
import sys, os, math, json, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector
import kit as K
import mal as M

FPS = 30
# shot: (длительность, начало реплики в плане, интервалы речи внутри отрывка)
TL = {
    's1': (2.6, 0.45, [(0.12, 1.15), (1.3, 1.92)]),
    's2': (2.2, 0.35, [(0.1, 1.5)]),
    's3': (2.5, 0.3, [(0.12, 0.85), (1.0, 1.88)]),
    's4a': (2.3, 0.15, [(0.1, 0.9), (1.4, 2.3)]),
    's4b': (2.6, -2.15, [(2.3, 4.34)]),
    's5a': (2.1, 0.1, [(0.0, 1.6)]),
    's5b': (2.6, -2.0, [(1.7, 4.0)]),
    's6': (3.2, 0.3, [(0.04, 2.5)]),
    's7': (1.9, 0.2, [(0.06, 0.74)]),
    's8': (3.4, 9, []),
}
TLF = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'timeline.json')
if os.path.exists(TLF):
    for k, v in json.load(open(TLF)).items():
        TL[k] = tuple(v)


def nf(shot):
    return max(2, int(round(TL[shot][0] * FPS)))


def speech_frames(shot):
    d, lead, iv = TL[shot]
    out = []
    for a, b in iv:
        f0 = int((lead + a) * FPS) + 1
        f1 = int((lead + b) * FPS) + 1
        f0, f1 = max(1, f0), min(nf(shot), f1)
        if f1 > f0:
            out.append((f0, f1))
    return out


def cam_move(cam, f0, f1, a, b, ta, tb, lens=None, lens2=None, ease=True):
    K.key_cam(cam, f0, a, ta, lens)
    K.key_cam(cam, f1, b, tb, lens2 or lens)
    for fc in K._iter_fcurves(cam):
        for kp in fc.keyframe_points:
            kp.interpolation = 'BEZIER'
            if ease:
                kp.easing = 'EASE_IN_OUT'


def hide_key(ob, f, vis):
    s = ob.get('_s', None)
    if s is None:
        ob['_s'] = list(ob.scale)
        s = ob['_s']
    ob.scale = s if vis else (0.0001, 0.0001, 0.0001)
    ob.keyframe_insert('scale', frame=f)


def talker(shot, loc, heading=0.0, quiet='normal', loud='angry', arms=None, arms_loud=None, name='Baby', **kw):
    """Малыш, который «говорит»: две версии (рот закрыт / открыт) под общим корнем, переключение каждые 3 кадра
    в интервалах речи."""
    mover = bpy.data.objects.new(name + 'Mv', None)
    K._new(mover)
    a = M.baby((0, 0, 0), 0.0, expr=quiet, arms=arms, name=name + 'Q', **kw)
    b = M.baby((0, 0, 0), 0.0, expr=loud, arms=arms_loud or arms, name=name + 'L', **kw)
    for o in (a, b):
        o.parent = mover
    mover.location = loc
    mover.rotation_euler = (0, 0, heading)
    hide_key(a, 1, True); hide_key(b, 1, False)
    for f0, f1 in speech_frames(shot):
        f = f0
        k = 0
        while f < f1:
            hide_key(a, f, k % 2 == 1); hide_key(b, f, k % 2 == 0)
            f += 3 if k % 2 == 0 else 2
            k += 1
        hide_key(a, f1, True); hide_key(b, f1, False)
    for o in (a, b):
        K._const(o)
    return mover


# ---------- планы ----------
def s1():
    """Хук: телефон снимает кроватку, малыш стоит спиной, резко оборачивается и орёт в камеру."""
    M.nursery(seed=0)
    arms = {-1: ((-0.2, -0.12, 0.6), (-0.16, -0.27, 0.72)), 1: ((0.2, -0.12, 0.6), (0.16, -0.27, 0.72))}
    mv = talker('s1', (0, 1.4, 0.5), 0.0, quiet='angry', loud='angry', arms=arms, arms_loud=M.ARMS_POINT)
    mv.rotation_euler = (0, 0, math.pi * 0.45)
    mv.keyframe_insert('rotation_euler', frame=1)
    mv.keyframe_insert('rotation_euler', frame=int(0.3 * FPS))
    mv.rotation_euler = (0, 0, 0)
    mv.keyframe_insert('rotation_euler', frame=int(0.5 * FPS))
    cam = K.camera((0, -1.4, 1.35), (0, 1.4, 1.1), lens=32)
    K.key_cam(cam, 1, (0.1, -1.4, 1.35), (0, 1.4, 1.1), 32)
    K.key_cam(cam, int(0.45 * FPS), (0.08, -1.2, 1.33), (0, 1.4, 1.15), 32)
    K.key_cam(cam, int(0.75 * FPS), (0.0, -0.05, 1.3), (0, 1.4, 1.22), 40)   # рывок на лицо
    K.key_cam(cam, nf('s1'), (0.0, 0.1, 1.29), (0, 1.4, 1.22), 40)


def s2():
    """Родня с телефонами вокруг стульчика; малыш смотрит исподлобья: «Я тиктокер, что ли?»"""
    M.kitchen(seed=1)
    mv = talker('s2', (0, 0.64, 0.5), 0.0, quiet='smirk', loud='angry', arms=M.ARMS_SHRUG, pose='sit')
    rels = [((-0.95, 0.0, 0), '#ff7eb6', True, 'long', '#d8d8d8', 1.6),    # бабушка
            ((0.95, 0.05, 0), '#3a6ac8', False, 'spiky', '#2a1a10', 1.82),  # дядя
            ((-0.75, 1.35, 0), '#ffd54a', True, 'long', '#6a3a1a', 1.7),    # мама
            ((0.8, 1.4, 0), '#2a9a5a', False, 'spiky', '#5a4a3a', 1.75)]    # дед
    for i, (p, c, g, hs, hc, h) in enumerate(rels):
        hd = math.atan2(0 - p[0], -(0.64 - p[1]))   # лицом к малышу
        M.adult(p, heading=hd, top=c, girl=g, hair_style=hs, hair=hc, h=h, name='Rel%d' % i)
    cam = K.camera((0, -1.7, 1.3), (0, 0.6, 1.25), lens=30)
    cam_move(cam, 1, nf('s2'), (-0.4, -3.0, 1.45), (0.1, -2.3, 1.35), (0, 0.6, 1.15), (0, 0.6, 1.2), 26, 30)


def s3():
    """Крупно: малыш на стульчике переворачивает пустую копилку."""
    M.kitchen(seed=1)
    mv = talker('s3', (0, 0.64, 0.5), 0.0, quiet='smirk', loud='angry', arms=M.ARMS_PIGGY, hold='piggy', pose='sit')
    mv.rotation_euler = (0, 0, 0)
    for i, (p, hd, c, g) in enumerate((((-0.75, 1.35, 0), 0, '#ff7eb6', True), ((0.8, 1.4, 0), 0, '#3a6ac8', False))):
        hd = math.atan2(0 - p[0], -(0.64 - p[1]))
        M.adult(p, heading=hd, top=c, girl=g, name='RelB%d' % i, expr='shock')
    cam = K.camera((0, -0.6, 1.4), (0, 0.6, 1.3), lens=34)
    cam_move(cam, 1, nf('s3'), (0.25, -0.95, 1.25), (-0.1, -0.7, 1.2), (0, 0.6, 1.05), (0, 0.6, 1.08), 32, 36)


def _kg(shot):
    M.kindergarten(seed=2)
    M.toy_supercar((0.9, 0.9, 0), heading=math.pi * 0.85, open_trunk=True, s=1.4)
    for j, (p, c, g, hd) in enumerate((((-1.6, 1.8, 0), '#7ab8ff', True, 0.3), ((1.8, 2.2, 0), '#ffd54a', False, -0.5),
                                        ((-2.4, 0.6, 0), '#c07aff', True, 0.7), ((2.6, 1.0, 0), '#7ae08a', False, -0.9))):
        M.kid(p, heading=hd, top=c, girl=g, name='KG%d' % j, expr='happy')
    K.person((-3.2, 2.2, 0), heading=0.6, top='#2a9a5a', legs='skirt', girl=True, hair_style='long', name='Vosp', expr='smile')


def s4a():
    """Садик: малыш у открытого «багажника» суперкара, рядом мальчик с огромными глазами."""
    _kg('s4a')
    talker('s4a', (0.1, 0.2, 0), 0.35, quiet='smirk', loud='happy', arms=M.ARMS_GIVE)
    M.kid((-0.65, 0.0, 0), heading=-0.9, top='#ff7a7a', expr='shock', name='Friend')
    cam = K.camera((-0.2, -1.8, 0.9), (-0.25, 0.1, 0.6), lens=30)
    cam_move(cam, 1, nf('s4a'), (-0.6, -2.0, 0.85), (-0.1, -1.5, 0.75), (-0.2, 0.1, 0.6), (-0.25, 0.1, 0.6), 30, 32)


def s4b():
    """Дарит мотоцикл с бантом: «организуем тебе моторашку», друг сияет."""
    _kg('s4b')
    talker('s4b', (0.1, 0.2, 0), 0.35, quiet='happy', loud='happy', arms=M.ARMS_GIVE)
    M.kid((-0.65, 0.0, 0), heading=-0.9, top='#ff7a7a', expr='happy', name='Friend', arms=M.ARMS_UP)
    mt = M.toy_moto((-0.25, -0.25, 0), heading=0.3)
    M.bow((-0.25, -0.25, 0.48), s=1.4)
    cam = K.camera((0.6, -1.2, 0.6), (-0.3, 0.0, 0.5), lens=28)
    cam_move(cam, 1, nf('s4b'), (0.9, -1.4, 0.55), (0.4, -1.0, 0.7), (-0.3, 0.0, 0.45), (-0.35, 0.0, 0.55), 28, 30)


def _yard_car(shot, x0, x1):
    M.playground(seed=4, frames=(1, nf(shot)))
    car = M.toy_supercar((0, 0, 0), heading=0.0, s=1.5, name='YardCar', open_top=True)
    drv = M.baby((-0.1, 0.0, 0.17), 0.0, expr='smirk', pose='sit', arms=M.ARMS_WHEEL, name='Driver')
    drv.scale = (1 / 1.5,) * 3
    drv.parent = car
    drv.rotation_euler = (0, 0, math.pi / 2)   # лицом вперёд по +X
    car.location = (x0, 0.4, 0.1)
    car.keyframe_insert('location', frame=1)
    car.location = (x1, 0.4, 0.1)
    car.keyframe_insert('location', frame=nf(shot))
    K._lin(car)
    # песок веером из-под колёс
    sand = K.toon('SandP', '#f2d48a', shade='#c8a050')
    rng = random.Random(7)
    for i in range(22):
        f = rng.randint(1, nf(shot) - 6)
        x = x0 + (x1 - x0) * f / nf(shot) - 0.9
        p = K.sphere(0.03, (x, 0.4 + rng.uniform(-0.4, 0.4), 0.12), sand, outline=False, segs=8, rings=4)
        p.scale = (0.001,) * 3; p.keyframe_insert('scale', frame=f - 1)
        p.scale = (1,) * 3; p.keyframe_insert('scale', frame=f); p.keyframe_insert('location', frame=f)
        p.location = (x - rng.uniform(0.3, 0.7), p.location.y + rng.uniform(-0.3, 0.3), 0.12)
        p.keyframe_insert('location', frame=f + 6)
        p.scale = (0.001,) * 3; p.keyframe_insert('scale', frame=f + 7)
    return car


def s5a():
    """Площадка: медленно и важно въезжает в песочницу на электромобиле (общий план)."""
    car = _yard_car('s5a', -2.8, -0.9)
    cam = K.camera((1.5, -3.5, 1.2), (-1.8, 0.4, 0.5), lens=26)
    cam_move(cam, 1, nf('s5a'), (1.8, -3.8, 1.3), (0.8, -3.0, 1.0), (-2.2, 0.4, 0.5), (-1.0, 0.4, 0.5), 26, 28, ease=False)


def s5b():
    """Проводка рядом с машиной, крупно: «на аккурате, на кондициях»."""
    car = _yard_car('s5b', -0.9, 1.2)
    cam = K.camera((0, -1.4, 0.7), (0, 0.4, 0.6), lens=30)
    cam_move(cam, 1, nf('s5b'), (0.6, -1.5, 1.1), (2.6, -1.3, 1.05), (-0.9, 0.4, 0.6), (1.2, 0.4, 0.6), 28, 30, ease=False)


def s6():
    """Утренник: малыш-зайчик на сцене, ряд родителей снимает на телефоны; он злится."""
    M.matinee_hall(seed=6)
    talker('s6', (-0.3, 3.0, 0.3), 0.0, quiet='angry', loud='angry', arms=M.ARMS_SHRUG, costume='bunny', chain=False, cap=False)
    M.parents_row(y=-0.6, n=7, seed=3, x0=-4.0, dx=1.45)
    M.parents_row(y=-1.8, n=6, seed=5, x0=-3.9, dx=1.5)
    cam = K.camera((0, -3.4, 3.0), (-0.3, 3.0, 0.95), lens=34)
    cam_move(cam, 1, nf('s6'), (-0.3, -3.2, 2.9), (-0.3, -1.4, 2.45), (-0.3, 3.0, 0.75), (-0.3, 3.0, 0.9), 32, 55)


def s7():
    """Вечер, двор: малыш поворачивает ключик в электромобиле и уезжает."""
    M.playground(seed=4, frames=(1, nf('s7')))
    bpy.context.scene.world = None
    K.sky(top='#1a2058', mid='#5a4a9a', horizon='#ff9a6a', strength=1.0)
    car = M.toy_supercar((0, 0.4, 0.1), heading=0.0, s=1.5, name='EveCar', open_top=True)
    drv = M.baby((-0.1, 0.0, 0.17), 0.0, expr='smirk', pose='sit', arms=M.ARMS_WHEEL, name='Driver')
    drv.scale = (1 / 1.5,) * 3
    drv.parent = car
    drv.rotation_euler = (0, 0, math.pi / 2)
    key = K.toon('Gold', M.GOLD, shade='#b07a10', hi='#fff2b0', steps=(0.45,))
    k = K.box((0.02, 0.06, 0.02), (0.22, 0.0, 0.45), key, thick=0.003)
    k.parent = car
    k.rotation_euler = (0, 0, 0); k.keyframe_insert('rotation_euler', frame=6)
    k.rotation_euler = (math.pi / 2, 0, 0); k.keyframe_insert('rotation_euler', frame=12)
    car.keyframe_insert('location', frame=16)
    car.location = (4.5, 0.4, 0.1)
    car.keyframe_insert('location', frame=nf('s7'))
    cam = K.camera((0.9, -1.3, 0.9), (0.2, 0.4, 0.6), lens=30)
    cam_move(cam, 1, nf('s7'), (1.3, -1.2, 1.05), (1.6, -1.9, 1.2), (0.0, 0.4, 0.6), (2.5, 0.4, 0.5), 30, 28)


def s8():
    """Концовка-петля: снова кроватка, малыш тычет пальцем в камеру."""
    M.nursery(seed=0)
    M.baby((0, 1.4, 0.5), 0.0, expr='smirk', arms=M.ARMS_POINT, name='BabyEnd')
    cam = K.camera((0, -0.3, 1.3), (0, 1.4, 1.2), lens=36)
    cam_move(cam, 1, nf('s8'), (0.15, -0.5, 1.32), (-0.05, -0.1, 1.28), (0, 1.4, 1.2), (0, 1.4, 1.22), 36, 40)


SHOTS = ['s1', 's2', 's3', 's4a', 's4b', 's5a', 's5b', 's6', 's7', 's8']


def build(shot, scale=1.0, samples=16):
    K.reset()
    sc = K.setup(samples=samples)
    sc.render.resolution_percentage = int(scale * 100)
    sc.frame_start, sc.frame_end = 1, nf(shot)
    globals()[shot]()
    return sc


if __name__ == '__main__':
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    shot, out = argv[0], argv[1]
    mode = argv[2] if len(argv) > 2 else 'still'
    scale = float(argv[3]) if len(argv) > 3 else 1.0
    os.makedirs(out, exist_ok=True)
    sc = build(shot, scale)
    if mode == 'still':
        fr = [int(x) for x in argv[4].split(',')] if len(argv) > 4 else [max(1, nf(shot) // 2)]
        sc.render.image_settings.file_format = 'JPEG'
        sc.render.image_settings.quality = 88
        for f in fr:
            sc.frame_set(f)
            sc.render.filepath = os.path.join(out, '%s_%03d.jpg' % (shot, f))
            bpy.ops.render.render(write_still=True)
    else:
        sc.render.image_settings.file_format = 'JPEG'
        sc.render.image_settings.quality = 92
        sc.render.filepath = os.path.join(out, 'f_')
        bpy.ops.render.render(animation=True)
