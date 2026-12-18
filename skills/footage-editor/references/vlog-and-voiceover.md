# Vlog and voiceover workflow (Mode B)

For personal-brand content: gym/fitness, day-in-the-life, behind-the-scenes, talking-head + b-roll, lifestyle vlogs. The deliverable is typically 30s to 3min, voiceover-led, often built from many short clips of the user doing different things.

This is a different rhythm from ad creative. Read this file when the user mentions personal brand, vlog, gym, daily content, voiceover, montage, or any "stitch these together" task.

## Table of contents

1. Mode A vs Mode B — knowing which workflow you're in
2. Multi-clip intake (5-30+ source files)
3. Voiceover-led editing (voice first, visuals follow)
4. Visual-led editing (build the cut, record voice after)
5. Audio mixing — voiceover + music + ambient
6. Captions and subtitles
7. Multi-source normalisation (different cameras, fps, exposure)
8. Pacing and rhythm for vlog content
9. Common vlog patterns

---

## 1. Mode A vs Mode B

Vlog/personal-brand work is fundamentally different from ad creative. Recognise which one you're in before designing the edit.

| | Mode A — Ad creative | Mode B — Vlog/personal brand |
|---|---|---|
| Duration | 6–15s | 30s–3min |
| Source clips | 1 master, trimmed | Many short clips, stitched |
| Audio spine | Music or none | Voiceover + music ducking |
| Pacing | Punchy, hook-reveal-hero | Conversational, voiceover-driven |
| Cut style | Hard cuts, fast | Mix of hard cuts + holds |
| Grade | Brand-led, often premium | Lighter, more authentic |
| Captions | Minimal | Often burned-in for autoplay |
| Brand voice | Strict, from the brand template | Personal, from the brand template's voice section |

If unclear which mode, ask: *"Is this for a paid ad placement, or for organic personal-brand posting?"* The answer drives every other decision.

---

## 2. Multi-clip intake

When the user has a folder with many source clips (gym session = 10–30 clips of different exercises, plus mirror selfies, plus a final outfit shot, etc.):

### Mandatory rule — subject must be in shot

For personal-brand content (Mode B), **the subject must be visibly in frame for the majority of every cut you select**. Empty-frame clips (equipment-only, room shots, b-roll without the person) read as filler and break the personal-brand contract.

Allowed exceptions:
- Brief moments (1–2s maximum) where the subject walks into or out of frame, **as long as they are in the cut for most of its duration**
- A deliberate cold-open visual hook that's clearly setting up the reveal of the subject in the next cut
- Establishing shots the user has explicitly asked for

**Verification gate — before committing to a seek timestamp:**
1. Sample at least the **start frame** of the chosen segment via `ffmpeg -ss <t> -i source -vframes 1`
2. For long segments (>5s), also sample the midpoint and end
3. If the subject isn't visible at the start of your seek window, **shift the timestamp** until they are — don't ship a cut where they appear halfway through

This is non-negotiable for Mode B work. The user will spot it immediately on first watch and the edit gets rejected.

### Step 1 — List and inspect

```bash
# List all video files in the source folder, sorted by name (which usually = recording order)
ls -la <source_folder>/*.{mp4,mov,MP4,MOV} 2>/dev/null

# Get specs per clip — duration is the critical one for cut planning
for f in <source_folder>/*.mp4; do
  echo "$(basename $f): $(ffprobe -v error -show_entries format=duration -of default=noprint_wrappers=1:nokey=1 $f)s"
done
```

### Step 2 — Sample one frame per clip

For 10+ clips, one representative frame each is enough for the user to recognise what each clip contains.

```bash
mkdir -p /tmp/vlog_thumbs
i=0
for f in <source_folder>/*.mp4; do
  # Sample at the midpoint of each clip
  dur=$(ffprobe -v error -show_entries format=duration -of default=noprint_wrappers=1:nokey=1 "$f")
  mid=$(echo "$dur / 2" | bc -l)
  ffmpeg -y -ss $mid -i "$f" -vframes 1 -vf "scale=480:-1" /tmp/vlog_thumbs/clip_$(printf %02d $i)_$(basename "$f" .mp4).jpg 2>/dev/null
  i=$((i+1))
done
```

Then `Read` each thumbnail to build a mental map of what's available.

### Step 3 — Get the user to label the clips

Before designing a cut, ask the user to caption each clip in 3–5 words: *"clip_03 = opening the shop, clip_04 = pouring a coffee, clip_05 = mirror selfie post-workout..."*. This becomes the source of truth for matching visuals to voiceover content.

You can also let the user provide a written shot list / outline first — then map their clip filenames to sections of the outline.

---

## 3. Voiceover-led editing

The voiceover is the spine. Visuals follow.

### The emotional VO principle (mandatory for personal-brand content)

**Visual shows the *what*. Voiceover gives the *why* and the *how it felt*.**

Bad: "Here's me opening my first market stall."
Good: "Forty people walked past before anyone stopped. Then the first one bought three."

