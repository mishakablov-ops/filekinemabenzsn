"""Аниме v2 (12.12.2026): материалы с дымкой/римом/узорами, гладкие персонажи на арматуре, нарисованные лица,
пряди волос, зимняя одежда, шаг/сидение/моргание. Опирается на anime_kit (K) для примитивов, камеры, света, текста."""
import bpy, bmesh, math, random, os
from mathutils import Vector, Matrix, Euler
import anime_kit as K

HERE = os.path.dirname(os.path.abspath(__file__))
TEX_DIR = os.environ.get('KH_TEX', os.path.join(HERE, '_tex'))
os.makedirs(TEX_DIR, exist_ok=True)

# ---------------------------------------------------------------- материалы
FOG = {'on': True, 'col': '#c8d6ee', 'start': 12.0, 'end': 260.0, 'max': 0.82}
NIGHT = None   # {'amb': '#rrggbb', 'lit': '#rrggbb', 'warm': '#rrggbb', 'wstep': 0.8} — множители цвета ночью
CHAR_TINT = None  # ночью персонажи рисуются «как днём», умноженные на этот цвет (читаемо)
_M = {}


def reset():
    global NIGHT, CHAR_TINT
    K.reset()
    _M.clear()
    NIGHT = None
    CHAR_TINT = None


def _sock(node, name, typ=None, out=False):
    for s in (node.outputs if out else node.inputs):
        if s.name == name and (typ is None or s.type == typ):
            return s
    raise KeyError(name)


def _mix(nt, fac, a, b, blend='MIX'):
    n = nt.nodes.new('ShaderNodeMix')
    n.data_type = 'RGBA'
    n.blend_type = blend
    if isinstance(fac, (int, float)):
        n.inputs[0].default_value = fac
    else:
        nt.links.new(fac, n.inputs[0])
    for s, v in ((_sock(n, 'A', 'RGBA'), a), (_sock(n, 'B', 'RGBA'), b)):
        if isinstance(v, tuple):
            s.default_value = v
        else:
            nt.links.new(v, s)
    return _sock(n, 'Result', 'RGBA', out=True)


def _math(nt, op, a, b=0.0, clamp=False):
    n = nt.nodes.new('ShaderNodeMath')
    n.operation = op
    n.use_clamp = clamp
    for i, v in enumerate((a, b)):
        if isinstance(v, (int, float)):
            n.inputs[i].default_value = v
        else:
            nt.links.new(v, n.inputs[i])
    return n.outputs[0]


def _ratio(base, shade):
    return tuple(min(4.0, s / max(b, 1e-4)) for b, s in zip(base[:3], shade[:3])) + (1.0,)


def mat(name, col, shade=None, hi=None, step=0.42, hi_step=0.93, emit=0.0, rim=None, fog=True, pattern=None,
        image=None, unique=False, alpha=None, fogk=1.0, floodlit=False, tint=None):
    """Cel-материал v2. pattern: ('brick', col2, mortar, scale, (bw, bh)) | ('noise', col2, scale, amount) |
    ('stripes', col2, period, axis) | ('checker', col2, scale). image: (path, uv_layer, atlas_n, value_name)
    — картинка поверх цвета по альфе (лицо). rim: (col, strength) — блик-контур на освещённой стороне."""
    key = (name, col, shade, hi, step, emit, str(rim), fog, str(pattern), fogk, floodlit, tint)
    if not unique and image is None and key in _M:
        return _M[key]
    base = K.hexc(col)
    shade_c = K.hexc(shade) if shade else (base[0] * 0.55, base[1] * 0.58, base[2] * 0.78 + 0.02, 1)
    if tint:
        tc_ = K.hexc(tint)
        base = tuple(base[i] * tc_[i] for i in range(3)) + (1,)
        shade_c = tuple(shade_c[i] * tc_[i] for i in range(3)) + (1,)
        if hi:
            hh = K.hexc(hi)
            hi = '#%02x%02x%02x' % tuple(int(min(1, hh[i] * tc_[i]) ** (1 / 2.2) * 255) for i in range(3))
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    em = nt.nodes.new('ShaderNodeEmission')
    # базовый цвет (с узором/картинкой)
    c = base
    if pattern:
        tc = nt.nodes.new('ShaderNodeTexCoord')
        kind = pattern[0]
        if kind == 'brick':
            _, c2, mortar, sc, (bw, bh) = pattern[:5]
            plane = pattern[5] if len(pattern) > 5 else 'XY'
            br = nt.nodes.new('ShaderNodeTexBrick')
            br.inputs['Color1'].default_value = base
            br.inputs['Color2'].default_value = K.hexc(c2)
            br.inputs['Mortar'].default_value = K.hexc(mortar)
            br.inputs['Scale'].default_value = sc
            br.inputs['Mortar Size'].default_value = 0.02
            br.inputs['Brick Width'].default_value = bw
            br.inputs['Row Height'].default_value = bh
            br.offset = 0.5
            if plane == 'XY':
                nt.links.new(tc.outputs['Object'], br.inputs['Vector'])
            else:
                sp = nt.nodes.new('ShaderNodeSeparateXYZ')
                cb = nt.nodes.new('ShaderNodeCombineXYZ')
                nt.links.new(tc.outputs['Object'], sp.inputs[0])
                nt.links.new(sp.outputs[plane[0]], cb.inputs[0])
                nt.links.new(sp.outputs[plane[1]], cb.inputs[1])
                nt.links.new(cb.outputs[0], br.inputs['Vector'])
            c = br.outputs['Color']
        elif kind == 'noise':
            _, c2, sc, amt = pattern
            nz = nt.nodes.new('ShaderNodeTexNoise')
            nz.inputs['Scale'].default_value = sc
            nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
            f = _math(nt, 'GREATER_THAN', nz.outputs['Fac'], 1.0 - amt)
            c = _mix(nt, f, base, K.hexc(c2))
        elif kind == 'stripes':
            _, c2, period, axis = pattern
            sep = nt.nodes.new('ShaderNodeSeparateXYZ')
            nt.links.new(tc.outputs['Object'], sep.inputs[0])
            v = _math(nt, 'DIVIDE', sep.outputs['XYZ'.index(axis)], period)
            f = _math(nt, 'GREATER_THAN', _math(nt, 'FRACT', v), 0.5)
            c = _mix(nt, f, base, K.hexc(c2))
        elif kind == 'checker':
            _, c2, sc = pattern
            ch = nt.nodes.new('ShaderNodeTexChecker')
            ch.inputs['Color1'].default_value = base
            ch.inputs['Color2'].default_value = K.hexc(c2)
            ch.inputs['Scale'].default_value = sc
            nt.links.new(tc.outputs['Object'], ch.inputs['Vector'])
            c = ch.outputs['Color']
    if image:
        path, uvname, n_tiles, vname = image
        uv = nt.nodes.new('ShaderNodeUVMap')
        uv.uv_map = uvname
        sep = nt.nodes.new('ShaderNodeSeparateXYZ')
        nt.links.new(uv.outputs['UV'], sep.inputs[0])
        val = nt.nodes.new('ShaderNodeValue')
        val.name = vname
        val.label = vname
        val.outputs[0].default_value = 0.0
        u = _math(nt, 'DIVIDE', _math(nt, 'ADD', sep.outputs['X'], val.outputs[0]), float(n_tiles))
        comb = nt.nodes.new('ShaderNodeCombineXYZ')
        nt.links.new(u, comb.inputs[0])
        nt.links.new(sep.outputs['Y'], comb.inputs[1])
        im = nt.nodes.new('ShaderNodeTexImage')
        im.image = bpy.data.images.load(path, check_existing=True)
        im.extension = 'CLIP'
        im.interpolation = 'Linear'
        nt.links.new(comb.outputs[0], im.inputs['Vector'])
        icol = im.outputs['Color']
        if tint:
            icol = _mix(nt, 1.0, icol, K.hexc(tint), 'MULTIPLY')
        c = _mix(nt, im.outputs['Alpha'], c, icol)
    # освещение -> ступени
    dif = nt.nodes.new('ShaderNodeBsdfDiffuse')
    dif.inputs[0].default_value = (1, 1, 1, 1)
    s2r = nt.nodes.new('ShaderNodeShaderToRGB')
    bw = nt.nodes.new('ShaderNodeRGBToBW')
    nt.links.new(dif.outputs[0], s2r.inputs[0])
    nt.links.new(s2r.outputs[0], bw.inputs[0])
    L = bw.outputs[0]
    if emit > 0:
        col_out = c
    elif NIGHT and not floodlit:
        lit = _math(nt, 'GREATER_THAN', L, step)
        shadow = _mix(nt, 1.0, _mix(nt, 1.0, c, _ratio(base, shade_c), 'MULTIPLY'), K.hexc(NIGHT['amb']), 'MULTIPLY')
        litc = _mix(nt, 1.0, c, K.hexc(NIGHT['lit']), 'MULTIPLY')
        col_out = _mix(nt, lit, shadow, litc)
        won = _math(nt, 'GREATER_THAN', L, NIGHT.get('wstep', 0.8))
        col_out = _mix(nt, won, col_out, _mix(nt, 1.0, c, K.hexc(NIGHT['warm']), 'MULTIPLY'))
    else:
        lit = _math(nt, 'GREATER_THAN', L, step)
        shadow = _mix(nt, 1.0, c, _ratio(base, shade_c), 'MULTIPLY')
        col_out = _mix(nt, lit, shadow, c)
        if hi and not NIGHT:
            hon = _math(nt, 'GREATER_THAN', L, hi_step)
            col_out = _mix(nt, hon, col_out, _mix(nt, 1.0, c, _ratio(base, K.hexc(hi)), 'MULTIPLY'))
        if rim:
            lw = nt.nodes.new('ShaderNodeLayerWeight')
            lw.inputs['Blend'].default_value = 0.5
            edge = _math(nt, 'GREATER_THAN', lw.outputs['Facing'], 0.8)
            f = _math(nt, 'MULTIPLY', _math(nt, 'MULTIPLY', edge, lit), rim[1])
            col_out = _mix(nt, f, col_out, K.hexc(rim[0]))
    if fog and FOG['on']:
        cd = nt.nodes.new('ShaderNodeCameraData')
        mr = nt.nodes.new('ShaderNodeMapRange')
        mr.clamp = True
        nt.links.new(cd.outputs['View Z Depth'], mr.inputs['Value'])
        mr.inputs['From Min'].default_value = FOG['start']
        mr.inputs['From Max'].default_value = FOG['end']
        mr.inputs['To Min'].default_value = 0.0
        mr.inputs['To Max'].default_value = FOG['max'] * (0.45 if emit > 0 else 1.0) * fogk
        col_out = _mix(nt, mr.outputs['Result'], col_out, K.hexc(FOG['col']))
    if isinstance(col_out, tuple):
        em.inputs[0].default_value = col_out
    else:
        nt.links.new(col_out, em.inputs[0])
    em.inputs[1].default_value = emit if emit > 0 else 1.0
    if alpha is not None:
        tr = nt.nodes.new('ShaderNodeBsdfTransparent')
        mx = nt.nodes.new('ShaderNodeMixShader')
        mx.inputs[0].default_value = alpha
        nt.links.new(tr.outputs[0], mx.inputs[1])
        nt.links.new(em.outputs[0], mx.inputs[2])
        nt.links.new(mx.outputs[0], out.inputs[0])
        m.blend_method = 'BLEND' if hasattr(m, 'blend_method') else None
        try:
            m.surface_render_method = 'BLENDED'
        except Exception:
            pass
    else:
        nt.links.new(em.outputs[0], out.inputs[0])
    if not unique and image is None:
        _M[key] = m
    return m


