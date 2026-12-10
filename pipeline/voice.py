"""Narration: projects/<slug>/script.json -> voice/<id>.mp3 + voice/<id>.json (word timings).
usage: python pipeline/voice.py <slug>        (re-run after editing a line: delete that line's files first)
Voice, speed and pitch come from style.json."""
import asyncio, json, os, subprocess, sys
import edge_tts

KIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
slug = sys.argv[1]
P = os.path.join(KIT, "projects", slug)
style = json.load(open(os.path.join(KIT, "style.json"), encoding="utf-8"))
if os.path.exists(os.path.join(P, "style.json")):
    style["voice"] = {**style.get("voice", {}), **json.load(open(os.path.join(P, "style.json"), encoding="utf-8")).get("voice", {})}
V = style.get("voice", {})
VOICE, RATE, PITCH = V.get("name", "en-US-ChristopherNeural"), V.get("rate", "+6%"), V.get("pitch", "-6Hz")
lines = json.load(open(os.path.join(P, "script.json"), encoding="utf-8"))["lines"]
os.makedirs(os.path.join(P, "voice"), exist_ok=True)


async def one(l):
    out = os.path.join(P, "voice", l["id"] + ".mp3"); meta = os.path.join(P, "voice", l["id"] + ".json")
    c = edge_tts.Communicate(l["text"], VOICE, rate=RATE, pitch=PITCH, boundary="WordBoundary")
    words, audio = [], bytearray()
    async for ch in c.stream():
        if ch["type"] == "audio": audio += ch["data"]
        elif ch["type"] == "WordBoundary": words.append(dict(w=ch["text"], t=ch["offset"] / 1e7, d=ch["duration"] / 1e7))
    open(out, "wb").write(audio); json.dump(words, open(meta, "w"))


async def main():
    for l in lines:
        mp3 = os.path.join(P, "voice", l["id"] + ".mp3")
        if os.path.exists(os.path.join(P, "voice", l["id"] + ".json")) and os.path.exists(mp3) and os.path.getsize(mp3) > 1000: continue
        for a in range(6):
            try: await one(l); break
            except Exception as e: print("retry", l["id"], e); await asyncio.sleep(5 * (a + 1))

asyncio.run(main())
bad = [l["id"] for l in lines if not os.path.exists(os.path.join(P, "voice", l["id"] + ".json"))]
if bad: raise SystemExit(f"voice service failed for lines {bad} -- wait a minute and run again (finished lines are kept)")
tot = 0
for l in lines:
    d = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", os.path.join(P, "voice", l["id"] + ".mp3")], capture_output=True, text=True).stdout.strip()
    tot += float(d or 0); print(f'{l["id"]:6} {float(d or 0):6.2f}s  {l["text"][:70]}')
print(f"narration total {tot:.1f}s")
