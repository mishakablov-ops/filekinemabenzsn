"""«Неделя без телефона» — vertical PIXCINE short (1080×1920), 06.12.2026.
mike picked «смешной прогрев (пиксель)», script v1 approved («все четко, делай грязь» = go; «нет нет без мата»).
Витёк (from «тупой»/«знакомства») puts his phone in a safe for a week: day by day gags, a chipmunk in glasses on day 7,
140 notifications on day 8. Format of the approved shorts: hook-teaser of the finale (Витёк + the chipmunk), rewind,
voice MiniMax Russian_ReliableMan ×1.35, no music (ambience + SFX), soft «переходи в профиль», ending theme `battery`
(profile on 1 %, the like charges it). Until the real voice exists, `placeholder_words.py bezt` gives the timings."""
import json
import math

from common_sh import K, Cut, Ep, H, W, Words, copy_voice, narration, save_loc

KID = "bezt"
w = Words(KID)
C = w.cards
SEC = {int(r["id"]): r for r in json.loads((narration(KID) / "sections.json").read_text(encoding="utf-8"))}
S = {k: v["start"] for k, v in SEC.items()}
A = w.at
END_STORY = round(S[10] - 0.05, 3)
END = round(w.duration + 2.5, 3)
V = "geroy"            # Витёк

# ----------------------------------------------------------------- sets
SAFE = (1.85, 1.0)     # safe on the floor against the right wall, door facing -x


def safe(open_=False, t_open=None):
    x, z = SAFE
    P = [{"t": "block", "p": [x, z], "size": [0.6, 0.75, 0.62], "tex": "metal", "color": "#3a3e46"},
         {"t": "block", "p": [x - 0.31, z], "y": 0.08, "size": [0.02, 0.6, 0.5], "tex": "metal", "color": "#4e535c", "solid": False},
         {"t": "block", "p": [x - 0.33, z - 0.08], "y": 0.42, "size": [0.03, 0.13, 0.13], "color": "#c8ccd4", "solid": False},   # dial
         {"t": "block", "p": [x - 0.33, z + 0.14], "y": 0.35, "size": [0.04, 0.22, 0.04], "color": "#b8a050", "solid": False}]   # handle
    if open_:
        P[1:] = [{"t": "block", "p": [x - 0.56, z + 0.31], "y": 0.08, "size": [0.5, 0.6, 0.02], "tex": "metal", "color": "#4e535c", "solid": False},
                 {"t": "block", "p": [x - 0.2, z], "y": 0.1, "size": [0.2, 0.02, 0.12], "emissive": "#5ac8ff", "ei": 1.6, "solid": False},  # the phone, screen up
                 {"t": "lightPt", "p": [x - 0.35, z], "y": 0.6, "i": 6, "d": 3.5, "color": "#8ad8ff", "blink": 2.0, "onAt": 0.0}]
    return P


ROOM = {"id": "bz_room", "interior": True, "tod": "interior_day",
        "props": [{"t": "room", "p": [0, 0], "w": 4.4, "d": 4.6, "h": 2.7, "wall": "wallpaper", "wallOpts": {"color": "#2a3042"}, "floor": "parquet", "floorOpts": {}, "ceiling": False},
                  {"t": "bed", "modern": True, "p": [-1.2, -1.0], "sheet": "#2a3a5a"}, {"t": "nightstand", "p": [-0.3, -1.85], "lamp": True},
                  {"t": "desk", "p": [1.25, -1.9], "on": False}, {"t": "windowModern", "p": [0.55, -2.28], "y": 1.55, "w": 1.3, "h": 1.1, "morning": True},
                  {"t": "poster", "p": [-2.17, 0.6], "y": 1.6, "r": 90, "v": 0}, {"t": "poster", "p": [2.17, -0.4], "y": 1.55, "r": -90, "v": 1},
                  {"t": "carpet", "p": [0.2, 0.2], "w": 1.8, "len": 2.2, "color": "#3a3448"},
                  {"t": "block", "p": [1.7, -0.6], "size": [0.4, 0.3, 0.3], "tex": "wood", "color": "#8a6a3a"},             # box of junk
                  {"t": "block", "p": [-1.9, 1.6], "size": [0.5, 1.6, 0.4], "tex": "wood", "color": "#5a4030"},             # wardrobe
                  {"t": "block", "p": [0.9, -1.95], "y": 0.76, "size": [0.3, 0.2, 0.04], "color": "#16171c", "solid": False},  # dark monitor
                  {"t": "shaft", "p": [0.55, -1.9], "top": 2.1, "w": 1.1, "h": 3, "tilt": -28, "color": "#ffe0b0", "opacity": 0.14}],
        "lights": [{"type": "spot", "p": [0.55, 2.2, -2.0], "target": [-0.2, 0.5, -0.4], "i": 7, "d": 9, "angle": 50, "color": "#ffe0b0", "shadow": True},
                   {"type": "point", "p": [1.0, 2.3, 1.5], "i": 1.4, "d": 7, "color": "#ffd8b0"}],
        "particles": [{"kind": "dust", "n": 120, "box": [-0.6, 0.4, -2.1, 1.4, 2.4, -0.2]}], "fog": 0.015, "hemi": ["#c8c0b8", "#3a2a20", 0.6]}
