"""Упаковать кадры планов в zip по частям (для передачи в облако): python zipit.py → D:\\aipollon\\litvin\\zips"""
import zipfile, os
R = r'D:\aipollon\litvin\frames'
O = r'D:\aipollon\litvin\zips'
os.makedirs(O, exist_ok=True)
for s in sorted(os.listdir(R)):
    with zipfile.ZipFile(os.path.join(O, s + '.zip'), 'w', zipfile.ZIP_STORED) as z:
        for f in sorted(os.listdir(os.path.join(R, s))):
            z.write(os.path.join(R, s, f), s + '/' + f)
open(os.path.join(O, 'DONE'), 'w').write('ok')