A VO script that only describes what's on screen is the most common reason a vlog underperforms — the viewer is already *seeing* it, so describing it adds zero. The job of the VO is to layer in the interior: feelings, sensory detail, what was going through your head, what you almost said, what you regretted, what hurt. Every personal-brand script should have at least one line drawn from inside the moment rather than outside it.

When the user provides a clip pool with notes (see "Pre-cut clip pool workflow" below), use those notes verbatim or as the seed for each emotional line. Don't invent feelings — they always read as fake.

### Pre-cut clip pool workflow

The fastest personal-brand setup: the user pre-cuts clips and names them semantically. Examples:

```
morning_coffee_pour.mov     night_run.MOV          packing_orders.MOV
first_market_stall.MOV      laptop_typing_close.MOV
```

The filename *is* the index. No separate metadata file needed. Read the folder once, you know what you've got.

When this convention exists in a project:
1. List the clip pool folder once at the start of the session.
2. Pick clips by filename relevance to the concept being scripted.
3. Render straight from clips — no source-video sampling or seeking needed.

If the user has a footage map (`<Projects folder>/footage-map.md`, built by the voice-note-to-video skill), read it first: it already lists what is in each clip and the good in-points.

This is dramatically faster than handling long source videos. Sampling thumbnails from a 15-min source can consume 60–70% of a session; with a pre-cut pool that drops to ~0.

**Where the emotional layer comes from:** since filenames only describe the *what*, the *feeling* has to come from the conversation. Before writing a script, ask the user clarifying questions — what was the moment, what did it feel like, what was going through their head. The user has the feelings; you have the craft. Don't invent feelings; ask for them.

### Step 1 — Get the voiceover audio file

User records the voiceover (phone, USB mic, etc.) and drops it in the project folder. Common formats: `.mp3`, `.m4a`, `.wav`, `.aac`. ffmpeg handles all of them.

### Step 2 — Get the voiceover duration and (optionally) transcript

```bash
ffprobe -v error -show_entries format=duration -of default=noprint_wrappers=1:nokey=1 voiceover.m4a
```

The kit's way: ElevenLabs Scribe (paid, billed per minute of audio; ask first). `~/.claude/skills/voice-note-to-video/scripts/transcribe.py <audio> --out <project>` writes `words.json` with every word's start and end. If the user would rather not spend credits and has Whisper installed locally (`brew install whisper-cpp` or `pip install openai-whisper`; Windows: `python -m pip install openai-whisper`), generate a transcript with timestamps:

```bash
# whisper.cpp
whisper-cli -m models/ggml-base.en.bin -f voiceover.m4a -ojson

# OpenAI whisper (Python)
whisper voiceover.m4a --model base --output_format json --word_timestamps True
```

The output JSON gives you `word`, `start`, `end` for every word. This is gold — you can map specific phrases to specific timestamps and design visual cuts that land exactly on key words.

If the user can't run Whisper, ask them to write out the voiceover text and rough timestamps for each beat. e.g.:
- 0:00–0:05 — "Today I trained legs."
- 0:05–0:12 — "Started with squats, four working sets."
- 0:12–0:20 — "Then leg press for the burnout."

### Step 3 — Apply overlap-edit to the VO (default-on for personal-brand TikTok/Reels)

**Why:** TikTok/Reels viewers have short attention spans. Audible breath gaps between sentences read as "this person is reading a script" and lose retention. Overlapping the end of one phrase with the start of the next eliminates the gaps — the audio feels constant, the energy never breaks, the viewer doesn't get a moment to swipe away.

**The technique:** at each natural pause boundary in the VO, fade the previous phrase out *while* fading the next phrase in, so the two overlap by 200–400ms. Net result: VO becomes 0.3s × (number of boundaries) shorter, and every transition feels seamless.