save_loc(ROOM)
save_loc({**ROOM, "id": "bz_room_night", "tod": "interior", "props": [p for p in ROOM["props"] if p["t"] != "shaft"],
          "lights": [{"type": "point", "p": [-0.3, 1.0, -1.85], "i": 2.0, "d": 5, "color": "#ffc890"}, {"type": "point", "p": [0.0, 2.4, 1.4], "i": 1.2, "d": 6, "color": "#8aa0d8"}],
          "particles": [], "hemi": ["#5a6080", "#1a1410", 0.55]})


def forest(id, tod="day"):
    """bright birch/pine forest with a clearing: the stump of the chipmunk at (0, 0), birds, mushrooms, a path"""
    P = []
    for i in range(46):
        a = i * 2.399
        r = 4.2 + (i % 9) * 1.6 + (i % 4) * 0.7
        x, z = math.cos(a) * r, math.sin(a) * r - 2.0
        if (z > -1.0 and abs(x) < 6.0) or math.hypot(x, z) < 4.0:     # keep the clearing and the camera side open
            continue
        P.append({"t": "tree", "p": [round(x, 2), round(z, 2)], "s": round(0.8 + (i % 5) * 0.12, 2), **({"kind": "pine"} if i % 3 == 0 else {})})
    for i in range(18):
        a = i * 1.7
        P.append({"t": "bush", "p": [round(math.cos(a) * (3.2 + i % 4), 2), round(math.sin(a) * (3.0 + i % 3) - 2.5, 2)], "s": 0.6 + (i % 3) * 0.15})
    P += [{"t": "rock", "p": [-2.6, -1.2], "s": 0.5}, {"t": "rock", "p": [2.8, -3.0], "s": 0.7},
          {"t": "block", "p": [0.0, 0.0], "size": [0.62, 0.5, 0.62], "tex": "wood", "color": "#7a5a3a"},              # the stump
          {"t": "block", "p": [0.0, 0.0], "y": 0.5, "size": [0.58, 0.02, 0.58], "color": "#c8a070", "solid": False},  # its rings
          {"t": "block", "p": [-1.6, 0.9], "size": [1.8, 0.22, 0.26], "tex": "wood", "color": "#6a4a2a"},             # fallen log
          *[{"t": "block", "p": [x, z], "y": 0.0, "size": [0.06, 0.12, 0.06], "color": "#e8e2d0", "solid": False} for x, z in [(1.2, 0.6), (1.35, 0.75), (-0.9, -0.8)]],
          *[{"t": "block", "p": [x, z], "y": 0.12, "size": [0.14, 0.06, 0.14], "color": "#c83a2a", "solid": False} for x, z in [(1.2, 0.6), (1.35, 0.75), (-0.9, -0.8)]],
          {"t": "crows", "p": [-3.0, -4.0], "n": 5, "spread": 2.0, "color": "#5a4a3a"},
          {"t": "crows", "p": [3.5, -1.5], "n": 3, "spread": 1.2, "color": "#6a5a4a"},
          {"t": "lightPt", "p": [0.6, 1.2], "y": 1.8, "i": 2.2, "d": 5, "color": "#fff0d0"}]
    save_loc({"id": id, "tod": tod, "fog": 0.018, "ground": {"tex": "grass_dark", "size": [200, 200]}, "props": P,
              "particles": [{"kind": "motes", "n": 120, "box": [-5, 0.3, -6, 5, 4, 1]}]})


forest("bz_forest")