def glow(name, col, strength=3.0):
    return mat(name, col, emit=strength)


OUT_COL = '#1b1726'


def outline_mat(col=OUT_COL):
    key = ('__outline', col)
    if key in _M:
        return _M[key]
    m = bpy.data.materials.new('Outline' + col)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    em = nt.nodes.new('ShaderNodeEmission')
    em.inputs[0].default_value = K.hexc(col)
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    nt.links.new(em.outputs[0], out.inputs[0])
    m.use_backface_culling = True
    m.use_backface_culling_shadow = True
    _M[key] = m
    return m


def assign(ob, m, outline=0.01, ocol=OUT_COL):
    ob.data.materials.clear()
    ob.data.materials.append(m)
    if outline:
        ob.data.materials.append(outline_mat(ocol))
        mod = ob.modifiers.new('Outline', 'SOLIDIFY')
        mod.thickness = outline
        mod.offset = 1.0
        mod.use_flip_normals = True
        mod.use_rim = False
        mod.material_offset = 1
    return ob


# ---------------------------------------------------------------- лофт-трубы
def _frame(t, ref=Vector((1, 0, 0))):
    t = t.normalized()
    x = ref - t * ref.dot(t)
    if x.length < 1e-4:
        x = Vector((0, 1, 0)) - t * t.y
    x.normalize()
    y = t.cross(x)
    return x, y


def loft_bm(rings, segs=14, cap0=True, cap1=True, ref=Vector((1, 0, 0)), bm=None, uv=None, groups=None, dl=None):
    """rings: [(center, rx, ry, weights{bone:w}), ...] — кольца вдоль пути, rx по ref, ry поперёк.
    Возвращает bm. Округлые торцы. weights пишутся в deform-слой (groups: name->index)."""
    bm = bm or bmesh.new()
    dl = dl or bm.verts.layers.deform.verify()
    pts = [Vector(r[0]) for r in rings]
    allrings = []
    n = len(rings)

    def tang(i):
        a = pts[max(0, i - 1)]
        b = pts[min(n - 1, i + 1)]
        return (b - a)
    ext = []
    if cap0:
        t = tang(0).normalized()
        c, rx, ry, w = rings[0]
        r = min(rx, ry)
        ext.append((Vector(c) - t * r * 0.55, rx * 0.62, ry * 0.62, w, 0))
        ext.append((Vector(c) - t * r * 0.85, rx * 0.16, ry * 0.16, w, 0))
    body = []
    for i, (c, rx, ry, w) in enumerate(rings):
        body.append((Vector(c), rx, ry, w, i))
    end = []
    if cap1:
        t = tang(n - 1).normalized()
        c, rx, ry, w = rings[-1]
        r = min(rx, ry)
        end.append((Vector(c) + t * r * 0.55, rx * 0.62, ry * 0.62, w, n - 1))
        end.append((Vector(c) + t * r * 0.85, rx * 0.16, ry * 0.16, w, n - 1))
    seq = list(reversed(ext)) + body + end
    for c, rx, ry, w, i in seq:
        t = tang(i)
        x, y = _frame(t, ref)
        ring = []
        for k in range(segs):
            a = 2 * math.pi * k / segs
            v = bm.verts.new(c + x * math.cos(a) * rx + y * math.sin(a) * ry)
            if groups is not None:
                for bn, ww in w.items():
                    v[dl][groups[bn]] = ww
            ring.append(v)
        allrings.append(ring)
    for r0, r1 in zip(allrings[:-1], allrings[1:]):
        for k in range(segs):
            bm.faces.new((r0[k], r0[(k + 1) % segs], r1[(k + 1) % segs], r1[k]))
    if cap0:
        bm.faces.new(list(reversed(allrings[0])))
    if cap1:
        bm.faces.new(allrings[-1])
    return bm


# ---------------------------------------------------------------- скелет
BONE_NAMES = ['hips', 'spine', 'chest', 'neck', 'head', 'thigh.L', 'shin.L', 'foot.L', 'thigh.R', 'shin.R', 'foot.R',
              'upperarm.L', 'forearm.L', 'hand.L', 'upperarm.R', 'forearm.R', 'hand.R']


def proportions(kind='male'):
    """Точки скелета в метрах для роста 1.75 (масштаб — объектом). Лицо смотрит в -Y."""
    f = kind == 'female'
    P = {}
    P['hip'] = 0.93 if not f else 0.92
    P['hipw'] = 0.092 if not f else 0.098
    P['knee'] = 0.5
    P['ankle'] = 0.085
    P['chest0'] = 1.14
    P['neck0'] = 1.44 if not f else 1.43
    P['head0'] = 1.53
    P['shw'] = 0.2 if not f else 0.175
    P['shz'] = 1.40 if not f else 1.39
    return P


def bones_for(P):
    hz, hw = P['hip'], P['hipw']
    B = [('hips', (0, 0, hz - 0.03), (0, 0, P['chest0']), None),
         ('spine', (0, 0, P['chest0']), (0, 0, 1.3), 'hips'),
         ('chest', (0, 0, 1.3), (0, 0, P['neck0']), 'spine'),
         ('neck', (0, 0, P['neck0']), (0, 0.0, P['head0']), 'chest'),
         ('head', (0, 0, P['head0']), (0, 0, P['head0'] + 0.24), 'neck')]
    for s, sfx in ((1, '.L'), (-1, '.R')):
        x = hw * s
        B += [('thigh' + sfx, (x, 0, hz), (x * 1.04, -0.005, P['knee']), 'hips'),
              ('shin' + sfx, (x * 1.04, -0.005, P['knee']), (x * 1.06, 0.01, P['ankle']), 'thigh' + sfx),
              ('foot' + sfx, (x * 1.06, 0.01, P['ankle']), (x * 1.08, -0.13, 0.03), 'shin' + sfx)]
        sx = P['shw'] * s
        B += [('upperarm' + sfx, (sx, 0.0, P['shz']), (sx * 1.27, 0.015, P['shz'] - 0.29), 'chest'),
              ('forearm' + sfx, (sx * 1.27, 0.015, P['shz'] - 0.29), (sx * 1.38, -0.02, P['shz'] - 0.53), 'upperarm' + sfx),
              ('hand' + sfx, (sx * 1.38, -0.02, P['shz'] - 0.53), (sx * 1.42, -0.03, P['shz'] - 0.63), 'forearm' + sfx)]
    return B


_ARM_CACHE = {}


def armature_data(kind):
    if kind in _ARM_CACHE and _ARM_CACHE[kind].name in bpy.data.armatures:
        return _ARM_CACHE[kind]
    P = proportions(kind)
    ad = bpy.data.armatures.new('Arm_' + kind)
    tmp = bpy.data.objects.new('_tmp_' + kind, ad)
    K._new(tmp)
    vl = bpy.context.view_layer
    for o in vl.objects:
        o.select_set(False)
    vl.objects.active = tmp
    tmp.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    ebs = {}
    for nm, h, t, par in bones_for(P):
        eb = ad.edit_bones.new(nm)
        eb.head, eb.tail = Vector(h), Vector(t)
        eb.roll = 0.0
        if par:
            eb.parent = ebs[par]
            eb.use_connect = False
        ebs[nm] = eb
    bpy.ops.object.mode_set(mode='OBJECT')
    bpy.data.objects.remove(tmp)
    _ARM_CACHE[kind] = ad
    return ad


# ---------------------------------------------------------------- лицо (PIL-атлас)
EXPRS = ['normal', 'blink', 'smile', 'shock', 'sad', 'serious', 'rub']
FACE = {'x0': -0.105, 'x1': 0.105, 'z0': -0.16, 'z1': 0.05}   # локально от центра головы (R≈0.1)


