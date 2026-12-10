"""Find and fetch footage for a project. Everything lands in projects/<slug>/src/ and is logged in credits.json.

  python pipeline/media.py commons <slug> "<query>" [n]     Wikimedia Commons photos (free licences, credit recorded)
  python pipeline/media.py nasa    <slug> "<query>" [n] [video] [year=1969]   NASA library (public domain), photos or video
  python pipeline/media.py nasa-id <slug> <nasa_id> [<nasa_id>...]           fetch exact NASA items by id
  python pipeline/media.py yt-search "<query>" [n]          list YouTube results: id | seconds | channel | title
  python pipeline/media.py yt-get  <slug> <id>[:start-end] ...  download YouTube videos or just a section (720p) -- see the copyright note in CLAUDE.md
  python pipeline/media.py yt-subs <slug> <id> [from] [to]  print a YouTube video's auto-captions with seconds
  python pipeline/media.py sheet   <slug> <file> [step] [start] [dur]   contact sheet of a video (1 frame per `step` s), stamped with seconds
  python pipeline/media.py stills  <slug>                   contact sheet of every photo in src/, labelled with file names
Sheets are written to projects/<slug>/check/ -- open them to choose shots and timestamps."""
import json, os, re, subprocess, sys, urllib.parse, urllib.request

KIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UA = {"User-Agent": "DocStyleKit/1.0 (documentary research tool)"}
IMG = (".jpg", ".jpeg", ".png", ".webp")


def proj(slug):
    p = os.path.join(KIT, "projects", slug)
    for d in ("src", "check"): os.makedirs(os.path.join(p, d), exist_ok=True)
    return p


def get_json(url):
    return json.load(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60))


def download(url, path):
    if os.path.exists(path) and os.path.getsize(path) > 1000: return True
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=180) as r, open(path, "wb") as f:
            while True:
                b = r.read(1 << 20)
                if not b: break
                f.write(b)
        return True
    except Exception as e:
        print("  FAIL", url, e); return False


def credit(p, name, info):
    fp = os.path.join(p, "credits.json")
    c = json.load(open(fp, encoding="utf-8")) if os.path.exists(fp) else {}
    c[name] = info; json.dump(c, open(fp, "w", encoding="utf-8"), indent=1, ensure_ascii=False)


def safe(s, n=40):
    return re.sub(r"[^a-z0-9]+", "_", s.lower()).strip("_")[:n]


def commons(slug, q, n=8):
    p = proj(slug)
    url = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode(dict(
        action="query", generator="search", gsrsearch=f"{q} filetype:bitmap", gsrnamespace=6, gsrlimit=int(n) * 2,
        prop="imageinfo", iiprop="url|extmetadata|size|mime", iiurlwidth=1920, format="json"))
    pages = sorted(get_json(url).get("query", {}).get("pages", {}).values(), key=lambda x: x.get("index", 0))
    got = 0
    for pg in pages:
        ii = (pg.get("imageinfo") or [{}])[0]
        if ii.get("width", 0) < 900 or ii.get("mime") not in ("image/jpeg", "image/png"): continue
        md = ii.get("extmetadata", {}); lic = md.get("LicenseShortName", {}).get("value", "?")
        artist = re.sub("<[^>]+>", "", md.get("Artist", {}).get("value", "unknown")).strip()
        name = f"cm_{safe(pg['title'][5:].rsplit('.', 1)[0])}.jpg"
        if download(ii.get("thumburl") or ii["url"], os.path.join(p, "src", name)):
            credit(p, name, dict(source="Wikimedia Commons", page=ii.get("descriptionurl"), licence=lic, author=artist))
            print(f"  {name}  [{lic}]  {artist[:40]}"); got += 1
        if got >= int(n): break
    print(f"{got} photos from Commons for '{q}'")


def nasa(slug, q, n=8, kind="image", year=None, ids=None):
    p = proj(slug)
    if ids:
        items = []
        for nid in ids:
            r = get_json("https://images-api.nasa.gov/search?" + urllib.parse.urlencode(dict(nasa_id=nid)))["collection"]["items"]
            items += r
        n = len(ids)
    else:
        items = get_json("https://images-api.nasa.gov/search?" + urllib.parse.urlencode(dict(q=q, media_type=kind)))["collection"]["items"]
    got = 0
    for it in items:
        d = it["data"][0]; nid = d["nasa_id"]
        if year and not d.get("date_created", "").startswith(str(year)): continue
        files = [x["href"] for x in get_json(f"https://images-api.nasa.gov/asset/{urllib.parse.quote(nid)}")["collection"]["items"]]
        if d.get("media_type", kind) == "video":
            pick = next((f for f in files if f.endswith("~medium.mp4")), None) or next((f for f in files if f.endswith("~orig.mp4")), None)
            ext = ".mp4"
        else:
            pick = next((f for f in files if f.endswith("~large.jpg")), None) or next((f for f in files if f.endswith("~orig.jpg")), None)
            ext = ".jpg"
        if not pick: continue
        name = f"na_{safe(nid)}{ext}"
        if download(pick.replace(" ", "%20").replace("http://", "https://"), os.path.join(p, "src", name)):
            credit(p, name, dict(source="NASA", id=nid, title=d.get("title"), date=d.get("date_created", "")[:10], licence="Public domain (NASA)"))
            print(f"  {name}  {d.get('date_created', '')[:10]}  {d.get('title', '')[:60]}"); got += 1
        if got >= int(n): break
    print(f"{got} files from NASA for '{q or ' '.join(ids)}'")


