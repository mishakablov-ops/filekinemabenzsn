"""One job file for mike's PC (Remote Control or Blender MCP), «Посчитаем вечера»:

    python -I pc_job.py SHA fetch            files of projects/kanal-poschitaem at commit SHA from GitHub raw, md5-checked
    python -I pc_job.py SHA voice            Gemini «Algenib» takes -> voice.wav + words.json (Replicate, ~$0.5)
    python -I pc_job.py SHA timeline         shots.json from the voice, spec.json (storyboard)
    python -I pc_job.py SHA stills [p01,p02] full-size stills 1080x1920 -> D:\\aipollon\\kanal-poschitaem\\stills + sheet.jpg

Paths are mike's PC (D:\\aipollon). The repo copy that already holds kanal-bez-lica and blender/library is REPO; the new
project goes next to kanal-bez-lica inside it. TEMP stays on C: (the flash drive is FAT32). Nothing is deleted.
"""
import hashlib
import json
import os
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

REPO = Path(r"D:\aipollon\kanal-bez-lica\repo-0bfa17b")
PROJ = REPO / "projects" / "kanal-poschitaem"
RS = Path(r"D:\aipollon\KINEMA\skills\reel-studio")
PY = RS / ".venv" / "Scripts" / "python.exe"
BL = Path(r"D:\aipollon\blender-mcp\blender-5.2.3-windows-x64\blender.exe")
WORK = Path(r"D:\aipollon\kanal-poschitaem")
RAW = "https://raw.githubusercontent.com/mishakablov-ops/filekinemabenzsn/{sha}/{path}"
TEMP = r"C:\Users\Gigabyte\AppData\Local\Temp"
# stills per shot: fractions of the shot (the moments to check: printing, the total, typing/cards, the walk, the ping...)
STILLS = {"p01": "0.1,0.9", "p02": "0.3,0.92", "p03": "0.2,0.92", "p04": "0.5", "p4b": "0.85", "p05": "0.45,0.95",
          "p06": "0.9", "p07": "0.12,0.92", "p08": "0.85", "p09": "0.85"}


def env():
    e = dict(os.environ)
    e.update(TEMP=TEMP, TMP=TEMP, KINEMA_RS=str(RS), REPLICATE_JOB="kanal-poschitaem", PYTHONIOENCODING="utf-8")
    e["PATH"] = str(RS / ".runtime" / "bin") + os.pathsep + e.get("PATH", "")
    return e


def fetch(sha):
    man = urllib.request.urlopen(RAW.format(sha=sha, path="projects/kanal-poschitaem/tools/manifest.txt"), timeout=60).read()
    bad = 0
    for line in man.decode("utf-8").splitlines():
        md5, path = line.split(" ", 1)
        dst = REPO / path
        if dst.exists() and hashlib.md5(dst.read_bytes()).hexdigest() == md5:
            continue
        data = urllib.request.urlopen(RAW.format(sha=sha, path=path), timeout=120).read()
        ok = hashlib.md5(data).hexdigest() == md5
        bad += not ok
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes(data)
        print(("OK  " if ok else "BAD ") + path, flush=True)
    # files of kanal-bez-lica this project imports must be the final v2 ones
    for path, md5 in (("projects/kanal-bez-lica/blender/sets/kanal.py", "abdfbff24b958fe9f3e4a8da46f414c1"),
                      ("projects/kanal-bez-lica/engine/voice_sections.py", "04e22f42ae8af61702b004acfcd4a8e3")):
        got = hashlib.md5((REPO / path).read_bytes()).hexdigest() if (REPO / path).exists() else "missing"
        if got != md5:
            data = urllib.request.urlopen(RAW.format(sha=sha, path=path), timeout=120).read()
            (REPO / path).write_bytes(data)
            got = hashlib.md5(data).hexdigest()
        print(("OK  " if got == md5 else "BAD ") + path, flush=True)
        bad += got != md5
    print("FETCH", "OK" if not bad else f"{bad} BAD", flush=True)


