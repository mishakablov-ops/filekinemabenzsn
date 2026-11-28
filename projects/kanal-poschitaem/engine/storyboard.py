"""Storyboard for «Посчитаем вечера» (kanal-poschitaem): every scene is an animated Blender clip (VideoBG), captions on
top, no music (mike lays his own house music), sounds on the events of the 3D picture; the end card in the «чек» theme:
the printer prints the receipt «лайк ✓ подписка ✓» and «ПОДДЕРЖИ ЛАЙКОМ И ПОДПИСКОЙ» lands over it. No sums, no link,
no «Телеграм» (promo-funnel.md, mike 26.11 «не называй суммы»).

    python storyboard.py [--rs RS] [--shots SHOTS_JSON]

Needs <RS>/engine/public/projects/kanal-poschitaem/words.json (engine/voice_sections.py) and shots.json filled by
tools/build_timeline.py; writes spec.json there. Sounds are checked against the engine's sfx index (the first live id of
each candidate list wins); a missing one is dropped with a note, never invented.
"""
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "tools"))
from build_timeline import END_GAP, PICTURE_LEAD, TAIL, TIN, TRANS, Words, last_word_end  # noqa: E402


def arg(name, default):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default


PID = "kanal-poschitaem"
RS = Path(arg("--rs", os.environ.get("KINEMA_RS", str(HERE.parents[2] / "kinema" / "skills" / "reel-studio"))))
PUB = RS / "engine" / "public"
P = PUB / "projects" / PID
SHOTS = Path(arg("--shots", str(HERE.parent / "blender" / "shots.json")))

try:
    _IDX = {x["id"]: x for x in json.loads((PUB / "sfx" / "index.json").read_text(encoding="utf-8"))}
except FileNotFoundError:
    _IDX = None
NOTES = []


def live(i, depth=0):
    x = _IDX.get(i) if _IDX is not None else None
    if x is None or depth > 6:
        return None
    if x.get("alias"):
        return live(x["alias"], depth + 1)
    return None if x.get("retired") else x


def pick(cands):
    cands = [cands] if isinstance(cands, str) else cands
    if _IDX is None:
        return cands[0], None
    for c in cands:
        x = live(c)
        if x:
            return c, x
    NOTES.append(f"no live sound among {cands}: cue dropped")
    return None, None


W = Words(P / "words.json")
S = json.loads(SHOTS.read_text(encoding="utf-8"))
SH = {s["id"]: s for s in S["shots"]}
if not SH["p03"].get("events"):
    raise SystemExit("shots.json has no clip starts/events: run tools/build_timeline.py on words.json first")


def c0(sid):
    return SH[sid]["start"]


def ev(sid, k, d=None):
    return SH[sid]["events"].get(k, d)


def clip(sid, zoom=(1.0, 1.03), **kw):
    return {"block": "VideoBG", "props": {"src": f"projects/{PID}/clips/{sid}.mp4", "zoom": list(zoom), **kw}}


def scene(sid, at, zoom=(1.0, 1.03), layers=None, **kw):
    s = {"id": sid, "at": at, "transition": TRANS[sid], "camera": "still", "bg": clip(sid, zoom)}
    if layers:
        s["layers"] = layers
    s.update(kw)
    return s


def chip(text, at, dy, preset="lower", size=48, accent=False):
    """a solid tag (Chips with one item): readable over the bright day room (kanal-bez-lica v2)"""
    return {"block": "Chips", "at": at, "pos": {"preset": preset, "dy": dy}, "enter": "pop",
            "props": {"items": [text], "size": size, "accentIdx": [0] if accent else []}}


end_last = last_word_end(W)
END_AT = f"@начать>+{END_GAP}"

scenes = [
    scene("p01", 0, zoom=(1.0, 1.05)),          # hook: the receipt of evenings crawls out of the printer to the floor
    scene("p02", "@Ролик в день"),              # night: «ИТОГО: 30 ВЕЧЕРОВ» at the slot, then the hero dozing at the timeline
    scene("p03", "@С KINEMA"),                  # one phrase typed, the step cards check in, the preview
    scene("p04", "@Пока ты"),                   # the embankment at sunset, walking with the phone
    scene("p4b", "@он уже"),                    # the phone close: «Ролик готов ✓»
    # one reel on three phones; the platform names as chips over each phone on their words (no real logos on screen)
    scene("p05", "@И подходит", layers=[chip("ТикТок", "@ТикТок", 230, size=44), chip("Шортс", "@Шортс", 320, size=44),
                                         chip("Клипы", "@Клипы", 410, size=44, accent=True)]),
    scene("p06", "@Любая тема"),                # topic tiles get ticked on their words
    scene("p07", "@Настроим"),                  # the long receipt is cut off, the short one prints «один раз»
    scene("p08", "@Кто напишет"),               # «чек» typed into the comments
    # the end card (video-ending-rule, theme «чек»): the printer prints «СПАСИБО · лайк ✓ · подписка ✓ · ИТОГО: ТЫ
    # КРАСАВА»; the title lands where the captions were once the voice is over
    {"id": "p09", "at": END_AT, "transition": "fade", "camera": "still", "captions": False, "bg": clip("p09", (1.0, 1.04)),
     "layers": [
         {"block": "Title", "at": 0.3, "pos": {"preset": "top", "dy": 130}, "enter": "none",
          "props": {"text": "ПОДДЕРЖИ ЛАЙКОМ / [И ПОДПИСКОЙ]", "size": 80, "weight": 900}},
     ]},
]

