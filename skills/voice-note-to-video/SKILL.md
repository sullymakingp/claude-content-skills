---
name: voice-note-to-video
description: Turn a recording of the user talking (a voice memo, an unscripted ramble, a selfie video talking to camera, an .m4a, .mp3 or .mov) into a finished 9:16 video in their own voice. Pulls out the key points, cuts the rambling and ums, reorders for a strong hook, overlaps the lines so there is no dead air, lays b-roll from their own footage that changes on the exact word it illustrates, then adds word-by-word captions, motion graphics and sound effects in their brand style. Use whenever the user gives you audio or video of themselves speaking and wants a video from it, or says "I've recorded something", "here's a voice note, make a video", "use my actual voice", "cut my brain dump", "turn this ramble into a TikTok", "make a talking-head video from this selfie clip", or "cut a story from these clips of me talking". Prefer this over footage-editor whenever the spine of the video is the user's own recorded talking rather than a script or an AI voice.
---

# Voice note to video

The user records themselves talking, unscripted, for a couple of minutes. You turn that into a
45-60 second vertical video with their own voice as the voiceover and their footage underneath,
then add captions, graphics and sound effects in their brand style.

Why it works: scripted voiceovers, even good ones read by a cloned voice, sound
written-then-performed. Speech that started as speech doesn't. The method below is what made the
first approved cuts: a three-minute voice memo became a one-minute video that sounded like the person, not
like an advert.

There are three ways in, all sharing the same transcript and edit method:

| What they give you | Mode | Main script |
|---|---|---|
| A voice memo / audio ramble | **Voice over b-roll** (the default) | `cut_voice.py` then `build_video.py` |
| A selfie video of them talking to the lens | **Talking head** | `cut_talking_head.py` |
| Several phone clips where they talk on camera across a day | **Story from clips** | `seq_cut.py` |

Then every video gets the **animation layer** (`animkit.py`) and the **sound-effect pass** (`add_sfx.py`).

Scripts live in `~/.claude/skills/voice-note-to-video/scripts/`. Below, `$S` means that folder.
Every script has `--help` with its full input format.

## Before you start

1. Read `~/.claude/video-kit/settings.md`. If it is missing, say so and run the `video-kit-setup`
   skill first. You need the **Projects folder**, **Footage folder**, **Brand template** and **Platform**.
2. Read the brand template (the path in settings, usually `~/.claude/video-kit/brand.md`) in full.
   It decides the caption wording rules, what must never be said or shown, the facts that must
   never be wrong, and any disclosure lines. Check `style.json` sits beside it: that file sets the
   colours, font and caption look of the animation layer. If there is no brand template, offer to
   run the `brand-template` skill first; if the user wants to go ahead anyway, the graphics use the
   neutral built-in style (`python3 $S/animkit.py --show-style` shows what will be used).
3. Read `<Projects folder>/footage-map.md` if it exists. If it doesn't, build it first (see
   "The footage map" below), or at least for the folders this video will use.
4. Check the tools, and stop with the fix if one is missing:
   - `ffmpeg` and `ffprobe` (`brew install ffmpeg`; Windows: `winget install Gyan.FFmpeg`)
   - `python3` with Pillow and numpy (`python3 -m pip install --user pillow numpy`)
   - An ElevenLabs key: `grep -c '^ELEVENLABS_API_KEY=.\+' ~/.claude/video-kit/.env` prints `1`.
     If not, the `video-kit-setup` skill walks the user through adding it. Never print the key.
   - For iPhone HDR footage: macOS `avconvert` (built in on a Mac). On Windows the scripts use
     ffmpeg's `zscale` + `tonemap` instead (the Gyan.FFmpeg build has both); see `scripts/hdr_to_sdr.py`.
   - **On Windows (Git Bash):** type `python` instead of `python3` in every command in this skill
     (`python3` may not exist), and open files and folders with `start "" <path>` instead of `open`.