def chip(x, z, y0=0.51, face=0.0, paw_at=None, glasses=True):
    """the chipmunk in glasses, pixel blocks sitting on the stump top (y0). face in degrees, 0 = looks at +z.
    paw_at = absolute time when it holds out its paw towards +z"""
    c, s_ = math.cos(math.radians(face)), math.sin(math.radians(face))

    def at(dx, dz):
        return [round(x + dx * c + dz * s_, 3), round(z - dx * s_ + dz * c, 3)]
    br, lt, dk = "#a8662a", "#e8c08a", "#3a2414"
    P = [{"t": "block", "p": at(0, 0), "y": y0, "size": [0.26, 0.32, 0.22], "color": br, "solid": False},              # body
         {"t": "block", "p": at(0, 0.1), "y": y0 + 0.04, "size": [0.16, 0.22, 0.04], "color": lt, "solid": False},     # belly
         {"t": "block", "p": at(0, 0.02), "y": y0 + 0.32, "size": [0.22, 0.2, 0.2], "color": br, "solid": False},      # head
         {"t": "block", "p": at(0, 0.11), "y": y0 + 0.34, "size": [0.12, 0.08, 0.04], "color": lt, "solid": False},    # muzzle
         {"t": "block", "p": at(-0.08, 0.0), "y": y0 + 0.52, "size": [0.05, 0.06, 0.04], "color": br, "solid": False}, # ears
         {"t": "block", "p": at(0.08, 0.0), "y": y0 + 0.52, "size": [0.05, 0.06, 0.04], "color": br, "solid": False},
         {"t": "block", "p": at(-0.06, 0.0), "y": y0 + 0.04, "size": [0.03, 0.3, 0.23], "color": dk, "solid": False}, # back stripes
         {"t": "block", "p": at(0.06, 0.0), "y": y0 + 0.04, "size": [0.03, 0.3, 0.23], "color": dk, "solid": False},
         {"t": "block", "p": at(0, -0.17), "y": y0 + 0.05, "size": [0.1, 0.42, 0.1], "color": br, "solid": False},     # tail up the back
         {"t": "block", "p": at(0, -0.22), "y": y0 + 0.4, "size": [0.12, 0.14, 0.12], "color": dk, "solid": False}]
    if glasses:
        P += [{"t": "block", "p": at(0, 0.125), "y": y0 + 0.41, "size": [0.24, 0.025, 0.02], "color": "#111114", "solid": False},
              {"t": "block", "p": at(-0.055, 0.13), "y": y0 + 0.37, "size": [0.08, 0.06, 0.02], "color": "#111114", "solid": False},
              {"t": "block", "p": at(0.055, 0.13), "y": y0 + 0.37, "size": [0.08, 0.06, 0.02], "color": "#111114", "solid": False},
              {"t": "block", "p": at(-0.04, 0.142), "y": y0 + 0.395, "size": [0.02, 0.015, 0.005], "color": "#ffffff", "solid": False}]
    paw = {"t": "block", "p": at(0.09, 0.12), "y": y0 + 0.16, "size": [0.05, 0.05, 0.08], "color": lt, "solid": False}
    if paw_at is not None:
        p0, p1 = at(0.09, 0.12), at(0.1, 0.24)
        paw["anim"] = [{"t": round(paw_at, 3), "p": [p0[0], y0 + 0.16, p0[1]]}, {"t": round(paw_at + 0.35, 3), "p": [p1[0], y0 + 0.24, p1[1]], "e": "out"}]
    P.append(paw)
    return P


# ----------------------------------------------------------------- episode
ep = Ep("shorts", KID, fps=30, w=W, h=H)
cut = Cut(ep, w)


def actor(s, id, char, at, face=0, act="idle", eyes=None, mouth=None, **arg):
    a = s.actor(id, char, at=at, face=face)
    a.act(0, act, **arg)
    if eyes or mouth:
        a.expr(0, eyes, mouth)
    return a


MIN_D = 3.4


def ks(s, keys, focus=None, ap=None, hh=None, md=None):
    """explicit camera keys in GLOBAL time: [(t, pos, look, fov[, ease]), …]; t = -1 → end of shot"""
    out = []
    for i, (t, p, l, f, *rest) in enumerate(keys):
        d = math.dist(p, l)
        lim = MIN_D if md is None else md
        if d < lim:
            p = [l[j] + (p[j] - l[j]) * lim / max(d, 0.05) for j in range(3)]
            f = max(f, 42)
        out.append(K(round(max(0.0, t - s.t0) if t != -1 else s.dur, 3), p, l, f, None if i == 0 else (rest[0] if rest else "inOut")))
    s.cam(out, focus=focus, aperture=ap, **({"handheld": hh} if hh is not None else {}))
    return s


def extra(s, *props):
    s.kw.setdefault("extra", []).extend(props)


def flash(t, d=0.12, color="#ffffff"):
    cut.card("black", t - 0.02, t + d, color=color, fi=0.02, fo=d * 0.8)


def day(n, t, t1):
    cut.card("day", t - 0.05, t1, n=n, y=0.13)
    cut.sfx(t, "usr-whoosh-whip-mid-snap-135", -10)