def face_atlas(key, iris=('#3b2412', '#c9853a'), girl=False, brow='#1f2238', lip=None, blush=False, exprs=EXPRS):
    path = os.path.join(TEX_DIR, f'face_{key}.png')
    if os.path.exists(path):
        return path, len(exprs)
    from PIL import Image, ImageDraw, ImageFilter
    S = 1024  # рисуем 2x, потом уменьшаем
    tiles = []
    for ex in exprs:
        im = Image.new('RGBA', (S, S), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        W = FACE['x1'] - FACE['x0']
        Hh = FACE['z1'] - FACE['z0']

        def P(x, z):
            return ((x - FACE['x0']) / W * S, (FACE['z1'] - z) / Hh * S)

        def hx(h, a=255):
            h = h.lstrip('#')
            return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) + (a,)
        dark = hx('#1a1222')
        for side in (-1, 1):
            ex_c = 0.04 * side
            ez = -0.025
            cx, cy = P(ex_c, ez)
            ew, eh = 0.040 / W * S, (0.040 if girl else 0.034) / Hh * S
            if ex == 'shock':
                eh *= 1.15
                ew *= 1.05
            if ex in ('serious', 'angry', 'yell', 'growl'):
                eh *= 0.72
            if ex == 'smirk':
                eh *= 0.6
            if ex == 'sad':
                eh *= 0.8
            # брови
            by = cy - eh * 0.95 - (0.012 / Hh * S if ex == 'shock' else 0)
            bx0, bx1 = cx - side * ew * 0.55, cx + side * ew * 0.62
            if ex in ('angry', 'yell', 'growl'):
                p0, p1 = (bx0, by + eh * 0.55), (bx1, by - eh * 0.22)
            elif ex == 'smirk':
                p0, p1 = ((bx0, by + eh * 0.3), (bx1, by + eh * 0.05)) if side < 0 else ((bx0, by - eh * 0.2), (bx1, by - eh * 0.35))
            elif ex in ('serious', 'rub'):
                p0, p1 = (bx0, by + eh * 0.28), (bx1, by - eh * 0.1)
            elif ex == 'sad':
                p0, p1 = (bx0, by - eh * 0.22), (bx1, by + eh * 0.18)
            elif ex == 'shock':
                p0, p1 = (bx0, by - eh * 0.05), (bx1, by - eh * 0.12)
            else:
                p0, p1 = (bx0, by + eh * 0.05), (bx1, by - eh * 0.06)
            d.line([p0, ((p0[0] + p1[0]) / 2, min(p0[1], p1[1]) - eh * 0.08), p1], fill=hx(brow),
                   width=int(S * (0.02 if ex in ('angry', 'yell', 'growl') else 0.014)),
                   joint='curve')
            if ex == 'blink':
                pts = [(cx - ew * 0.55, cy + eh * 0.05), (cx, cy + eh * 0.28), (cx + ew * 0.55, cy + eh * 0.05)]
                d.line(pts, fill=dark, width=int(S * 0.012), joint='curve')
                continue
            if ex == 'smile' and not girl:
                # счастливые глаза-дуги
                pts = [(cx - ew * 0.55, cy + eh * 0.2), (cx, cy - eh * 0.2), (cx + ew * 0.55, cy + eh * 0.2)]
                d.line(pts, fill=dark, width=int(S * 0.014), joint='curve')
                continue
            top = cy - eh * 0.5
            bot = cy + eh * 0.5
            # белок
            d.ellipse([cx - ew * 0.5, top, cx + ew * 0.5, bot + eh * 0.08], fill=hx('#fbfcff'))
            d.chord([cx - ew * 0.5, top, cx + ew * 0.5, top + eh * 0.5], 180, 360, fill=hx('#c9d3ea'))
            # радужка
            iw = ew * (0.34 if ex == 'shock' else 0.62)
            ih = eh * (0.5 if ex == 'shock' else 0.98)
            icx = cx + side * ew * (0.0 if ex == 'shock' else 0.04) + (ew * 0.16 if ex == 'smirk' else 0.0)
            icy = cy + eh * 0.06
            if ex == 'rub':
                d.ellipse([icx - iw / 2, icy - ih / 2, icx + iw / 2, icy + ih / 2], fill=hx('#f6c431'))
                f = None
                try:
                    from PIL import ImageFont
                    f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', int(ih * 0.85))
                except Exception:
                    pass
                d.text((icx, icy), '₽', fill=hx('#7a4a00'), font=f, anchor='mm')
            else:
                c0, c1 = hx(iris[0]), hx(iris[1])
                steps = 14
                for k in range(steps):
                    tt = k / (steps - 1)
                    col = tuple(int(c0[j] + (c1[j] - c0[j]) * tt ** 1.4) for j in range(3)) + (255,)
                    yk = icy - ih / 2 + ih * tt * 0.55
                    d.ellipse([icx - iw / 2, yk, icx + iw / 2, icy + ih / 2], fill=col)
                d.ellipse([icx - iw / 2, icy - ih / 2, icx + iw / 2, icy + ih / 2], outline=hx('#24140c'),
                          width=int(S * 0.004))
                pw, ph = iw * (0.32 if ex == 'shock' else 0.42), ih * (0.3 if ex == 'shock' else 0.42)
                d.ellipse([icx - pw / 2, icy - ph / 2 - ih * 0.04, icx + pw / 2, icy + ph / 2 - ih * 0.04],
                          fill=hx('#120a10'))
                # блики
                d.ellipse([icx - iw * 0.42, icy - ih * 0.42, icx - iw * 0.02, icy - ih * 0.06], fill=hx('#ffffff'))
                d.ellipse([icx + iw * 0.1, icy + ih * 0.16, icx + iw * 0.3, icy + ih * 0.34], fill=hx('#ffffff', 220))
            # верхнее веко — толстая линия с хвостиком
            lw = int(S * (0.022 if girl else 0.017))
            lid = [(cx - ew * 0.56, cy - eh * 0.12), (cx - ew * 0.3, top - eh * 0.04), (cx + ew * 0.05, top - eh * 0.08),
                   (cx + ew * 0.4, top), (cx + ew * 0.6, cy - eh * 0.18)]
            if side < 0:
                lid = [(2 * cx - x, y) for x, y in lid]
            if ex in ('sad', 'smirk'):
                lid = [(x, y + eh * 0.12) for x, y in lid]
            d.line(lid, fill=dark, width=lw, joint='curve')
            tip = lid[-1] if side > 0 else lid[0]
            d.polygon([tip, (tip[0] + side * ew * 0.16, tip[1] - eh * (0.24 if girl else 0.12)),
                       (tip[0] - side * ew * 0.08, tip[1] - eh * 0.05)], fill=dark)
            if ex == 'sad':
                # веко прикрывает верх
                d.chord([cx - ew * 0.55, top - eh * 0.1, cx + ew * 0.55, top + eh * 0.55], 180, 360, fill=hx('#ffe3cf'))
                d.line([(x, y + eh * 0.05) for x, y in lid], fill=dark, width=lw, joint='curve')
                d.arc([cx - ew * 0.4, bot - eh * 0.25, cx + ew * 0.4, bot + eh * 0.25], 10, 170, fill=hx('#7fc4ff', 230),
                      width=int(S * 0.008))
            # нижнее веко
            lo = [(cx + side * ew * 0.12, bot + eh * 0.06), (cx + side * ew * 0.42, bot - eh * 0.05)]
            d.line(lo, fill=hx('#5b3a3a'), width=int(S * 0.005))
            if ex == 'shock':
                for k in range(3):
                    xk = cx - ew * 0.3 + k * ew * 0.3
                    d.line([(xk, top - eh * 0.9), (xk, top - eh * 0.6)], fill=hx('#6a7fd0', 170), width=int(S * 0.006))
        # нос
        nx, ny = P(0.004, -0.072)
        d.line([(nx, ny - S * 0.012), (nx + S * 0.008, ny)], fill=hx('#d48d78'), width=int(S * 0.006))
        # рот
        mx, my = P(0.0, -0.103)
        mw = S * 0.05
        if ex == 'shock':
            d.ellipse([mx - mw * 0.45, my - mw * 0.35, mx + mw * 0.45, my + mw * 0.75], fill=hx('#5a1f2a'),
                      outline=dark, width=int(S * 0.005))
            d.ellipse([mx - mw * 0.25, my + mw * 0.25, mx + mw * 0.25, my + mw * 0.65], fill=hx('#d9636e'))
        elif ex in ('smile',):
            d.chord([mx - mw * 0.7, my - mw * 0.45, mx + mw * 0.7, my + mw * 0.75], 0, 180, fill=hx('#5a1f2a'),
                    outline=dark, width=int(S * 0.005))
            d.chord([mx - mw * 0.35, my + mw * 0.15, mx + mw * 0.35, my + mw * 0.72], 180, 360, fill=hx('#d9636e'))
        elif ex == 'rub':
            d.chord([mx - mw * 0.6, my - mw * 0.3, mx + mw * 0.6, my + mw * 0.55], 0, 180, fill=hx('#5a1f2a'),
                    outline=dark, width=int(S * 0.005))
            d.rectangle([mx - mw * 0.45, my + mw * 0.12, mx + mw * 0.45, my + mw * 0.22], fill=hx('#ffffff'))
        elif ex == 'sad':
            d.line([(mx - mw * 0.5, my + mw * 0.15), (mx - mw * 0.2, my), (mx + mw * 0.05, my + mw * 0.1),
                    (mx + mw * 0.3, my), (mx + mw * 0.5, my + mw * 0.15)], fill=dark, width=int(S * 0.007),
                   joint='curve')
        elif ex == 'yell':
            mw = mw * 1.9
            my = my + mw * 0.05
            d.polygon([(mx - mw * 0.62, my - mw * 0.32), (mx + mw * 0.62, my - mw * 0.32), (mx + mw * 0.42, my + mw * 0.62),
                       (mx - mw * 0.42, my + mw * 0.62)], fill=hx('#5a1f2a'), outline=dark)
            d.rectangle([mx - mw * 0.5, my - mw * 0.3, mx + mw * 0.5, my - mw * 0.16], fill=hx('#ffffff'))
            d.ellipse([mx - mw * 0.3, my + mw * 0.3, mx + mw * 0.3, my + mw * 0.6], fill=hx('#d9636e'))
            d.line([(mx - mw * 0.62, my - mw * 0.32), (mx + mw * 0.62, my - mw * 0.32), (mx + mw * 0.42, my + mw * 0.62),
                    (mx - mw * 0.42, my + mw * 0.62), (mx - mw * 0.62, my - mw * 0.32)], fill=dark, width=int(S * 0.006))
        elif ex in ('talk', 'growl'):
            mw = mw * 1.7
            d.ellipse([mx - mw * 0.32, my - mw * 0.18, mx + mw * 0.32, my + mw * 0.42], fill=hx('#5a1f2a'), outline=dark,
                      width=int(S * 0.005))
            d.ellipse([mx - mw * 0.18, my + mw * 0.16, mx + mw * 0.18, my + mw * 0.38], fill=hx('#d9636e'))
        elif ex == 'smirk':
            d.line([(mx - mw * 0.4, my + mw * 0.06), (mx, my + mw * 0.04), (mx + mw * 0.32, my - mw * 0.06),
                    (mx + mw * 0.5, my - mw * 0.2)], fill=hx('#6b2c34'), width=int(S * 0.008), joint='curve')
        elif ex == 'angry':
            d.line([(mx - mw * 0.42, my + mw * 0.12), (mx, my - mw * 0.04), (mx + mw * 0.42, my + mw * 0.12)],
                   fill=hx('#6b2c34'), width=int(S * 0.008), joint='curve')
        else:
            bend = 0.0 if ex == 'serious' else -0.12
            d.line([(mx - mw * 0.42, my), (mx, my + mw * bend * -1), (mx + mw * 0.42, my)], fill=hx('#6b2c34'),
                   width=int(S * 0.007), joint='curve')
        if lip and ex not in ('shock', 'smile', 'yell', 'talk', 'growl'):
            d.ellipse([mx - mw * 0.32, my - mw * 0.1, mx + mw * 0.32, my + mw * 0.2], fill=hx(lip))
        if blush or ex in ('shock', 'smile', 'rub', 'yell'):
            for side in (-1, 1):
                bx, byy = P(0.06 * side, -0.07)
                bl = Image.new('RGBA', (S, S), (0, 0, 0, 0))
                ImageDraw.Draw(bl).ellipse([bx - S * 0.06, byy - S * 0.022, bx + S * 0.06, byy + S * 0.022],
                                           fill=(255, 120, 130, 120))
                bl = bl.filter(ImageFilter.GaussianBlur(S * 0.01))
                im = Image.alpha_composite(im, bl)
                d = ImageDraw.Draw(im)
                for k in range(3):
                    x0 = bx - S * 0.03 + k * S * 0.022
                    d.line([(x0, byy + S * 0.012), (x0 + S * 0.012, byy - S * 0.012)], fill=(230, 90, 110, 200),
                           width=int(S * 0.004))
        if ex in ('angry', 'yell', 'growl'):
            vx, vy = P(0.075, 0.03)
            r_ = S * 0.032
            for a_ in (45, 135, 225, 315):
                ca, sa = math.cos(math.radians(a_)), math.sin(math.radians(a_))
                d.arc([vx + ca * r_ - r_ * 0.8, vy + sa * r_ - r_ * 0.8, vx + ca * r_ + r_ * 0.8, vy + sa * r_ + r_ * 0.8],
                      a_ + 90, a_ + 270, fill=hx('#e0303a'), width=int(S * 0.008))
        tiles.append(im.resize((512, 512), Image.LANCZOS))
    atlas = Image.new('RGBA', (512 * len(tiles), 512), (0, 0, 0, 0))
    for i, t in enumerate(tiles):
        atlas.paste(t, (512 * i, 0))
    atlas.save(path)
    return path, len(exprs)


