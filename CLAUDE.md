# DocStyleKit: make a documentary in this style about anything

You are Claude, working inside this folder. The person wants a documentary video in this kit's
house style: a cinematic cold open, cuts timed to the spoken words, glass info cards, lower thirds,
animated stats, a three-panel "triptych" beat, and a title reveal. Follow this recipe end to end.
Do the work yourself; ask the person only the questions in step 1, and show them check frames before
the long full render.

## 0. One-time setup (check, don't assume)
If the person pasted a repo link instead of opening this folder: `git clone <link> .` (or into a new folder
and work from there), then continue.
Run these and install whatever is missing (ask before installing anything system-wide):
- `node --version` (18+), `python --version` (3.10+), `ffmpeg -version`
- `python -m pip install edge-tts numpy yt-dlp`
- `cd engine && npm install` (first time only)
Windows, macOS and Linux all work. Run every pipeline command from this folder (the kit root).

## 1. Ask (one message, then go)
1. **Topic** — a person, event, place, company, mystery... anything.
2. **Length** — `preview` (≈45 s cold open, 7 lines; the default) or `full` (cold open + 4–6 chapters, 8–15 min).
3. **Footage** — `safe` (default: NASA, Wikimedia Commons and other public-domain/free-licence media,
   nothing that can get a copyright strike) or `youtube` (clips from YouTube for commentary/fair use; the
   person takes responsibility for that use).
4. **Look** — keep `style.json`, or give colours / font / voice / channel name to change (write them to
   `projects/<slug>/style.json`, which overrides the kit style for that video only).

Pick a short lowercase `slug` for the project (e.g. `chernobyl`). Everything for it lives in `projects/<slug>/`.

## 2. Research and script → `projects/<slug>/script.json`
- Research with web search. **Every fact must be checked**: dates, numbers, names, quotes. List what you
  relied on under `sources_checked`. If two sources disagree, use the safer wording ("about", "nearly").
- Write narration in the house voice: short sentences, present tense for the cold open, concrete detail,
  one idea per sentence. Numbers are written as words (the voice reads them better): "nineteen sixty-nine".
- **Cold open shape (the preview is exactly this, 7 lines):**
  - `h1` the moment of highest stakes, with a date ("July the sixteenth, nineteen sixty-nine. ...")
  - `h2` scale: two hard numbers, then a human beat ("And three men strapped to the top of it.")
  - `h3` a short punch line, 2–6 words (names, a person, a twist)
  - `h4` rewind: "But rewind to ..." / "Eight years earlier, ..." — where it began
  - `h5` three beats in a row ("Then came the X. The Y. The Z.") — this becomes the triptych
  - `h6` the turn ("And suddenly, the whole world was watching.")
  - `h7` "This is <TOPIC>."
- Full length: after the cold open, add chapters. Each chapter starts with a line whose first shot is a
  `chapter` card (`num`: "CHAPTER 1", `title`, `sub`), then 6–15 lines. End on a reflective line and a quote.
```json
{"title": "...", "sources_checked": ["fact — source", "..."],
 "lines": [{"id": "h1", "text": "..."}, {"id": "h2", "text": "..."}]}
```

## 3. Voice
`python pipeline/voice.py <slug>` → `voice/<id>.mp3` + word timings. It prints each line's length.
To change one line: edit script.json, delete that line's two files in `voice/`, run again.

## 4. Footage → `projects/<slug>/src/`
`python pipeline/media.py` prints every command. Typical session:
```
python pipeline/media.py nasa    <slug> "apollo 11 launch" 8 year=1969     # public domain photos
python pipeline/media.py nasa    <slug> "apollo 11" 4 video                # public domain video
python pipeline/media.py commons <slug> "chernobyl reactor 1986" 10         # free-licence photos, credited
python pipeline/media.py yt-search "topic keywords" 8                       # youtube mode only
python pipeline/media.py yt-get  <slug> VIDEOID                             # youtube mode only
python pipeline/media.py stills  <slug>                                     # sheet of every photo
python pipeline/media.py sheet   <slug> file.mp4 60                         # 1 frame / 60 s with seconds
python pipeline/media.py sheet   <slug> file.mp4 6 700 240                  # zoom: 1 frame / 6 s from 700 s
```
- **Open every contact sheet image and look at it** before choosing a timestamp. Coarse sheet first,
  then a fine sheet around what you want. Never guess a timestamp.
- Remove off-topic downloads (and their `credits.json` entries).
- YouTube footage often has captions, timers or sponsor segments burned in. Pick moments without
  on-screen text, skip sponsor reads, and remember a shot plays for several seconds from its start time:
  check the fine sheet covers the whole shot. `crop: [w, h, x, y]` (fractions) zooms into part of a frame,
  e.g. a webcam box.
- Archive reels can be hours long and gigabytes big: check free disk space; after the final render,
  delete big sources (the cut clips in `engine/public/<slug>/clips` are all the render needs).