# ======================================================== 1. HOOK — teaser: Витёк and the chipmunk shake hands in the forest
T_SEM = A("седьмой")
s = cut.shot("bz_forest", round(T_SEM - 0.05, 3), tod="day")
extra(s, *chip(0.0, 0.0, face=55, paw_at=0.3))
v = actor(s, "hero", V, (0.95, 0.25), face=-100, act="kneel", eyes="happy", mouth="smile")
ks(s, [(s.t0, [1.2, 1.5, 4.2], [0.5, 0.95, 0.1], 46), (-1, [0.9, 1.35, 3.7], [0.5, 0.9, 0.1], 42)], focus="hero", ap=5)
cut.card("label", s.t0, s.t1 - 0.03, text="7 ДНЕЙ", sub="БЕЗ ТЕЛЕФОНА", x=0.06, y=0.15, border="#5ad05a")
cut.sfx(0.0, "usr-whoosh-roar-low-swell-322", -8)

s = cut.shot("bz_forest", S[2], tod="day")
extra(s, *chip(0.0, 0.0, face=55, paw_at=s.t0 - 0.5))
v = actor(s, "hero", V, (0.95, 0.25), face=-100, act="kneel", eyes="happy", mouth="smile")
ks(s, [(s.t0, [-0.2, 0.95, 1.7], [0.15, 0.85, 0.0], 40), (-1, [-0.15, 0.92, 1.5], [0.15, 0.86, 0.0], 36)], focus=None, ap=8, md=1.4)
cut.card("stat", A("бурундуком") - 0.05, s.t1 - 0.03, text="БРО", label="БУРУНДУК В ОЧКАХ", y=0.17, size=150, color="#e8c08a")
cut.sfx(A("бурундуком"), "usr-cartoon-bloop-mid-snap-061", -9)
T_RW = S[2]
flash(T_RW, 0.16)
cut.card("label", T_RW, T_RW + 1.2, text="◀◀ ПЕРЕМОТКА", sub="ДЕНЬ 1, 9:00", x=0.06, y=0.15, border="#ff4a2a")
cut.sfx(T_RW - 0.12, "usr-tape-rewind-mid-swell-049", -5, dur=0.9)

# ======================================================== 2. Day 1 — phone into the safe; the code is in the phone
T_SEJF = A("сейф")
s = cut.shot("bz_room", round(C[2]["start"] - 0.05, 3))
extra(s, *safe())
v = actor(s, "hero", V, (0.95, 1.0), face=90, act="phone_up", eyes="sad", mouth="closed")
v.hold(0, B="phone")
v.act(T_SEJF - s.t0 - 0.2, "kneel")
v.hold(T_SEJF - s.t0 + 0.2, B=None)
ks(s, [(s.t0, [-0.6, 1.6, 3.4], [1.2, 0.9, 0.9], 44), (-1, [-0.3, 1.3, 3.0], [1.4, 0.7, 0.9], 40)], focus="hero", ap=5)
day(1, S[2], s.t1 - 0.03)
cut.sfx(T_SEJF + 0.2, "door-heavy-close", -12)
cut.sfx(T_SEJF + 0.45, "usr-click-pop-bright-snap-215", -10)
cut.card("label", A("Код") - 0.05, s.t1 - 0.03, text="КОД ОТ СЕЙФА:", sub="В ТЕЛЕФОНЕ", x=0.06, y=0.22, border="#ff4a2a")

s = cut.shot("bz_room", S[3])
extra(s, *safe())
v = actor(s, "hero", V, (0.7, 0.6), face=-15, act="shrug", eyes="normal", mouth="smile")
ks(s, [(s.t0, [0.2, 1.6, 4.0], [0.7, 1.4, 0.6], 42), (-1, [0.3, 1.6, 3.8], [0.7, 1.45, 0.6], 40)], focus="hero", ap=10)
cut.card("bubble", C[2]["start"] - 0.05, s.t1 - 0.03, who="ВИТЁК", whoColor="#ffd84a", text="Ладно. Так даже честнее.", y=0.15, side="left")

# ======================================================== 3. Day 2 — the hand goes to the pocket; swiping the dumplings
s = cut.shot("tp_kitchen", round(C[4]["start"] - 0.05, 3))
v = actor(s, "hero", V, (0.3, 0.3), face=20, act="pockets", eyes="side", mouth="grit")
ks(s, [(s.t0, [1.0, 1.5, 3.2], [0.3, 1.1, 0.3], 42), (-1, [0.8, 1.3, 2.8], [0.3, 1.0, 0.3], 38)], focus="hero", ap=6)
day(2, S[3], s.t1 - 0.03)
cut.card("stat", A("Сорок") - 0.05, s.t1 - 0.03, **{"from": 0, "to": 40, "rollAt": A("Сорок"), "rollDur": 0.8}, label="РАЗ В ЧАС", y=0.22, size=170)