# ---------------------------------------------------------------- персонаж
SKIN = '#ffe1cc'
SKIN_SH = '#f0a98f'


class Char:
    pass


def _group_ob(name, bm, rig, groups, m, outline=0.008, subsurf=1, smooth=True, uv=None, thick=0.0):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    if smooth:
        me.shade_smooth()
    ob = bpy.data.objects.new(name, me)
    K._new(ob)
    for bn in BONE_NAMES:
        ob.vertex_groups.new(name=bn)
    ob.parent = rig
    am = ob.modifiers.new('Arm', 'ARMATURE')
    am.object = rig
    if subsurf:
        ss = ob.modifiers.new('Sub', 'SUBSURF')
        ss.levels = subsurf
        ss.render_levels = subsurf
    if thick:
        so = ob.modifiers.new('Thick', 'SOLIDIFY')
        so.thickness = thick
        so.offset = -1.0
    assign(ob, m, outline)
    return ob


def _new_bm():
    bm = bmesh.new()
    dl = bm.verts.layers.deform.verify()
    return bm, dl


GI = {n: i for i, n in enumerate(BONE_NAMES)}


def _wv(t, a, b):
    """Вес по параметру t: плавный переход a->b."""
    return {a: 1 - t, b: t} if 0 < t < 1 else ({a: 1.0} if t <= 0 else {b: 1.0})


def _limb_rings(p0, p1, p2, r0, r1, r2, b0, b1, n=7, blend=0.18, pre=None, rr=None):
    """Кольца через сустав p1: веса b0 -> b1 плавно около p1. r — (rx, ry)."""
    p0, p1, p2 = Vector(p0), Vector(p1), Vector(p2)
    rings = []
    if pre:
        rings += pre
    L0 = (p1 - p0).length
    L1 = (p2 - p1).length
    tot = L0 + L1
    for i in range(n):
        s = i / (n - 1)
        d = s * tot
        if d <= L0:
            c = p0.lerp(p1, d / L0)
            rad = (r0[0] + (r1[0] - r0[0]) * d / L0, r0[1] + (r1[1] - r0[1]) * d / L0)
        else:
            c = p1.lerp(p2, (d - L0) / L1)
            u = (d - L0) / L1
            rad = (r1[0] + (r2[0] - r1[0]) * u, r1[1] + (r2[1] - r1[1]) * u)
        if rr:
            rad = rr(s, rad)
        tw = (d - (L0 - blend * tot * 0.5)) / (blend * tot)
        rings.append((c, rad[0], rad[1], _wv(tw, b0, b1)))
    return rings


def _head_bm(R, jaw=0.42, chin=0.13):
    bm, dl = _new_bm()
    bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=20, radius=R)
    for v in bm.verts:
        x, y, z = v.co
        if z < 0:
            t = -z / R
            v.co.x = x * (1 - jaw * t ** 1.5)
            v.co.y = y * (1 - 0.35 * t ** 1.6) - chin * R * t ** 2 * (1 if y < 0 else 0.3)
            v.co.z = z * 1.28
        else:
            v.co.z = z * 1.02
            v.co.y = y * 1.04
        if v.co.y < 0:
            v.co.y *= 0.93  # чуть плоское лицо
    for v in bm.verts:
        v[dl][GI['head']] = 1.0
    return bm, dl


def _uv_face(bm, Rz=0.0):
    uvl = bm.loops.layers.uv.new('Face')
    W = FACE['x1'] - FACE['x0']
    Hh = FACE['z1'] - FACE['z0']
    bm.normal_update()
    for f in bm.faces:
        front = all(l.vert.normal.y < -0.12 and l.vert.co.y < 0 for l in f.loops)
        for l in f.loops:
            x, y, z = l.vert.co
            if front:
                l[uvl].uv = ((x - FACE['x0']) / W, (z - Rz - FACE['z0']) / Hh)
            else:
                l[uvl].uv = (-3.0, -3.0)


def _hair_clump(bm, dl, root, direction, length, width, curl=Vector((0, 0, 0)), flat=0.55, segs=8, gi=None):
    d = Vector(direction).normalized()
    pts = []
    n = 6
    for i in range(n):
        s = i / (n - 1)
        p = Vector(root) + d * length * s + curl * (s ** 2) * length
        w = width * (1 - s ** 1.25) + 0.0015
        pts.append((p, w, w * flat, {'head': 1.0}))
    ref = Vector((0, 0, 1)) if abs(d.z) < 0.8 else Vector((1, 0, 0))
    loft_bm(pts, segs=segs, cap0=True, cap1=False, ref=ref, bm=bm, groups=GI, dl=dl)


def _saw(x):
    f = x - math.floor(x)
    return abs(f * 2 - 1)


def hair_shell(bm, dl, hc, R, th0, th1, edge, r0=1.08, r1=1.14, nv=9, cols=None, top=88.0, yscale=1.06):
    """Оболочка волос: θ (0 = лицо, -Y) от th0 до th1 в градусах, сверху (top°) вниз до edge(θ)°.
    Радиус растёт от r0*R наверху до r1*R у края — пряди отходят от головы."""
    cols = cols or [th0 + (th1 - th0) * i / 40 for i in range(41)]
    grid = []
    for th in cols:
        e = edge(th)
        col = []
        for j in range(nv):
            v = j / (nv - 1)
            ph = math.radians(top + (e - top) * v)
            rr = R * (r0 + (r1 - r0) * v ** 1.6)
            t = math.radians(th)
            p = hc + Vector((math.sin(t) * math.cos(ph) * rr, -math.cos(t) * math.cos(ph) * rr * yscale,
                             math.sin(ph) * rr + R * 0.05))
            vv = bm.verts.new(p)
            vv[dl][GI['head']] = 1.0
            col.append(vv)
        grid.append(col)
    for a, b in zip(grid[:-1], grid[1:]):
        for j in range(nv - 1):
            bm.faces.new((a[j], b[j], b[j + 1], a[j + 1]))
    return grid


def zigzag_cols(th0, th1, n):
    """Столбцы сетки: острия и впадины точно в узлах."""
    cols = []
    for i in range(4 * n + 1):
        cols.append(th0 + (th1 - th0) * i / (4 * n))
    return cols


def _cm(name, col, **kw):
    """Материал персонажа: ночью — «как днём» с тинтом (CHAR_TINT)."""
    if CHAR_TINT:
        kw.setdefault('tint', CHAR_TINT)
        kw.setdefault('floodlit', True)
    return mat(name, col, **kw)


