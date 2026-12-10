"""Edit: projects/<slug>/{script.json, edit.json, voice/, src/} -> engine/public/<slug>/{clips/, tl.json, mix.wav}
usage: python pipeline/build.py <slug>
Cuts land on spoken words, so the picture always follows the narration. See CLAUDE.md for the edit.json format."""
import json, os, shutil, subprocess, sys, wave
import numpy as np

KIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
slug = sys.argv[1]
P = os.path.join(KIT, "projects", slug)
PUB = os.path.join(KIT, "engine", "public", slug)
os.makedirs(os.path.join(PUB, "clips"), exist_ok=True)
SR = 48000
OV = 0.33   # overlap of dissolve / push / blur transitions
IMG = (".jpg", ".jpeg", ".png", ".webp")

style = json.load(open(os.path.join(KIT, "style.json"), encoding="utf-8"))
if os.path.exists(os.path.join(P, "style.json")):   # a project may override any part of the kit style
    for k, v in json.load(open(os.path.join(P, "style.json"), encoding="utf-8")).items():
        style[k] = {**style.get(k, {}), **v} if isinstance(v, dict) else v
script = json.load(open(os.path.join(P, "script.json"), encoding="utf-8"))
edit = json.load(open(os.path.join(P, "edit.json"), encoding="utf-8"))
SRC = edit["sources"]; E = edit["shots"]; GAP = edit.get("gaps", {})
TEXT = {l["id"]: l["text"] for l in script["lines"]}
ORDER = [l["id"] for l in script["lines"]]
missing = [l for l in ORDER if l not in E]
if missing: raise SystemExit(f"edit.json has no shots for lines: {missing}")


def srcpath(name):
    if name not in SRC: raise SystemExit(f"source '{name}' is not in edit.json sources")
    return os.path.join(P, "src", SRC[name])


def is_img(name): return SRC[name].lower().endswith(IMG)


def words(lid): return json.load(open(os.path.join(P, "voice", lid + ".json"), encoding="utf-8"))


def find(ws, key, lid):
    """Time of the cue word in line `lid`. 'word' = first word starting with it; 'word@2' = the 2nd such word."""
    k, _, nth = key.partition("@"); k = k.lower().strip(".,?!'\""); nth = int(nth or 1)
    for w in ws:
        if w["w"].lower().strip(".,?!'\"").startswith(k):
            nth -= 1
            if nth == 0: return w["t"]
    raise SystemExit(f"cue word '{key}' not spoken in line {lid}: {[w['w'] for w in ws]}")


def portrait(name):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0", srcpath(name)], capture_output=True, text=True).stdout.strip().split("\n")[0]
    try: w, h = map(int, r.split(",")[:2]); return h > w * 1.05
    except ValueError: return False


# ---- timeline: each line's shots, cut on cue words
shots, vo, subs_words = [], [], []
t = 0.3
for lid in ORDER:
    ws = words(lid); d = ws[-1]["t"] + ws[-1]["d"] + 0.1
    start = t; vo.append(dict(id=lid, at=round(start, 3)))
    for w in ws: subs_words.append(dict(w=w["w"], s=round(start + w["t"], 3), e=round(start + w["t"] + w["d"], 3), line=lid))
    seg = E[lid]; tail = max(s.get("tail", 0) for s in seg)
    end = start + d + GAP.get(lid, 0.6) + tail
    cuts = [start if not shots else shots[-1]["e"]] + [start + find(ws, s["cut"], lid) - 0.12 for s in seg[1:]] + [end]
    for i, s in enumerate(seg):
        sh = {k: v for k, v in s.items() if k != "cut"}
        sh["s"], sh["e"] = round(cuts[i], 3), round(cuts[i + 1], 3)
        sh["pre"] = OV if (sh["tr"] in ("dissolve", "push", "blur") and shots) else 0
        if "stats" in sh: sh["stats"] = [dict(v=a, u=b, d=c, t=round(start + find(ws, k, lid) - sh["s"] + sh["pre"], 3)) for a, b, c, k in sh["stats"]]
        if "call" in sh.get("panel", {}):
            ws_ = sh["panel"]["call"]["words"]; ss0 = sh["src"][1]
            sh["panel"]["call"]["words"] = [dict(w=w, s=round(x - ss0 + sh["pre"], 3), e=round((ws_[k + 1][1] if k + 1 < len(ws_) else x + 0.5) - ss0 + sh["pre"], 3)) for k, (w, x) in enumerate(ws_)]
        for j, p in enumerate(sh.get("panels", [])):
            p["at"] = 0.0 if j == 0 else round(start + find(ws, p["key"], lid) - 0.15 - sh["s"] + sh["pre"], 3)
        shots.append(sh)
    t = end
