---
name: dynamic-thinking
description: The edit director. Before editing, it watches and listens to the footage or voice note, works out what is said, the themes, the real message and the tone of voice, reads the person's brief ("I want it punchy, show the numbers, end on a question"), and decides the best edit for every moment — hook, cuts, pacing, b-roll, which animation style, caption emphasis, sound effects and ending — as an edit plan the other kit skills then build. Use it whenever someone asks for an edit with a brief or a vibe ("make this feel…", "I want X, Y, Z", "edit this however you think is best", "what's the best way to edit this?", "plan the edit", "/dynamic-thinking"), and before any edit longer than about 15 seconds.
---

# Dynamic thinking: the edit director

Most bad edits come from editing the words instead of the meaning. This skill makes Claude stop and think like a good editor before touching the timeline: what is this person actually saying, what do they want the viewer to feel and do, and how should each moment look and sound to get there? It doesn't render anything itself. It writes an **edit plan**, gets a yes, then hands each part to the skill that builds it.

## Before you start

1. Read `~/.claude/video-kit/settings.md` (missing → run `video-kit-setup` first) and the brand template (`~/.claude/video-kit/brand.md`): voice, words they never use, facts, look.
2. Get the material: the video(s), voice note or script, plus any reference videos they like.
3. Get the brief in their words. If they gave none, ask one question: *"Anything you want this to feel like, or a point it has to land? Or shall I decide?"* — then go with their answer.

## Step 1: Watch and listen (free, local)

```bash
python3 ~/.claude/skills/dynamic-thinking/scripts/analyze.py "<file>"
```

On Windows (Git Bash) type `python` instead of `python3`. Transcription there uses faster-whisper
(`python -m pip install faster-whisper`) instead of mlx_whisper, which only runs on Apple Silicon.

It writes `analysis.json` (every word with its time, sentences, pauses, loudness each second, scene cuts, speaking pace), `transcript.txt` and `sheet.png` (frames across the video). Then:

- **Read `transcript.txt`** in full.
- **Look at `sheet.png`** (Read the image). Note what is on screen: the person, the setting, products, text already on screen, energy of the body language.
- **Read the loudness and pauses** in `analysis.json`: loud bursts = excitement or a punchline; long pauses = thinking, emphasis or dead air; a rising line = building to something. Low `speech_share` means music-led: read the on-screen text from the sheet instead.
- For reference videos, do the same and note their pace (`cuts_per_10s`, words per minute), caption style, graphics and sound.

If the transcript sounds wrong in places (names, brands), say which words look mis-heard and fix them with the person.

## Step 2: Understand it — four lenses

Write these down before deciding anything. Keep each short.

1. **What they say.** Break it into beats (one idea each), with times: `0.0–3.2 hook: "I baked 200 cookies…"`. Mark the type of each beat (see the table in Step 4): hook, claim, number, story, step, list, joke, emotion, product, before/after, place, call to action.
2. **Themes.** The 2–4 topics running through it (e.g. "failure → pivot", "AI tools", "honesty"). Themes decide the b-roll and the recurring visual motif.
3. **What they mean.** The message in one sentence, as the viewer should leave with it — not a summary of the words. Then: what should the viewer **feel** (curious, reassured, amused, fired up) and **do** (follow, comment, buy, save)?
4. **Tone of voice.** How they actually sound: calm or excited, serious or playful, confident or unsure, polished or chatty. Note the energy curve (flat, building, peaks at…). The edit must match the voice, not fight it.

## Step 3: Match it to the brief

Put their asks next to what the material really is.
- Where they agree, lean in.
- Where they clash (they want "hype" but the voice is reflective and honest), say so plainly and offer two routes: *"Your voice here is calm and honest — I can keep that and make it tight and clean, or push it louder with faster cuts. I'd keep it honest; want that?"*
- Never add facts, results, numbers or feelings that aren't in the material or the brief. If a beat needs a number they didn't give, use "???" or ask.

## Step 4: Decide the edit, beat by beat

Use the playbook in `references/playbook.md`. The short version:

| Beat type | Usually best | Animation style (if installed) | Sound |
|---|---|---|---|
| Hook | Strongest or most surprising line first, even if it was said later; kinetic title on the payoff word; cut in under 1 s | kinetic-type | impact or click on the title |
| Number / result | Hold on it; count it up | stat-chart, split-flap | tick, chime on the land |
| Claim / "news" | Make it look official | headline | camera or click |
| Steps / process | Number them; tick as each lands | split-flap, checklist | tick per item |
| List | Build one item per beat, keep earlier items visible | kinetic-type | pop per item |
| Story / journey | Real footage, fewer graphics, let it run | map-route (places) | whoosh_soft between chapters only |
| Before / after | Same framing twice, hard cut or flip | paper-desk | switch, whoosh_fast |
| Explaining how something works | Diagram it | blueprint | click |
| Joke / punchline | Cut on the word, half-beat of silence, then react | — | pop after the line, never on it |
| Emotion / vulnerable | Slow down, no graphics, no SFX, captions only | — | none |
| Nostalgia / throwback | Old footage, label it | retro-vhs | glitch once |
| Product | Close-ups, the product name as a pill | — | pop |
| Call to action | Clear end card or pill with the exact action | — | pop or chime |

