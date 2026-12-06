"""Placeholder word timings for stills before the real voice exists: words.json + sections.json from script.md
(≈2.9 words/s like MiniMax ×1.35, «//» = 0.16 s, line = 0.28 s, section = 0.68 s). Marked "placeholder": true.
Usage: python placeholder_words.py <id>   (replaced by voice_grid.py on the PC)"""
import json
import re
import sys
from pathlib import Path

kid = sys.argv[1]
d = Path(__file__).resolve().parent / "narration" / kid
words, cards, secs = [], [], []
t = 0.15
sec = None
for line in (d / "script.md").read_text(encoding="utf-8").splitlines():
    m = re.match(r"#\s*---\s*(\d+)", line)
    if m:
        if sec:
            sec["end"] = round(words[-1]["end"], 3); t += 0.4
        sec = {"id": m.group(1), "start": round(t, 3)}
        secs.append(sec)
        continue
    if not line.strip() or line.startswith("#"):
        continue
    clean = re.sub(r"\{([^|}]*)\|[^}]*\}", r"\1", line)
    clean = re.sub(r"==|\[|\]|\*|~~|\^|«|»", "", clean)
    card = {"i": len(cards), "start": round(t, 3), "words": []}
    for ph in clean.split("//"):
        for wtxt in ph.split():
            if not re.search(r"\w", wtxt):
                continue
            n = len(re.sub(r"\W", "", wtxt))
            dur = 0.1 + 0.036 * n
            words.append({"i": len(words), "text": wtxt, "start": round(t, 3), "end": round(t + dur, 3), "card": card["i"]})
            card["words"].append(len(words) - 1)
            t += dur + 0.03
        t += 0.16
    card["end"] = round(words[-1]["end"], 3)
    cards.append(card)
    t += 0.12
sec["end"] = round(words[-1]["end"], 3)
dur = round(words[-1]["end"] + 0.2, 3)
(d / "words.json").write_text(json.dumps({"words": words, "cards": cards, "duration": dur, "placeholder": True}, ensure_ascii=False, indent=1), encoding="utf-8")
(d / "sections.json").write_text(json.dumps(secs, ensure_ascii=False, indent=1), encoding="utf-8")
print(f"{kid}: {len(words)} words, {len(cards)} cards, {len(secs)} sections, {dur:.1f} s")
