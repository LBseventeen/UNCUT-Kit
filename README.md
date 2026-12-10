# UNCUT Kit

**Free for everyone.** Built by the UNCUT DOX channel from the same system behind its documentaries,
for anyone who wants to make documentaries or start a channel of their own.

Make a cinematic documentary about **anything** with one sentence to Claude Code.

> "Make me a documentary about the Titanic."

Claude researches the story, writes and voices the script, finds the footage, edits it on the
spoken words (cards, lower thirds, animated stats, triptychs, title reveal, sound design) and renders
an MP4. You approve a few check frames along the way.

## What you need
- [Claude Code](https://claude.com/claude-code) (desktop app or terminal)
- Node.js 18+, Python 3.10+, FFmpeg (Claude checks these and helps install what's missing)
- A normal laptop. A 45-second preview renders in about 10–30 minutes; longer videos take longer.

## Start
**Easiest:** open Claude Code in an empty folder and paste:

> Clone https://github.com/LBseventeen/UNCUT-Kit into this folder, then make me a documentary about ___ in its style.

**Or:** click the green **Code → Download ZIP** button above, unzip it, open the folder in Claude Code and
say **"Make me a documentary about ___ in this style."**

Claude asks four quick questions (topic, length, footage source, look) and gets to work.
The whole recipe it follows is in [CLAUDE.md](CLAUDE.md).

## Examples
`projects/apollo-11` and `projects/titanic` are two finished test videos (script, edit and credits). Their
footage isn't included; ask Claude to "rebuild the titanic example" and it re-downloads the public-domain
sources listed in `credits.json`.

## Make it yours
Edit [style.json](style.json), or just tell Claude what you want:
- **Colours:** the seven palette colours (background, accent, glow, text...)
- **Fonts:** Inter, Montserrat, Oswald, Bebas Neue, Playfair Display, Space Grotesk + a mono font
- **Voice:** any Microsoft Edge neural voice (free), with its speed and pitch
- **Channel name:** shown under the title card

A project can also carry its own `projects/<name>/style.json` to give one video a different look.

## Footage, safely
- **safe** (default): NASA, Wikimedia Commons and other public-domain or free-licence media. Every file's
  source and licence goes into `credits.json` so you can paste credits into your description.
- **youtube**: clips from YouTube for commentary. Copyright and Content ID are your responsibility in this mode.
- Your own images or AI-generated images work too: drop them in `projects/<name>/src/`.

## What's inside
```
CLAUDE.md          the recipe Claude follows
style.json         your look: colours, fonts, voice, channel name
engine/            the renderer (Remotion / React): every shot type and transition
pipeline/          voice.py · media.py · build.py · render.py
music/             5 tracks by Kevin MacLeod, CC BY 4.0 (credit him: see music/CREDITS.txt)
projects/          one folder per video
```

## Licences
- The renderer uses [Remotion](https://www.remotion.dev/license): free for individuals and companies of up
  to 3 people; larger companies need a Remotion company licence.
- Narration uses Microsoft Edge's online text-to-speech through the `edge-tts` package.
- Music: Kevin MacLeod (incompetech.com), CC BY 4.0. Credit required.