TOTAL = round(t + 0.2, 2); shots[-1]["e"] = TOTAL


# ---- black-bar detection: archive footage is often 4:3 inside 16:9 (or letterboxed); bars are cropped off automatically
CROPS_F = os.path.join(P, "check", "crops.json"); os.makedirs(os.path.dirname(CROPS_F), exist_ok=True)
CROPS = json.load(open(CROPS_F)) if os.path.exists(CROPS_F) else {}


def bars(name, ss):
    """crop=w:h:x:y for the picture area around `ss`, or '' when there are no bars. Set "nocrop": true on a shot to skip."""
    key = f"{name}@{int(ss) // 60}"
    if key not in CROPS:
        r = subprocess.run(["ffmpeg", "-v", "info", "-ss", str(max(0, ss)), "-i", srcpath(name), "-t", "6", "-vf", "cropdetect=24:2:0", "-f", "null", "-"], capture_output=True, text=True).stderr
        found = [l.split("crop=")[-1].strip() for l in r.splitlines() if "crop=" in l]
        c = ""
        if found:
            w, h, x, y = map(int, max(set(found), key=found.count).split(":"))
            W, H = map(int, subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0", srcpath(name)], capture_output=True, text=True).stdout.strip().split("\n")[0].split(",")[:2])
            if (W - w > W * 0.04 or H - h > H * 0.04) and w > W * 0.4 and h > H * 0.4: c = f"crop={w}:{h}:{x}:{y},"
        CROPS[key] = c; json.dump(CROPS, open(CROPS_F, "w"), indent=1)
    return CROPS[key]


# ---- clips: every shot gets its own 1920x1080 30fps clip; portrait sources get blurred side bars; photos become clips
def cut(name, ss, dur, out, vertical, nocrop=False, zoom=None):
    fp = os.path.join(PUB, out)
    if os.path.exists(fp) and os.path.getmtime(fp) > os.path.getmtime(os.path.join(P, "edit.json")): return
    if vertical is None: vertical = portrait(name)
    cr = "" if (nocrop or is_img(name)) else bars(name, ss)
    if zoom:   # "crop": [w, h, x, y] as fractions of the frame, e.g. [0.47, 0.62, 0, 0] = top-left webcam box
        w_, h_, x_, y_ = zoom; cr = f"crop=iw*{w_}:ih*{h_}:iw*{x_}:ih*{y_},"
    vf = (f"[0:v]{cr}split[a][b];[a]scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,boxblur=30:2,eq=brightness=-0.2[bg];[b]scale=-2:1080[fg];[bg][fg]overlay=(W-w)/2:0,format=yuv420p"
          if vertical else f"[0:v]{cr}scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,format=yuv420p")
    inp = ["-loop", "1", "-framerate", "30", "-i", srcpath(name)] if is_img(name) else ["-ss", str(max(0, ss)), "-i", srcpath(name)]
    subprocess.run(["ffmpeg", "-v", "error", "-y", *inp, "-t", f"{dur:.2f}", "-an", "-filter_complex", vf, "-r", "30",
                    "-c:v", "libx264", "-preset", "fast", "-crf", "18", "-bf", "0", "-g", "30", fp], check=True)


for i, sh in enumerate(shots):
    name, ss = (sh["src"] + [0])[:2] if isinstance(sh["src"], list) else (sh["src"], 0)
    dur = sh["e"] - sh["s"] + sh["pre"] + 0.8
    out = f"clips/s{i:02d}_{name}.mp4"; sh["clip"] = f"{slug}/{out}"; sh["ss"] = ss; sh["srcname"] = name
    cut(name, ss - sh["pre"], dur, out, sh.get("vertical"), sh.get("nocrop"), sh.get("crop"))
    for j, p in enumerate(sh.get("panels", [])):
        pn, pss = (p.pop("src") + [0])[:2]; po = f"clips/s{i:02d}p{j}_{pn}.mp4"; p["clip"] = f"{slug}/{po}"; p["ss"] = pss; p["srcname"] = pn
        cut(pn, pss, dur - p["at"], po, p.get("vertical"), p.get("nocrop"), p.get("crop"))
    del sh["src"]

# ---- captions (short chunks, punctuation restored from the script)
subs = []
for lid in ORDER:
    lw = [w for w in subs_words if w["line"] == lid]; toks = TEXT[lid].split(); ti = 0
    for w in lw:
        while ti < len(toks) and not toks[ti].strip(".,?!'\"").lower().startswith(w["w"].lower()[:3]): ti += 1
        if ti < len(toks): w["w"] = toks[ti]; ti += 1
    cur = []
    for j, w in enumerate(lw):
        cur.append(w)
        if w["w"][-1] in ".,?!" or len(cur) >= 6 or j == len(lw) - 1:
            subs.append(dict(s=round(cur[0]["s"] - 0.05, 3), e=round(cur[-1]["e"] + 0.3, 3), words=[dict(w=x["w"], s=x["s"], e=x["e"]) for x in cur])); cur = []
for a, b in zip(subs, subs[1:]): a["e"] = min(a["e"], round(b["s"] - 0.02, 3))
st = {k: v for k, v in style.items() if not k.startswith("_")}
tl = dict(total=TOTAL, shots=shots, subs=subs, style=st)
json.dump(tl, open(os.path.join(PUB, "tl.json"), "w"))
json.dump(tl, open(os.path.join(P, "timeline.json"), "w"), indent=1)
print("TOTAL", TOTAL, "s,", len(shots), "shots")
for s in shots: print(f"{s['s']:7.2f}-{s['e']:7.2f} {s['kind']:7} {s['tr']:9} {s['srcname']}")

# ---- audio mix: voice + music (ducked) + original clip audio + synthesised SFX on transitions
N = int((TOTAL + 0.5) * SR)


def load(path, ss=0.0, dur=None, ch=2, af=None):
    cmd = ["ffmpeg", "-v", "error", "-ss", str(ss), "-i", path] + (["-t", str(dur)] if dur else []) + (["-af", af] if af else []) + ["-ac", str(ch), "-ar", str(SR), "-f", "f32le", "-"]
    a = np.frombuffer(subprocess.run(cmd, capture_output=True).stdout, np.float32)
    return a.reshape(-1, ch).copy() if len(a) else np.zeros((1, ch), np.float32)


def db(x): return 10 ** (x / 20)


def put(buf, a, at, g=1.0):
    i = max(0, int(at * SR)); a = a[: max(0, len(buf) - i)]; buf[i:i + len(a)] += a * g


voice = np.zeros((N, 2), np.float32); music = np.zeros((N, 2), np.float32); fx = np.zeros((N, 2), np.float32); orig = np.zeros((N, 2), np.float32)
for v in vo: put(voice, load(os.path.join(P, "voice", v["id"] + ".mp3")), v["at"])


def orig_put(name, ss, at, L, g, af=None):
    if is_img(name) or g is None or g <= -60: return
    a = load(srcpath(name), ss, L, af=af)
    n = len(a); f = int(0.06 * SR)
    if n > 2 * f: a[:f] *= np.linspace(0, 1, f)[:, None]; a[-f:] *= np.linspace(1, 0, f)[:, None]
    put(orig, a, at, db(g))


for sh in shots:
    if "panels" in sh:
        ps = sh["panels"]
        for j, p in enumerate(ps):
            a0 = sh["s"] + p["at"]; a1 = sh["s"] + ps[j + 1]["at"] if j + 1 < len(ps) else sh["e"]
            orig_put(p["srcname"], p["ss"], a0, a1 - a0, sh.get("aud", -20))
    else:
        orig_put(sh["srcname"], sh["ss"], sh["s"], sh["e"] - sh["s"], sh.get("aud", -30), sh.get("afx"))

# music plan: segments placed by line id ("start" / "end" / a line id), each with its own gain and fades
h = {v["id"]: v["at"] for v in vo}; h["start"] = 0.0; h["end"] = TOTAL
mdir = os.path.join(KIT, "music")
for m in edit.get("music", []):
    a = h[m.get("from", "start")] + m.get("fromOff", 0); b = h[m.get("to", "end")] + m.get("toOff", 0)
    x = load(os.path.join(mdir, m["file"]), m.get("ss", 0), b - a)
    n = len(x); fi, fo = int(m.get("fin", 0.4) * SR), int(m.get("fout", 0.6) * SR)
    x[:min(fi, n)] *= np.linspace(0, 1, min(fi, n))[:, None]; x[-min(fo, n):] *= np.linspace(1, 0, min(fo, n))[:, None]
    put(music, x, a, db(m.get("gain", -6)))

# SFX, synthesised so there is nothing to license
rng = np.random.default_rng(3)
def env(n, a, d): e = np.exp(-np.arange(n) / (d * SR)); e[: int(a * SR)] *= np.linspace(0, 1, int(a * SR)); return e
def whoosh(L=0.45):
    n = int(L * SR); x = rng.standard_normal(n); k = np.linspace(0, 1, n); y = np.zeros(n); lp = 0
    for i in range(n): c = 0.02 + 0.5 * np.sin(np.pi * k[i]); lp += c * (x[i] - lp); y[i] = lp
    y *= np.sin(np.pi * k) ** 2; return np.stack([y * (1 - k * 0.6), y * (0.4 + k * 0.6)], 1) * 1.6
def boom(L=1.2):
    n = int(L * SR); tt = np.arange(n) / SR; f = 55 * np.exp(-tt * 2) + 30
    y = np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.003, 0.35) + rng.standard_normal(n) * env(n, 0.001, 0.05) * 0.5
    return np.stack([y, y], 1)