T_SV = A("Свайп")
s = cut.shot("tp_kitchen", S[4])
v = actor(s, "hero", V, (-1.0, -0.6), face=20, act="phone_up", eyes="normal", mouth="closed")
v.hold(0, B="pelmeni")
v.expr(A("Не", after=T_SV) - s.t0, "sad", "frown")
extra(s, {"t": "block", "p": [-1.75, -1.02], "y": 1.0, "size": [0.7, 0.9, 0.02], "emissive": "#d8f0ff", "ei": 0.6, "solid": False})   # fridge light
ks(s, [(s.t0, [-0.2, 1.65, 2.6], [-1.0, 1.5, -0.6], 38), (-1, [-0.4, 1.6, 2.3], [-1.0, 1.52, -0.6], 34)], focus="hero", ap=10)
cut.card("label", A("пачку") - 0.05, T_SV - 0.05, text="ЛЕНТА: ПЕЛЬМЕНИ", sub="1 ПОСТ", x=0.06, y=0.15, border="#3a6ab8")
cut.card("label", T_SV - 0.05, s.t1 - 0.03, text="СВАЙП ↑", sub="НЕ ОБНОВЛЯЕТСЯ", x=0.06, y=0.15, border="#ff4a2a")
cut.sfx(T_SV, "usr-whoosh-light-mid-snap-221", -10)
cut.sfx(A("работает") , "usr-error-alert-mid-snap-078", -12)

# ======================================================== 4. Day 3 — bus stop: everyone in phones, Витёк looks at people
STOP = (6.5, -19.0)


def stop_people(s, cross_at=None):
    for i, (dz, ch) in enumerate([(-0.7, "p2"), (0.0, "p5"), (0.7, "p4")]):
        a = actor(s, f"s{i}", ch, (6.5, -19 + dz), face=-90, act="sit", seat=0.46)
        a.hold(0, B="phone")
    actor(s, "st", "p1", (5.6, -17.4), face=-60, act="phone_up").hold(0, B="phone")
    b = actor(s, "baba", "babka1", (5.5, -20.6), face=-20, act="idle", eyes="wide", mouth="o")
    if cross_at is not None:
        b.act(cross_at - s.t0, "salute")
    return b


s = cut.shot("tt2_day", round(C[6]["start"] - 0.05, 3), tod="day")
stop_people(s)
v = actor(s, "hero", V, (4.6, -19.0), face=90, act="idle", eyes="wide", mouth="smile")
ks(s, [(s.t0, [5.0, 1.7, -13.2], [5.5, 1.2, -19.0], 46), (-1, [5.1, 1.6, -13.8], [5.5, 1.2, -19.0], 44)], focus="hero", ap=4)
day(3, S[4], s.t1 - 0.03)
cut.card("label", A("людей") - 0.05, s.t1 - 0.03, text="СМОТРИТ НА ЛЮДЕЙ", sub="БЕЗ ПРИЧИНЫ", x=0.06, y=0.22, border="#ffd84a")

T_BAB = A("Бабушка")
s = cut.shot("tt2_day", S[5], tod="day")
stop_people(s, cross_at=T_BAB)
v = actor(s, "hero", V, (4.6, -19.0), face=90, act="idle", eyes="happy", mouth="smile")
ks(s, [(s.t0, [3.4, 1.6, -22.6], [5.8, 1.3, -19.8], 44), (-1, [3.6, 1.6, -22.8], [5.6, 1.3, -20.2], 42)], focus="baba", ap=6)
cut.card("label", T_BAB - 0.05, s.t1 - 0.03, text="БАБУШКА:", sub="«ГОСПОДИ, ЖИВОЙ ВЗГЛЯД»", x=0.06, y=0.15, border="#c8a0ff")
cut.sfx(T_BAB, "usr-voice-bruh-mid-swell-097", -12)

# ======================================================== 5. Day 4 — trees in the yard, neighbour Коля for 20 years
s = cut.shot("tt2_yard_day", round(C[8]["start"] - 0.05, 3), tod="day")
v = actor(s, "hero", V, (-6.4, -3.4), face=-140, act="look_around", eyes="wide", mouth="o")
ks(s, [(s.t0, [-2.6, 1.3, -6.6], [-6.8, 1.6, -4.0], 50), (-1, [-2.9, 1.1, -6.9], [-7.0, 2.0, -4.2], 52)], focus="hero", ap=3)
day(4, S[5], s.t1 - 0.03)
cut.card("label", A("деревья") - 0.05, s.t1 - 0.03, text="ОТКРЫТИЕ:", sub="ДЕРЕВЬЯ (НАСТОЯЩИЕ)", x=0.06, y=0.22, border="#5ad05a")
cut.sfx(A("деревья"), "usr-brass-swell-mid-tail-146", -12)