# ----------------------------------------------------------------------------- sounds (no music, no airy noise)
PRINT = ["usr-paper-slide-bright-swell-112", "usr-paper-slide-mid-swell-317", "paper-rustle"]
PRINT_B = ["usr-paper-slide-mid-swell-317", "usr-paper-slide-bright-swell-112", "paper-rustle"]
RIP = ["usr-paper-rip-bright-snap-111", "tape-rip"]
NOTIFY = ["usr-notify-ding-mid-swell-102", "pk-notify-notification-sfx-1"]
SUCCESS = ["usr-success-jingle-mid-late-282", "usr-notify-ding-mid-snap-171", "pk-notify-notification-sfx-1"]
TAP = ["usr-keyboard-typing-bright-snap-179", "pk-click-ui-button"]
POP = ["pk-pop-ui-menu"]
CLICK = ["usr-mouse-click-bright-swell-108", "pk-click-ui-button"]
CUES = []


def cue(at, cands, vol, peak=False, dur=None, fade=0.25):
    i, x = pick(cands)
    if not i:
        return
    if dur is not None and x is not None:
        CUES.append({"at": round(at, 3) if not isinstance(at, str) else at, "id": i, "src": x["file"], "from": 0,
                     "dur": round(dur, 2), "fade": fade, "volume": vol})
        return
    CUES.append({"at": round(at, 3) if not isinstance(at, str) else at, "id": i, "volume": vol, "alignPeak": peak})


# p01: the printer feeds paper the whole shot (two paper slides back to back), quiet keyboard behind
d1 = SH["p01"]["dur"]
cue(0.05, PRINT, 0.34, dur=min(1.05, d1 / 2))
cue(d1 / 2, PRINT_B, 0.3, dur=min(1.05, d1 / 2 - 0.3))
cue(0.2, ["typing-long", "typing-medium"], 0.16, dur=d1 - 0.4)
# p02: the last lines print up to the total, then the clock ticks fast over the dozing
cue(c0("p02") + 0.1, PRINT, 0.3, dur=max(0.4, ev("p02", "total") - 0.1))
t_w = c0("p02") + ev("p02", "wide")
cue(t_w - 0.1, ["usr-clock-fast-bright-late-072"], 0.28, dur=c0("p03") + 0.4 - t_w, fade=0.4)
# p03: the phrase typed, a pop per step card, a small jingle when the reel is ready
tt = ev("p03", "typed")
cue(c0("p03") + 0.05, ["typing-medium", "typing-long"], 0.3, dur=max(0.4, tt - 0.1))
for j in range(3):
    cue(c0("p03") + ev("p03", f"s{j}"), POP, 0.3)
cue(c0("p03") + ev("p03", "s3"), SUCCESS, 0.36)
# p4b: the notification
cue(c0("p4b") + ev("p4b", "ping"), NOTIFY, 0.45)
# p05: a pop per phone on its platform word
for j in range(3):
    cue(c0("p05") + ev("p05", f"f{j}"), POP, 0.3)
# p06: a click per ticked topic
for j in range(4):
    cue(c0("p06") + ev("p06", f"t{j}"), CLICK, 0.28)
# p07: the cut (paper rip) and the short receipt printing in steps
cue(c0("p07") + ev("p07", "cut"), RIP, 0.4)
cue(c0("p07") + ev("p07", "cut") + 0.75, PRINT, 0.28, dur=max(0.4, ev("p07", "r3") - ev("p07", "cut") - 0.4))
# p08: «чек» typed letter by letter, the send button lights up
t0, t1 = 0.3, ev("p08", "typed")
for j in range(1, 4):
    cue(c0("p08") + t0 + (t1 - t0) * j / 3, TAP, 0.35)
cue(c0("p08") + t1 + 0.25, POP, 0.3)
# end: the like receipt prints, a pop with the title
cue(f"@начать>+{END_GAP + 0.25:.2f}", PRINT_B, 0.3, dur=1.6)
cue(f"@начать>+{END_GAP + 0.5:.2f}", POP, 0.3)

SPEC = {
    "id": PID, "mode": "explainer", "style": "dusk", "fps": 30,
    "voice": {"src": f"projects/{PID}/voice.wav", "words": f"projects/{PID}/words.json"},
    "tail": TAIL,
    "autoSfx": False,
    "grain": 0.02, "vignette": 0.12,
    "captions": {"mode": "editorial", "pos": "top", "uppercase": True},
    "sfx": CUES,
    "scenes": scenes,
}

if __name__ == "__main__":
    P.mkdir(parents=True, exist_ok=True)
    (P / "spec.json").write_text(json.dumps(SPEC, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{PID}: scenes {len(scenes)}, sfx {len(CUES)}, voice {W.dur:.2f} s, last word ends {end_last:.2f} s")
    for n in NOTES:
        print("NOTE", n)