def make_char(name='Hero', kind='male', h=1.75, skin=SKIN, top='hoodie', top_col='#ff8a2a', top_col2=None,
              legs_col='#2b3350', shoes_col='#f5f5f5', sole_col='#c9ccd6', hair='spiky', hair_col='#1f2238',
              hair_hi='#46558e', iris=('#3b2412', '#c9853a'), hat=None, hat_col='#d23c3c', scarf=None, bag=None,
              face_key=None, lip=None, blush=False, girth=1.0, rim=None, outline=0.0062, loc=(0, 0, 0), heading=0.0,
              exprs=EXPRS, skirt=None, boots=False, detail=2, apron=None):
    """Собирает персонажа: rig (объект-арматура) + меши, привязанные к костям. Возвращает Char."""
    ch = Char()
    ch.name = name
    ad = armature_data(kind)
    rig = bpy.data.objects.new(name, ad)
    K._new(rig)
    rig.show_in_front = False
    ch.rig = rig
    P = proportions(kind)
    fem = kind == 'female'
    sk = _cm('Skin' + skin, skin, shade=SKIN_SH, step=0.45, rim=rim)
    g = girth
    parts = []

    # --- голова
    HS = 1.13
    R = 0.1 * HS
    hc = Vector((0, -0.004, P['head0'] + 0.09 * HS))
    bm, dl = _head_bm(0.1, jaw=0.46 if fem else 0.4)
    _uv_face(bm)
    bmesh.ops.scale(bm, verts=bm.verts, vec=(HS, HS, HS))
    bmesh.ops.translate(bm, verts=bm.verts, vec=hc)
    fk = face_key or ('f' if fem else 'm') + '_' + '_'.join(iris).replace('#', '') + ('_l' + lip if lip else '') + \
        '_n%d' % len(exprs) + ('_b' if blush else '')
    apath, ntiles = face_atlas(fk.replace('#', ''), iris=iris, girl=fem, brow=hair_col if hair_col != '#f2e6c8' else '#8a6a3a',
                               lip=lip, blush=blush, exprs=exprs)
    face_m = _cm('Face_' + name, skin, shade=SKIN_SH, step=0.45, image=(apath, 'Face', ntiles, 'EXPR'), rim=rim)
    head = _group_ob(name + '_head', bm, rig, GI, face_m, outline=outline, subsurf=1)
    ch.face_mat = face_m
    ch.exprs = exprs
    parts.append(head)
    # уши
    bm, dl = _new_bm()
    for s in (1, -1):
        loft_bm([(hc + Vector((s * R * 0.93, 0.008, -0.01)), 0.012, 0.02, {'head': 1}),
                 (hc + Vector((s * R * 1.0, 0.012, -0.012)), 0.014, 0.024, {'head': 1})], segs=10, bm=bm, groups=GI,
                dl=dl, ref=Vector((0, 1, 0)))
    parts.append(_group_ob(name + '_ears', bm, rig, GI, sk, outline=outline * 0.7, subsurf=1))
    # шея
    bm, dl = _new_bm()
    loft_bm([(Vector((0, 0.005, P['neck0'] - 0.06)), 0.045, 0.042, {'chest': 1}),
             (Vector((0, 0.005, P['neck0'] + 0.02)), 0.04, 0.038, {'neck': 1}),
             (Vector((0, 0.008, P['head0'] + 0.03)), 0.038, 0.036, {'head': 1})], segs=12, bm=bm, groups=GI, dl=dl)
    parts.append(_group_ob(name + '_neck', bm, rig, GI, sk, outline=0, subsurf=1))

    # --- волосы
    hm = _cm('Hair' + hair_col, hair_col, hi=hair_hi, step=0.4, hi_step=0.78, rim=rim)
    bm, dl = _new_bm()
    if hair != 'bald':
        rng = random.Random(hash(name) & 0xfff)
        if hair == 'spiky':
            # затылок и бока: оболочка с зубцами внизу
            def e_cap(th):
                a_ = abs(((th + 180) % 360) - 180)          # 0 спереди, 180 сзади
                base = 30 - (a_ - 60) * 0.55 if a_ > 60 else 30
                base = max(base, -48)
                n = 14
                return base - (14 if a_ > 70 else 6) * (1 - _saw((th - 60) / 360 * n))
            hair_shell(bm, dl, hc, R, 55, 305, e_cap, r0=1.04, r1=1.13, nv=10, cols=zigzag_cols(55, 305, 14))
            # чёлка: лист с острыми прядями до бровей
            nb = 6

            def e_bang(th):
                k = (th + 62) / 124 * nb
                depth = 26 + 7 * math.cos(math.radians(th) * 1.6)
                return -4 + depth * _saw(k) - 3 * math.cos(math.radians(th))
            hair_shell(bm, dl, hc, R, -62, 62, e_bang, r0=1.06, r1=1.19, nv=10, cols=zigzag_cols(-62, 62, nb),
                       top=86)
            # височные пряди
            for s_ in (1, -1):
                th = 68 * s_
                def e_side(t, s_=s_):
                    return -30 + 22 * _saw((t - 58 * s_) / 22 * 2)
                hair_shell(bm, dl, hc, R, 52 if s_ > 0 else -80, 80 if s_ > 0 else -52, e_side, r0=1.1, r1=1.17, nv=8,
                           cols=zigzag_cols(52 if s_ > 0 else -80, 80 if s_ > 0 else -52, 2), top=40)
            # крупные шипы на макушке и сзади — силуэт как у героя v1
            for (dx, dy, dz, ln, w) in [(-0.75, 0.35, 0.6, 1.05, 0.4), (-0.4, 0.45, 0.85, 1.25, 0.46),
                                        (0.0, 0.4, 1.0, 1.35, 0.48), (0.42, 0.45, 0.82, 1.2, 0.46),
                                        (0.78, 0.35, 0.55, 1.0, 0.4), (-0.45, 0.95, 0.35, 1.05, 0.42),
                                        (0.15, 1.0, 0.45, 1.1, 0.44), (0.6, 0.9, 0.25, 0.95, 0.4),
                                        (-0.15, 0.1, 1.0, 1.05, 0.4), (0.25, -0.1, 1.0, 0.9, 0.36)]:
                d = Vector((dx, dy, dz)).normalized()
                root = hc + d * R * 0.72 + Vector((0, 0, R * 0.05))
                _hair_clump(bm, dl, root, d + Vector((0, 0.15, 0.5)), R * ln * 1.25, R * w,
                            curl=Vector((0, 0.3, -0.1)), flat=0.72, gi=GI)
        elif hair in ('long', 'bob', 'bun', 'short'):
            low = {'long': -62, 'bob': -38, 'bun': 8, 'short': 0}[hair]

            def e_cap2(th):
                a_ = abs(((th + 180) % 360) - 180)
                if a_ <= 55:
                    return 30
                return max(low, 30 - (a_ - 55) * 0.9) - 5 * (1 - _saw((th - 50) / 260 * 12))
            hair_shell(bm, dl, hc, R, 50, 310, e_cap2, r0=1.05, r1=1.12 if hair != 'long' else 1.22, nv=11,
                       cols=zigzag_cols(50, 310, 12))
            nb = 5
            hair_shell(bm, dl, hc, R, -58, 58, lambda th: 4 + 16 * _saw((th + 58) / 116 * nb) - 2 * math.cos(math.radians(th)),
                       r0=1.06, r1=1.16, nv=9, cols=zigzag_cols(-58, 58, nb), top=86)
            if hair == 'bun':
                loft_bm([(hc + Vector((0, R * 0.7, R * 0.9)), R * 0.42, R * 0.42, {'head': 1}),
                         (hc + Vector((0, R * 0.95, R * 1.12)), R * 0.44, R * 0.4, {'head': 1})], segs=12, bm=bm,
                        groups=GI, dl=dl)
            if fem and hair in ('long', 'bob'):
                for s_ in (1, -1):
                    root = hc + Vector((s_ * R * 0.92, -R * 0.38, R * 0.3))
                    _hair_clump(bm, dl, root, Vector((s_ * 0.1, -0.12, -1)), R * (2.3 if hair == 'long' else 1.25),
                                R * 0.3, flat=0.5, gi=GI)
        hob = _group_ob(name + '_hair', bm, rig, GI, hm, outline=outline * 0.8, subsurf=1, thick=0.007)
        hob.visible_shadow = False
        parts.append(hob)
    else:
        bm.free()

    # --- шапка
    if hat:
        hmat = _cm('Hat' + hat_col, hat_col, step=0.3)
        bm, dl = _new_bm()
        if hat == 'beanie':
            rings = []
            for i in range(7):
                s = i / 6
                z = R * (-0.05 + 1.25 * s)
                r = R * 1.16 * math.sqrt(max(0.0, 1 - (s * 0.97) ** 2.2)) + 0.004
                rings.append((hc + Vector((0, R * 0.08, z + R * 0.12)), r, r * 1.04, {'head': 1}))
            loft_bm(rings, segs=20, cap0=True, cap1=True, bm=bm, groups=GI, dl=dl, ref=Vector((1, 0, 0)))
            parts.append(_group_ob(name + '_hat', bm, rig, GI, hmat, outline=outline, subsurf=1))
            bm, dl = _new_bm()
            loft_bm([(hc + Vector((0, R * 0.08, R * 0.0)), R * 1.2, R * 1.24, {'head': 1}),
                     (hc + Vector((0, R * 0.08, R * 0.32)), R * 1.18, R * 1.22, {'head': 1})], segs=20, bm=bm,
                    groups=GI, dl=dl)
            parts.append(_group_ob(name + '_hatband', bm, rig, GI,
                                   _cm('HatB' + hat_col, hat_col, pattern=('stripes', '#000000', 0.012, 'X'), step=0.3)
                                   if False else hmat, outline=outline, subsurf=1))
            bm, dl = _new_bm()
            loft_bm([(hc + Vector((0, R * 0.1, R * 1.45)), R * 0.32, R * 0.32, {'head': 1}),
                     (hc + Vector((0, R * 0.1, R * 1.6)), R * 0.34, R * 0.34, {'head': 1})], segs=12, bm=bm,
                    groups=GI, dl=dl)
            parts.append(_group_ob(name + '_pom', bm, rig, GI, _cm('Pom', '#f4f1ea', step=0.3), outline=outline, subsurf=2))
        elif hat == 'ushanka':
            loft_bm([(hc + Vector((0, R * 0.05, R * 0.2)), R * 1.28, R * 1.3, {'head': 1}),
                     (hc + Vector((0, R * 0.05, R * 0.9)), R * 1.22, R * 1.25, {'head': 1}),
                     (hc + Vector((0, R * 0.05, R * 1.25)), R * 0.9, R * 0.95, {'head': 1})], segs=20, bm=bm,
                    groups=GI, dl=dl)
            for s in (1, -1):
                loft_bm([(hc + Vector((s * R * 1.12, R * 0.05, R * 0.1)), R * 0.22, R * 0.55, {'head': 1}),
                         (hc + Vector((s * R * 1.1, R * 0.05, -R * 0.6)), R * 0.2, R * 0.48, {'head': 1})], segs=10,
                        bm=bm, groups=GI, dl=dl, ref=Vector((0, 1, 0)))
            parts.append(_group_ob(name + '_hat', bm, rig, GI, hmat, outline=outline, subsurf=1))

    # --- торс / верхняя одежда
    tm = _cm('Top' + top_col, top_col, step=0.22, rim=rim)
    tm2 = _cm('Top2' + (top_col2 or top_col), top_col2 or top_col, step=0.22, rim=rim)
    hz = P['hip']
    shz = P['shz']
    sw = P['shw']
    bm, dl = _new_bm()
    if top == 'shirt':
        prof = [(hz - 0.08, 0.165, 0.112, {'hips': 1}), (hz + 0.05, 0.158, 0.108, {'hips': 0.5, 'spine': 0.5}),
                (hz + 0.2, 0.168, 0.112, {'spine': 1}), (1.28, 0.18, 0.118, {'spine': 0.5, 'chest': 0.5}),
                (1.36, 0.19, 0.115, {'chest': 1}), (shz + 0.02, 0.165, 0.105, {'chest': 1}),
                (shz + 0.06, 0.07, 0.065, {'chest': 1})]
        hem = hz - 0.08
    elif top == 'hoodie':
        prof = [(hz - 0.19, 0.19, 0.134, {'hips': 1}), (hz - 0.07, 0.182, 0.128, {'hips': 1}),
                (hz + 0.1, 0.168, 0.115, {'hips': 0.4, 'spine': 0.6}), (hz + 0.22, 0.178, 0.12, {'spine': 1}),
                (1.28, 0.19, 0.126, {'spine': 0.5, 'chest': 0.5}), (1.36, 0.2, 0.122, {'chest': 1}),
                (shz + 0.02, 0.17, 0.11, {'chest': 1}), (shz + 0.055, 0.08, 0.075, {'chest': 1})]
        hem = hz - 0.19
    elif top in ('coat', 'puffer', 'fur', 'long_puffer'):
        long = top in ('coat', 'fur', 'long_puffer')
        hem = (0.42 if top == 'long_puffer' else 0.52) if long else hz - 0.12
        bulk = {'coat': 1.0, 'puffer': 1.16, 'long_puffer': 1.15, 'fur': 1.2}[top]
        prof = []
        if long:
            prof += [(hem, 0.2 * bulk, 0.15 * bulk, {'hips': 1}), (hz - 0.2, 0.185 * bulk, 0.135 * bulk, {'hips': 1})]
        prof += [(hz - 0.1, 0.18 * bulk, 0.125 * bulk, {'hips': 1}), (hz + 0.05, 0.17 * bulk, 0.118 * bulk, {'hips': 0.5, 'spine': 0.5}),
                 (hz + 0.2, 0.175 * bulk, 0.12 * bulk, {'spine': 1}), (1.28, 0.19 * bulk, 0.128 * bulk, {'spine': 0.5, 'chest': 0.5}),
                 (1.36, 0.2 * bulk, 0.125 * bulk, {'chest': 1}), (shz + 0.02, 0.17 * bulk, 0.112 * bulk, {'chest': 1}),
                 (shz + 0.06, 0.07 * bulk + 0.02, 0.07 * bulk + 0.01, {'chest': 1})]
        if fem and long:
            prof = [(z, rx * (0.95 if z > hz else 1.0), ry, w) for z, rx, ry, w in prof]
    else:
        prof = []
    if fem:
        prof = [(z, rx * (0.9 if z > hz + 0.15 else 1.04), ry * 0.97, w) for z, rx, ry, w in prof]
    if top in ('puffer', 'long_puffer'):
        q = []
        for i in range(len(prof) - 1):
            z0, z1 = prof[i][0], prof[i + 1][0]
            nseg = max(1, int((z1 - z0) / 0.085))
            for k in range(nseg):
                tt = k / nseg
                rx = prof[i][1] + (prof[i + 1][1] - prof[i][1]) * tt
                ry = prof[i][2] + (prof[i + 1][2] - prof[i][2]) * tt
                bump = 1.0 if k % 2 == 0 else 1.06
                q.append((z0 + (z1 - z0) * tt, rx * bump, ry * bump, prof[i][3] if tt < 0.5 else prof[i + 1][3]))
        q.append(prof[-1])
        prof = q
    rings = [(Vector((0, 0.004, z)), rx * g, ry * g, w) for z, rx, ry, w in prof]
    loft_bm(rings, segs=20, cap0=False, cap1=True, bm=bm, groups=GI, dl=dl)
    # подол закрыть кольцом-резинкой
    ch.hem = hem
    parts.append(_group_ob(name + '_top', bm, rig, GI, tm, outline=outline, subsurf=1))
    # дно (низ куртки внутри)
    bm, dl = _new_bm()
    loft_bm([(Vector((0, 0.004, hem - 0.002)), prof[0][1] * g * 0.98, prof[0][2] * g * 0.98, {'hips': 1}),
             (Vector((0, 0.004, hem + 0.05)), prof[0][1] * g * 0.7, prof[0][2] * g * 0.7, {'hips': 1})],
            segs=20, cap0=True, cap1=True, bm=bm, groups=GI, dl=dl)
    parts.append(_group_ob(name + '_inner', bm, rig, GI, _cm('Inner', '#2a2230', step=0.5), outline=0, subsurf=0))
    if top == 'hoodie':
        # резинка подола, капюшон, карман, шнурки
        bm, dl = _new_bm()
        loft_bm([(Vector((0, 0.004, hem - 0.008)), 0.188 * g, 0.132 * g, {'hips': 1}),
                 (Vector((0, 0.004, hem + 0.045)), 0.185 * g, 0.13 * g, {'hips': 1})], segs=20, cap0=False, cap1=False,
                bm=bm, groups=GI, dl=dl)
        parts.append(_group_ob(name + '_hem', bm, rig, GI, tm2, outline=outline, subsurf=1))
        bm, dl = _new_bm()
        pts = []
        for i in range(11):
            a = math.pi * (0.08 + 0.84 * i / 10)
            x = math.cos(a) * 0.08
            y = math.sin(a) * 0.07 + 0.018
            z = shz + 0.05 + 0.03 * math.sin(a)
            r = 0.018 + 0.016 * math.sin(a)
            pts.append((Vector((x, y, z)), r, r * 0.8, {'chest': 1}))
        loft_bm(pts, segs=12, bm=bm, groups=GI, dl=dl, ref=Vector((0, 0, 1)))
        # тело капюшона на спине
        loft_bm([(Vector((0, 0.095, shz + 0.05)), 0.085, 0.025, {'chest': 1}),
                 (Vector((0, 0.128, shz - 0.04)), 0.095, 0.03, {'chest': 1}),
                 (Vector((0, 0.132, shz - 0.13)), 0.055, 0.018, {'chest': 1})], segs=12, bm=bm, groups=GI, dl=dl,
                ref=Vector((1, 0, 0)))
        parts.append(_group_ob(name + '_hood', bm, rig, GI, tm, outline=outline, subsurf=1))
        bm, dl = _new_bm()
        y0 = -0.118 * g
        loft_bm([(Vector((0, y0 - 0.004, hz - 0.06)), 0.11, 0.01, {'hips': 0.6, 'spine': 0.4}),
                 (Vector((0, y0 - 0.008, hz + 0.02)), 0.1, 0.012, {'hips': 0.4, 'spine': 0.6}),
                 (Vector((0, y0 - 0.006, hz + 0.1)), 0.07, 0.01, {'spine': 1})], segs=12, bm=bm, groups=GI, dl=dl,
                ref=Vector((1, 0, 0)))
        parts.append(_group_ob(name + '_pocket', bm, rig, GI, tm2, outline=outline * 0.8, subsurf=1))
        bm, dl = _new_bm()
        for s in (1, -1):
            loft_bm([(Vector((s * 0.032, -0.072, shz + 0.03)), 0.003, 0.003, {'chest': 1}),
                     (Vector((s * 0.036, -0.122 * g, shz - 0.04)), 0.003, 0.003, {'chest': 1}),
                     (Vector((s * 0.038, -0.129 * g, shz - 0.13)), 0.003, 0.003, {'chest': 1})], segs=6, bm=bm,
                    groups=GI, dl=dl)
            loft_bm([(Vector((s * 0.038, -0.129 * g, shz - 0.13)), 0.0048, 0.0048, {'chest': 1}),
                     (Vector((s * 0.038, -0.13 * g, shz - 0.155)), 0.0048, 0.0048, {'chest': 1})], segs=6, bm=bm,
                    groups=GI, dl=dl)
        parts.append(_group_ob(name + '_strings', bm, rig, GI, _cm('String', '#fbf3e6', step=0.3), outline=0.0018,
                               subsurf=0))
    elif top in ('coat', 'fur'):
        bm, dl = _new_bm()  # воротник
        pts = []
        for i in range(13):
            a = 2 * math.pi * i / 12
            pts.append((Vector((math.cos(a) * 0.075, math.sin(a) * 0.07 + 0.01, shz + 0.075)), 0.03, 0.022, {'chest': 1}))
        loft_bm(pts[:-1], segs=10, bm=bm, groups=GI, dl=dl, ref=Vector((0, 0, 1)))
        parts.append(_group_ob(name + '_collar', bm, rig, GI, tm2, outline=outline, subsurf=1))
    if apron:
        am_ = _cm('Apron' + apron, apron, step=0.25)
        bm, dl = _new_bm()
        yy = -prof[2][2] * g - 0.012
        loft_bm([(Vector((0, -0.112 * g, shz - 0.02)), 0.09, 0.008, {'chest': 1}),
                 (Vector((0, -0.124 * g, 1.2)), 0.13, 0.01, {'spine': 1}),
                 (Vector((0, -0.12 * g, hz)), 0.17, 0.012, {'hips': 1}),
                 (Vector((0, -0.13 * g, hz - 0.3)), 0.18, 0.012, {'hips': 1})], segs=10, bm=bm, groups=GI, dl=dl,
                ref=Vector((1, 0, 0)))
        parts.append(_group_ob(name + '_apron', bm, rig, GI, am_, outline=outline, subsurf=1))
    # шарф
    if scarf:
        sm = _cm('Scarf' + scarf, scarf, step=0.3)
        bm, dl = _new_bm()
        pts = []
        for i in range(17):
            a = 2 * math.pi * i / 16
            pts.append((Vector((math.cos(a) * 0.062, math.sin(a) * 0.058 + 0.004, shz + 0.1)), 0.03, 0.026, {'neck': 1}))
        loft_bm(pts[:-1], segs=10, bm=bm, groups=GI, dl=dl, ref=Vector((0, 0, 1)))
        loft_bm([(Vector((0.03, -0.07, shz + 0.08)), 0.032, 0.012, {'chest': 1}),
                 (Vector((0.045, -0.12, shz - 0.12)), 0.03, 0.01, {'chest': 1}),
                 (Vector((0.05, -0.13 * g, shz - 0.22)), 0.03, 0.01, {'chest': 1})], segs=8, bm=bm, groups=GI, dl=dl,
                ref=Vector((1, 0, 0)))
        parts.append(_group_ob(name + '_scarf', bm, rig, GI, sm, outline=outline, subsurf=1))

    # --- руки (рукава + кисти)
    arm_r = 0.064 * (1.18 if top in ('puffer', 'long_puffer', 'fur') else 1.0) * (0.88 if fem else 1.0)
    bm, dl = _new_bm()
    hands = []
    B = {b[0]: b for b in bones_for(P)}
    for sfx in ('.L', '.R'):
        _, sh, el, _ = B['upperarm' + sfx]
        _, el2, wr, _ = B['forearm' + sfx]
        sh = Vector(sh)
        start = sh + Vector((-math.copysign(0.06, sh.x), 0, -0.01))
        rings = _limb_rings(start, el, wr, (arm_r * 1.02, arm_r * 1.06), (arm_r * 0.86, arm_r * 0.84),
                            (arm_r * 0.8, arm_r * 0.78), 'upperarm' + sfx, 'forearm' + sfx, n=9, blend=0.22)
        rings[0] = (rings[0][0], rings[0][1], rings[0][2], {'chest': 0.6, 'upperarm' + sfx: 0.4})
        if top in ('puffer', 'long_puffer'):
            rings = [(c, rx * (1.07 if i % 2 else 1.0), ry * (1.07 if i % 2 else 1.0), w) for i, (c, rx, ry, w) in enumerate(rings)]
        loft_bm(rings, segs=14, bm=bm, groups=GI, dl=dl)
        hands.append((Vector(wr), Vector(B['hand' + sfx][2]), sfx))
    parts.append(_group_ob(name + '_sleeves', bm, rig, GI, tm, outline=outline, subsurf=1))
    bm, dl = _new_bm()
    for wr, tip, sfx in hands:
        loft_bm([(wr + (wr - tip).normalized() * 0.01, arm_r * 0.86, arm_r * 0.84, {'forearm' + sfx: 1}),
                 (wr + (tip - wr).normalized() * 0.012, arm_r * 0.84, arm_r * 0.82, {'forearm' + sfx: 1})], segs=14,
                bm=bm, groups=GI, dl=dl, cap0=False, cap1=False)
    parts.append(_group_ob(name + '_cuffs', bm, rig, GI, tm2, outline=outline, subsurf=1))
    bm, dl = _new_bm()
    for wr, tip, sfx in hands:
        d = (tip - wr).normalized()
        side = 1 if sfx == '.L' else -1
        loft_bm([(wr + d * 0.005, 0.034, 0.025, {'hand' + sfx: 1}), (wr + d * 0.055, 0.041, 0.023, {'hand' + sfx: 1}),
                 (wr + d * 0.105, 0.034, 0.018, {'hand' + sfx: 1})], segs=10, bm=bm, groups=GI, dl=dl,
                ref=Vector((0, 1, 0)))
        th0 = wr + d * 0.03 + Vector((0, -0.02, 0))
        loft_bm([(th0, 0.011, 0.011, {'hand' + sfx: 1}), (th0 + Vector((-side * 0.006, -0.018, -0.035)), 0.009, 0.009,
                                                           {'hand' + sfx: 1})], segs=8, bm=bm, groups=GI, dl=dl)
    parts.append(_group_ob(name + '_hands', bm, rig, GI, sk, outline=outline * 0.8, subsurf=1))

    # --- ноги / низ
    lm = _cm('Legs' + legs_col, legs_col, step=0.22, rim=rim)
    bm, dl = _new_bm()
    if not skirt:
        loft_bm([(Vector((0, 0.006, hz + 0.02)), 0.15 * g * (1.06 if fem else 1), 0.102 * g, {'hips': 1}),
                 (Vector((0, 0.006, hz - 0.06)), 0.158 * g * (1.06 if fem else 1), 0.106 * g, {'hips': 1}),
                 (Vector((0, 0.006, hz - 0.1)), 0.12 * g, 0.09 * g, {'hips': 1})], segs=18, bm=bm, groups=GI, dl=dl)
    leg_r = 0.07 * g * (1.0 if not fem else 0.92)
    for sfx in ('.L', '.R'):
        _, hp, kn, _ = B['thigh' + sfx]
        _, kn2, an, _ = B['shin' + sfx]
        hp = Vector(hp) + Vector((0, 0, 0.04))
        rings = _limb_rings(hp, kn, an, (leg_r * 1.0, leg_r * 1.0), (leg_r * 0.8, leg_r * 0.82),
                            (leg_r * 0.74, leg_r * 0.76), 'thigh' + sfx, 'shin' + sfx, n=10, blend=0.16)
        rings[0] = (rings[0][0], leg_r * 0.85, leg_r * 0.85, {'hips': 0.7, 'thigh' + sfx: 0.3})
        rings[1] = (rings[1][0], rings[1][1] * 1.08, rings[1][2] * 1.08, {'hips': 0.3, 'thigh' + sfx: 0.7})
        if boots:
            rings = [r for r in rings if r[0].z > 0.3]
        loft_bm(rings, segs=14, bm=bm, groups=GI, dl=dl)
    parts.append(_group_ob(name + '_legs', bm, rig, GI, lm, outline=outline, subsurf=1))
    if skirt:
        bm, dl = _new_bm()
        loft_bm([(Vector((0, 0.006, hz + 0.06)), 0.16, 0.11, {'hips': 1}),
                 (Vector((0, 0.006, hz - 0.2)), 0.2, 0.15, {'hips': 1})], segs=18, bm=bm, groups=GI, dl=dl, cap1=False)
        parts.append(_group_ob(name + '_skirt', bm, rig, GI, _cm('Skirt' + skirt, skirt, step=0.25), outline=outline,
                               subsurf=1))
    # обувь
    shm = _cm('Shoe' + shoes_col, shoes_col, step=0.3, rim=rim)
    som = _cm('Sole' + sole_col, sole_col, step=0.3)
    bm, dl = _new_bm()
    bm2, dl2 = _new_bm()
    for sfx in ('.L', '.R'):
        _, an, toe, _ = B['foot' + sfx]
        an = Vector(an)
        x = an.x
        fb = 'foot' + sfx
        if boots:
            loft_bm([(Vector((x, 0.01, 0.42)), leg_r * 0.85, leg_r * 0.85, {'shin' + sfx: 1}),
                     (Vector((x, 0.01, 0.12)), leg_r * 0.8, leg_r * 0.82, {'shin' + sfx: 0.5, fb: 0.5})], segs=12, bm=bm,
                    groups=GI, dl=dl, cap0=False)
        rings = [(Vector((x, 0.05, 0.06)), 0.042, 0.04, {fb: 1}), (Vector((x, 0.0, 0.065)), 0.046, 0.05, {fb: 1}),
                 (Vector((x, -0.07, 0.05)), 0.047, 0.04, {fb: 1}), (Vector((x, -0.13, 0.035)), 0.04, 0.027, {fb: 1})]
        loft_bm(rings, segs=12, bm=bm, groups=GI, dl=dl, ref=Vector((1, 0, 0)))
        rings = [(Vector((x, 0.06, 0.014)), 0.046, 0.014, {fb: 1}), (Vector((x, -0.05, 0.014)), 0.05, 0.015, {fb: 1}),
                 (Vector((x, -0.15, 0.016)), 0.04, 0.013, {fb: 1})]
        loft_bm(rings, segs=12, bm=bm2, groups=GI, dl=dl2, ref=Vector((1, 0, 0)))
    parts.append(_group_ob(name + '_shoes', bm, rig, GI, shm, outline=outline * 0.9, subsurf=1))
    parts.append(_group_ob(name + '_soles', bm2, rig, GI, som, outline=outline * 0.9, subsurf=1))

    # --- сумка
    if bag:
        kind_b, bcol = bag
        bmm = _cm('Bag' + bcol, bcol, step=0.3, hi='#ffffff' if kind_b == 'lux' else None)
        bm, dl = _new_bm()
        if kind_b == 'lux':
            wr = hands[1][0]
            c = wr + Vector((0, 0, -0.13))
            loft_bm([(c + Vector((0, 0, -0.07)), 0.12, 0.05, {'hand.R': 1}), (c + Vector((0, 0, 0.07)), 0.1, 0.045,
                                                                              {'hand.R': 1})], segs=4, bm=bm, groups=GI,
                    dl=dl, ref=Vector((1, 0, 0)))
            parts.append(_group_ob(name + '_bag', bm, rig, GI, bmm, outline=outline, subsurf=0))
        elif kind_b == 'courier':
            loft_bm([(Vector((0, 0.2, 1.0)), 0.2, 0.12, {'chest': 1}), (Vector((0, 0.2, 1.42)), 0.2, 0.12, {'chest': 1})],
                    segs=4, bm=bm, groups=GI, dl=dl, ref=Vector((1, 1, 0)))
            parts.append(_group_ob(name + '_bag', bm, rig, GI, bmm, outline=outline, subsurf=0))
        elif kind_b == 'shopper':
            wr = hands[0][0]
            c = wr + Vector((0.02, 0, -0.2))
            loft_bm([(c + Vector((0, 0, -0.14)), 0.13, 0.05, {'hand.L': 1}), (c + Vector((0, 0, 0.14)), 0.13, 0.05,
                                                                              {'hand.L': 1})], segs=4, bm=bm, groups=GI,
                    dl=dl, ref=Vector((1, 0, 0)))
            parts.append(_group_ob(name + '_bag', bm, rig, GI, bmm, outline=outline, subsurf=0))
    ch.parts = parts
    rig.location = loc
    rig.rotation_euler = (0, 0, heading)
    s = h / (1.75 if not fem else 1.66)
    rig.scale = (s, s, s)
    bpy.context.view_layer.update()
    for pb in rig.pose.bones:
        pb.rotation_mode = 'XYZ'
    rest_pose(ch)
    return ch


