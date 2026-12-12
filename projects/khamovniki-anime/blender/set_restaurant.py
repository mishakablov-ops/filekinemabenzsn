"""Ресторан вечером с видом на ХХС: столики, свечи, гирлянды, официант, пары за столами, большое окно,
за ним — подсвеченный храм Христа Спасителя. Герой за столиком у окна, лицом к камере (-Y), окно за ним (+Y)."""
import math, random
from mathutils import Vector
import bpy
import anime_kit as K
import anime_v2 as V
import anime_city as C


def light_evening():
    V.NIGHT = {'amb': '#4a4f8a', 'lit': '#9a9ad0', 'warm': '#ffd6a8', 'wstep': 0.7}
    V.CHAR_TINT = '#f2dcc8'
    V.FOG.update({'on': True, 'col': '#2a2f6a', 'start': 30.0, 'end': 500.0, 'max': 0.5})
    K.sky(top='#0d1440', mid='#2a2f7a', horizon='#6a5a9a')
    K.sun(0.8, rot=(math.radians(60), 0, math.radians(200)), col='#c8d6ff', angle=2.0)


def build(seed=61):
    mm = C.M()
    B = C.Batch('Rest')
    rng = random.Random(seed)
    floor = V.mat('RFloor', '#6a3a2a', shade='#3a2018', hi='#a06a4a', step=0.4, hi_step=0.85,
                  pattern=('brick', '#5e3426', '#4a281e', 2.0, (0.9, 0.15)), floodlit=True)
    wallm = V.mat('RWall', '#3a2a3a', shade='#2a1e2a', step=0.4, floodlit=True)
    wood = V.mat('RWood', '#7a4a32', shade='#4a2a1e', hi='#b07a52', step=0.4, hi_step=0.85, floodlit=True)
    cloth = V.mat('Cloth', '#e6d6c4', shade='#a08a80', step=0.4, floodlit=True)
    gold = V.mat('RGold', '#e8b84a', shade='#9a6a2a', hi='#fff0b0', step=0.4, hi_step=0.8, floodlit=True)
    B.box((14, 14, 0.1), (0, 0, -0.05), floor)
    # окно во всю стену за героем (y=+2.4): рама и переплёты
    fr = V.mat('RFrame', '#1f1a22', step=0.4, floodlit=True)
    for x in (-4.5, -2.7, -0.95, 0.95, 2.7, 4.5):
        B.box((0.1, 0.2, 3.6), (x, 2.4, 1.8), fr, outline=0.006)
    B.box((9.4, 0.2, 0.08), (0, 2.4, 2.75), fr, outline=0.004)
    # шторы по краям и гирлянда по верху окна
    cur = V.mat('Curtain', '#7a1f2c', shade='#4a1220', hi='#b84a5a', step=0.4, hi_step=0.85, floodlit=True)
    for x in (-3.6, 3.6):
        for k in range(5):
            B.cyl(0.12, 3.5, (x + (k - 2) * 0.2, 2.2, 1.85), cur, segs=10, outline=0.005)
    C.garland(B, (-4.6, 2.25, 3.45), (4.6, 2.25, 3.45), sag=0.35, n=60, mm=mm)
    B.box((9.4, 0.22, 0.16), (0, 2.4, 0.5), fr, outline=0.006)
    B.box((9.4, 0.22, 0.2), (0, 2.4, 3.6), fr, outline=0.006)
    B.box((9.4, 0.6, 0.5), (0, 2.5, 0.25), wood, outline=0.01)
    # стены по бокам, потолок с гирляндами
    B.box((0.3, 12, 4), (-4.8, -3, 2), wallm, outline=0.02)
    B.box((0.3, 12, 4), (4.8, -3, 2), wallm, outline=0.02)
    B.box((10, 12, 0.2), (0, -3, 4.0), V.mat('RCeil', '#2a1e2a', step=0.4, floodlit=True))
    for k in range(5):
        C.garland(B, (-4.6, -6 + k * 2.0, 3.9), (4.6, -5.4 + k * 2.0, 3.9), sag=0.4, n=36, mm=mm)
    # столики
    def table(x, y, r=0.45):
        B.cyl(r, 0.04, (x, y, 0.76), cloth, segs=20, outline=0.006)
        B.cyl(r + 0.01, 0.25, (x, y, 0.62), cloth, r2=r + 0.06, segs=20)
        B.cyl(0.05, 0.6, (x, y, 0.3), fr, segs=8)
        B.cyl(0.03, 0.1, (x + 0.12, y - 0.05, 0.83), V.glow('Candle', '#fff2d6', 1.5), segs=8)
        B.sph(0.02, (x + 0.12, y - 0.05, 0.9), V.glow('Flame', '#ffb84a', 4.0), scale=(1, 1, 1.8), segs=8, rings=4)
        K.point((x + 0.12, y - 0.05, 1.0), energy=25, col='#ffb84a', r=0.02)
        for a in (0.6, 2.4):
            B.cyl(0.035, 0.18, (x + math.cos(a) * 0.25, y + math.sin(a) * 0.25, 0.87), V.mat('WineGl', '#d9e6f6', step=0.5, floodlit=True), r2=0.045, segs=10, outline=0.003)
    table(0.0, 1.2, 0.5)          # стол героя у окна
    for (x, y) in ((-2.6, 0.6), (2.7, 0.4), (-2.9, -2.8), (2.4, -3.2), (0.2, -5.0)):
        table(x, y)
    # бар на заднем плане слева
    B.box((0.8, 4.0, 1.1), (-4.1, -4.0, 0.55), wood, outline=0.01)
    for k in range(14):
        B.cyl(0.05, rng.uniform(0.25, 0.35), (-4.5, -5.6 + k * 0.25, 1.75), V.mat('Bottle' + str(k % 3), ['#2a5a3a', '#7a2a2a', '#c9a24a'][k % 3], step=0.4, hi='#ffffff', floodlit=True), segs=8, outline=0.003)
    B.box((0.3, 4.0, 0.04), (-4.55, -4.0, 1.58), wood)
    # ёлка в углу
    B.cyl(0.7, 2.6, (3.9, 1.6, 1.3), V.mat('RFir', '#2f6a4a', shade='#1b3a2e', step=0.4, floodlit=True), r2=0.03, segs=12, outline=0.01)
    for k in range(40):
        a = k * 2.4
        hh = 0.3 + (k % 10) * 0.22
        rr = 0.7 * (1 - hh / 2.6)
        B.sph(0.04, (3.9 + math.cos(a) * rr, 1.6 + math.sin(a) * rr, hh), mm['bulb'] if k % 3 else gold, segs=8, rings=4, smooth=True)
    B.done()
    # вид из окна: ХХС ночью, подсветка
    Bo = C.Batch('RestOut')
    C.xxc(Bo, (10, 210, -8), s=1.0, lit=True, mm=mm)
    C.far_city(Bo, -300, -40, 330, seed=62, lit=0.55, mm=mm, cols=['#4a4f7a', '#3a3f6a', '#5a5a8a'])
    C.far_city(Bo, 70, 400, 330, seed=63, lit=0.55, mm=mm, cols=['#4a4f7a', '#3a3f6a', '#5a5a8a'])
    # улица/набережная под окном с огнями машин
    for k in range(40):
        Bo.sph(0.15, (-60 + k * 3.2, 40 + rng.uniform(-1, 1), -6.5), mm['bulb'] if k % 2 else V.glow('Tail', '#ff4a4a', 2.0), segs=8, rings=4)
    Bo.done()
    K.point((0, 0.2, 2.6), energy=300, col='#ffcf9a', r=0.05)
    K.point((-2.6, -1.5, 3.0), energy=200, col='#ffcf9a', r=0.05)
    K.point((2.6, -1.5, 3.0), energy=200, col='#ffcf9a', r=0.05)
    return mm
