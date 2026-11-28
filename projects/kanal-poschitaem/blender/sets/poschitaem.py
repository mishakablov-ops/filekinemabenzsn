"""«Посчитаем вечера» (kanal-poschitaem, второй рекламный ролик воронки, 28.11.2026): та же комната героя и «Метрополис»,
что в «Канале без лица» (projects/kanal-bez-lica/blender/sets/kanal.py — помощники берутся оттуда), но свои планы:
чековый принтер с длинным чеком вечеров, ночь за монтажом, ролик из одной фразы, прогулка по набережной, один ролик на
трёх телефонах, темы, короткий чек «настроим за тебя», слово «чек» в комменты, концовка-квитанция. Сумм нет нигде.

Время внутри плана — shot['events'] (tools/build_timeline.py по таймингам голоса), без них доли длительности.
Планы: printer, night, build, walk, ready, phones, topics, cut, comment, endprint.
"""
import json
import math
import os
import random

import bpy
from mathutils import Vector

import lib
import kanal as KB
import sila_fx as FX
import sila_hero as H

F = lib.sec2f
HERE = os.path.dirname(os.path.abspath(__file__))
for _d in (os.path.join(HERE, '..', '..', 'ui'), os.environ.get('POSCH_UI', '')):
    if _d and _d not in KB.UI_DIRS:
        KB.UI_DIRS.insert(0, _d)
ui, media, _ev = KB.ui, KB.media, KB._ev
DESK, MON, SCR_Z, MON_W, MON_H = KB.DESK, KB.MON, KB.SCR_Z, KB.MON_W, KB.MON_H

# ----------------------------------------------------------------------------- чековый принтер
PRN = Vector((-0.84, 0.86, 0.78))           # центр низа принтера на столе (правый край стола, перед мышью — не на коврике)
PRN_W, PRN_D, PRN_H = 0.12, 0.16, 0.09
SLOT = Vector((PRN.x, 0.80, PRN.z + PRN_H + 0.002))     # щель сверху у переднего края
PAPER_W = 0.1
RISE, ARC_R, BEND_R = 0.1, 0.055, 0.03       # чек поднимается из щели, перегибается вперёд за край стола и падает на пол
FOLD_R, PASS_L = 0.013, 0.36                 # на полу — складки «гармошкой»
TEX_LONG = 3.6                               # длина текстуры receipt_long.png, м (tools/ui_textures.py)
TEX_SHORT = 0.34


def receipt_meta():
    for d in KB.UI_DIRS:
        p = os.path.join(d, 'receipt_long.json') if d else ''
        if p and os.path.exists(p):
            return json.load(open(p))
    raise SystemExit('receipt_long.json not found (tools/ui_textures.py)')


def printer(coll):
    body = lib.mat('PrnBody', '#2B2D33', rough=0.42, spec=0.5)
    lid = lib.mat('PrnLid', '#3A3D45', rough=0.35, spec=0.5)
    lib.box((PRN_W, PRN_D, PRN_H - 0.02), (PRN.x, PRN.y, PRN.z), body, bevel=0.012, name='Printer', coll=coll, origin='bottom')
    lib.box((PRN_W - 0.004, PRN_D - 0.05, 0.022), (PRN.x, PRN.y + 0.022, PRN.z + PRN_H - 0.022), lid, bevel=0.01, name='PrnLid',
            coll=coll, origin='bottom')
    lib.box((PRN_W - 0.004, 0.034, 0.02), (PRN.x, PRN.y - 0.06, PRN.z + PRN_H - 0.024), body, bevel=0.008, name='PrnFront',
            coll=coll, origin='bottom')
    lib.box((PAPER_W + 0.006, 0.004, 0.004), (SLOT.x, SLOT.y, SLOT.z - 0.003), lib.mat('PrnSlot', '#0C0C0E', rough=0.8), bevel=0.0,
            name='PrnSlot', coll=coll)
    led = lib.mat('PrnLed', '#3CE07A', emit='#3CE07A', emit_strength=6.0)
    lib.sphere(0.004, (PRN.x + 0.04, PRN.y - PRN_D / 2 - 0.001, PRN.z + 0.05), led, 8, 6, name='PrnLed', coll=coll)
    lib.box((0.03, 0.006, 0.012), (PRN.x - 0.03, PRN.y - PRN_D / 2 - 0.002, PRN.z + 0.05), lib.mat('PrnBtn', '#55585F', rough=0.5),
            bevel=0.002, name='PrnBtn', coll=coll)
    for sx in (-1, 1):                                      # резиновые ножки, принтер стоит на столе
        for sy in (-1, 1):
            lib.cyl(0.008, 0.004, (PRN.x + sx * 0.045, PRN.y + sy * 0.06, PRN.z), lib.mat('PrnFoot', '#111111', rough=0.9), verts=10,
                    name='PrnFoot', coll=coll, origin='bottom')


