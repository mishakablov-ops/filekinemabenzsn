# Как тратят деньги в Хамовниках (`khamovniki-anime`)

- **Стиль:** аниме (новый, оформить в `styles/anime/` после одобрения пробных кадров)
- **Длительность:** ~45 с · **Голос:** Gemini TTS «Orus» (Replicate)
- **Статус:** v2 выдан 12.12.2026 (`output/khamovniki-anime-v2.mp4`, Blender заново); v1 11.12 — «сыро»
- **Факты и источники:** в `script.md`

## Журнал версий
- сценарий v1 10.12 — отправлен mike.
- v1 11.12 — выдан; mike: «очень сыро», голос норм, добавить детали Хамовников.
- v2 12.12 — всё заново в Blender: `blender/shots_v2.py` (11 планов), локации `set_*.py`, герой/массовка `anime_v2.py`,
  `anime_crowd.py`, город `anime_city.py`; сборка `tools/comp_v2.py`, звук `tools/sfx_v2.py`. Голос и тайминги v1.
  Пробные кадры: project-files `khamovniki-anime/kadry-v2-1212/`. Рендер на ПК: `run_pc_v2.py` (пакет из blender/ + fonts + _tex),
  813 кадров ≈ 20 мин (1–2 с/кадр). Хук H1 переснят: лицо крупно с первого кадра. Сборка: comp_v2 → ffmpeg (x264 10 Мбит/с,
  faststart), звук голос + sfx_v2 ×0.45, loudnorm −14. Проверки: 1080×1920, 30 к/с, −14,0 LUFS, пик −1,8 dBTP, без застываний.
  Выдан 12.12 в `D:\aipollon\output\khamovniki-anime-v2.mp4` + `-cover.jpg`, MD5 8fa4cacd0571c44d542b61100b212e3e.

## Пробные кадры (10.12)
`blender/anime_kit.py` — аниме-набор: cel-заливка (Shader to RGB → ступенчатый ColorRamp → Emission), контуры inverted hull
(Solidify + чёрный материал с backface culling и `use_backface_culling_shadow`, иначе рябь теней), небо-градиент, облака,
аниме-люди (большие глаза, колючие волосы конусами), особняки, «гелики». `blender/shot_a|b|c.py` — Остоженка, кофейня, витрина.
`tools/overlay.py` — титры, сканер кошелька, линии скорости, концовка-чек. Рендер Eevee в облаке: нужен `apt install libegl1`
и `VK_ICD_FILENAMES=/opt/lavapipe/lvp_icd.json`, ~30 с/кадр 1080×1920. Кадры: project-files `khamovniki-anime/kadry-1012/`.
