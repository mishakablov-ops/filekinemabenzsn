# Как тратят деньги в Хамовниках (`khamovniki-anime`)

- **Стиль:** аниме (новый, оформить в `styles/anime/` после одобрения пробных кадров)
- **Длительность:** ~45 с · **Голос:** Gemini TTS «Orus» (Replicate)
- **Статус:** v1 выдан 11.12.2026 (`output/khamovniki-anime-v1.mp4`)
- **Факты и источники:** в `script.md`

## Журнал версий
- сценарий v1 10.12 — отправлен mike.

## Пробные кадры (10.12)
`blender/anime_kit.py` — аниме-набор: cel-заливка (Shader to RGB → ступенчатый ColorRamp → Emission), контуры inverted hull
(Solidify + чёрный материал с backface culling и `use_backface_culling_shadow`, иначе рябь теней), небо-градиент, облака,
аниме-люди (большие глаза, колючие волосы конусами), особняки, «гелики». `blender/shot_a|b|c.py` — Остоженка, кофейня, витрина.
`tools/overlay.py` — титры, сканер кошелька, линии скорости, концовка-чек. Рендер Eevee в облаке: нужен `apt install libegl1`
и `VK_ICD_FILENAMES=/opt/lavapipe/lvp_icd.json`, ~30 с/кадр 1080×1920. Кадры: project-files `khamovniki-anime/kadry-1012/`.