def _arc(c, r, a0, a1, step=0.004):
    n = max(2, int(abs(a1 - a0) * r / step))
    return [(c[0] + r * math.cos(a0 + (a1 - a0) * i / n), c[1] + r * math.sin(a0 + (a1 - a0) * i / n)) for i in range(1, n + 1)]


def _line(a, b, step=0.004):
    n = max(1, int(math.dist(a, b) / step))
    return [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(1, n + 1)]


def long_profile():
    """Профиль длинного чека в плоскости (d — вперёд от щели к краю стола, z — вверх от щели): подъём, перегиб, падение
    за краем стола, изгиб на полу, гармошка из PASS_L-проходов. Возвращает [(d, z, w_off)]."""
    zf = -SLOT.z + 0.0012                           # пол
    pts = [(0.0, 0.0)]
    pts += _line(pts[-1], (0.0, RISE))
    pts += _arc((ARC_R, RISE), ARC_R, math.pi, 0.0)                 # через верх вперёд
    d_drop = 2 * ARC_R
    pts += _line(pts[-1], (d_drop + 0.006, zf + BEND_R))            # падает почти отвесно, чуть отходя от стола
    pts += _arc((d_drop + 0.006 + BEND_R, zf + BEND_R), BEND_R, math.pi, 1.5 * math.pi)
    out = [(d, z, 0.0) for d, z in pts]
    d0, zl = pts[-1]
    rng = random.Random(3)
    direction = 1
    w = 0.0
    z = zl                                          # высота бумаги в начале прохода (после складки — выше слоя)
    for k in range(7):
        # проход лежит на предыдущем слое (+1,6 мм), у складок поднимается к петле: ничего не висит в воздухе
        d1 = d0 + direction * PASS_L * (1.0 - 0.06 * k)
        w1 = w + rng.uniform(-0.025, 0.025)
        seg = []
        if z > zl + 0.001:
            seg += _line((d0, z), (d0 + direction * 0.05, zl))
        seg += _line(seg[-1] if seg else (d0, z), (d1, zl))
        out += [(dd, zz, w + (w1 - w) * i / len(seg)) for i, (dd, zz) in enumerate(seg, 1)]
        w = w1
        c = (d1, zl + FOLD_R)
        a0, a1 = (-0.5 * math.pi, 0.5 * math.pi) if direction > 0 else (-0.5 * math.pi, -1.5 * math.pi)
        out += [(dd, zz, w) for dd, zz in _arc(c, FOLD_R, a0, a1)]
        z = zl + 2 * FOLD_R
        zl += 0.0016
        d0 = d1
        direction = -direction
    return out


def short_profile(h=0.2):
    """Короткий чек: стоит из щели вверх, верх чуть загибается назад (термобумага)."""
    pts = [(0.0, 0.0)] + _line((0.0, 0.0), (0.0, h * 0.75))
    pts += _arc((0.06, h * 0.75), 0.06, math.pi, math.pi * 0.62)
    return [(-d, z, 0.0) for d, z in pts]