- `credits.json` records source and licence for every file — put the credits in the video description.
- Other good free sources you can fetch by URL: Library of Congress, US National Archives, Internet
  Archive public-domain films, Pexels/Pixabay stock. AI-generated images are fine too; save them in `src/`.

## 5. Edit → `projects/<slug>/edit.json`
Map each script line to 1–4 shots. The first shot of a line starts with the line; every other shot
starts on its `cut` word (cue words: `"word"` = first spoken word starting with it, `"word@2"` = the second).
```json
{
 "sources": {"launch": "nasa_launch.mp4", "crew": "na_8903695.jpg"},
 "gaps": {"h1": 0.9, "h7": 2.2},
 "music": [
  {"file": "Hitman.mp3", "ss": 28.0, "from": "start", "to": "h3", "toOff": -0.1, "gain": -8, "fin": 0.8, "fout": 0.5},
  {"file": "Touching_Moments_Two_-_Higher.mp3", "ss": 0, "from": "h3", "fromOff": -0.3, "to": "h5", "gain": -2, "fin": 0.6, "fout": 0.15},
  {"file": "Hitman.mp3", "ss": 50.8, "from": "h5", "fromOff": -0.12, "to": "end", "gain": -6, "fin": 0.01, "fout": 1.2}
 ],
 "shots": {"h1": [{"kind": "clip", "tr": "fade", "src": ["launch", 1074], "card": {...}}], "...": []}
}
```
`src` is `[sourceName, startSeconds]` (photos: `[name, 0]`). `gaps` = silence after a line (default 0.6 s).
Music `from`/`to` are `start`, `end` or a line id (+ `fromOff`/`toOff` seconds). Tracks are in `music/`.
The three-track plan above (tension → emotion → drop on the triptych) is the house sound; reuse it.

**Shot kinds** (all accept `tr`, `aud` = original-audio dB, `-60` mutes it, `archive` = "ARCHIVE · 1961"
badge + black-and-white grade, `pos` = "50% 30%" framing, `vertical`, `nocrop`, `zoomOut`, `tail`, `dip`):
| kind | use for | extra fields |
|---|---|---|
| `clip` | most shots | `lt` lower third `{k,title,sub,at}`, `card` glass card `{k,title,meta[],at,icon:"play"/"doc"}`, `date` `{k:"REWIND",d:"May 1961"}`, `feat` badge, `rewind`/`heart` SFX |
| `split` | framed footage + facts panel | `panel {k,title,rows:[[label,value],...]}` or `panel.call` (real audio quote, see speed example) |
| `stat` | 1–3 big numbers counting up on the spoken word | `kicker`, `stats: [[value, UNIT, description, cueWord], ...]` — value like "363", "7.5M", "$60", "40+" |
| `tri` | the h5 three-beat line | `panels: [{src, key: cueWord, title, sub, pos}, x3]` |
| `brand` | a name / product / place reveal | `word`, `kicker`, `sub` |
| `chapter` | chapter opener | `num`, `title`, `sub` |
| `quote` | a real, sourced quote | `quote`, `kicker`, `who` |
| `title` | last shot of the cold open | `title`, `sub` (channel line comes from style.json) |

Transitions `tr`: `fade` (first shot), `dissolve`, `push`, `blur`, `light` (light leak, for rewinds),
`drop` (riser + boom, for the triptych), `cut`. Whooshes, booms, risers, ticks are added automatically.
Rhythm rules of the style: a new shot every 2–5 s; cards and lower thirds on the first shot of a beat;
one `stat` per minute at most; text on screen must match what is being said.

## 6. Build, check, render
```
python pipeline/build.py <slug>                         # cuts clips, timeline, audio mix (prints the shot list)
python pipeline/render.py <slug> stills 2 6 12 20 30   # PNG check frames in projects/<slug>/out/
python pipeline/render.py <slug>                        # final MP4 → projects/<slug>/out/<slug>.mp4
```
Look at the check frames yourself: wrong moment, black bars (`build.py` crops them, `nocrop` turns that off),
text overlapping a face (move with `pos`), unreadable text. Fix edit.json, rebuild, re-check. Then show the
person 3–4 frames, and run the full render (≈1–3 min of render per 10 s of video on a normal laptop).
`cd engine && npx remotion studio src/index.ts` opens a live preview if they want to scrub through it.

## 7. Deliver
Tell the person where the MP4 is, its length, and paste the credits from `credits.json` for the description.

## Rules
- Facts checked, sources listed. No invented quotes, numbers, or events.
- `safe` footage mode unless the person chose `youtube`. Never download from sites that forbid it.
- Do not imitate a real channel's branding; the look comes from `style.json`.
- The music in `music/` is by Kevin MacLeod (incompetech.com), licensed CC BY 4.0: credit it in the description
  (see `music/CREDITS.txt`).
