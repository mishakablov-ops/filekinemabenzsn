# zastavka-demo — демо-заставки для кворка «3D-заставка для канала» (06.12.2026)

Портфолио кворка на Kwork (нужно ≥ 5 примеров). Одна сцена — крыша дома в «Метрополисе» с неоновой вывеской-логотипом
(медальон с лампочками + имя с разрядкой + подпись другим шрифтом на тёмной подложке с рамкой) и нашим героем, который
оборачивается на вывеску и машет; камера подъезжает к логотипу. Бренд задаётся в `blender/shots.json` (`brand`).

| shot | канал | шрифт | неон / время |
|---|---|---|---|
| z01 | AIPOLLON + Гермес, «AI VIDEO STUDIO» | Cinzel Black | оранжевый, вечер |
| z02 | «Вкусно дома», кулинарный | Lobster | красный, вечер |
| z03 | GAME ZONE, игровой | Audiowide | голубой, ночь |
| z04 | «ГАРАЖ 77», авто | Russo One | белый, ночь |
| z05 | «ДОРОГА», путешествия | Unbounded Bold | бирюзовый, закат |

Пожелания mike 06.12: фон — наш «Метрополис»; фокус на вывеске, город в размытии; больше деталей на крыше; шрифт
сменить на профессиональный. Шрифты OFL (`blender/assets/OFL-*.txt`), логотипы z02–z05 нарисованы нами (`assets/logos-src.html`).

Как собрать (ПК, Blender 5.2.3):
1. кадры: `blender -b --factory-startup --python blender/build_pc.py -- --shot z01 --seq <dir> --samples 64` (≈4 с/кадр на ПК,
   докачка: готовые кадры пропускаются); стоп-кадры для согласования: `--still DIR --ts 0.05,0.35,0.6,0.95 --scale 0.5`.
2. звук: `python3 tools/sound.py --events <строка EVENTS из сборки> --sfx blender/kit/audio/sfx --out z.wav`, затем
   `ffmpeg -i z.wav -af "volume=<до -14 LUFS>dB,aresample=192000,alimiter=limit=0.75,aresample=48000" zvuk.wav`.
3. MP4: `blender -b --factory-startup --python tools/assemble_vse.py -- --seq <dir> --shot z01 --wav zvuk.wav --out <mp4>`.

Готовое: `D:\aipollon\portfolio-birzhi\zastavka-0N-*.mp4` (строки в `output/README.md`).