def strip_mesh(name, prof, D, W, origin, coll, mat_):
    """Лента бумаги по профилю: точки origin + D*d + Z*z, ширина вдоль W. UV: x — поперёк (0..1 по +W), y — метры от щели."""
    D, W = Vector(D).normalized(), Vector(W).normalized()
    verts, uvs = [], []
    s = 0.0
    prev = None
    for d, z, wo in prof:
        p = Vector(origin) + D * d + Vector((0, 0, z)) + W * wo
        if prev is not None:
            s += (p - prev).length
        prev = p
        verts += [p - W * PAPER_W / 2, p + W * PAPER_W / 2]
        uvs.append(s)
    faces = [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(prof) - 1)]
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    uv = me.uv_layers.new(name='UVMap')
    for f in me.polygons:
        for li in f.loop_indices:
            vi = me.loops[li].vertex_index
            uv.data[li].uv = (float(vi % 2), uvs[vi // 2])
    me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    if mat_:
        me.materials.append(mat_)
    ob = bpy.data.objects.new(name, me)
    lib._link(ob, coll)
    return ob, s


def paper_mat(name, png, tex_len, P_keys, D_keys=()):
    """Термобумага: видна от щели до напечатанного (s <= P + D), после обрыва — с D (бумага ушла вниз по пути на D м).
    Картинка: шапка вверху текстуры, c = P + D - s — метры от шапки; обе стороны с текстом (изнанка зеркалится обратно)."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    N, L = nt.nodes, nt.links
    N.clear()
    out = N.new('ShaderNodeOutputMaterial')
    uvn = N.new('ShaderNodeUVMap')
    uvn.uv_map = 'UVMap'
    sep = N.new('ShaderNodeSeparateXYZ')
    L.new(uvn.outputs['UV'], sep.inputs[0])
    Pv = N.new('ShaderNodeValue')
    Pv.label = 'P'
    Dv = N.new('ShaderNodeValue')
    Dv.label = 'D'

    def math_node(op, a, b=None, val=None):
        n = N.new('ShaderNodeMath')
        n.operation = op
        if hasattr(a, 'bl_idname') or hasattr(a, 'links'):
            L.new(a, n.inputs[0])
        else:
            n.inputs[0].default_value = a
        if b is not None:
            if hasattr(b, 'links'):
                L.new(b, n.inputs[1])
            else:
                n.inputs[1].default_value = b
        return n.outputs[0]

    s = sep.outputs['Y']
    u = sep.outputs['X']
    pd = math_node('ADD', Pv.outputs[0], Dv.outputs[0])
    c = math_node('SUBTRACT', pd, s)
    v = math_node('SUBTRACT', 1.0, math_node('DIVIDE', c, tex_len))
    geo = N.new('ShaderNodeNewGeometry')
    bf = geo.outputs['Backfacing']
    u2 = math_node('ADD', u, math_node('MULTIPLY', bf, math_node('SUBTRACT', 1.0, math_node('MULTIPLY', u, 2.0))))
    comb = N.new('ShaderNodeCombineXYZ')
    L.new(u2, comb.inputs['X'])
    L.new(v, comb.inputs['Y'])
    tex = N.new('ShaderNodeTexImage')
    tex.image = bpy.data.images.load(png, check_existing=True)
    tex.extension = 'EXTEND'
    tex.interpolation = 'Cubic'
    L.new(comb.outputs[0], tex.inputs['Vector'])
    bsdf = N.new('ShaderNodeBsdfPrincipled')
    bsdf.inputs['Roughness'].default_value = 0.55
    try:
        bsdf.inputs['Subsurface Weight'].default_value = 0.08
    except KeyError:
        pass
    L.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
    vis = math_node('MULTIPLY', math_node('GREATER_THAN', c, -0.0005), math_node('GREATER_THAN', s, Dv.outputs[0]))
    tr = N.new('ShaderNodeBsdfTransparent')
    mix = N.new('ShaderNodeMixShader')
    L.new(vis, mix.inputs['Fac'])
    L.new(tr.outputs[0], mix.inputs[1])
    L.new(bsdf.outputs[0], mix.inputs[2])
    L.new(mix.outputs[0], out.inputs['Surface'])
    for prop, val in (('surface_render_method', 'DITHERED'), ('use_transparent_shadow', True), ('use_backface_culling', False)):
        try:
            setattr(m, prop, val)
        except Exception:
            pass
    for sock, keys in ((Pv.outputs[0], P_keys), (Dv.outputs[0], D_keys or [(0.0, 0.0)])):
        for t, val in keys:
            sock.default_value = val
            sock.keyframe_insert('default_value', frame=F(t))
    ad = nt.animation_data
    if ad and ad.action:
        for fc in ad.action.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = 'LINEAR'
    return m


def long_receipt(coll, P_keys, D_keys=()):
    prof = long_profile()
    m = paper_mat('PaperLong', ui('receipt_long'), TEX_LONG, P_keys, D_keys)
    ob, total = strip_mesh('ReceiptLong', prof, (0, -1, 0), (1, 0, 0), SLOT, coll, m)
    return ob, total


def short_receipt(coll, png, P_keys, name='ReceiptShort'):
    m = paper_mat('Paper' + name, ui(png), TEX_SHORT, P_keys)
    ob, total = strip_mesh(name, short_profile(), (0, -1, 0), (1, 0, 0), SLOT, coll, m)
    return ob


def print_keys(t0, t1, P0, P1, n=12):
    """Принтер тянет бумагу рывками строк: ровно, с лёгкой ступенькой (как термопринтер)."""
    keys = []
    for i in range(n + 1):
        w = i / n
        keys.append((t0 + (t1 - t0) * w, P0 + (P1 - P0) * w))
    return keys


# ----------------------------------------------------------------------------- герой за столом
def seated_tired(coll, dur, nod=True):
    h = KB.seated(coll)
    tp = KB.type_pose()
    KB.typing(h, 0, dur * 0.5, tp)
    if nod:
        H.key_pose(h, dur * 0.66, H.pose(tp, head=(0, 28, 6), lean=13.0))       # клюёт носом
        H.key_pose(h, dur * 0.78, H.pose(tp, head=(0, -4, 0), lean=6.0))        # вздрогнул
        H.key_pose(h, dur, H.pose(tp, head=(0, 20, -4), lean=11.0))
    return h


# ============================================================================= планы
def v_printer(shot, fps):
    """Хук: вечер, лампа; из принтера ползёт чек «ВЕЧЕР 9, 10, 11…», перегибается за край стола и стекает на пол.
    Герой за монтажом за ним, лицо видно (камера спереди-справа ниже линии головы, голова монитор не закрывает)."""
    dur = shot['dur']
    rng = random.Random(31)
    coll, out, scr = KB.base(night=True, rng=rng)
    KB.screen(coll, 'Edit', ui('mon_edit'), MON_W, MON_H, scr[0], scr[1], strength=1.4)
    KB.desk_stuff(coll, rng, night=True, mugs=2)
    printer(coll)
    meta = receipt_meta()
    P0 = meta['e9'] - 0.03
    long_receipt(coll, print_keys(0.0, dur, P0, P0 + 0.3 * dur))
    lib.light('AREA', (MON.x, MON.y - 0.25, SCR_Z), (math.radians(90), 0, 0), energy=5, color='#9DB8FF', size=0.6, name='MonGlow',
              coll=coll)
    h = KB.seated(coll)
    tp = KB.type_pose()
    KB.typing(h, 0, dur, tp)
    H.key_pose(h, dur, H.pose(tp, head=(0, 6, 14)))              # к концу косится на чек
    # спереди-справа от героя, со стороны окна: лицо в 3/4 в свете монитора, чек и его падение под край стола
    c0, c1 = (-0.28, 1.12, 1.06), (-0.33, 1.08, 1.04)
    tg0, tg1 = (-1.0, 0.6, 0.93), (-1.0, 0.6, 0.9)
    cam = lib.camera(c0, tg0, 30)
    lib.animate_camera(cam, [(0, c0), (dur, c1)], [(0, tg0), (dur, tg1)])
    cam.data.clip_start = 0.02
    return dict(fill=0.08, exposure=0.15, samples=32, fill_col='#FFD9B0', still_t=0.6, city='dusk')


def v_night(shot, fps):
    """Ночь: камера на чеке у щели — допечатывается «ИТОГО: 30 ВЕЧЕРОВ» (на «тридцать вечеров»), затем отъезжает
    на героя, который клюёт носом над таймлайном; часы бегут, кружки копятся."""
    dur = shot['dur']
    rng = random.Random(32)
    coll, out, scr = KB.base(night=True, rng=rng)
    KB.screen(coll, 'Edit', ui('mon_edit'), MON_W, MON_H, scr[0], scr[1], strength=1.5)
    lib.light('AREA', (MON.x, MON.y - 0.25, SCR_Z), (math.radians(90), 0, 0), energy=6, color='#9DB8FF', size=0.6, name='MonGlow',
              coll=coll)
    _, cups = KB.desk_stuff(coll, rng, night=True, mugs=2)
    for k, grp in enumerate(cups[2:], 2):
        for o in grp:
            FX.key_hide(o, [(0, False), (dur * (0.35 + 0.2 * (k - 1)), True)])
    KB.wall_clock(coll, turns=(4.0, 4.0 / 12), dur=dur)
    printer(coll)
    meta = receipt_meta()
    t_tot = _ev(shot, 'total', dur * 0.3)
    Pend = meta['total'] + 0.06
    long_receipt(coll, [(0.0, Pend - 0.22), (t_tot, Pend), (dur, Pend)])
    seated_tired(coll, dur)
    t_w = _ev(shot, 'wide', dur * 0.55)
    s0, s1 = (-0.78, 0.38, 0.96), (-0.79, 0.42, 0.96)          # крупно щель и чек: итог читается
    st0 = (-0.84, 0.8, 0.94)
    w0, w1 = (-0.3, -0.12, 1.62), (-0.36, -0.02, 1.58)           # сзади-справа: голова слева, монитор и чек справа
    wt = (-1.3, 0.95, 1.0)
    cam = lib.camera(s0, st0, 32)
    lib.animate_camera(cam, [(0, s0), (max(0.3, t_w - 0.5), s1), (t_w + 0.6, w0), (dur, w1)],
                       [(0, st0), (max(0.3, t_w - 0.5), st0), (t_w + 0.6, wt), (dur, wt)])
    cam.data.clip_start = 0.02
    return dict(fill=0.04, exposure=0.1, samples=32, fill_col='#9DB0E0', still_t=0.25, city='night')


def v_build(shot, fps):
    """День: руки печатают одну фразу (камера у клавиатуры справа), камера поднимается к монитору; карточки
    «Сценарий, Голос, 3D, Субтитры» въезжают по словам, справа превью ролика. Принтер стоит, длинный чек лежит на полу."""
    dur = shot['dur']
    rng = random.Random(33)
    coll, out, scr = KB.base(rng=rng)
    KB.desk_stuff(coll, rng, mugs=1)
    printer(coll)
    meta = receipt_meta()
    long_receipt(coll, [(0.0, meta['end'])])
    KB.wall_clock(coll, turns=(0.02, 0.0), dur=dur)
    tt = _ev(shot, 'typed', dur * 0.25)
    st = [_ev(shot, 's%d' % k, tt + (dur - tt) * (0.12 + 0.17 * k)) for k in range(4)]
    items = [('mon2_type0', 0.0), ('mon2_type35', tt * 0.3), ('mon2_type70', tt * 0.6), ('mon2_type100', tt * 0.85),
             ('mon2_build0', tt)] + [('mon2_build%d' % (k + 1), st[k]) for k in range(4)]
    KB.stack(coll, 'Build', items, MON_W, MON_H, scr[0], scr[1], strength=1.3)
    h = KB.seated(coll)
    tp = KB.type_pose()
    KB.typing(h, 0, tt, tp)
    lean_back = H.pose('sit', arm=(18, 22), fore=(24, 62), lean=-9.0, head=(0, -4, 8))
    H.key_pose(h, tt + 0.6, lean_back)
    H.key_pose(h, dur, H.pose(lean_back, head=(0, -2, -6)))
    c = Vector(scr[0])
    k0, k0t = (-0.98, 0.5, 0.97), (-1.38, 0.86, 0.8)            # справа у клавиатуры: руки и экран за ними
    m0, m1 = (c.x + 0.12, c.y - 0.66, c.z + 0.03), (c.x + 0.08, c.y - 0.56, c.z + 0.02)
    cam = lib.camera(k0, k0t, 30)
    lib.animate_camera(cam, [(0, k0), (max(0.4, tt - 0.3), (-1.0, 0.46, 1.0)), (tt + 0.5, m0), (dur, m1)],
                       [(0, k0t), (max(0.4, tt - 0.3), (-1.38, 0.9, 0.86)), (tt + 0.5, tuple(c)), (dur, tuple(c))])
    cam.data.clip_start = 0.02
    return dict(fill=0.35, exposure=0.4, samples=32, still_t=0.85, city='day')


def v_phones(shot, fps):
    """Один ролик на трёх телефонах в подставках на столе: три вертикальные ленты (без логотипов — названия плашками
    в KINEMA на словах), каждый телефон чуть подпрыгивает и вспыхивает на своём слове; на «любая» камера отъезжает."""
    dur = shot['dur']
    rng = random.Random(35)
    coll, out, scr = KB.base(rng=rng)
    KB.screen(coll, 'Idle', ui('mon2_build4'), MON_W, MON_H, scr[0], scr[1], strength=1.0)
    for k in range(2):                                           # кружки — стол не пустой
        KB.PR.cup(DESK.x - 0.6 + k * 0.12, DESK.y + 0.14, 0.78, coll, steam=False, coffee='#3E2414', name='PMug%d' % k)
    printer(coll)
    for o in bpy.data.objects:                                   # стул пуст (герой гуляет) и стоит на пути камеры
        if o.name.startswith(('Seat', 'Back', 'Leg', 'Chair')):
            o.hide_render = o.hide_viewport = True
    stand = lib.mat('Stand', '#C9CCD2', rough=0.3, metal=0.6)
    ts = [_ev(shot, 'f%d' % k, dur * (0.2 + 0.22 * k)) for k in range(3)]
    frames = int(round(dur * fps)) + 2
    for k, x in enumerate((-1.74, -1.4, -1.06)):
        y = 0.92
        lib.box((0.12, 0.1, 0.012), (x, y + 0.02, 0.78), stand, bevel=0.004, name='StandFoot', coll=coll, origin='bottom')
        lib.box((0.1, 0.012, 0.13), (x, y + 0.055, 0.785), stand, rot=(math.radians(-15), 0, 0), bevel=0.003, name='StandBack',
                coll=coll, origin='bottom')
        lib.box((0.12, 0.03, 0.012), (x, y - 0.02, 0.79), stand, bevel=0.003, name='StandLip', coll=coll, origin='bottom')
        ph = KB.phone(coll, 'Ph%d' % k)
        ph.location = (x, y + 0.012, 0.79 + KB.PH_H / 2 + 0.004)
        ph.rotation_euler = (math.radians(-15), 0, 0)
        ph.location.y += math.sin(math.radians(15)) * KB.PH_H / 2
        ph.location.z -= (1 - math.cos(math.radians(15))) * KB.PH_H / 2
        KB.phone_screen_on(ph, coll, items=[('phone_feed%d' % k, 0.0)], strength=1.25, movie=media('feed_hero.mp4'),
                           frames=frames)
        base_loc = ph.location.copy()
        t = ts[k]
        for tt, dz, sc_ in ((0.0, 0.0, 1.0), (t - 0.05, 0.0, 1.0), (t + 0.08, 0.025, 1.05), (t + 0.28, 0.0, 1.0)):
            ph.location = base_loc + Vector((0, 0, dz))
            ph.scale = (sc_, sc_, sc_)
            ph.keyframe_insert('location', frame=F(max(0.0, tt)))
            ph.keyframe_insert('scale', frame=F(max(0.0, tt)))
        gl = lib.light('POINT', (x, y - 0.25, 0.95), energy=0.0, color='#CFE0FF', size=0.05, name='PhGlow%d' % k, coll=coll)
        KB.pc.key_light(gl, [(0, 0.15), (t - 0.02, 0.15), (t + 0.05, 1.8), (t + 0.5, 0.4), (dur, 0.4)])
    tp = _ev(shot, 'pull', dur * 0.75)
    c0, c1, c2 = (-1.4, 0.24, 1.0), (-1.4, 0.3, 0.99), (-1.4, 0.02, 1.08)
    tg = (-1.4, 0.92, 0.9)
    cam = lib.camera(c0, tg, 34)
    lib.animate_camera(cam, [(0, c0), (max(0.2, tp - 0.1), c1), (dur, c2)], [(0, tg), (dur, (-1.4, 0.92, 0.92))])
    cam.data.clip_start = 0.02
    cam.data.dof.use_dof = True
    cam.data.dof.focus_distance = 0.66
    cam.data.dof.aperture_fstop = 4.0
    return dict(fill=0.35, exposure=0.4, samples=32, still_t=0.6, city='day')


def v_topics(shot, fps):
    """Монитор слева-спереди: плитки тем, на словах отмечаются «Факты, Истории, Юмор, Реклама своего дела»."""
    dur = shot['dur']
    rng = random.Random(36)
    coll, out, scr = KB.base(rng=rng)
    KB.desk_stuff(coll, rng, mugs=1)
    printer(coll)
    ts = [_ev(shot, 't%d' % k, dur * (0.12 + 0.2 * k)) for k in range(4)]
    KB.stack(coll, 'Top', [('mon_topics0', 0.0)] + [('mon_topics%d' % (k + 1), ts[k]) for k in range(4)], MON_W, MON_H, scr[0],
             scr[1], strength=1.3)
    h = KB.seated(coll)
    mp = H.pose('sit', arm=((14, 52), (20, 40)), fore=((10, 95), (12, 70)), head=(0, 4, 0), lean=8.0)
    H.key_pose(h, 0, mp)
    for k, t in enumerate(ts):                                   # кликает мышью на каждую тему
        H.key_pose(h, t - 0.12, H.pose(mp, head=(0, 4, 2 - k)))
        H.key_pose(h, t, H.pose(mp, fore=((10, 95), (14, 66)), head=(0, 5, 2 - k)))
        H.key_pose(h, t + 0.15, H.pose(mp, head=(0, 4, 2 - k)))
    H.key_pose(h, dur, H.pose(mp, head=(0, 2, -6)))
    c = Vector(scr[0])
    c0, c1 = (c.x - 0.26, c.y - 0.62, c.z + 0.03), (c.x - 0.16, c.y - 0.5, c.z + 0.02)
    cam = lib.camera(c0, tuple(c), 30)
    lib.animate_camera(cam, [(0, c0), (dur, c1)], [(0, tuple(c)), (dur, tuple(c))])
    cam.data.clip_start = 0.02
    return dict(fill=0.3, exposure=0.35, samples=32, still_t=0.9, city='day')


def v_cut(shot, fps):
    """День: на «Настроим» длинный чек обрывается у щели и уходит вниз за край стола; принтер печатает короткий:
    «KINEMA · настроим за тебя ✓ · один раз ✓ · дальше — сколько хочешь». Герой за ним откидывается на спинку."""
    dur = shot['dur']
    rng = random.Random(37)
    coll, out, scr = KB.base(rng=rng)
    KB.desk_stuff(coll, rng, mugs=1)
    KB.screen(coll, 'Done', ui('mon2_build4'), MON_W, MON_H, scr[0], scr[1], strength=1.2)
    printer(coll)
    meta = receipt_meta()
    t_cut = _ev(shot, 'cut', 0.35)
    Pend = meta['total'] + 0.06
    fall = 0.9
    D_keys = [(0.0, 0.0), (t_cut, 0.0)] + [(t_cut + 0.7 * (i / 6), fall * (i / 6) ** 2) for i in range(1, 7)]
    long_receipt(coll, [(0.0, Pend)], D_keys)
    r = [_ev(shot, 'r%d' % k, t_cut + 0.6 + 0.9 * k) for k in range(1, 4)]
    # короткий чек: строки выходят по словам (шапка «KINEMA» первой, «СКОЛЬКО ХОЧЕШЬ» — на «сколько хочешь»)
    pk = [(0.0, 0.0), (t_cut + 0.75, 0.0), (r[0] - 0.05, 0.075), (r[1] - 0.05, 0.1), (r[2] - 0.05, 0.135), (r[2] + 0.35, 0.165),
          (dur, 0.165)]
    short_receipt(coll, 'receipt_short', sorted(pk))
    h = KB.seated(coll)
    p0 = KB.type_pose()
    lean_back = H.pose('sit', arm=(18, 22), fore=(24, 62), lean=-9.0, head=(0, -4, 12))
    H.key_pose(h, 0, p0)
    H.key_pose(h, t_cut + 0.3, p0)
    H.key_pose(h, t_cut + 1.0, lean_back)
    H.key_pose(h, dur, H.pose(lean_back, head=(0, -6, 16)))
    c0, c1 = (-0.62, 0.42, 0.98), (-0.64, 0.47, 0.97)
    tg = (-0.84, 0.8, 0.95)
    cam = lib.camera(c0, tg, 30)
    lib.animate_camera(cam, [(0, c0), (dur, c1)], [(0, tg), (dur, (-0.84, 0.8, 0.96))])
    cam.data.clip_start = 0.02
    cam.data.dof.use_dof = True
    cam.data.dof.focus_distance = 0.5
    cam.data.dof.aperture_fstop = 3.2
    return dict(fill=0.35, exposure=0.4, samples=32, still_t=0.9, city='day')


def v_comment(shot, fps):
    """POV на кровати: телефон в руках, в поле комментария печатается «чек», загорается кнопка отправки."""
    dur = shot['dur']
    rng = random.Random(38)
    coll, out, scr = KB.base(rng=rng)
    h, ph = KB._bed_hero(coll, dur)
    t0, t1 = 0.3, _ev(shot, 'typed', dur * 0.5)
    items = [('phone_check0', 0.0)] + [('phone_check%d' % k, t0 + (t1 - t0) * k / 3) for k in range(1, 4)] + \
            [('phone_check4', t1 + 0.25)]
    KB.phone_screen_on(ph, coll, items=items, strength=1.3)
    KB.phone_cam(h, ph, dur)
    return dict(fill=0.25, exposure=0.3, samples=32, still_t=0.8, city='day')


def v_endprint(shot, fps):
    """Концовка в теме «чек»: принтер крупно печатает квитанцию «СПАСИБО · лайк ✓ · подписка ✓ · ИТОГО: ТЫ КРАСАВА»;
    сверху KINEMA кладёт «ПОДДЕРЖИ ЛАЙКОМ И ПОДПИСКОЙ»."""
    dur = shot['dur']
    rng = random.Random(39)
    coll, out, scr = KB.base(rng=rng)
    KB.desk_stuff(coll, rng, mugs=1)
    KB.screen(coll, 'Done', ui('mon2_build4'), MON_W, MON_H, scr[0], scr[1], strength=1.1)
    printer(coll)
    short_receipt(coll, 'receipt_like', [(0.0, 0.0), (0.25, 0.0), (0.9, 0.075), (1.5, 0.12), (2.0, 0.165), (dur, 0.165)],
                  name='ReceiptLike')
    h = KB.seated(coll)
    lb = H.pose('sit', arm=(18, 22), fore=(24, 62), lean=-9.0, head=(0, -4, 14))
    H.key_pose(h, 0, lb)
    H.key_pose(h, dur, H.pose(lb, head=(0, -6, 18)))
    c0, c1 = (-0.66, 0.36, 0.92), (-0.68, 0.42, 0.93)
    tg = (-0.84, 0.8, 0.95)
    cam = lib.camera(c0, tg, 32)
    lib.animate_camera(cam, [(0, c0), (dur, c1)], [(0, tg), (dur, tg)])
    cam.data.clip_start = 0.02
    cam.data.dof.use_dof = True
    cam.data.dof.focus_distance = 0.48
    cam.data.dof.aperture_fstop = 3.0
    return dict(fill=0.35, exposure=0.4, samples=32, still_t=0.8, city='day')


# ============================================================================= улица: набережная «Метрополиса»
WALK_Y = 3.2                                  # променад y 0..14, верх плиты z = 0.3, перила у y = 0.4
GROUND = 0.3


def street(shot, fps, focus, keep_path, preset='golden'):
    import metro
    import metro_build as MB
    import metro_mats as MM
    frames = max(1, int(round(shot['dur'] * fps)))
    MM.set_global('FocusX', focus[0])
    MM.set_global('FocusY', focus[1])
    MM.set_global('FocusR', 300.0)
    MB.build_city(focus=focus, detail_r=300.0, filler=True, fps=fps, frames=frames, night=metro.PRESETS[preset]['night'],
                  keep=keep_path)
    p = metro.apply_preset(preset, shot.get('over'))
    MM.key_time(fps, frames)
    metro.water_probe((focus[0], focus[1], 1.7))
    lib.bloom(0.2, 1.4, 6)
    return p


def v_walk(shot, fps):
    """Набережная на закате: герой идёт к камере с телефоном в руках (1,3 м/с), камера пятится перед ним;
    за ним башни даунтауна и река."""
    dur = shot['dur']
    coll = lib.collection('Walk')
    x0 = -296.0
    speed = 1.3
    x1 = x0 - speed * dur
    h = H.load(coll, (x0, WALK_Y, GROUND), -math.pi / 2)
    base = H.pose('stand', head=(0, 22, 0), **KB.HOLD)
    H.walk(h, 0.0, dur, [(x0, WALK_Y), (x1, WALK_Y)], speed=speed, A=18.0, base=base, arms=False)
    ph = KB.hold_phone(h, KB.phone(coll), 0.0, 'Right', tilt=60)
    KB.phone_screen_on(ph, coll, items=[('phone_ready0', 0.0)], strength=1.2)
    cx0 = x0 - 2.6
    c0, c1 = (cx0, WALK_Y - 0.8, GROUND + 1.3), (cx0 - speed * dur * 0.92, WALK_Y - 0.85, GROUND + 1.27)
    tg0, tg1 = (x0, WALK_Y, GROUND + 1.0), (x1, WALK_Y, GROUND + 1.0)
    cam = lib.camera(c0, tg0, 45)
    lib.animate_camera(cam, [(0, c0), (dur, c1)], [(0, tg0), (dur, tg1)])
    cam.data.clip_start = 0.05
    cam.data.clip_end = 20000.0
    p = street(shot, fps, (x0, WALK_Y), [((c0[0], c0[1]), (c1[0], c1[1]), 1.6), ((x0, WALK_Y), (x1, WALK_Y), 1.6)])
    return dict(fill=0.2, exposure=p['exposure'], samples=32, still_t=0.5, street=True)


def v_ready(shot, fps):
    """У перил набережной: экран телефона крупно, приходит «Ролик готов ✓»; за телефоном в размытии река и закат."""
    dur = shot['dur']
    coll = lib.collection('Ready')
    at = (-300.0, 1.05)
    h = H.load(coll, (at[0], at[1], GROUND), 0.0)            # лицом к реке (-y)
    sp = H.pose('stand', head=(0, 24, 0), **KB.HOLD)
    H.key_pose(h, 0, sp)
    t1 = _ev(shot, 'ping', dur * 0.35)
    H.key_pose(h, t1 + 0.15, H.pose(sp, head=(0, 20, 3)))
    H.key_pose(h, dur, H.pose(sp, head=(0, 21, -2)))
    ph = KB.hold_phone(h, KB.phone(coll), 0.0, 'Right', tilt=60)
    KB.phone_screen_on(ph, coll, items=[('phone_ready0', 0.0), ('phone_ready1', t1)], strength=1.4)
    glow = lib.light('POINT', (0, 0, 0), energy=0.4, color='#FFF1DA', size=0.05, name='PhoneGlow', coll=coll)
    glow.parent = ph
    glow.location = (0, -0.12, 0)
    KB.pc.key_light(glow, [(0, 0.4), (t1, 0.4), (t1 + 0.05, 1.6), (t1 + 0.5, 0.7), (dur, 0.7)])
    KB.phone_cam(h, ph, dur)
    p = street(shot, fps, at, [((at[0], at[1]), (at[0], at[1] + 0.5), 1.6)])
    return dict(fill=0.2, exposure=p['exposure'], samples=32, still_t=0.8, street=True)


# ============================================================================= сборка плана
def build(shot, fps=30):
    res = globals()['v_' + shot['variant']](shot, fps) or {}
    city = res.pop('city', None)
    street_ = res.pop('street', False)
    if city:
        KB.city_view(shot, fps, city)
    KB.hero_tone(shot.get('hero_value', 0.5))
    if not street_ and city != 'night':          # 26.11 (mike «гг слишком яркий»): днём картинка на ~1/4 ступени темнее
        res['exposure'] = round(res.get('exposure', 0.1) - 0.25, 3)
        res['fill'] = round(res.get('fill', 0.6) * 0.6, 3)
    return res