s = cut.shot("tt2_yard_day", S[6], tod="day")
k = actor(s, "kolya", "sosed", (-3.6, 1.6), face=0, act="sit", eyes="normal", mouth="smile", seat=0.46)
k.act(A("Сосед") - s.t0, "wave", )
v = actor(s, "hero", V, (-2.3, 1.9), face=-95, act="idle", eyes="wide", mouth="o")
ks(s, [(s.t0, [-2.0, 1.6, 6.8], [-3.0, 1.2, 1.7], 46), (-1, [-2.2, 1.55, 6.2], [-3.0, 1.2, 1.7], 44)], focus="kolya", ap=5)
cut.card("label", A("Коля") - 0.05, A("двадцать") - 0.1, text="ДЯДЯ КОЛЯ", sub="СОСЕД", x=0.06, y=0.15, border="#ffd84a")
cut.card("stat", A("двадцать") - 0.05, s.t1 - 0.03, text="20 ЛЕТ", label="ЖИВЁТ ЗА СТЕНКОЙ", y=0.17, size=150)

# ======================================================== 6. Day 5 — to the shop by the stars, arrived by lunch
s = cut.shot("tt2_night", round(C[10]["start"] - 0.05, 3), tod="night")
v = actor(s, "hero", V, (-5.4, 2.0), face=15, act="think", eyes="narrow", mouth="closed")
ks(s, [(s.t0, [-4.6, 0.9, 6.2], [-5.4, 1.9, 2.0], 52), (-1, [-4.7, 0.8, 5.8], [-5.4, 2.1, 2.0], 54)], focus="hero", ap=3)
day(5, S[6], s.t1 - 0.03)
cut.card("label", A("звёздам") - 0.05, s.t1 - 0.03, text="НАВИГАТОР:", sub="БОЛЬШАЯ МЕДВЕДИЦА", x=0.06, y=0.22, border="#9ad0ff")

s = cut.shot("tt2_day", S[7], tod="day")
v = actor(s, "hero", V, (-5.0, -17.2), face=0, act="idle", eyes="dead", mouth="o")
v.walk(0.05, (-5.0, -15.2), dur=1.6)
ks(s, [(s.t0, [-3.0, 1.8, -10.4], [-5.6, 1.9, -15.4], 48), (-1, [-3.2, 1.8, -10.8], [-5.6, 2.0, -15.4], 46)], focus="hero", ap=4)
cut.card("label", A("ста") - 0.05, A("Дошёл") - 0.1, text="ДО МАГАЗИНА", sub="100 МЕТРОВ", x=0.06, y=0.15)
cut.card("stat", A("Дошёл") - 0.05, s.t1 - 0.03, text="13:00", label="ДОШЁЛ", y=0.17, size=170, color="#ffd23a")

# ======================================================== 7. Day 6 — a whole paper book; the head hums like a phone on 1 %
s = cut.shot("tt2_yard_day", round(C[12]["start"] - 0.05, 3), tod="day")
v = actor(s, "hero", V, (-3.6, 1.6), face=0, act="read", eyes="narrow", mouth="closed", seat=0.46)
v.hold(0, B="book")
ks(s, [(s.t0, [-3.2, 1.4, 4.6], [-3.6, 1.1, 1.6], 40), (-1, [-3.3, 1.35, 4.3], [-3.6, 1.1, 1.6], 38)], focus="hero", ap=8)
day(6, S[7], s.t1 - 0.03)
cut.card("stat", A("Целую") - 0.05, s.t1 - 0.03, text="312 СТР.", label="БЕЗ ВИДЕО-КРАТКОГО", y=0.17, size=130)

s = cut.shot("tt2_yard_day", S[8], tod="day")
v = actor(s, "hero", V, (-3.6, 1.6), face=0, act="facepalm", eyes="closed", mouth="grit", seat=0.46)
v.hold(0, B="book")
s.fxk(A("гудит") - s.t0, "shake", d=0.8, v=0.03)
ks(s, [(s.t0, [-3.6, 1.45, 4.4], [-3.6, 1.3, 1.6], 38), (-1, [-3.6, 1.45, 4.1], [-3.6, 1.32, 1.6], 36)], focus="hero", ap=10)
cut.card("stat", A("один") - 0.05, A("Говорят") - 0.1, text="1%", label="ЗАРЯД ГОЛОВЫ", y=0.17, size=180, color="#ff3a2a")
cut.card("label", A("Говорят") - 0.05, s.t1 - 0.03, text="МОЗГ:", sub="ВКЛЮЧАЕТСЯ...", x=0.06, y=0.15, border="#5ad05a")
cut.sfx(A("гудит"), "terminal-hum", -12, dur=1.2)