def heartbeat():
    out = np.zeros((int(1.6 * SR), 2))
    for at in (0.0, 0.28, 0.9, 1.18):
        n = int(0.25 * SR); tt = np.arange(n) / SR; y = np.sin(2 * np.pi * 48 * tt) * env(n, 0.005, 0.07)
        i = int(at * SR); out[i:i + n] += np.stack([y, y], 1) * (1 if at in (0.0, 0.9) else 0.7)
    return out
def rewind(L=0.9):
    n = int(L * SR); tt = np.arange(n) / SR; f = 2400 - 1800 * tt / L
    y = np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * 0.25 + rng.standard_normal(n) * 0.15
    y *= np.sin(np.pi * tt / L); return np.stack([y, y], 1)
def tick(): n = int(0.05 * SR); y = rng.standard_normal(n) * env(n, 0.0005, 0.008); return np.stack([y, y], 1)
def riser(L=0.7):
    n = int(L * SR); tt = np.arange(n) / SR; y = rng.standard_normal(n); lp = 0; out = np.zeros(n)
    for i in range(n): c = 0.01 + 0.25 * (tt[i] / L) ** 2; lp += c * (y[i] - lp); out[i] = lp
    out *= (tt / L) ** 2; return np.stack([out, out], 1) * 2.2