# ---------------------------------------------------------------- позы и анимация
def pb(ch, n):
    return ch.rig.pose.bones[n]


def R(deg):
    return math.radians(deg)


def rest_pose(ch):
    for b in ch.rig.pose.bones:
        b.rotation_euler = (0, 0, 0)
        b.location = (0, 0, 0)
    # руки чуть согнуты, не манекен
    for s, sfx in ((1, '.L'), (-1, '.R')):
        pb(ch, 'forearm' + sfx).rotation_euler = (R(-14), 0, 0)
        pb(ch, 'hand' + sfx).rotation_euler = (R(-6), 0, 0)


def set_pose(ch, pose, frame=None):
    """Позы: dict bone -> (rx, ry, rz) в градусах; 'hips_loc' -> (x, y, z) локально кости."""
    for n, v in pose.items():
        if n == 'hips_loc':
            pb(ch, 'hips').location = v
            if frame is not None:
                pb(ch, 'hips').keyframe_insert('location', frame=frame)
            continue
        pb(ch, n).rotation_euler = tuple(R(a) for a in v)
        if frame is not None:
            pb(ch, n).keyframe_insert('rotation_euler', frame=frame)


SIT = {'thigh.L': (-88, 0, -4), 'thigh.R': (-88, 0, 4), 'shin.L': (86, 0, 0), 'shin.R': (86, 0, 0),
       'foot.L': (4, 0, 0), 'foot.R': (4, 0, 0), 'hips_loc': (0, -0.43, 0), 'spine': (-4, 0, 0), 'chest': (6, 0, 0),
       'neck': (8, 0, 0), 'head': (6, 0, 0), 'upperarm.L': (-28, 0, 6), 'upperarm.R': (-28, 0, -6),
       'forearm.L': (-38, 0, -18), 'forearm.R': (-38, 0, 18)}