**Default behaviour:** apply this by default to personal-brand Mode B content where the source is a TTS VO from ElevenLabs or a transcribed recording of the user. Flag the application to the user: they can override if a script has deliberate dramatic pauses. (For the user's own unscripted recordings, the voice-note-to-video skill does this with word-level cuts, which is better.)

**Overlap-edit depends on the content type:**

| Content type | Overlap-edit? |
|---|---|
| **Personal-brand vlog/TikTok** (the user talking about their own life, training, projects) | **YES**, auto-apply. Dead-air gaps kill retention on first-person content. |
| **Brand-voice piece** (the user speaking *as a business*: product pitch, sponsor work) | **NO**, keep the raw VO. The natural breath gaps carry authority and clarity. Overlap-edit on brand voice makes words slur and hurts intelligibility, and a viewer who can't clearly parse the brand message won't buy. |
| Stock or narrator voices | Per script: apply only when the script has an obviously choppy multi-sentence structure. |

**Why the split:** personal content benefits from energy and pace; brand pieces benefit from gravitas and clarity. The same voice needs to wear two rhythms, and overlap-edit picks which one.

**Trigger for "brand voice":** any script that names a brand the user is fronting and pitches its product or positioning. If in doubt, ask before applying overlap-edit, and lean towards NOT applying it for brand work: under-trimming is recoverable (re-mix), viewer confusion is not (they've already scrolled).

### Cloned-voice TTS settings

Use the voice ID and "Default voice settings" line in `~/.claude/video-kit/settings.md`. Generating TTS spends ElevenLabs credits: say how many characters or lines you'll generate and wait for a yes.

| Setting | Starting point | Why |
|---|---|---|
| `model_id` | `eleven_multilingual_v2` | Keeps a cloned voice's identity best. Newer expressive models can sound better but often drift away from the speaker's own voice; test before switching. |
| `stability` | from settings (0.35-0.5) | Lower = more variation in tone within a sentence, less monotone. Too low and the accent can drift. |
| `similarity_boost` | from settings (0.85-0.9) | How closely it sticks to the clone |
| `style` | from settings (0.35-0.55) | Higher = more expressive range (laughs and surprise come through). Too high and it drifts. |

If the user says the voice sounds flat or "like a phone-tree announcement", lower stability by 0.05-0.1 and raise style by 0.1, one step at a time, and update the settings line once they like it.

**Emotional script punctuation**, for any TTS script:
- **Ellipses (`…`) before emphasis** — *"and somehow… I look like I've just finished a marathon"* gives a natural breath pause + lifts the punchline
- **Exclamation marks on peak beats** — *"finally hit 5K!"* / *"that's genuinely wild!"* — TTS reads the energy
- **Break punchlines into their own sentence** — *"I'm blaming the heat. It cannot just be the running."* hits harder than the same idea as a comma list
- Don't overdo it — 2–4 expressive markers per 200-word script is the sweet spot. More = melodramatic.

**Worked example** — same line, two settings:
- ❌ Flat (old default): `stability=0.5, style=0.4` → *"that's genuinely wild"* sounds like a phone-tree announcement
- ✅ Expressive (new default): `stability=0.35, style=0.55` + `That's genuinely wild!` (added exclamation) → actual surprise lifts the inflection

### Script length budget (mandatory pre-write step)

Because overlap-edit shaves ~3.5–4.5s off a typical 40–60s VO, you must **write the script longer than the target by ~10%** to land at the right duration after overlap-edit.

| Target finished duration | Write the script for (raw VO) | Expected post-overlap |
|---|---|---|
| 15s | 16–17s | ~15s |
| 30s | 33–34s | ~30s |
| 45s | 49–50s | ~45s |
| 60s | 65–67s | ~60s |
| 90s | 97–100s | ~90s |

Rule of thumb: **add ~0.3s × (expected boundary count)** to the raw target. Boundary count is roughly 1 per sentence in a punchy script, 1 per 5–7 words in a comma-heavy script.

Once the overlap-edit lands, verify the new duration and trim the cut plan to match.

### Script writing rules for ElevenLabs TTS (mandatory)

These two rules apply to **every** script handed to ElevenLabs, especially a cloned voice. Forgetting either of them is a quality regression.

**1. No hyphens or em-dashes — use natural connectives.**

ElevenLabs handles em-dashes/hyphens awkwardly: it either swallows them with no pause, or treats them as a long pause that breaks the natural flow. Cloned voices in particular sound stiff when the script is dash-heavy. Always rewrite with connectives that flow naturally.

Bad: `It's called a sourdough starter — basically wild yeast — and mine was dead.`
Good: `It's called a sourdough starter, which is basically wild yeast, and mine was dead.`

Bad: `A nice shopfront doesn't mean good coffee — the busiest looking café can have the worst beans.`
Good: `A nice shopfront doesn't mean good coffee. The busiest looking café can have the worst beans.`

Bad: `three new flavours — vanilla, pistachio, salted caramel — and a waiting list`
Good: `three new flavours like vanilla, pistachio, and salted caramel, and a waiting list`

Hyphenated compound modifiers (e.g. `busiest-looking`, `10-minute`) are also avoided — write `busiest looking`, `ten minute`. The voice handles plain word sequences better than hyphenated compounds.

**2. Brand-name phonetic overrides for ElevenLabs.**

Some brand names with irregular spellings get pronounced badly. Always substitute the phonetic spelling in the TTS-bound script, even though the on-screen spelling stays correct.

| Brand spelling (logos, captions, etc.) | TTS spelling (script for ElevenLabs) |
|---|---|
| **Nrthwnd** (made-up example) | **Northwind** |
| **KLIQ** (made-up example) | **Click** |

Keep the user's list in the brand template (voice section). When a brand name is new, generate a single short test TTS first ("This is BrandName.") to confirm pronunciation. If it's wrong, find the phonetic spelling and add it to the brand template.

---

### Claims and banned words

If the brand template has a **Never say** list (health, money or results claims, regulated words), apply it to every script before generating audio. Reframe rather than delete the idea: the same fact can usually be told as curiosity or data ("most people never read the label") instead of fear or a promise ("this will change your life"). When in doubt, ask the user.

### Overlap-edit: when not to apply, and how

**When NOT to apply:**
- Very short VOs (under 20s) where pauses are part of the punctuation
- Spoken-word / poetry-style scripts where rhythm depends on silence
- Scripts where one specific transition is a dramatic beat the user wants preserved (cherry-pick which boundaries to overlap and which to leave)

**Step-by-step:**

1. **Get word-level timestamps** for the VO via ElevenLabs Scribe (curl the API directly — the MCP wrapper drops timestamps). See §6 Step 1 for the curl pattern.
2. **Find pause boundaries** — walk the word list, mark any consecutive-word gap > 400ms as a boundary. Each boundary's split point = the midpoint of the gap.
3. **Split the VO** at each boundary into N+1 segments.
4. **Chain `acrossfade=d=0.3`** between every adjacent pair of segments.

**ffmpeg recipe — sequential crossfade chain:**

```bash
# Suppose boundaries.json contains splits = [0.84, 3.40, 4.08, ...]
# Cut points: cuts = [0.0, *splits, src_duration]
# Build via Python: atrim each segment, chain acrossfade

ffmpeg -y -i source_vo.mp3 -filter_complex "
[0:a]atrim=0:0.84,asetpts=PTS-STARTPTS[s0];
[0:a]atrim=0.84:3.40,asetpts=PTS-STARTPTS[s1];
[0:a]atrim=3.40:4.08,asetpts=PTS-STARTPTS[s2];
... (one atrim per segment) ...
[s0][s1]acrossfade=d=0.3:c1=tri:c2=tri[x1];
[x1][s2]acrossfade=d=0.3:c1=tri:c2=tri[x2];
... (chain n-1 crossfades) ...
[x_last][s_n]acrossfade=d=0.3:c1=tri:c2=tri[outa]
" -map "[outa]" -c:a libmp3lame -b:a 192k overlap_vo.mp3
```

The build is verbose; write it as a Python helper that reads `boundaries.json` and emits the filter_complex programmatically. Working reference: `cut_voice.py` in the voice-note-to-video skill does exactly this (and more) from a word-range spec.

**Detection threshold tuning:**
- `gap > 0.40s` → typical sentence boundary (the default)
- `gap > 0.60s` → more conservative, keeps natural rhythm
- `gap > 0.30s` → aggressive, eats almost every breath (use for ultra-dense ad-style VO)

**Crossfade duration tuning:**
- `d=0.30s` → moderate overlap, words still clearly distinct (default)
- `d=0.20s` → minimal overlap, almost feels like a tight cut
- `d=0.40s` → heavier overlap, can smear words together — use only if you want a deliberate "talking over yourself" stutter effect

**Render-time bonus:** because the new VO is shorter than the original by ~0.3s × number-of-boundaries, the compressed VO often fits **inside** the source video duration, even when the original didn't. That unlocks **stream-copy** for the final render (10s instead of 5-10min for 4K HEVC). Always check after overlap-editing whether the new VO duration enables stream-copy, and route accordingly (see `references/recipes.md` §13).

**Always tell the user when overlap-edit is being applied** so they can override on the specific transitions they want preserved as dramatic pauses.

### Step 4 — Map voiceover beats to source clips

Build a table:

| VO timestamp | VO content | Source clip | Source in–out |
|---|---|---|---|
| 0:00–0:05 | "Today I trained legs." | clip_01 (gym entry) | 0:02–0:07 |
| 0:05–0:12 | "Started with squats..." | clip_03 (squat set) | 0:00–0:07 |
| 0:12–0:20 | "Then leg press..." | clip_05 (leg press) | 0:01–0:09 |

Each visual segment should be slightly longer or equal to the voiceover phrase it covers. The cuts then land on natural pauses in the voiceover.

### Step 5 — Build the edit

Standard multi-segment concat with the voiceover as the audio track:

```bash
ffmpeg -y \
  -ss 2  -t 5 -i source_folder/clip_01.mp4 \
  -ss 0  -t 7 -i source_folder/clip_03.mp4 \
  -ss 1  -t 8 -i source_folder/clip_05.mp4 \
  -i voiceover.m4a \
  -filter_complex "
[0:v]scale=1080:1920,setsar=1,fps=30[v0];
[1:v]scale=1080:1920,setsar=1,fps=30[v1];
[2:v]scale=1080:1920,setsar=1,fps=30[v2];
[v0][v1][v2]concat=n=3:v=1:a=0[outv]
" \
  -map "[outv]" -map 3:a \
  -c:v libx264 -pix_fmt yuv420p -crf 18 \
  -c:a aac -b:a 192k \
  -shortest output.mp4
```

`-shortest` truncates to whichever stream ends first — usually that's the voiceover, so the visuals stop when the voice does.

### Step 6 — Add ambient or music underneath (optional)

See the audio mixing section below.

---

## 4. Visual-led editing

Reverse approach: build the visual montage first to a target rhythm/duration, then deliver to the user so they can record the voiceover to match.

This is good when:
- The user hasn't recorded the voiceover yet
- The visual rhythm is the priority (e.g. set to a music track)
- They want flexibility in what they say

### Step 1 — Pick a target duration

For Reels/Shorts/TikTok: 15–60s. For YouTube Shorts vertical: up to 60s. For YouTube standard: 60s–3min for vlog content.

### Step 2 — Pick a music track (if any)

The music's tempo dictates cut timing. For 120 BPM music, every cut should land on a beat — that's every 0.5s. For most vlog music (90–110 BPM), cuts at 0.65–0.7s feel right for the punchy bits, longer holds for atmosphere.

### Step 3 — Build the cut

Standard concat. Target average shot length:
- Energetic / hype: 0.8–1.5s per shot
- Conversational / lifestyle: 2–4s per shot
- Atmospheric / cinematic: 3–6s per shot

### Step 4 — Deliver with a "VO target" note

In the BRIEF.md, note the cut duration so the user knows how long their voiceover should be. e.g.: *"Cut is 47 seconds. Aim voiceover at 42–45 seconds — leave space at the start and end."*

When the user comes back with the voiceover, swap it in via `ffmpeg -i video.mp4 -i voice.m4a -map 0:v -map 1:a -c:v copy ...`.

---

## 5. Audio mixing — voiceover + music + ambient

### Voiceover only (cleanest, most common for vlogs)

```bash
ffmpeg -y -i video.mp4 -i voiceover.m4a \
  -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k -shortest output.mp4
```

### Voiceover + music (music ducks under voice)

Use sidechain compression so the music drops automatically when voiceover is present:

```bash
ffmpeg -y -i video.mp4 -i voiceover.m4a -i music.mp3 \
  -filter_complex "
[2:a]volume=0.5[music_v];
[music_v][1:a]sidechaincompress=threshold=0.05:ratio=8:attack=20:release=400[music_ducked];
[music_ducked][1:a]amix=inputs=2:duration=first:weights='1 1.5'[aout]
" \
  -map 0:v -map "[aout]" -c:v copy -c:a aac -b:a 192k -shortest output.mp4
```

Tune the sidechain:
- `threshold=0.05` — how loud the voiceover must be to trigger ducking (lower = more sensitive)
- `ratio=8` — how much the music drops when triggered (higher = stronger duck)
- `attack=20` (ms) — how fast the music drops when voice starts
- `release=400` (ms) — how fast the music returns when voice stops (longer = smoother)

### Voiceover + music + original ambient (gym noise, traffic, etc.)

Sometimes the original camera audio adds atmosphere — clinking weights, breathing, ambient room noise. Mix it in low under the voice:

```bash
ffmpeg -y -i video.mp4 -i voiceover.m4a -i music.mp3 \
  -filter_complex "
[0:a]volume=0.15[ambient];
[2:a]volume=0.4[music];
[music][1:a]sidechaincompress=threshold=0.05:ratio=8:attack=20:release=400[music_ducked];
[ambient][music_ducked][1:a]amix=inputs=3:duration=first:weights='0.5 1 1.5'[aout]
" \
  -map 0:v -map "[aout]" -c:v copy -c:a aac -b:a 192k -shortest output.mp4
```

### Audio fades

Add fade-in at start and fade-out at end of the music to avoid abrupt entrances/exits:

```
afade=t=in:st=0:d=0.5,afade=t=out:st=<dur-0.5>:d=0.5
```

Apply to the music stream before mixing.

### Honest limit

Claude cannot hear audio quality. After any mix, the user must listen and verify perceived levels. If something sounds off (music too loud, voice clipping, ambient distracting), the user describes the problem and you adjust the volumes/thresholds.

For visual sanity-check, generate a waveform to spot clipping or silent gaps:

```bash
ffmpeg -y -i output.mp4 -filter_complex "showwavespic=s=1920x240:colors=white" -frames:v 1 /tmp/wave.png
```

Then `Read` /tmp/wave.png to see the levels.

---

## 6. Captions and subtitles

Most social platforms autoplay muted, so burned-in captions massively boost retention. Hand-timing captions against a script always drifts — **always derive timings from the actual audio**, never from your estimate of speech pace.

### Decision: which path to use

```
Does ffmpeg have libass?       (run: ffmpeg -filters | grep -E "subtitles|^.. ass ")
├── Yes → Path A: .ass file + subtitles filter (cleanest, supports styling tags)
└── No  → Path B: Pillow-rendered PNG overlays (works on any ffmpeg build)

Did the VO come from ElevenLabs (or do you have the audio file)?
├── Yes → Get word-level timestamps from Scribe API (Path C, below)
└── No  → User provides script + you hand-time, or use Whisper if installed
```

### Step 1 — Get word-level timestamps from the VO audio

If the VO came from ElevenLabs `text_to_speech` (or anywhere else), the cleanest way to time captions is to feed the resulting mp3 BACK through ElevenLabs Scribe to get word-level timing.

**Important:** the ElevenLabs MCP `speech_to_text` tool strips timestamps — it only returns the plain text. To get word-level timings, call the API directly:

```bash
curl -s -X POST "https://api.elevenlabs.io/v1/speech-to-text" \
  -H "xi-api-key: $ELEVENLABS_API_KEY" \
  -F "model_id=scribe_v1" \
  -F "language_code=eng" \
  -F "timestamps_granularity=word" \
  -F "file=@voiceover.mp3" \
  -o stt_words.json
```

This is a paid call (billed per minute of audio): ask first. The key comes from `~/.claude/video-kit/.env`; load it into the environment without printing it, for example `export $(grep '^ELEVENLABS_API_KEY=' ~/.claude/video-kit/.env)`.

The response is JSON with a `words` array, each entry containing `text`, `start`, `end`, `type` (either `word` or `spacing`). Filter to `type == "word"` to walk the actual transcript.

**Critical offset:** if you applied `adelay=Nms` to the VO in the final mix, add N/1000 to every word's `start` and `end` to align with the video timeline.

If Whisper is installed locally, `whisper audio.mp3 --word_timestamps True --output_format json` produces a similar structure. ElevenLabs Scribe is usually faster and more accurate when you have access to the key.

### Step 2 — Group words into caption phrases

Decide phrase boundaries based on visual rhythm, not raw word count. Short punchy lines (2–4 words) read better on social than long sentences. Walk the word list, match each phrase's normalised tokens against consecutive word entries, and record `(phrase, accent, group_start, group_end)`. Punctuation in the original phrase need not match the transcribed words exactly — strip it before comparing.

**Use sequential word consumption, not fuzzy matching.** Each caption "claims" the next N transcribed words. This is far more reliable than trying to fuzzy-match phrase strings against transcript text — Scribe handles hyphenated terms ("long-term", "follow-up", "e-commerce") as single tokens, and fuzzy matchers cascade-fail when one phrase doesn't match. The sequential approach: count the words in each caption, walk the transcript taking that many words per caption, take the first word's `start` and the last word's `end` as the caption timing.

### Display text vs match text — brand name pronunciation

When a brand has a phonetic spelling that differs from its visual spelling (e.g. a made-up brand **Nrthwnd** pronounced "Northwind"), the TTS text and the caption text need to differ:

- **TTS input text uses the phonetic spelling**, "Northwind", so the voice pronounces it correctly. Sending "Nrthwnd" to ElevenLabs gets letter-by-letter or garbled pronunciation.
- **Caption display text uses the brand spelling**, "NRTHWND", so the visible brand name is correct.

Implement as a `(display, n_words, accent)` tuple where `display` is what shows on screen and `n_words` is how many transcribed words to consume. The transcribed words come from Scribe parsing the phonetic spelling, but the caption shows the brand spelling.

Example:
```python
# Script sent to TTS contains:  "...the Northwind linen midi dress..."
# Scribe transcribes 5 words:    "the", "Northwind", "linen", "midi", "dress"
# Caption tuple:
("the Nrthwnd linen midi dress", 5, "accent")
# Display says "THE NRTHWND LINEN MIDI DRESS" with the timing of those 5 transcribed words.
```

Always confirm the phonetic spelling with the user before generating TTS for a brand-mention video, and keep the list in the brand template.

### Path A — .ass file + libass

Generate an Advanced SubStation Alpha file with timed dialogues. Use Alignment=2 for bottom-center, set MarginV by platform (see below), and prefer Bold sans-serif fonts with thick black outline.

```bash
ffmpeg -y -i video.mp4 \
  -vf "subtitles=captions.ass" \
  -c:a copy output.mp4
```

ASS supports rich styling tags: `{\fad(120,80)}` for fade in/out, `{\b1}` for bold, `{\c&HFFFFFF&}` for colour. Use per-word overrides for "karaoke" reveal.

### Path B — Pillow-rendered PNG overlays (libass missing)

When `ffmpeg -filters | grep subtitles` returns empty, libass isn't compiled in. Build captions as transparent PNGs and overlay them via `enable='between(t,start,end)'`. This works on every ffmpeg build.

```python
# make_captions.py — width-aware caption renderer for 9:16
from PIL import Image, ImageDraw, ImageFont

W, H = 1080, 1920
SAFE_W = 920          # max text width; gives ~80px margin each side
BASE_SIZE = 104
MIN_SIZE = 64
FONT = "/System/Library/Fonts/Avenir Next.ttc"   # default; use the font path from style.json
                                                 # Windows: "C:/Windows/Fonts/seguibli.ttf" (Segoe UI Black Italic)
FONT_INDEX = 6        # Avenir Next Heavy Italic (index only applies to .ttc collections)

def fit_lines(draw, text, base_size):
    """Auto-shrink and auto-wrap until every line fits SAFE_W."""
    text = text.upper().rstrip(".,!?")
    # try a single line at progressively smaller sizes
    for size in range(base_size, MIN_SIZE - 1, -4):
        font = ImageFont.truetype(FONT, size, index=FONT_INDEX)
        if draw.textbbox((0, 0), text, font=font)[2] <= SAFE_W:
            return [text], size
    # split into 2 lines near the middle
    words = text.split()
    best = None
    for split in range(1, len(words)):
        l1, l2 = " ".join(words[:split]), " ".join(words[split:])
        for size in range(base_size, MIN_SIZE - 1, -4):
            font = ImageFont.truetype(FONT, size, index=FONT_INDEX)
            w1 = draw.textbbox((0, 0), l1, font=font)[2]
            w2 = draw.textbbox((0, 0), l2, font=font)[2]
            if w1 <= SAFE_W and w2 <= SAFE_W:
                diff = abs(w1 - w2) + abs(split - len(words) // 2) * 10
                if best is None or diff < best[0]:
                    best = (diff, [l1, l2], size)
                break
    return (best[1], best[2]) if best else ([text], MIN_SIZE)

def render(text, accent="white"):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    lines, size = fit_lines(draw, text, BASE_SIZE)
    font = ImageFont.truetype(FONT, size, index=FONT_INDEX)
    line_h = int(size * 1.20)
    centre_y = int(H * 0.78)               # bottom-third centre
    start_y = centre_y - (line_h * len(lines)) // 2
    fill = ACCENT_RGBA if accent == "accent" else (255, 255, 255, 255)   # ACCENT_RGBA from style.json colours.accent
    stroke = max(3, size // 24)
    for i, line in enumerate(lines):
        bbox = draw.textbbox((0, 0), line, font=font)
        x = (W - (bbox[2] - bbox[0])) // 2
        y = start_y + i * line_h
        # drop shadow
        for dx, dy in [(stroke + 2, stroke + 2), (stroke + 1, stroke + 1)]:
            draw.text((x + dx, y + dy), line, font=font, fill=(0, 0, 0, 180))
        # heavy outline
        for dx in range(-stroke, stroke + 1):
            for dy in range(-stroke, stroke + 1):
                if dx or dy:
                    draw.text((x + dx, y + dy), line, font=font, fill=(0, 0, 0, 255))
        # fill on top
        draw.text((x, y), line, font=font, fill=fill)
    return img
```

Then chain overlays in ffmpeg, one per caption:

```bash
# For 35 captions: 35 `-i cap_NN.png` inputs, and a filter chain that walks
# them sequentially, each enabled only during its time window.
FILT="[base][12:v]overlay=0:0:enable='between(t,0.92,2.24)'[ov1];"
FILT+="[ov1][13:v]overlay=0:0:enable='between(t,2.84,3.64)'[ov2];"
# ... etc, terminating in [outv]
```

The PNGs are full 1080×1920 with the caption pre-positioned at y≈78% — so `overlay=0:0` is correct, no positioning maths in the filter.

### Width-fit rule (mandatory for 9:16 — applies to ALL text overlays)

**Always test text width against SAFE_W = ~85% of frame width** (920px on a 1080-wide canvas). This applies to **every** PIL-rendered overlay, not just word-sync captions:

- Word-sync captions (the obvious case)
- **Punch cards** ("3 DAYS LEFT", "TRY THIS")
- **Stat cards** (value cards, counters)
- **Pain-point cards** ("BUSY ≠ PRODUCTIVE")
- **End cards** (brand name, CTA)
- **Stinger overlays** ("AND THEN THE PARCEL ARRIVED")

Long phrases like "FOLD THE CORNERS IN FIRST" or "AND THEN THE PARCEL" at full base size will run off the edges. The width-fit routine:
1. Tries the text on one line at the base size, shrinking until it fits.
2. If still over budget at MIN_SIZE, splits into two lines near the middle.
3. If still over budget, falls back to three lines.

**FAILURE MODE TO AVOID — explicit font_size that bypasses auto-shrink:**
When a render helper accepts a `font_size` parameter, do NOT skip the SAFE_W check just because the caller specified a size. Always verify the resulting text fits and either auto-shrink OR auto-wrap. A common bug pattern:

```python
# BUG — font_size short-circuits the width check
def render_caption(text, font_size=None):
    s = font_size if font_size else fit_font(text, 110)
    f = ImageFont.truetype(FONT, s, ...)
    # text at this font_size may be wider than SAFE_W — bleeds off edges
```

```python
# FIX — always validate, even when font_size is explicit
def render_caption(text, font_size=None, max_lines=2):
    target = font_size or 110
    s, lines, f = _best_fit(text, target, min_size=40,
                            max_w=SAFE_W, max_lines=max_lines)
    # now `lines` may be 1 or 2 strings, each guaranteed ≤ SAFE_W
```

Same applies to **text stacks** (vertical lists like "PLAN / FILM / EDIT / POST"): each line must auto-shrink individually — the longest word in the stack dictates the size, otherwise the wide line overflows while the rest sit small.

`render_text_stack` boilerplate:
```python
for line in lines:
    s = font_size
    for try_s in range(font_size, 28, -3):
        f_try = ImageFont.truetype(FONT, try_s, index=HEAVY)
        if draw.textbbox((0, 0), line.upper(), font=f_try)[2] <= SAFE_W:
            s = try_s; break
    # render at s
```

When viewing rendered PNGs to verify, check that the wrap chose sensible break points (don't split a phrase like "WHITE / CAST" — prefer "NO WHITE CAST" on one line or "BUT NO / WHITE CAST" if it has to wrap).

**Minimum boilerplate for any text overlay script:**

```python
SAFE_W = 920  # 60px padding each side on 1080-wide canvas

def fit_size(text, target_size, font_index=HEAVY_ITALIC, min_size=48):
    tmp = ImageDraw.Draw(Image.new("RGBA", (W, H)))
    for size in range(target_size, min_size - 1, -4):
        f = ImageFont.truetype(FONT, size, index=font_index)
        if tmp.textbbox((0, 0), text, font=f)[2] <= SAFE_W:
            return size
    return min_size
```

Then call `fit_size(text, target_size)` before drawing. Two-line cards: `fit_size` each line independently, use the smaller result for both lines so they read as one block.

Never trust the eye — measure with `textbbox` before placing. A card that overflows by even 20px looks amateur and breaks the brand.

### MarginV by platform

The Pillow renderer places at y=0.78×H by default. If you go the ASS route, use:
- TikTok/Reels: MarginV ≈ 220–280 (UI cuts the bottom ~15%)
- YouTube Shorts: MarginV ≈ 180–220
- Square/feed: MarginV ≈ 80–120
- 9:16 with controls hidden (preview): MarginV ≈ 120–180

---

## 7. Multi-source normalisation

When clips are shot on different devices (phone + GoPro + DSLR), they'll have different fps, codecs, exposures, white balances, sometimes different dimensions.

### Same fps and dimensions

Always normalise both per segment in the filter chain before concat:

```
scale=1080:1920,fps=30,setsar=1
```

### Same white balance

Phone footage is usually warm; GoPro is usually neutral or slightly cool. Bring them together with the `colortemperature` filter (or a manual `colorbalance` adjustment per segment):

```bash
# Warm a cool clip slightly
[1:v]colortemperature=temperature=4500[v1];
# Cool a warm clip slightly
[2:v]colortemperature=temperature=6500[v2];
```

Default daylight reference is 6500K. Lower = warmer, higher = cooler.

### Same exposure

If one clip is noticeably darker, brighten with `eq=brightness=0.05` (subtle) to `eq=brightness=0.12` (noticeable). Don't go above 0.15 or you'll crush the highlights.

### Worst case — apply a uniform light grade across everything

Slight grade applied to every segment evens out small differences:

```
eq=contrast=1.05:saturation=0.95:gamma=1.02
```

Then any per-clip corrections happen on top.

---

## 8. Pacing and rhythm for vlog content

### Average shot length by content type

- **Energetic / hype workout / training montage:** 0.8–1.5s per shot
- **Day-in-the-life conversational:** 2–4s per shot, with longer holds on emotional/atmospheric beats
- **Storytelling / narrative-led:** 3–6s per shot, sometimes longer
- **Lifestyle / aesthetic:** 4–8s per shot with subtle camera movement

### Rule of thumb

Open with a 1–2s strong visual hook (movement, expression, surprising frame), then settle into the natural rhythm of the content. Last 3–5s should hold longer than average — gives the viewer time to absorb the conclusion and decide to follow/save/comment.

### Cut on motion

When cutting between two clips that both have movement, let the motion direction match. e.g. cut from a left-pan to another left-pan, not left-pan to right-pan. The eye stays comfortable.

### Cut on action

Cut at the peak of an action, not before or after. For a squat: cut at the moment of standing back up, not while standing still afterwards. Keeps energy high.

### Reaction cuts

If voiceover says something specific ("...and that's when I realised I forgot my pre-workout"), cut the visual to a reaction or relevant b-roll exactly on that line for comedic timing.

---

## 9. Common vlog patterns

### "Day in the life" pattern (60–120s)

```
0:00–0:03   Hook — strong visual or punchy line
0:03–0:15   Morning / start of day b-roll, voiceover sets up
0:15–0:60   Middle of day — main activities, varied b-roll, voiceover narrates
0:60–1:30   Evening / wind-down
1:30–end    Reflection / takeaway
```

### "Gym session" pattern (30–90s)

```
0:00–0:03   Pre-workout selfie or arrival hook
0:03–0:08   "Today I'm training X" line + first exercise
0:08–0:50   Exercise montage — 4–6 clips of working sets, fast cuts
0:50–end    Post-workout selfie + outro line
```

### "Talking head + b-roll" pattern (60–180s)

```
0:00–0:05   Hook (could be talking head or b-roll)
0:05–0:30   Talking head delivers main idea, b-roll cut over key moments
0:30–end    Mostly b-roll under voiceover continuation, talking head returns for conclusion
```

### "Behind the scenes" pattern (45–90s)

```
0:00–0:05   Final result hook (the finished product/output, brief glimpse)
0:05–0:60   Process steps — clips showing each stage, voiceover explaining
0:60–end    Final result (held longer this time) + outro
```

---

## Personal brand voice

Tone, look, caption font and colours, audience and words to avoid all live in the user's brand template (path in `~/.claude/video-kit/settings.md`, with `style.json` beside it). If there isn't one, offer to run the `brand-template` skill; it takes about ten minutes and every later video uses it. If the user would rather not, ask once: tone, colours and caption font, audience, words to avoid, and use the answers for this session.