WH = whoosh()
for sh in shots:
    tr = sh["tr"]
    if tr in ("push", "light"): put(fx, WH, sh["s"] - 0.25, 0.35)
    if tr == "blur": put(fx, WH, sh["s"] - 0.3, 0.22)
    if tr == "drop": put(fx, riser(), sh["s"] - 0.7, 0.5); put(fx, boom(), sh["s"], 0.85)
    if sh["kind"] == "brand": put(fx, boom(1.4), sh["s"] + 0.1, 0.6)
    if sh["kind"] == "chapter": put(fx, boom(1.0), sh["s"] + 0.1, 0.5)
    if sh.get("heart"): put(fx, heartbeat(), sh["s"] + 0.1, 0.7)
    if sh.get("rewind"): put(fx, rewind(), sh["s"], 0.22)
    for s_ in sh.get("stats", []):
        at = sh["s"] - sh["pre"] + s_["t"]; put(fx, boom(0.4), at, 0.25)
        for k in range(10): put(fx, tick(), at + k * 0.05, 0.16)
    for p in sh.get("panels", [])[1:]: put(fx, boom(0.5), sh["s"] + p["at"], 0.4); put(fx, WH, sh["s"] + p["at"] - 0.25, 0.25)
    if sh["kind"] == "title": put(fx, boom(1.8), sh["s"] + 0.1, 0.8)

# ducking: music and original audio sit under the voice; "dip": true on a shot lowers music for real dialogue
venv = np.abs(voice).max(1); w = int(0.25 * SR)
duck = np.clip(np.convolve(venv, np.ones(w) / w, "same") * 12, 0, 1)
music *= (1 - 0.55 * duck)[:, None]; orig *= (1 - 0.6 * duck)[:, None]
g = np.ones(N); rmp = int(0.3 * SR)
for sh in shots:
    if sh.get("dip"):
        i0, i1 = int(sh["s"] * SR), int(sh["e"] * SR)
        g[i0:i1] = np.minimum(g[i0:i1], 0.45); g[i0:i0 + rmp] = np.minimum(g[i0:i0 + rmp], np.linspace(1, 0.45, len(g[i0:i0 + rmp])))
music *= g[:, None]
vpk = np.abs(voice).max() or 1
mix = voice / vpk * db(-3) + music * db(-14) + fx * db(-12) + orig
pk = np.abs(mix).max(); mix = mix / pk * db(-1) if pk > db(-1) else mix
a16 = (np.clip(mix, -1, 1) * 32767).astype(np.int16)
with wave.open(os.path.join(PUB, "mix.wav"), "wb") as wv: wv.setnchannels(2); wv.setsampwidth(2); wv.setframerate(SR); wv.writeframes(a16.tobytes())
print("mix ok", round(len(mix) / SR, 2), "s")