def _fc_cycle(ob):
    for fc in K._iter_fcurves(ob):
        if not any(m.type == 'CYCLES' for m in fc.modifiers):
            fc.modifiers.new('CYCLES')


def walk(ch, f0, f1, speed=1.35, cycle=24, phase=0, start=(0, 0), heading=0.0, run=False, arms=True, z=0.0):
    """Цикл шага (FK) + перемещение объекта с постоянной скоростью вдоль heading (лицо в -Y до поворота)."""
    rig = ch.rig
    A = 1.5 if run else 1.0
    keys = [  # t, thigh, shin, foot
        (0.0, -24, 6, 8), (0.125, -15, 16, -2), (0.25, -3, 6, 0), (0.375, 9, 5, -4), (0.5, 20, 14, -16),
        (0.625, 10, 52, -6), (0.75, -12, 60, 4), (0.875, -27, 26, 10)]
    for k in range(9):
        t, th, sh, ft = keys[k % 8]
        fr = phase + t * cycle if k < 8 else phase + cycle
        for sfx, off in (('.L', 0.0), ('.R', 0.5)):
            tt = (t + off) % 1.0
            kk = min(range(8), key=lambda i: abs(keys[i][0] - tt))
            _, th2, sh2, ft2 = keys[kk]
            pb(ch, 'thigh' + sfx).rotation_euler = (R(th2 * A), 0, 0)
            pb(ch, 'shin' + sfx).rotation_euler = (R(sh2 * (1.3 if run else 1)), 0, 0)
            pb(ch, 'foot' + sfx).rotation_euler = (R(ft2), 0, 0)
            for bn in ('thigh', 'shin', 'foot'):
                pb(ch, bn + sfx).keyframe_insert('rotation_euler', frame=fr)
            if arms:
                sw = 18 * math.cos(2 * math.pi * tt) * A
                pb(ch, 'upperarm' + sfx).rotation_euler = (R(sw), 0, R(-4 if sfx == '.L' else 4))
                pb(ch, 'forearm' + sfx).rotation_euler = (R(-18 - max(0, -sw) * 0.9 - (40 if run else 0)), 0, 0)
                pb(ch, 'upperarm' + sfx).keyframe_insert('rotation_euler', frame=fr)
                pb(ch, 'forearm' + sfx).keyframe_insert('rotation_euler', frame=fr)
        bob = 0.022 * A * (0.5 - 0.5 * math.cos(4 * math.pi * t))
        pb(ch, 'hips').location = (0, bob - 0.012 * A, 0)
        pb(ch, 'hips').rotation_euler = (R(-3 if run else 0), 0, R(5 * math.sin(2 * math.pi * t)))
        pb(ch, 'chest').rotation_euler = (R(4 if run else 1), 0, R(-7 * math.sin(2 * math.pi * t)))
        pb(ch, 'head').rotation_euler = (R(-2), 0, R(2 * math.sin(2 * math.pi * t)))
        for bn, prop in (('hips', 'location'), ('hips', 'rotation_euler'), ('chest', 'rotation_euler'),
                         ('head', 'rotation_euler')):
            pb(ch, bn).keyframe_insert(prop, frame=fr)
    _fc_cycle(rig)
    # перемещение
    d = Vector((0, -1, 0))
    d.rotate(Euler((0, 0, heading)))
    rig.rotation_euler = (0, 0, heading)
    p0 = Vector((start[0], start[1], z))
    rig.location = p0
    rig.keyframe_insert('location', frame=f0)
    rig.location = p0 + d * speed * (f1 - f0) / 30.0
    rig.keyframe_insert('location', frame=f1)
    for fc in K._iter_fcurves(rig):
        if fc.data_path == 'location':
            for kp in fc.keyframe_points:
                kp.interpolation = 'LINEAR'
            fc.extrapolation = 'LINEAR'
    return ch


