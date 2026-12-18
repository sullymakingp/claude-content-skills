---
name: footage-editor
description: Edit raw footage the user already has (phone or camera clips, unboxings, product shots, b-roll, vlog footage, photos) into ready-to-post videos for TikTok, Reels, Shorts, YouTube and Meta, with ffmpeg on their Mac. Two modes - (A) short ad creatives, 6-15 s, hook / reveal / hero; (B) vlog or personal-brand montages, 30 s to 3 min, voiceover-led, from many short clips. Use to cut, trim, join, recrop, colour grade, stabilise, add end cards or captions, change speed, mix voiceover or music, build a montage or a photo slideshow, or reformat to 9:16, 1:1, 4:5 or 16:9. Triggers - "edit this clip", "cut this to 10 seconds", "make a 9:16 version", "turn this footage into an ad", "stitch these clips together", "build a vlog from this footage", "put music under this", "remove the wobble", "make a slideshow from these photos". For a recording of the user talking that becomes the voiceover, use voice-note-to-video. For AI-generated video or images, use product-ad-videos or product-ad-images.
---

# Footage editor

Edits raw video and still images the user already has into platform-ready videos, with ffmpeg on
their own Mac. No AI generation, no credits (except optional ElevenLabs transcription for
captions). Cuts, recropping, colour grading, multi-ratio output, end cards, captions, music,
slideshows.

## Two modes: know which one you're in

| | Mode A: ad creative | Mode B: vlog / personal brand |
|---|---|---|
| Length | 6-15 s | 30 s - 3 min |
| Source | 1 master clip, trimmed | Many short clips, stitched |
| Audio | Music or none | Voiceover, music ducked under it |
| Pacing | Punchy: hook, reveal, hero | Conversational, follows the voice |
| Grade | Brand-led, often premium | Lighter, more natural |
| Captions | Minimal | Usually burned in (most people watch muted) |

If it's unclear, ask: *"Is this for a paid ad, or for posting on your own account?"* The answer
drives every other decision. Mode B detail (multi-clip intake, voiceover sync, overlap-edit,
captions, mixing, pacing, common vlog shapes): `references/vlog-and-voiceover.md`. Command
patterns for everything: `references/recipes.md`.

Not for: generating new clips or images (product-ad-videos, product-ad-images), heavy VFX or
rotoscoping (After Effects territory), or judging how audio sounds (Claude can't hear; the user
checks).

## Before you start

1. Read `~/.claude/video-kit/settings.md`. If it is missing, say so and run the `video-kit-setup`
   skill first. You need the **Projects folder**, **Footage folder** and **Platform**.
2. Read the brand template (the **Brand template** path in settings) before writing any caption,
   end card or on-screen text: voice, words never to use, facts never to get wrong, font and
   colours (`style.json` beside it has the font file path and hex colours). If there's no brand
   template, offer to run `brand-template`; if the user would rather not, ask once for tone,
   colours and font, and whether there are words to avoid.
3. If `<Projects folder>/footage-map.md` exists, read it: it lists what's in each clip and the
   good in-points, so you don't scan everything again.