# ======================================================== 8. Day 7 — the forest, birds, silence, the chipmunk in glasses
s = cut.shot("bz_forest", round(A("бурундук", after=S[8]) - 0.05, 3), tod="day")
v = actor(s, "hero", V, (-0.8, -3.4), face=10, act="idle", eyes="happy", mouth="smile")
v.walk(0.05, (-0.2, -1.3), dur=round(min(2.4, s.dur - 0.2), 3))
extra(s, *chip(0.0, 0.0, face=0))
ks(s, [(s.t0, [1.8, 2.2, 5.6], [-0.3, 1.2, -1.6], 52), (-1, [1.5, 1.9, 5.0], [-0.2, 1.1, -1.2], 48)], focus="hero", ap=3)
day(7, S[8], A("Птицы") - 0.1)
cut.card("label", A("тишина") - 0.05, s.t1 - 0.03, text="УВЕДОМЛЕНИЙ: 0", sub="ПТИЦ: 6", x=0.06, y=0.22, border="#5ad05a")

s = cut.shot("bz_forest", round(C[14]["start"] - 0.05, 3), tod="day")
extra(s, *chip(0.0, 0.0, face=0))
ks(s, [(s.t0, [0.35, 0.98, 1.6], [0.0, 0.85, 0.0], 40), (-1, [0.25, 0.95, 1.45], [0.0, 0.86, 0.0], 36)], focus=None, ap=10, md=1.4)
cut.card("label", A("бурундук", after=S[8]) - 0.05, s.t1 - 0.03, text="БУРУНДУК", sub="В ОЧКАХ. ПРОСТО ТАК", x=0.06, y=0.15, border="#e8c08a")
cut.sfx(A("бурундук", after=S[8]), "usr-cartoon-bloop-mid-snap-061", -9)

T_LAPA = A("лапу")
s = cut.shot("bz_forest", round(A("Витёк", after=T_LAPA) - 0.05, 3), tod="day")
extra(s, *chip(0.0, 0.0, face=55, paw_at=T_LAPA - 0.2))
v = actor(s, "hero", V, (0.95, 0.25), face=-100, act="kneel", eyes="wide", mouth="o")
ks(s, [(s.t0, [1.2, 1.5, 4.2], [0.5, 0.95, 0.1], 46), (-1, [0.9, 1.35, 3.7], [0.5, 0.9, 0.1], 42)], focus="hero", ap=6)
cut.card("label", T_LAPA - 0.05, s.t1 - 0.03, text="ПРОТЯГИВАЕТ ЛАПУ", sub="КАК НЕТВОРКИНГ", x=0.06, y=0.15, border="#e8c08a")
cut.sfx(T_LAPA, "usr-cartoon-bloop-low-swell-284", -9)

s = cut.shot("bz_forest", S[9], tod="day")
extra(s, *chip(0.0, 0.0, face=55, paw_at=s.t0 - 1.0))
v = actor(s, "hero", V, (0.95, 0.25), face=-100, act="kneel", eyes="happy", mouth="smile")
ks(s, [(s.t0, [1.4, 1.7, 4.6], [0.5, 0.9, 0.1], 46), (-1, [2.4, 3.6, 7.0], [0.4, 0.9, -0.4], 54)], focus="hero", ap=3)
cut.card("stat", A("настоящая") - 0.05, s.t1 - 0.03, text="ЖИЗНЬ", label="НАСТОЯЩАЯ", y=0.17, size=170, color="#5ad05a")
cut.sfx(A("настоящая"), "usr-brass-swell-mid-tail-146", -10)

# ======================================================== 9. Day 8 — the safe, 140 notifications, «Бро, ты живой?»
s = cut.shot("bz_room", round(A("читает") - 0.05, 3))
extra(s, *safe(open_=True))
v = actor(s, "hero", V, (1.05, 1.75), face=-35, act="kneel", eyes="wide", mouth="o")
ks(s, [(s.t0, [-0.3, 1.5, 4.6], [1.3, 0.8, 1.2], 44), (-1, [-0.1, 1.35, 4.3], [1.3, 0.75, 1.2], 40)], focus="hero", ap=5)
cut.card("day", S[9] - 0.05, A("Сейф", after=S[9]) - 0.05, n=8, y=0.13)
cut.card("stat", A("Сто") - 0.05, s.t1 - 0.03, **{"from": 0, "to": 140, "rollAt": A("Сто"), "rollDur": 0.9}, label="УВЕДОМЛЕНИЙ", y=0.06, size=170, color="#5ac8ff")
for i in range(6):
    cut.sfx(A("Сто") + i * 0.14, "pk-notify-notification-sfx-1", -14 - i)