def expr_key(ch, name, frame):
    """Ставит выражение лица с кадра frame (константно)."""
    m = ch.face_mat
    node = m.node_tree.nodes['EXPR']
    node.outputs[0].default_value = float(ch.exprs.index(name))
    node.outputs[0].keyframe_insert('default_value', frame=frame)
    ad = m.node_tree.animation_data
    if ad and ad.action:
        for fc in _iter_nt(m.node_tree):
            for kp in fc.keyframe_points:
                kp.interpolation = 'CONSTANT'


def _iter_nt(nt):
    ad = nt.animation_data
    if not ad or not ad.action:
        return
    act = ad.action
    try:
        for lay in act.layers:
            for st in lay.strips:
                for cb in st.channelbags:
                    for fc in cb.fcurves:
                        yield fc
    except AttributeError:
        for fc in act.fcurves:
            yield fc


def expr_set(ch, name):
    ch.face_mat.node_tree.nodes['EXPR'].outputs[0].default_value = float(ch.exprs.index(name))


def blinks(ch, f0, f1, base='normal', every=(55, 90), seed=0):
    rng = random.Random(seed)
    f = f0 + rng.randint(8, 30)
    expr_key(ch, base, f0)
    while f < f1 - 4:
        expr_key(ch, 'blink', f)
        expr_key(ch, base, f + 3)
        f += rng.randint(*every)


def head_world(ch):
    """Мировая точка центра головы (для сканера/наведения)."""
    rig = ch.rig
    b = rig.pose.bones['head']
    return rig.matrix_world @ (b.head + (b.tail - b.head) * 0.4)


def spot(loc, target, energy=300, col='#ffd9a8', angle=25, blend=0.4, r=0.05):
    import bpy as _b
    d = _b.data.lights.new('Spot', 'SPOT')
    d.energy = energy
    d.color = K.hexc(col)[:3]
    d.spot_size = math.radians(angle)
    d.spot_blend = blend
    d.shadow_soft_size = r
    ob = _b.data.objects.new('Spot', d)
    ob.location = loc
    K._new(ob)
    dv = Vector(target) - Vector(loc)
    ob.rotation_euler = dv.to_track_quat('-Z', 'Y').to_euler()
    return ob
