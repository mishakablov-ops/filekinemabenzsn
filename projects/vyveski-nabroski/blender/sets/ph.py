"""Poly Haven (CC0) on demand, 14.12.2026: HDRI, PBR textures and models are downloaded once into a cache folder
(env PH_CACHE, else D:/aipollon/assets3d-cache/polyhaven on mike's PC, else ~/.cache/polyhaven) and loaded from there.
Nothing heavy goes to git; assets3d/manifest.csv lists what the reels use (CC0, author Poly Haven)."""
import json
import os
import urllib.request

API = 'https://api.polyhaven.com/files/'


def cache():
    for d in (os.environ.get('PH_CACHE'), 'D:/aipollon/assets3d-cache/polyhaven'):
        if d and os.path.isdir(os.path.dirname(d.rstrip('/'))):
            os.makedirs(d, exist_ok=True)
            return d
    d = os.path.expanduser('~/.cache/polyhaven')
    os.makedirs(d, exist_ok=True)
    return d


def _get(url, path):
    if os.path.exists(path) and os.path.getsize(path) > 0:
        return path
    os.makedirs(os.path.dirname(path), exist_ok=True)
    req = urllib.request.Request(url, headers={'User-Agent': 'aipollon-blender/1.0'})
    with urllib.request.urlopen(req, timeout=120) as r, open(path + '.part', 'wb') as f:
        while True:
            b = r.read(1 << 20)
            if not b:
                break
            f.write(b)
    os.replace(path + '.part', path)
    print(f'PH got {os.path.basename(path)} {os.path.getsize(path) >> 10} KB', flush=True)
    return path


def _files(name):
    p = os.path.join(cache(), '_api', name + '.json')
    if not os.path.exists(p):
        os.makedirs(os.path.dirname(p), exist_ok=True)
        req = urllib.request.Request(API + name, headers={'User-Agent': 'aipollon-blender/1.0'})
        with urllib.request.urlopen(req, timeout=60) as r:
            open(p, 'wb').write(r.read())
    return json.load(open(p, encoding='utf-8'))


def hdri(name, res='2k'):
    f = _files(name)['hdri'][res]['exr']
    return _get(f['url'], os.path.join(cache(), 'hdri', f'{name}_{res}.exr'))


def texture(name, res='2k', maps=('Diffuse', 'nor_gl', 'Rough')):
    """{'Diffuse': path, 'nor_gl': path, 'Rough': path} (jpg)."""
    fs = _files(name)
    out = {}
    for m in maps:
        if m in fs and res in fs[m]:
            f = fs[m][res].get('jpg') or fs[m][res].get('png')
            out[m] = _get(f['url'], os.path.join(cache(), 'tex', name, os.path.basename(f['url'])))
    return out


def model(name, res='1k'):
    """Path to the .blend (its textures next to it, as the file expects)."""
    f = _files(name)['blend'][res]['blend']
    d = os.path.join(cache(), 'models', name)
    for rel, inc in f.get('include', {}).items():
        _get(inc['url'], os.path.join(d, rel))
    return _get(f['url'], os.path.join(d, os.path.basename(f['url'])))