T_ZH = A("живой")
s = cut.shot("bz_room", round(S[10] - 0.05, 3))
extra(s, *safe(open_=True))
v = actor(s, "hero", V, (0.6, 0.9), face=20, act="phone_up", eyes="normal", mouth="closed")
v.hold(0, B="phone")
v.expr(A("Уже") - s.t0, "happy", "smile")
ks(s, [(s.t0, [0.7, 1.55, 4.2], [0.6, 1.45, 0.9], 40), (-1, [0.7, 1.55, 4.0], [0.6, 1.47, 0.9], 38)], focus="hero", ap=10)
cut.card("phone", A("читает") - 0.1, A("Уже") - 0.1, app="ЧАТ: ДИМОН", clock="09:00", signal="LTE", battery="1%",
         msgs=[{"t": round(T_ZH - A("читает") - 0.2, 3), "who": "them", "text": "Бро, ты живой?"}])
cut.card("bubble", A("Уже") - 0.05, s.t1 - 0.03, who="ВИТЁК", whoColor="#ffd84a", text="Уже да.", y=0.15, side="left")

# ======================================================== 10. CTA — battery theme: profile on 1 %, the like charges it
t0 = ep.t
s = ep.shot("bz_forest", round(END - t0, 3), tod="day")
extra(s, *chip(0.0, 0.0, face=30, paw_at=t0 + 0.2))
v = actor(s, "hero", V, (0.95, 0.4), face=-20, act="wave", eyes="happy", mouth="smile")
ks(s, [(t0, [2.4, 1.5, 4.0], [0.2, 0.9, 0.3], 46), (-1, [2.6, 1.5, 4.3], [0.2, 0.9, 0.3], 48)], focus="hero", ap=5)
t_hl = A("профиль", after=S[10])
T_SUP = round(SEC[10]["end"] + 0.05, 3)
T_LIKE, T_SUB = round(T_SUP + 0.45, 3), round(T_SUP + 1.35, 3)
cut.card("black", t0, END, color="rgba(0,0,0,0.55)", fi=0.25, fo=0.01)
cut.card("profile", t0, END, hlAt=t_hl, theme="battery", chargeAt=T_LIKE)
ep.sfx(t_hl, "pk-notify-notification-sfx-1", -6)
cut.card("support", T_SUP - 0.1, END, theme="battery", title="ПОДДЕРЖИ ЛАЙКОМ И ПОДПИСКОЙ",
         likeCap="ЗАРЯДИ\nАВТОРА", subCap="БУРУНДУК\nОДОБРЯЕТ", likeAt=T_LIKE, subAt=T_SUB, y=0.625)
ep.sfx(T_LIKE, "usr-suction-pop-mid-snap-087", -9)
ep.sfx(T_LIKE + 0.1, "usr-notify-ding-bright-snap-105", -10)
ep.sfx(T_SUB - 0.03, "usr-mouse-double-bright-snap-069", -8)
ep.sfx(T_SUB + 0.12, "usr-notify-ding-mid-swell-102", -10)

# ----------------------------------------------------------------- sound: voice + ambience + SFX, NO music
if not json.loads((narration(KID) / "words.json").read_text(encoding="utf-8")).get("placeholder"):
    ep.voice(0, copy_voice(KID, KID), gain=0)
w.subs(ep, 0.3)
for sub, c in zip(ep.subs[-len(C):], C):
    sub["t1"] = round(min(sub["t1"], c["end"] + 0.8), 3)
ep.subs[-1]["t1"] = round(min(ep.subs[-1]["t1"], T_SUP - 0.12), 3)
ep.amb(0.0, S[2], "room-tone", gain=-34, fi=0.05, fo=0.2)
ep.amb(S[2], S[4], "room-tone", gain=-32, fi=0.1, fo=0.2)
ep.amb(S[4], S[6], "shorts/street_day", gain=-28, fi=0.2, fo=0.2)
ep.amb(S[6], S[7], "city-hum", gain=-34, fi=0.2, fo=0.2)
ep.amb(S[7], S[8], "shorts/street_day", gain=-28, fi=0.2, fo=0.2)
ep.amb(S[8], S[9], "room-tone", gain=-36, fi=0.2, fo=0.2)
ep.amb(S[9], S[10], "room-tone", gain=-32, fi=0.1, fo=0.2)
ep.amb(S[10], END, "room-tone", gain=-36, fi=0.1, fo=1.0)
ep.save()
print(f"{KID}: {ep.t:.2f}s, {len(ep.shots)} shots")

# ----------------------------------------------------------------- cover (07.12 mike: «сделай мне потом еще обложку»)
cv = Ep("shorts", "bezt_cover", fps=30, w=W, h=H)
s = cv.shot("bz_forest", 1.0, tod="day")
s.kw.setdefault("extra", []).extend(chip(0.0, 0.0, face=25, paw_at=-1.0))
a = s.actor("hero", V, at=(0.95, 0.3), face=-35)
a.act(0, "kneel"); a.expr(0, "happy", "smile")
s.cam([K(0, [0.7, 1.15, 4.3], [0.5, 1.05, 0.1], 46)], focus="hero", aperture=4)
cv.save()