**Pace from the tone** (cuts and graphics per second):

| Tone | Cut every | Graphic every | SFX per 10 s |
|---|---|---|---|
| High energy / hype | 0.8–1.5 s | 2–3 s | 3–4 |
| Chatty / diary | 1.5–3 s | 2–4 s | 2–3 |
| Calm / explainer | 3–5 s | 4–6 s | 1–2 |
| Serious / emotional | 5 s+ | rarely | 0–1 |

**Restraint rules** (these matter more than ideas):
- One idea on screen at a time. If a graphic and the b-roll say the same thing, drop one.
- Every graphic and sound effect is tied to a word or a visible event. Nothing decorative.
- One accent colour (from the brand). No graphic over a face.
- The quietest moment in the video should be the most important line.
- Cut the ums, false starts and repeats, but keep one natural hesitation if it makes them sound human.
- Captions: emphasise only the words that carry the meaning (1–2 per sentence), not every noun.

## Step 5: Write the edit plan and get a yes

Save `EDIT_PLAN.md` in the project folder:

```
# Edit plan: <title>
Message: <one sentence>   Feel: <…>   Do: <…>   Tone: <…>   Length: <target s>
Brief: <their asks, and how the plan meets each>

| Time | What's said | Beat | Picture | Graphic / style | Caption emphasis | Sound |
|---|---|---|---|---|---|---|
| 0.0–2.1 | "I baked 200 cookies…" (moved from 0:14) | hook | kitchen, push in | kinetic-type "200 COOKIES" | 200 | click |
...

Ending: <CTA and end card>
Cut: <what was left out and why>
Questions: <anything only they can answer>
Alternatives: <1–2 other hooks worth testing>
```

Show it in a short form (the message, the hook, the beat table) and ask *"Build it like this?"* If they already said "just do it", build straight away and show the plan with the result.

## Step 6: Hand off to the builders

| Part of the plan | Built by |
|---|---|
| Voice-led cut, b-roll on the word, captions, animation layer | `voice-note-to-video` |
| Footage edits, montages, ads | `footage-editor` |
| TikTok Shop structures and combinations | `tiktok-shop-editor`, `batch-filming-cutter` |
| Animation inserts (headline, stat-chart, split-flap…) | `motion-styles` and the `anim-*` skills |
| Titles, logo, end card in the safe zone | `safe-zone-overlays` |
| Sound effects | `add_sfx.py` in `voice-note-to-video` (sounds from the kit's library, picked by `use_for`) |
| Stock b-roll | `stock-footage-finder` |

Pass each builder the exact times, words and choices from the plan so nothing is re-decided.

## Step 7: Check the result against the plan

Run `analyze.py` on the finished video and look at its `sheet.png`. Then answer honestly:
- Does the first 2 seconds land the hook?
- Is the message obvious to someone who only watches with the sound off?
- Does the pace match the tone (compare `cuts_per_10s` with the table)?
- Any graphic over a face, outside the safe zone, or saying something the voice doesn't?
Fix what fails, then deliver with the caption `.txt` and a two-line note: the message you edited for, and anything you left out.

## What you get

- `EDIT_PLAN.md`: the thinking, beat by beat, that the person can read and change.
- The finished video from the builder skills, edited to the meaning rather than the words.
- `analysis.json`, `transcript.txt`, `sheet.png` for the source and the result.

## Common problems

| Problem | Fix |
|---|---|
| "No local Whisper found" | `python3 -m pip install --user mlx-whisper` (Apple Silicon Macs); Windows and other computers: `python -m pip install faster-whisper` (runs on the CPU; the first run downloads the model). Or use the ElevenLabs transcribe script in `voice-note-to-video` (paid) |
| Transcript full of "Thank you." | Whisper invents that over music; the script removes repeats. If the video is music-only, read the on-screen text from the sheet instead |
| First run is slow | Whisper downloads its model once (about 1.5 GB for turbo). Use `--model small` for a quicker, rougher pass |
| The plan feels generic | Re-read the four lenses. A good plan names specific words, times and reasons, not "add engaging graphics" |
| The person wants a different vibe than the voice gives | Offer the two routes (Step 3); if they still want it, do it their way |