def run(cmd, log=None):
    print(">", " ".join(map(str, cmd)), flush=True)
    if log:
        with open(log, "w", encoding="utf-8", errors="replace") as lf:
            r = subprocess.run(list(map(str, cmd)), env=env(), stdout=lf, stderr=subprocess.STDOUT, cwd=str(PROJ))
        return r.returncode
    return subprocess.run(list(map(str, cmd)), env=env(), cwd=str(PROJ)).returncode


def voice():
    rc = run([PY, "-I", PROJ / "engine" / "voice_sections.py"])
    kp = RS / "engine" / "public" / "projects" / "kanal-poschitaem"
    print("VOICE", "OK" if rc == 0 and (kp / "words.json").exists() else f"FAILED {rc}", flush=True)


def timeline():
    kp = RS / "engine" / "public" / "projects" / "kanal-poschitaem"
    rc = run([PY, "-I", PROJ / "tools" / "build_timeline.py", kp / "words.json", PROJ / "blender" / "shots.json"])
    rc = rc or run([PY, "-I", PROJ / "engine" / "storyboard.py", "--rs", RS])
    print("TIMELINE", "OK" if rc == 0 else f"FAILED {rc}", flush=True)


def stills(only=""):
    out = WORK / "stills"
    logs = WORK / "logs"
    out.mkdir(parents=True, exist_ok=True)
    logs.mkdir(parents=True, exist_ok=True)
    shots = json.loads((PROJ / "blender" / "shots.json").read_text(encoding="utf-8"))["shots"]
    want = [x for x in only.split(",") if x]
    for s in shots:
        sid = s["id"]
        if want and sid not in want:
            continue
        t0 = time.time()
        rc = run([BL, "-b", "--factory-startup", "--python", PROJ / "blender" / "build_pc.py", "--", "--shot", sid, "--still", out,
                  "--ts", STILLS.get(sid, "0.5"), "--scale", "1.0", "--fps", "30", "--samples", "32"], log=logs / f"still_{sid}.log")
        text = (logs / f"still_{sid}.log").read_text(encoding="utf-8", errors="replace")
        keep = [ln for ln in text.splitlines() if any(k in ln for k in ("BUILD", "STILL", "Error", "rror:", "Traceback", "File \""))]
        print(f"{sid}: exit {rc}, {time.time() - t0:.0f} s\n  " + "\n  ".join(keep[-12:]), flush=True)
    jpgs = sorted(p for p in out.glob("p*.jpg"))
    ff = RS / ".runtime" / "bin" / "ffmpeg.exe"
    if jpgs:
        cols = 6
        rows = (len(jpgs) + cols - 1) // cols
        ins = sum([["-i", str(j)] for j in jpgs], [])
        fc = "".join(f"[{i}]scale=360:640[v{i}];" for i in range(len(jpgs)))
        fc += "".join(f"[v{i}]" for i in range(len(jpgs))) + f"xstack=inputs={len(jpgs)}:layout=" + "|".join(
            f"{(i % cols) * 360}_{(i // cols) * 640}" for i in range(len(jpgs))) + ":fill=black"
        if len(jpgs) == 1:
            fc = "[0]scale=360:640"
        subprocess.run([str(ff), "-y", "-loglevel", "error", *ins, "-filter_complex", fc, "-q:v", "3", str(out / "sheet.jpg")])
        print("SHEET", out / "sheet.jpg", f"{len(jpgs)} stills, {rows} rows", flush=True)
    print("STILLS DONE", flush=True)


if __name__ == "__main__":
    sha, step = sys.argv[1], sys.argv[2]
    if step == "fetch":
        fetch(sha)
    elif step == "voice":
        voice()
    elif step == "timeline":
        timeline()
    elif step == "stills":
        stills(sys.argv[3] if len(sys.argv) > 3 else "")
