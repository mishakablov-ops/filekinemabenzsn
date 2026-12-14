"""Логотип клиента → контуры для 3D (14.12.2026): из картинки логотипа вынимаем фигуры по цвету и пишем JSON
с полигонами в метрах (центр картинки = 0, высота картинки = 1). Сцена выдавливает их в объёмные детали вывески.
    python3 tools/logo_shapes.py logo.jpg out.json --color red=#9E2A2B --color white=#FFFFFF [--tol 60] [--eps 0.004]
"""
import argparse, json
import cv2
import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument('img')
ap.add_argument('out')
ap.add_argument('--color', action='append', default=[], help='name=#RRGGBB')
ap.add_argument('--tol', type=float, default=70.0)
ap.add_argument('--eps', type=float, default=0.003, help='simplify, fraction of the image height')
ap.add_argument('--min_area', type=float, default=0.0004)
a = ap.parse_args()
im = cv2.imread(a.img)
h, w = im.shape[:2]
out = {'aspect': w / h, 'shapes': {}}
for spec in a.color:
    name, hx = spec.split('=')
    rgb = np.array([int(hx[i:i + 2], 16) for i in (1, 3, 5)][::-1], float)
    mask = (np.linalg.norm(im.astype(float) - rgb, axis=2) < a.tol).astype(np.uint8) * 255
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    cs, hier = cv2.findContours(mask, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    polys = []
    for i, c in enumerate(cs):
        area = cv2.contourArea(c) / (h * h)
        if area < a.min_area:
            continue
        c = cv2.approxPolyDP(c, a.eps * h, True)[:, 0, :]
        pts = [((x - w / 2) / h, (h / 2 - y) / h) for x, y in c]
        polys.append({'pts': [[round(p[0], 4), round(p[1], 4)] for p in pts], 'hole': bool(hier[0][i][3] >= 0),
                      'area': round(area, 4)})
    out['shapes'][name] = polys
    print(name, len(polys), [len(p['pts']) for p in polys], [p['hole'] for p in polys])
json.dump(out, open(a.out, 'w'), indent=0)