4. Check the tools, and stop with the fix if one is missing:
   - `ffmpeg` and `ffprobe` (`brew install ffmpeg`; Windows: `winget install Gyan.FFmpeg`, which
     has vidstab, drawtext and libass). Stabilising needs `vidstab`:
     `ffmpeg -filters | grep vidstab` (Homebrew's ffmpeg includes it).
   - **Captions only:** check once whether ffmpeg can draw text:
     `ffmpeg -filters | grep -E "subtitles|drawtext"`. Many Homebrew builds ship without libass and
     freetype, so those filters aren't there. If the grep is empty, plan Pillow-rendered PNG overlays
     (python3 with Pillow: `python3 -m pip install --user pillow`) instead of an .ass file
     (`references/vlog-and-voiceover.md` section 6, Path B). Checking first saves a failed render.
   - **Word-timed captions only:** an ElevenLabs key in `~/.claude/video-kit/.env` (or Whisper
     installed locally). Transcription is paid: say how many minutes of audio and wait for a yes.
5. Confirm the source files exist at the paths the user gave before planning anything.
6. On Windows (Git Bash): type `python` instead of `python3`, and use `start "" <file>` instead
   of `open <file>`.

## Rules that apply to every edit

- **Never hand-time captions when you have the audio.** Hand-timed captions drift. Get word
  timings from the audio itself (ElevenLabs Scribe via `curl`, because the MCP speech-to-text
  tool drops timestamps; or `~/.claude/skills/voice-note-to-video/scripts/transcribe.py`).
  `references/vlog-and-voiceover.md` section 6.
- **Landscape to portrait defaults to a blurred-background fit.** The full original frame sits in
  the middle (1080x608) with a blurred, slightly darkened copy filling the top and bottom, so the
  subject is never cropped out. Tell the user you've done this so they can ask for a tighter
  per-clip crop instead. Recipe: `references/recipes.md` section 4.
- **Personal brand: the person must be in shot.** In Mode B the user must be visibly in frame for
  most of every cut. A second or two of walking in or out is fine if they're in for the rest. Never
  use empty-frame or equipment-only clips unless the user asks. Before committing to an in-point,
  grab the start frame (and the middle and end of anything over 5 s) and check.
- **Look at the footage, don't trust the filename.** Sample frames before choosing.
- **Safe zone (TikTok 9:16, 1080x1920):** keep text out of the top 280 px, below y 1440 (captions
  excepted), and right of x 950 in the lower half. Every text overlay is width-checked to fit
  (`SAFE_W` rule in `references/vlog-and-voiceover.md`).
- **Never post or upload anything.** The skill ends with files on disk, checked.

## Workflow

### 1. Source intake

Get the specs:

```bash
ffprobe -v error -show_entries stream=width,height,duration,r_frame_rate,codec_name,color_transfer -show_entries format=duration,size,bit_rate -of default=noprint_wrappers=1 source.mp4
```

**Check for rotation flags.** Phone footage often records 16:9 with a rotation flag meaning the
picture is really 9:16. Grab a frame and compare:

```bash
ffmpeg -y -ss 0 -i source.mp4 -vframes 1 <project>/thumbs/check.jpg
ffprobe -v error -show_entries stream=width,height -of csv=p=0 <project>/thumbs/check.jpg   # works on Mac and Windows
```

If ffprobe says 3840x2160 but the frame is 2160x3840, the content is portrait: do the crop maths
against 2160x3840.

**HDR iPhone footage** (`color_transfer` = `arib-std-b67` or `smpte2084`) looks washed out once
mixed with normal clips. Tone-map it first: `avconvert -s in.MOV -p Preset3840x2160 -o in_sdr.mov`
(Windows or any computer: `python ~/.claude/skills/voice-note-to-video/scripts/hdr_to_sdr.py in.MOV in_sdr.mov`)
(built into macOS).

**Sample frames** to see what's there. For a 30-60 s clip, every 6 s for a first pass, then every
1-2 s over the action:

```bash
mkdir -p <project>/thumbs
for t in 0 6 12 18 24 30 36 42; do
  ffmpeg -y -ss $t -i source.mp4 -vframes 1 -vf "scale=480:-1" <project>/thumbs/frame_${t}s.jpg 2>/dev/null
done
```

Then read each thumbnail. For many clips, a contact sheet is quicker:
`python3 ~/.claude/skills/voice-note-to-video/scripts/contact_sheet.py --out <project>/sheet.png --dir <folder>`.
Summarise what's in the footage for the user before proposing cuts: they like seeing the whole map.

### 2. Plan the cut

Mode A, a 6-15 s ad:
- **Hook (0-2 s):** the strongest single visual. Stops the scroll.
- **Reveal (2-5 s):** builds context or shows the product.
- **Hero (5-10 s):** the moment you most want remembered.
- **End card (10-12 s, optional):** brand mark and call to action.

**Hard cuts, not cross-fades**, for anything that should feel native to social. Cross-fades read
as "TV commercial": fine for a premium brand, wrong for casual creator content. Match the brand
template.

Mode B: follow `references/vlog-and-voiceover.md` (voiceover first, then map lines to clips).

Propose specific timestamps before building. The user knows their footage and may pick other beats.

### 3. Build the edit

Usually one ffmpeg command does cut, join, crop, scale, grade, vignette and audio in a single
filter chain:

```bash
ffmpeg -y \
  -ss <t1> -t <d1> -i source.mp4 \
  -ss <t2> -t <d2> -i source.mp4 \
  -ss <t3> -t <d3> -i source.mp4 \
  -filter_complex "
[0:v]<crop>,<scale>,<grade>,<vignette>,setsar=1,fps=<fps>[v0];
[1:v]<crop>,<scale>,<grade>,<vignette>,setsar=1,fps=<fps>[v1];
[2:v]<crop>,<scale>,<grade>,<vignette>,setsar=1,fps=<fps>[v2];
[v0][v1][v2]concat=n=3:v=1:a=0[outv]
" -map "[outv]" -c:v libx264 -pix_fmt yuv420p -preset medium -crf 18 -an output.mp4
```

`-an` strips audio. To keep or replace it, see the audio sections in `references/recipes.md`.

### 4. Check before delivering

After every render:

```bash
ffprobe -v error -show_entries stream=width,height,duration -of default=noprint_wrappers=1 output.mp4
ls -lah output.mp4
```

Confirm the size, length and that the file size is sensible (a sub-15 s 1080p clip lands around
1-15 MB; Meta caps ads at 4 GB). Grab frames from each cut and read them, especially for text
running off the edge. Then `open output.mp4` so the user can watch it.

### 5. Output

One dated folder per job, in the Projects folder:

```
<Projects folder>/<YYYY-MM-DD>_<slug>/
  <slug>_9x16.mp4
  <slug>_9x16.txt        post caption, in the brand template's voice
  <slug>_1x1.mp4          (if asked)
  <slug>_4x5.mp4          (if asked)
  BRIEF.md                cut points, source paths, filters, grade values, ratios
  thumbs/                 frames used for planning
```

`BRIEF.md` is for next time: paste in the cut timestamps, the ffmpeg command(s) and any grade
values, so nobody has to explain the edit again.

## Recipes (in `references/recipes.md`)

Multi-segment cut from one source; several aspect ratios in one pass; tight crop and reframe
(with the crop maths); blurred-background landscape-to-portrait; Ken Burns photo slideshow;
colour grade presets (premium, warm, cinematic, neutral, throwback, 3D LUT, vignette); hard cut,
cross-fade, fade to black, dip to white; two-pass stabilisation; end cards and text (drawtext or
PNG overlay); audio (strip, replace, mix, fade, duck); speed (slow-mo, fast, interpolation,
time-remap); output specs; stream-copy versus re-encode; freeze-frame extension.
If something isn't covered, ffmpeg almost certainly has a filter for it (`ffmpeg -filters`).

## Gotchas (each one came from a real failed render)

- **`-loop 1 -t N` into zoompan blows up the length.** zoompan multiplies frames per input frame;
  a long looped input gives a multi-minute output. Use `-framerate 1 -loop 1 -t 1` for single-image
  inputs to zoompan and set the length with `d=<frames>`.
- **`eq` is destructive past moderate values.** Saturation below 0.7 looks washed out; contrast
  above 1.3 crushes blacks. Stay in 0.85-1.15 for both unless the user wants a stylised look.
- **No timecodes, watermarks or other logos burned into ads.** Platforms reject or down-rank ads
  with persistent logos that aren't the advertiser's. A brand mark on the end card is fine;
  "Recorded on iPhone" overlays are not.
- **Always check the dimensions.** Wrong aspect ratios get rejected by ad uploaders with no useful
  error ("preview unavailable").
- **Rotation flags.** Some filter chains honour them, some don't. Check the decoded orientation
  before designing a crop.
- **No heavy grain or film LUTs on product detail.** Buyers need to see the product clearly. Save
  stylised grades for b-roll.
- **Audio is the user's call.** Claude can't hear. Strip by default (`-an`) in Mode A; if they want
  to keep or replace it, they say so and they check the result.
- **`-pix_fmt yuv420p` always.** Without it, files play in QuickTime but not in web previews.

## Worked examples

Both are known to work; adapt the numbers.

### Example 1: four-segment ad from one unboxing clip

Source: `unboxing.MP4`, 2160x3840 portrait (after checking rotation), 25 fps, 48 s. Goal: a 10 s
9:16 ad with a tight crop, premium grade and vignette.

```bash
ffmpeg -y \
  -ss 0  -t 2 -i unboxing.MP4 \
  -ss 4  -t 2 -i unboxing.MP4 \
  -ss 14 -t 3 -i unboxing.MP4 \
  -ss 19 -t 3 -i unboxing.MP4 \
  -filter_complex "
[0:v]crop=1836:3264:162:288,scale=1080:1920,eq=contrast=1.12:saturation=0.88:gamma=1.04,vignette=PI/4,setsar=1,fps=25[v0];
[1:v]crop=1836:3264:162:288,scale=1080:1920,eq=contrast=1.12:saturation=0.88:gamma=1.04,vignette=PI/4,setsar=1,fps=25[v1];
[2:v]crop=1836:3264:162:288,scale=1080:1920,eq=contrast=1.12:saturation=0.88:gamma=1.04,vignette=PI/4,setsar=1,fps=25[v2];
[3:v]crop=1836:3264:162:288,scale=1080:1920,eq=contrast=1.12:saturation=0.88:gamma=1.04,vignette=PI/4,setsar=1,fps=25[v3];
[v0][v1][v2][v3]concat=n=4:v=1:a=0[outv]
" -map "[outv]" -c:v libx264 -pix_fmt yuv420p -preset medium -crf 18 -an output_9x16.mp4
```

- Four trimmed segments from one source (`-ss N -t M -i source` repeated per segment).
- Each gets the same chain: an 85% centred crop (1836x3264 at offset 162,288 from 2160x3840),
  scaled to 1080x1920, a subtle premium grade, a vignette, then SAR and fps normalised.
- Joined into one stream, audio stripped.

### Example 2: Ken Burns slideshow from three stills

Source: three 2048x2048 product photos. Goal: 6.5 s 9:16 with a slow zoom on each, cross-faded.

```bash
ffmpeg -y \
  -framerate 1 -loop 1 -t 1 -i img1.jpeg \
  -framerate 1 -loop 1 -t 1 -i img2.jpeg \
  -framerate 1 -loop 1 -t 1 -i img3.jpeg \
  -filter_complex "
[0:v]scale=4096:4096,zoompan=z='min(zoom+0.0008,1.25)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=75:s=1080x1920:fps=30[v0];
[1:v]scale=4096:4096,zoompan=z='min(zoom+0.0008,1.25)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=75:s=1080x1920:fps=30[v1];
[2:v]scale=4096:4096,zoompan=z='min(zoom+0.001,1.30)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=75:s=1080x1920:fps=30[v2];
[v0][v1]xfade=transition=fade:duration=0.5:offset=2[v01];
[v01][v2]xfade=transition=fade:duration=0.5:offset=4
" -c:v libx264 -pix_fmt yuv420p -r 30 -preset medium -crf 18 output.mp4
```

- `-framerate 1 -loop 1 -t 1` per image = exactly one input frame. Without it zoompan multiplies
  frames and the output runs for minutes.
- `scale=4096:4096` upsamples before zoompan so the zoom doesn't pixelate.
- `d=75` is the zoompan length in frames: 2.5 s at 30 fps.
- `xfade` `offset=` is (segment length x index) minus the fade length.

## What you get

In `<Projects folder>/<YYYY-MM-DD>_<slug>/`: the video at each requested ratio, a caption `.txt`
beside each video, `BRIEF.md` (sources, cut points, filters, grade values, ratios) and the
`thumbs/` used for planning. File paths are listed in the reply so the user can open them. Then
stop: no uploading, no posting, no launching campaigns.

## Common problems

| Problem | Cause and fix |
|---|---|
| Output is far longer than expected | zoompan length blow-up. Check the `-framerate 1 -loop 1 -t 1` input flags. |
| Crop gives black bars | Crop is bigger than the decoded frame. Redo the maths against the real (rotation-corrected) size. |
| Looks washed out | Grade too strong (especially saturation): reset to `eq=contrast=1.0:saturation=1.0:gamma=1.0` and step up. Or HDR iPhone footage that wasn't tone-mapped: convert with `avconvert` first (Windows: `voice-note-to-video/scripts/hdr_to_sdr.py`). |
| Concat fails with "non-monotonic DTS" | Segments have different SAR or fps. Add `setsar=1,fps=<target>` to every segment before concat. |
| Plays in QuickTime but not in a web or ad preview | Missing `-pix_fmt yuv420p`. |
| "No option name near captions.ass" / no drawtext | ffmpeg built without libass/freetype. Use Pillow PNG overlays (Path B). |
| Captions drift out of sync | They were hand-timed. Re-time from the audio with word timestamps. If the voice was delayed with `adelay`, add that delay to every word time. |
| Text runs off the edge | No width check. Fit every overlay to `SAFE_W` (920 px) by shrinking, then wrapping. |
| Grade looks great locally, flat on Instagram | Instagram re-encodes and crushes contrast. Bake in a slightly stronger grade for Instagram placements. |
| Music too loud or voice clipping | Claude can't hear: ask the user, then adjust volumes and sidechain settings. A waveform image helps spot clipping. |
| Re-encodes of 4K footage take minutes | Use stream-copy when only the audio changes (`references/recipes.md` section 13), and warn the user before long re-encodes. |