5. **Paid step.** Transcription uses ElevenLabs speech-to-text, billed per minute of audio.
   A normal job uses two transcriptions: the raw recording, then the cut voiceover as a check.
   Before the first one, tell the user roughly how many minutes of audio will be sent and that it
   uses their ElevenLabs credits, and wait for a yes. One yes covers the whole job.

Work in a dated project folder: `<Projects folder>/<YYYY-MM-DD>_<slug>/`. Put every spec file
(`edit.json`, `shots.json`, `cues.json`, the animation script) and every output there.

## The rule that matters most

**Only their words, only in an order that doesn't change what they meant.** You are an editor,
not a writer. Cut freely and reorder freely, but never splice words into a sentence they didn't
say, and never tighten a claim they were unsure about into one that sounds certain. If they said
"maybe thirty or maybe forty per cent" because they didn't know which, the line goes; it
doesn't become "thirty per cent". Health, money and results claims get the most care.
Anything the brand template lists under "never say" goes, however good the line is.

## Mode 1: voice over b-roll

### 1. Transcribe

```bash
python3 $S/transcribe.py <recording> --out <project>
```

Prints the phrases (to read) and every word with its index (to cut against), and saves
`words.json`. **Never re-transcribe after writing the edit**: the transcriber isn't
deterministic, so a second run can merge or split a word and shift every index after it.

### 2. Decide the edit

Read the phrases like an editor and decide:

- **The hook.** Their best line is usually not their first. Openers are often "so this is a quick
  little test"; the gold is often 40 seconds in. Look for a line that is specific, funny or honest,
  ideally all three (for example *"As long as the stall pays for its own pitch, that's all I really
  care about, to be honest"*). Move it to the front. Don't repeat it at the end.
- **The key points, and their order.** Group by topic, then order so each section hands to the
  next. Their own connectives ("But", "So", "And") make great joins: a "But" from one part of the
  recording can pivot into a line from another.
- **What goes.** Preamble about the video itself, repeated attempts at a sentence (keep the
  better one, usually the second), ums, "sort of"-heavy restarts, uncertain specifics, figures they
  half-remember, tangents, and anything the brand template rules out.
- **What stays even though it's "filler".** Asides like *"You never know"* or *"I dunno"* are their
  personality and the reason this beats a script. Keep a few.
- **Length.** 45-60 seconds unless the user or brand template says otherwise.
- **Disclosure lines stay.** If they say on tape that a featured business is theirs, or that
  something is a paid partnership, keep that line even when cutting for length: it is the
  disclosure. Keep shout-outs short and any call to action in the last ~10 seconds.

Write `edit.json`: segments in *play* order, each a list of inclusive word-index ranges
(`python3 $S/cut_voice.py --help` shows the format). Several ranges in one segment splice out a
stutter: `[[168,169],[171,178]]` drops word 170, a repeated "the". Add `"starts": "first few words"`
to each segment so the script refuses to cut if the transcript doesn't match.

### 3. Cut the voice

```bash
python3 $S/cut_voice.py <project>/edit.json
```

This cleans the audio, splits every kept range at pauses over 0.45 s, crossfades the pieces by
0.12 s (the overlap edit: lines run slightly into each other, no dead air, and the ums sitting in
pauses disappear), applies a two-pass *linear* loudnorm and forces 48 kHz. Then it
**re-transcribes the result** and saves `vo_words.json`.

You can't listen, so that re-read is the check. Look for half-words or garbled words at splice
points, audio events (laughs, breaths, music) and pauses still over 0.4 s. If a splice clips a
word, widen that range by one word or nudge `pre`/`post` in the spec, and re-run.

### 4. Choose the b-roll: by looking, not by filename

Start from `footage-map.md`. For anything not in it, or when you need a specific moment, make a
contact sheet and read the image:

```bash
python3 $S/contact_sheet.py --out <project>/sheet.png street=<path>/walk.MOV kitchen=<path>/cooking.MP4
```

Matching principles that work:

- **Literal where you can.** "Fresh bread" gets the loaf coming out of the oven. "Forty people walked
  past" gets the street. Viewers trust the voice more when the picture agrees with it.
- **Funny where it fits.** "I'm incredibly unfit" over a red, grinning face on a treadmill beats
  any literal shot.
- **Nearest honest substitute** when there's no footage. No cycling footage? A cycling line gets
  the street. Never fake it with something that implies a thing they didn't do.
- **A new shot every 1.5-3 seconds**, and never let a shot outstay its line.
- **Variety in texture**: alternate indoors, outdoors, close-ups, screens.
- **No set-up moments or lens-looks.** Freshly filmed clips include propping the phone up, reaching
  for it and looking into the camera. They read as fake. Scan new clips densely
  (`contact_sheet.py --cols 12`, or crop in on the face) and keep in-points clear of them. A
  lens-look in the middle of a shot counts too.
- **Check the frame edges** for the rig: a shelf edge or a phone mount. `zoom` and `cy` in the shot
  list crop it out. Render a small zoom/position grid and look before choosing; guessing the geometry
  usually makes it worse first time.
- **Check every frame for things that shouldn't be there**: another brand's logo, a legible
  document, private screens, anything the brand template's footage rules forbid.

### 5. Write the shot list on the word

Use the word timings from `vo_words.json`. Each shot's `t` is the start time of the word it
illustrates: that is what makes the cut feel tight. Set `cx` for landscape clips (the footage map
lists them). Format: `python3 $S/build_video.py --help`.

### 6. Build and check every frame

```bash
python3 $S/build_video.py <project>/shots.json
```

It renders the master and a `_qc.png` with one frame from every shot. **Read the QC sheet.** It
catches a centre crop showing a coffee machine instead of the person, or someone cut off at the
edge. Fix with `cx`/`zoom` and re-render only those shots with `--only <indices>`.

HDR iPhone footage is converted automatically. If the user says the colour looks off or washed
out, check this before anything else.

Then add the animation layer and the sound effects (below), and deliver.

## Mode 2: talking head (a selfie video talking to camera)

Their face is the main shot and the b-roll becomes the cover.

1. **Tone-map the whole clip first**, once: `avconvert -s in.MOV -p Preset3840x2160 -o in_sdr.mov`
   (Windows or any computer: `python $S/hdr_to_sdr.py in.MOV in_sdr.mov`)
   (no `--start`). iPhone selfie clips are HLG, and avconvert also bakes in the rotation. The cut
   needs 30 fps; the script stops and tells you if it isn't.
2. Transcribe the SDR file with `transcribe.py`, then write `edit.json` with `beats` (format in
   `python3 $S/cut_talking_head.py --help`). Each range carries its first and last word, and the
   script checks them.
3. `python3 $S/cut_talking_head.py <project>/edit.json` cuts picture and sound together, splits on
   pauses over 0.4 s, and switches between a wide and a 1.16x crop at every cut so the jump cuts read
   as deliberate. Set `face_cy` (the face's centre height in the 1080x1920 frame) from a frame grab.
   It writes `base_9x16.mp4` and `out_words.json` for the captions.

Rules that came from real cuts:

- **Brain dumps repeat themselves.** The same idea can come up five times. Keep the clearest one
  and drop the rest. Drop tangents and figures they half-remember: never put an unverified number
  on screen.
- **Hook = their best direct-to-viewer line**, even if it comes from the last 10 seconds.
- **Cover, don't cut.** Where they look away, rub an eye or have a hand over their mouth, keep the
  words and lay a full-screen cutaway (`Cutaway` in animkit) or a full-screen card over them. Make a
  frame sheet of every piece (3 frames each), then a dense one around anything suspicious.
- **Captions lower than usual**, about y 1520 (on the chest). At y 1330 they sit on the chin and mouth.
  Pass `y=1520` to `Captions`.
- **Lip sync.** The script cuts picture by frame number, checks every piece's frame count, builds
  the sound as one continuous track with 25 ms handles crossfaded at the joins (so its length equals
  the picture's exactly), and trims back the denoiser's 25 ms delay. If the user sees drift, verify
  by cross-correlating the cut's audio against the source at a few pieces: it should read 0 ms.
- **Never fade to silence at each join.** Short fades at every cut make the room tone cut in and out
  dozens of times, which sounds "cagey". The script crossfades instead, and keeps the denoiser light
  (`nr=5`); `nr=10` makes the voice watery.
- **Recording quality.** Phone mic at arm's length in an echoey room is the usual weak point. A
  Bluetooth headset mic stops at 8 kHz and sounds thin: check the file has content above 8 kHz. A
  clip-on mic fixes the echo. If the transcript has lots of misheard words, say the recording is
  rough rather than pretending the clean-up rescued it.
- **Look in their own footage before reaching for stock**: their real shots beat stock clips.
  Screen recordings of their own work make good picture-in-picture (crop the top part).

## Mode 3: a story from their own clips (seq_cut)

When a story already exists in their phone footage (selfie rants, a day out, chats in the car),
cut it with `seq_cut.py`: a JSON list of segments (picture source and in-point, an optional
different sound source for J and L cuts, `inset` for landscape clips, slow-motion push-ins).
Frame-exact, crossfaded sound, HDR tone-mapped, sync within a few milliseconds.

- **Read the recording timestamps first** (`ffprobe -v error -show_entries format_tags=creation_time <clip>`).
  They turn scattered clips into one day's story, in order.
- Transcribe every clip from the day (paid: say how many minutes first). Leave out other people's
  swearing, old discount-code plugs and background music they don't own.
- Never claim an outcome the footage doesn't show: end on a question ("did he lift it?") instead.
- Old footage goes out labelled as a throwback (for example "Throwback to <year>") in the caption.

## The animation layer (every video)

A plain cut plus voice looks bare next to most creators. After the base build, add an animation
pass with `animkit.py`, then the sound-effect pass on top of it.

Copy `$S/anim_example.py` into the project as `anim.py`, rewrite `draw()` for this video, and run
it. Elements: `Captions`, `title`, `pill`, `flap` (split-flap board), `checklist`, `bars`, `stamp`,
`counter`, `line_chart`, `emoji`, `Pip` (picture-in-picture), `Cutaway` (full-screen b-roll),
`fullscreen` (darken for a card), `render` and `qc_sheet`. A video's layer is then about 25 lines.
`python3 $S/anim_example.py --demo` renders a free test so the user can see their style moving.

**Style comes from the brand.** animkit reads `style.json` (written by the `brand-template` skill,
beside the brand template): font file, accent / dark / highlight / light / text / outline colours,
caption style (`box` = active word on an accent box, `colour` = active word in the accent colour),
caption size, height, words per caption, uppercase, and caption spellings. Never hard-code colours
or fonts in a video's `anim.py`; use the names `ACCENT`, `ACCENT_DARK`, `HIGHLIGHT`, `LIGHT`,
`WHITE` (text colour) and `INK` (outline). To change the look for every video, change `style.json`.
`python3 $S/animkit.py --swatch <project>/style.png` previews it.

Rules:

- **Captions on every video**, word by word, about y 1500 (1520 on talking heads). Fix brand and
  product spellings the transcriber gets wrong with `spellings` in style.json or `fixes=` in
  `Captions`.
- **Kinetic hook title** for the first 2-3 seconds: the hook's key words slam in line by line, on the
  word, with the payoff word in `ACCENT` (on a box). Keep every line inside the frame (check the
  widest line on a frame grab).
- **One graphic per beat**, roughly every 2-4 seconds, each starting on its word (`caps.at("word")`):
  a split-flap board (numbers, scores, "PART 2"), a pill, a card with ticks or bars, a stamp, an
  emoji sticker, an end pill ("FOLLOW FOR PART 2"). Pop in with a slight overshoot; fade out over
  about 0.15 s.
- **Never invent data.** Unknown values show as ??? or a "RESULT HIDDEN" stamp. Numbers only from
  their footage, their words or their own screens. Bars with no figures are fine for "more vs less".
- **Graphics in the top third** (y about 220-640) so faces in the middle and captions at the bottom
  stay clear. On screen recordings, keep graphics low (about y 1100) so the screen stays readable.
- **Safe zone** (TikTok 9:16): nothing in the top 280 px, below y 1440 except the captions, or right of
  x 950 in the lower half (the like/comment buttons). Picture-in-picture sits top right, clear of them.
- **Check every graphic's hero frame** with `qc_sheet(video, [times], out_png)` and read it.
- **Don't fake product screens or logos.** Draw your own simple icons; use the user's real screen
  recordings, and read them at full size for private details before using them.
- For a brand that adds its own captions, also render a clean copy: `render(..., caps=None)`.

## Sound effects (every video, last step)

A light sound-effect pass, mixed so each sound's hit lands on its cue:

```bash
python3 $S/add_sfx.py <project>/<slug>_anim_9x16.mp4 <project>/cues.json -o <project>/<slug>_9x16.mp4
```

The library lives in `~/.claude/video-kit/sfx/` (wav files plus `catalog.json`). The kit doesn't
ship sounds. On first use, if there is no library, follow `references/sound-effects.md`: the user
downloads a few free sounds (or makes them with ElevenLabs, paid) and `build_sfx_library.py` turns
them into the library. Claude can't hear them, so every sound starts as unverified; the user plays
each once, and you mark the ones they like `"verified": true`.

- **Restraint:** about one effect per 4-5 seconds, each tied to something visible: a section change
  (soft whoosh, at most 3-4 a video), a sticker, card or picture-in-picture appearing (pop), an app or
  dashboard (click), a ticked card or a win (chime). Never on every cut.
- **Levels:** -8 to -10 dB on the library file sits the effect 5-10 dB under the voice. -15 to -20 is
  inaudible on a phone.
- **Check without ears:** subtract the original mix from the new one and measure each effect in its
  window against the voice. Each should read 5-12 dB under the voice.

## The footage map

`<Projects folder>/footage-map.md` is the user's own list of what is actually in their clips, so
each video doesn't start by scanning everything. Filenames are a starting point, not a map: clips
get named after the wrong thing, or the good moment is 60 seconds in. Build it the first time, and
add to it whenever new footage arrives. Full method and the table layout:
`references/footage-map.md`. In short:

1. List the footage folder (from settings) by subfolder, with each clip's length, size and whether
   it's landscape, HDR (`color_transfer` of `arib-std-b67` or `smpte2084`) or wide-colour.
2. Make contact sheets folder by folder: `python3 $S/contact_sheet.py --out <project>/map/<folder>.png --dir <folder>`.
   Read every sheet.
3. Write the map: per topic, each clip with its good in-points, what is in them, flags (L for
   landscape plus the `cx` that keeps the subject in frame, HDR), and a **Never use** table for clips
   or moments that show things the brand template rules out (private documents, other brands, the
   wrong product, anything the user vetoes).
4. Show the user the map and ask what you got wrong and what must never be used. Their vetoes go
   in the Never use table.

## Deliver

- Final file: `<project>/<slug>_9x16.mp4` (the animated, sound-effected version). Keep the base
  cut (`<slug>_base_9x16.mp4`, the `out` in shots.json) and the animated version beside it.
- Write the post caption beside the video as `<slug>_9x16.txt`, in the voice the brand template sets,
  using only things they actually said. If a paid partner or their own business features, start
  with the disclosure line the brand template gives (for example "Ad |") and tell the user which
  platform disclosure setting to tick (on TikTok, "Branded content" for a paid partner, "Your brand"
  for their own business).
- Never post anything. The user posts.
- Tell the user, briefly: the cut (from -> to length), what you dropped and why (especially anything
  they said that you deliberately left out), any visible brand or logo that isn't the one featured,
  the disclosure settings, and that you couldn't listen to it, so the splices and sound effects need
  their ears.

## What you get

In `<Projects folder>/<YYYY-MM-DD>_<slug>/`:

| File | What it is |
|---|---|
| `words.json` | Transcript of the raw recording with word timings |
| `edit.json` | Which words were kept, in play order |
| `vo.wav`, `vo_words.json` | The cut voiceover and its re-transcription (voice-over mode) |
| `shots.json`, `<slug>_base_9x16.mp4`, `<slug>_base_9x16_qc.png` | Shot list, base cut, one frame per shot |
| `base_9x16.mp4`, `out_words.json` | Talking-head base cut and its word timings (talking-head mode) |
| `anim.py`, `<slug>_anim_9x16.mp4` | The animation layer spec and the video with captions and graphics |
| `cues.json`, final `<slug>_9x16.mp4` | Sound-effect cues and the finished video |
| `<slug>_9x16.txt` | The post caption |

Plus `<Projects folder>/footage-map.md`, shared by every job.

## Common problems

| Problem | Fix |
|---|---|
| "segment X: expected it to start ..." | `words.json` changed after you wrote the edit (a re-transcription). Rebuild the edit from the current `words.json`. |
| A word is clipped or garbled at a splice | Widen that range by one word, or raise `pre`/`post` in edit.json, and re-run `cut_voice.py`. |
| Some shots look washed out next to others | HDR or Display P3 footage that wasn't tone-mapped. `build_video.py` and `seq_cut.py` do it automatically (macOS `avconvert`; elsewhere ffmpeg zscale, via `hdr_to_sdr.py`); for talking heads, convert the whole clip first. If a Windows render warns "no zscale", install the full build: `winget install Gyan.FFmpeg`. |
| All videos in a folder came out the same short length | Two `build_video.py` jobs ran in the same folder at once. They share `_seg/` and overwrite each other. Run them one after another. |
| Voice pumps or sounds squashed | Single-pass loudnorm. The scripts use two-pass linear loudnorm and resample to 48 kHz after it (loudnorm upsamples to 192 kHz internally). Don't replace it. |
| The voiceover file reads about -11.5 LUFS, not -14 | Expected: loudness is measured on mono, then duplicated to stereo. Platforms normalise anyway. |
| Talking head lips drift from the sound | Source wasn't 30 fps, or a denoiser was added without trimming its delay. Use `cut_talking_head.py` as is. |
| Room tone cuts in and out ("cagey" sound) | Fades to silence at each join. Crossfade instead (the scripts do). |
| Graphics show the wrong font or colours | `python3 $S/animkit.py --show-style` says which style.json was loaded. Re-run `brand-template` or edit style.json. A missing font file falls back to the system font with a warning. |
| Captions sit on the chin | Move them down: `Captions(..., y=1520)`. |
| A caption or title runs off the edge | Long words at a big size. Lower `size` or split the title over more lines; check the widest line on a frame grab. |
| `add_sfx.py` refuses a sound as unverified | Nobody has heard it. Ask the user to play the file, then set `"verified": true` in catalog.json. |
| "No ElevenLabs key" | Run `video-kit-setup`, which has the user add `ELEVENLABS_API_KEY` to `~/.claude/video-kit/.env`. |
| Voice notes sent through a chat app arrive as tiny, low-quality files, or not at all | Ask for the original file from the phone's Voice Memos (AirDrop or Files) and give Claude its path. |
