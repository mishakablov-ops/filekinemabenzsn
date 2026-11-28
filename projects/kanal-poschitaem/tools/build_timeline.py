"""Shot lengths and in-shot events of «Посчитаем вечера» from the voice word timings (the same scheme as kanal-bez-lica).

    python build_timeline.py WORDS_JSON [SHOTS_JSON]       (SHOTS_JSON default: ../blender/shots.json)

Each 3D clip starts where KINEMA starts playing it: the scene cuts 0.07 s before its anchor word and its video begins half
a transition earlier (LEAD = 0.07 + tin/2) and lasts until the next anchor plus 0.5 s for the transition. p09 is the end
card's own clip (the receipt «лайк ✓ подписка ✓»): it starts 0.2 s after the last word and lasts TAIL + 0.5 s.
Events (the total on the receipt, typing, check cards, the ping, the phones, topics, the cut, «чек») land on their words,
in seconds from the clip start. Pure Python.
"""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TAIL = 3.4                     # the end card after the last word (storyboard.py uses the same)
OVER = 0.5
END_GAP = 0.2                  # the end card cuts in this long after the last word

ANCHORS = [("p01", None), ("p02", "Ролик в день"), ("p03", "С KINEMA"), ("p04", "Пока ты"), ("p4b", "он уже"),
           ("p05", "И подходит"), ("p06", "Любая тема"), ("p07", "Настроим"), ("p08", "Кто напишет")]
TRANS = {"p01": "cut", "p02": "dip", "p03": "blur", "p04": "whip", "p4b": "push", "p05": "zoom", "p06": "whip",
         "p07": "push", "p08": "zoom", "p09": "fade"}
TIN = {"cut": 0.0, "fade": 0.4, "blur": 0.5, "zoom": 0.55, "push": 0.5, "whip": 0.3, "dip": 0.6}
PICTURE_LEAD = 0.07


def lead(sid):
    return 0.0 if sid == "p01" else PICTURE_LEAD + TIN[TRANS[sid]] / 2


def norm(s):
    s = s.lower().replace("ё", "е")
    s = re.sub(r"[«»\"“”„'’`.,!?…:;()\[\]{}*_=~^|/\\—–-]", " ", s)
    return re.sub(r"\s+", " ", s).strip()


class Words:
    def __init__(self, path):
        d = json.loads(Path(path).read_text(encoding="utf-8"))
        self.words = d["words"]
        self.toks = [norm(w["text"]) for w in self.words]
        self.dur = float(d.get("duration") or self.words[-1]["end"])

    def find(self, phrase, after=0.0, occ=1):
        want = norm(phrase).split()
        seen = 0
        for i, w in enumerate(self.words):
            if w["start"] < after - 0.05:
                continue
            pieces = " ".join(self.toks[i:i + len(want) + 2]).split()
            if pieces[:len(want) - 1] == want[:-1] and len(pieces) >= len(want) and pieces[len(want) - 1].startswith(want[-1]):
                seen += 1
                if seen == occ:
                    k = i
                    got = 0
                    while got < len(want):
                        got += len(self.toks[k].split())
                        k += 1
                    return w["start"], self.words[k - 1]["end"]
        raise SystemExit(f"anchor not found: {phrase!r} after {after:.2f}s")


def last_word_end(W):
    return W.find("начать", W.find("Кто напишет")[0])[1]


def main(words_path, shots_path):
    W = Words(words_path)
    starts = []
    for sid, ph in ANCHORS:
        starts.append(0.0 if ph is None else W.find(ph, starts[-1] if starts else 0.0)[0])
    end_voice = last_word_end(W)
    end_cut = end_voice + END_GAP - PICTURE_LEAD
    end = end_cut + TAIL
    S = json.loads(Path(shots_path).read_text(encoding="utf-8"))
    by = {s["id"]: s for s in S["shots"]}
    a = {sid: st - lead(sid) for (sid, _), st in zip(ANCHORS, starts)}
    a["p09"] = end_cut - TIN["fade"] / 2
    t = lambda ph, sid, edge=0: W.find(ph, a[sid])[edge] - a[sid]          # noqa: E731
    ev = {
        "p02": {"total": t("тридцать", "p02"), "wide": t("монтажом", "p02")},
        "p03": {"typed": t("фразу", "p03", 1), **{f"s{k}": t(ph, "p03") + 0.2
                                                   for k, ph in enumerate(["сценарий", "голос", "3D", "субтитры"])}},
        "p4b": {"ping": t("готов", "p4b")},
        "p05": {"f0": t("ТикТок", "p05"), "f1": t("Шортс", "p05"), "f2": t("Клипы", "p05"), "pull": t("любая", "p05")},
        "p06": {f"t{k}": t(ph, "p06") for k, ph in enumerate(["факты", "истории", "юмор", "реклама"])},
        "p07": {"cut": t("Настроим", "p07") + 0.15, "r1": t("за тебя", "p07"), "r2": t("один раз", "p07"),
                "r3": t("сколько", "p07")},
        "p08": {"typed": t("чек", "p08", 1)},
    }
    nxt_start = {sid: (starts[i + 1] if i + 1 < len(ANCHORS) else end_cut) for i, (sid, _) in enumerate(ANCHORS)}
    for sid, _ in ANCHORS:
        s = by[sid]
        s["start"] = round(a[sid], 3)
        s["dur"] = round(nxt_start[sid] + OVER - a[sid], 2)
        s["events"] = {k: round(v, 3) for k, v in ev.get(sid, {}).items()}
    s = by["p09"]
    s["start"] = round(a["p09"], 3)
    s["dur"] = round(end + 0.3 - a["p09"], 2)
    s["events"] = {}
    S["ends"] = {"1": round(end, 2)}
    Path(shots_path).write_text(json.dumps(S, ensure_ascii=False, indent=1), encoding="utf-8")
    for s in S["shots"]:
        print(f"{s['id']} start {s['start']:6.2f}  dur {s['dur']:5.2f}  {s['events']}")
    print(f"voice {W.dur:.2f} s (last word {end_voice:.2f}), video {end:.2f} s, "
          f"frames at 30 fps: {sum(round(s['dur'] * 30) for s in S['shots'])}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else str(HERE.parent / "blender" / "shots.json"))