def yt_search(q, n=6):
    subprocess.run([sys.executable, "-m", "yt_dlp", "--flat-playlist", "--print", "%(id)s | %(duration)s | %(channel)s | %(title)s", f"ytsearch{n}:{q}"])


def yt_get(slug, ids):
    """ids: VIDEOID (whole video) or VIDEOID:START-END in seconds (only that part; saved as yt_<id>_<start>.mp4,
    so times inside it start at 0). Use sections for long videos."""
    p = proj(slug)
    for spec in ids:
        i, _, sec = spec.partition(":")
        name = f"yt_{i}.mp4" if not sec else f"yt_{i}_{sec.split('-')[0]}.mp4"
        out = os.path.join(p, "src", name)
        if os.path.exists(out): print("have", name); continue
        extra = ["--download-sections", f"*{sec}", "--force-keyframes-at-cuts"] if sec else []
        subprocess.run([sys.executable, "-m", "yt_dlp", "-q", "--no-warnings", "-f", "bv*[height<=720][ext=mp4]+ba[ext=m4a]/b[height<=720]",
                        *extra, "--merge-output-format", "mp4", "-o", out, f"https://www.youtube.com/watch?v={i}"])
        if os.path.exists(out):
            credit(p, name, dict(source="YouTube", url=f"https://www.youtube.com/watch?v={i}", section=sec or "whole", licence="check -- usually copyrighted (fair-use commentary only)"))
            print("ok", name)
        else: print("FAIL", spec)


def yt_subs(slug, i, a=0, b=99999):
    p = proj(slug); base = os.path.join(p, "check", f"sub_{i}")
    if not os.path.exists(base + ".en.vtt"):
        subprocess.run([sys.executable, "-m", "yt_dlp", "-q", "--no-warnings", "--skip-download", "--write-auto-subs", "--sub-langs", "en", "--sub-format", "vtt", "-o", base, f"https://www.youtube.com/watch?v={i}"])
    try: txt = open(base + ".en.vtt", encoding="utf-8").read()
    except OSError: print("no subs"); return
    seen = set()
    for t, blk in re.findall(r"(\d\d:\d\d:\d\d\.\d+) --> [^\n]*\n(.*?)\n\n", txt, re.S):
        line = re.sub(r"<[^>]+>", "", blk).strip().split("\n")[-1].replace("&nbsp;", " ")
        h, m, s = t.split(":"); x = int(h) * 3600 + int(m) * 60 + float(s)
        if line.strip() and line not in seen and float(a) <= x <= float(b): seen.add(line); print(int(x), line)


FONT = "C\\:/Windows/Fonts/arial.ttf" if os.name == "nt" else "/System/Library/Fonts/Supplemental/Arial.ttf" if sys.platform == "darwin" else "DejaVuSans.ttf"


def sheet(slug, f, step=3, ss=0, du=9999):
    p = proj(slug); src = os.path.join(p, "src", f); out = os.path.join(p, "check", f"s_{safe(f)}_{int(float(ss))}.jpg")
    vf = (f"fps=1/{step},scale=300:-1,drawtext=fontfile='{FONT}':text='%{{eif\\:t+{ss}\\:d}}':x=6:y=6:fontsize=26:fontcolor=yellow:box=1:boxcolor=black@0.7,tile=8x5")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(ss), "-t", str(du), "-i", src, "-vf", vf, "-frames:v", "1", out])
    print(out)


def stills(slug):
    p = proj(slug); fs = sorted(x for x in os.listdir(os.path.join(p, "src")) if x.lower().endswith(IMG))
    for k in range(0, len(fs), 20):
        chunk = fs[k:k + 20]; ins = []; flt = []
        for j, x in enumerate(chunk):
            ins += ["-i", os.path.join(p, "src", x)]
            lab = x[:34].replace(":", "")
            flt.append(f"[{j}:v]scale=360:240:force_original_aspect_ratio=decrease,pad=360:270:(ow-iw)/2:0:black,drawtext=fontfile='{FONT}':text='{lab}':x=4:y=248:fontsize=15:fontcolor=yellow[v{j}]")
        while len(flt) < 20:
            j = len(flt); ins += ["-f", "lavfi", "-i", "color=black:s=360x270:d=1"]; flt.append(f"[{j}:v]null[v{j}]")
        grid = "".join(f"[v{j}]" for j in range(20)) + "xstack=inputs=20:layout=" + "|".join(f"{(j % 5) * 360}_{(j // 5) * 270}" for j in range(20)) + "[o]"
        out = os.path.join(p, "check", f"stills_{k // 20}.jpg")
        subprocess.run(["ffmpeg", "-v", "error", "-y", *ins, "-filter_complex", ";".join(flt) + ";" + grid, "-map", "[o]", "-frames:v", "1", out])
        print(out)


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a: print(__doc__); sys.exit()
    cmd = a[0]
    if cmd == "commons": commons(a[1], a[2], *(a[3:4]))
    elif cmd == "nasa":
        rest = a[3:]; yr = next((x[5:] for x in rest if x.startswith("year=")), None)
        num = next((x for x in rest if x.isdigit()), 8)
        nasa(a[1], a[2], num, "video" if "video" in rest else "image", yr)
    elif cmd == "nasa-id": nasa(a[1], None, ids=a[2:])
    elif cmd == "yt-search": yt_search(a[1], *(a[2:3]))
    elif cmd == "yt-get": yt_get(a[1], a[2:])
    elif cmd == "yt-subs": yt_subs(a[1], a[2], *a[3:5])
    elif cmd == "sheet": sheet(a[1], a[2], *a[3:6])
    elif cmd == "stills": stills(a[1])
    else: print(__doc__)
