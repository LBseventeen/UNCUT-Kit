"""Render: engine/public/<slug>/ -> projects/<slug>/out/<slug>.mp4
  python pipeline/render.py <slug>                 full video (in parts, retried, then joined with the mix at -14 LUFS)
  python pipeline/render.py <slug> stills 3 9.5 20  PNG frames at those seconds, to check the look before a full render
Options: --concurrency=N (default 3; more can stall weak machines), --part=FRAMES (default 300)"""
import json, os, shutil, subprocess, sys

KIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENG = os.path.join(KIT, "engine")
args = [a for a in sys.argv[1:] if not a.startswith("--")]
opts = dict(a[2:].split("=", 1) for a in sys.argv[1:] if a.startswith("--") and "=" in a)
slug = args[0]
P = os.path.join(KIT, "projects", slug); OUT = os.path.join(P, "out"); os.makedirs(OUT, exist_ok=True)
props = os.path.join(OUT, "props.json"); json.dump({"slug": slug}, open(props, "w"))
RB = ["node", os.path.join(ENG, "node_modules", "@remotion", "cli", "remotion-cli.js")]
CONC = opts.get("concurrency", str(max(1, min(3, (os.cpu_count() or 4) // 4))))
tl = json.load(open(os.path.join(ENG, "public", slug, "tl.json"), encoding="utf-8"))
TOT = round(tl["total"] * 30)


def rem(*a, limit=900):
    """Run the Remotion CLI; a stalled headless browser is killed after `limit` seconds and the call reports failure."""
    p = subprocess.Popen([*RB, *a, f"--props={props}", "--log=error", "--timeout=240000"], cwd=ENG)
    try:
        return p.wait(timeout=limit)
    except subprocess.TimeoutExpired:
        print("  render stalled, retrying")
        if os.name == "nt": subprocess.run(["taskkill", "/F", "/T", "/PID", str(p.pid)], capture_output=True)
        else: p.kill()
        return 1


if len(args) > 1 and args[1] == "stills":
    for s in args[2:]:
        f = min(TOT - 1, round(float(s) * 30)); o = os.path.join(OUT, f"still_{s}s.png")
        for attempt in range(3):
            if rem("still", "src/index.ts", "Doc", o, f"--frame={f}", limit=240) == 0: break
        print(o)
    sys.exit()

PART = int(opts.get("part", 300)); parts = os.path.join(OUT, "parts"); os.makedirs(parts, exist_ok=True)
lst = []; s = 0; i = 0
while s < TOT:
    e = min(s + PART, TOT) - 1; f = os.path.join(parts, f"p{i:02d}.mp4")
    if not (os.path.exists(f) and os.path.getsize(f) > 0):
        for attempt in range(4):
            if rem("render", "src/index.ts", "Doc", f, f"--frames={s}-{e}", "--muted", "--crf=19", f"--concurrency={CONC}") == 0 and os.path.exists(f): break
            print("retry part", i)
    lst.append(f"file '{os.path.basename(f)}'"); print(f"part {i} frames {s}-{e} done", flush=True)
    s = e + 1; i += 1
open(os.path.join(parts, "list.txt"), "w").write("\n".join(lst) + "\n")
final = os.path.join(OUT, f"{slug}.mp4")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", os.path.join(parts, "list.txt"), "-i", os.path.join(ENG, "public", slug, "mix.wav"),
                "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", "48000", "-c:a", "aac", "-b:a", "256k", "-shortest", final], check=True)
shutil.rmtree(parts)
print("DONE", final)
