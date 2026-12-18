# ffmpeg recipes for the footage-editor skill

Canonical command patterns. Adapt timestamps, dimensions, and filenames per job. Every recipe is verified against ffmpeg 6.0+.

## Table of contents

1. Source intake — frame sampling, specs, rotation check
2. Multi-segment concat
3. Multi-aspect-ratio output in one pass
4. Tight crop / reframe
5. Ken Burns from stills (with framerate gotcha)
6. Colour grading presets
7. Cuts and transitions
8. Stabilisation
9. End cards and text overlays
10. Audio handling
11. Speed adjustments
12. Output specs reference

---

## 1. Source intake

### Specs
```bash
ffprobe -v error \
  -show_entries stream=width,height,duration,r_frame_rate,codec_name \
  -show_entries format=duration,size,bit_rate \
  -of default=noprint_wrappers=1 source.mp4
```

### Rotation flag detection
```bash
# Extract a frame and compare its actual dimensions against ffprobe output
ffmpeg -y -ss 0 -i source.mp4 -vframes 1 /tmp/check.jpg
ffprobe -v error -show_entries stream=width,height -of csv=p=0 /tmp/check.jpg   # width,height of the decoded frame
```

If `ffprobe` says `3840x2160` but the JPG is `2160x3840`, the actual content is portrait. Plan crops against the decoded orientation, not the reported one.

### Frame sampling for cut planning
```bash
mkdir -p /tmp/source_thumbs
# Coarse pass — every 6s
for t in 0 6 12 18 24 30 36 42; do
  ffmpeg -y -ss $t -i source.mp4 -vframes 1 -vf "scale=480:-1" /tmp/source_thumbs/frame_${t}s.jpg 2>/dev/null
done

# Fine pass on the action portion — every 1s
for t in $(seq 0 1 22); do
  ffmpeg -y -ss $t -i source.mp4 -vframes 1 -vf "scale=480:-1" /tmp/source_thumbs/frame_${t}s.jpg 2>/dev/null
done
```

Then `Read` each thumbnail with the harness's image-reading capability to inspect what's at each timestamp.

---

## 2. Multi-segment concat from one source

Use multiple `-ss / -t / -i` pairs, then concat in the filter graph. This is the single most common pattern — build a 6–15s ad from 3–5 trimmed beats.

```bash
ffmpeg -y \
  -ss <start1> -t <dur1> -i source.mp4 \
  -ss <start2> -t <dur2> -i source.mp4 \
  -ss <start3> -t <dur3> -i source.mp4 \
  -filter_complex "
[0:v]setsar=1,fps=30[v0];
[1:v]setsar=1,fps=30[v1];
[2:v]setsar=1,fps=30[v2];
[v0][v1][v2]concat=n=3:v=1:a=0[outv]
" -map "[outv]" -c:v libx264 -pix_fmt yuv420p -preset medium -crf 18 -an output.mp4
```

`setsar=1` and a fixed `fps=` per segment prevent the "non-monotonic DTS" error that bites when segments have slightly different parameters.

---

## 3. Multi-aspect-ratio output in one pass

Generate 9:16 + 1:1 + 4:5 from one input efficiently. Each gets its own output file.

```bash
ffmpeg -y -i master.mp4 \
  -filter_complex "
[0:v]split=3[v9x16][v1x1][v4x5];
[v9x16]crop=ih*9/16:ih,scale=1080:1920[out9x16];
[v1x1]crop=min(iw\,ih):min(iw\,ih),scale=1080:1080[out1x1];
[v4x5]crop=ih*4/5:ih,scale=1080:1350[out4x5]
" \
  -map "[out9x16]" -c:v libx264 -pix_fmt yuv420p -crf 18 -an output_9x16.mp4 \
  -map "[out1x1]" -c:v libx264 -pix_fmt yuv420p -crf 18 -an output_1x1.mp4 \
  -map "[out4x5]" -c:v libx264 -pix_fmt yuv420p -crf 18 -an output_4x5.mp4
```

Note: this assumes the source is taller than wide (vertical content). For a horizontal source, swap `iw` and `ih` in the crop expressions.

If the source needs reframing per ratio (e.g. centred subject doesn't sit nicely in a 1:1 crop), do separate ffmpeg passes with custom crop offsets per ratio.

---

## 4. Tight crop / reframe

Crop to remove unwanted background edges, then scale to delivery resolution.

```bash
# Crop W×H from offset (X,Y) of a 2160×3840 source, scale to 1080×1920
ffmpeg -y -i source.mp4 \
  -vf "crop=1836:3264:162:288,scale=1080:1920" \
  -c:v libx264 -pix_fmt yuv420p -crf 18 -an output.mp4
```

**Crop math:** for a centred crop at `K%` of the source:
- `W_crop = W_source * K`
- `H_crop = H_source * K`
- `X_offset = (W_source - W_crop) / 2`
- `Y_offset = (H_source - H_crop) / 2`

For a 2160×3840 portrait phone source at an 85% crop:
- W_crop = 2160 × 0.85 = 1836
- H_crop = 3840 × 0.85 = 3264
- X_offset = (2160 − 1836) / 2 = 162
- Y_offset = (3840 − 3264) / 2 = 288

So `crop=1836:3264:162:288`.

For an off-centre crop (subject sits in upper-third, etc.), shift `X_offset` or `Y_offset` accordingly.

### Landscape → portrait: blurred-background fit (default)

When the source is **landscape (16:9 or 4:3)** and output is **9:16 portrait**, a centre-crop throws away 70% of the frame width — the subject often falls off-screen, and even when centred the result looks heavily zoomed-in.

**Default approach: blurred-background fit.** The full landscape frame is scaled down to fit horizontally (e.g. 1080×608 inside a 1080×1920 canvas) and overlaid on a heavily blurred + darkened + desaturated copy of the same footage that fills the top/bottom bars. The subject is **never cropped out**, the framing matches whatever the camera saw, and the bars look intentional (this is the modern TikTok/Reels aesthetic) rather than letterboxed.

```bash
# Per-clip filter for blurred-bg fit (source 3840x2160 → output 1080x1920)
[X:v]split=2[bg][fg];
[bg]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,boxblur=30:5,eq=brightness=-0.15:saturation=0.7[bgf];
[fg]scale=1080:-2:flags=lanczos[fgf];
[bgf][fgf]overlay=(W-w)/2:(H-h)/2,setsar=1,fps=30[vX]
```

Plug each clip through this chain, then concat normally.

**When to override to a tighter per-clip crop:**
- The user explicitly asks for the subject closer / "more zoomed in"
- The clip is a close-up where the subject already fills most of the landscape frame (crop math wastes less)
- You've sampled at least 3 frames across the segment and confirmed the subject's horizontal position is stable

**Always tell the user when blurred-bg fit is being applied so they can override.** Default is blurred-bg fit; tight per-clip crop is an opt-in.

---

## 5. Ken Burns photo slideshow

Build a short video from still images with slow zoom-in motion and cross-fades.

**Critical:** input must be `-framerate 1 -loop 1 -t 1` per image. Without `-framerate 1`, zoompan multiplies frames per input frame and you get a multi-minute output by accident. This is the #1 failure mode.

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

Parameters:
- `scale=4096:4096` — upsample before zoom so the result doesn't pixelate
- `z='min(zoom+0.0008,1.25)'` — slow zoom-in starting at 1.0, ending at 1.25 (±25%)
- `d=75` — output frames per input image; at `fps=30` that's 2.5s per image
- `s=1080x1920` — output resolution per zoompan
- `xfade offset=` — set to `(segment_duration × N − fade_duration)` where N is the segment index

For pan instead of zoom, manipulate `x=` and `y=` over time instead of `z=`. e.g.:
```
zoompan=z=1.2:x='iw/2-(iw/zoom/2)+sin(on/30)*100':y='ih/2-(ih/zoom/2)':d=75
```

---

## 6. Colour grading presets

The `eq` filter handles brightness/contrast/saturation/gamma. Stay in moderate ranges; aggressive values look amateur.

### Premium (subtle, default for premium brands)
```
eq=contrast=1.12:saturation=0.88:gamma=1.04
```
Very slight contrast bump, very slight desat (premium ads tend slightly desaturated), gamma lift to brighten midtones. Pair with a light vignette: `vignette=PI/4`.

### Warm (cosy, autumn, candlelit)
```
eq=contrast=1.08:saturation=1.02:gamma=1.02:gamma_r=1.06:gamma_b=0.96
```
Warmer skin tones via per-channel gamma. Pair with `colorbalance=rs=0.05:gs=0.0:bs=-0.05`.

### Cinematic (darker, more contrast, slightly teal/orange)
```
eq=contrast=1.20:saturation=0.95:gamma=1.0,curves=preset=increase_contrast,colorbalance=rs=0.04:bs=-0.04
```
Slight teal in shadows, orange in highlights. Use sparingly — looks dated quickly.

### Neutral (no grade, just preserve)
Skip the `eq` filter entirely. Useful when source is already well-graded.

### Throwback / "past tense" (for mixed-era narratives)

When a video mixes older footage with current footage (e.g. "I used to be... / now I'm..." stories, before/after, uni-era vs working-era), apply a separate grade to the older clips so the viewer reads "past vs present" instantly without needing a date overlay.

```
# Throwback clips (older era)
eq=contrast=1.05:saturation=0.70:gamma=1.05

# Current clips (present era) — use Premium or a standard grade
eq=contrast=1.06:saturation=0.94:gamma=1.02
```

The key differentiator is **saturation 0.70** on throwbacks — that alone reads as "memory". The slightly warmer gamma (1.05) adds a nostalgic golden-hour cast.

**When to use:** explicit before/after arcs, throwback montages, era contrasts.
**When NOT to use:** single-era videos, tightly-cut montages where the grade jump becomes distracting.
**Always tell the user when applying** so they can override if they want uniform colour treatment.

### 3D LUT
If the user provides a `.cube` LUT file:
```
lut3d=file=path/to/grade.cube
```
Apply BEFORE any `eq` filter so the LUT works on the original colour space.

### Vignette
```
vignette=PI/4    # subtle
vignette=PI/3    # medium
vignette=PI/2.5  # strong
```

Numbers are angle of fall-off; smaller = stronger vignette.

---

## 7. Cuts and transitions

### Hard cut
Default behaviour from `concat`. No filter needed.

### Cross-fade between two clips
```bash
ffmpeg -y -i clip1.mp4 -i clip2.mp4 \
  -filter_complex "[0:v][1:v]xfade=transition=fade:duration=0.5:offset=<dur1-0.5>" \
  -c:v libx264 -pix_fmt yuv420p -crf 18 -an output.mp4
```

`offset` = duration of `clip1` minus the fade duration. So if clip1 is 3s and fade is 0.5s, `offset=2.5`.

Other transitions: `wipeleft`, `wiperight`, `slideup`, `circleopen`, `circleclose`, `dissolve`, `pixelize`. See `ffmpeg -h filter=xfade`.

### Fade to black at end
```
fade=t=out:st=<start_seconds>:d=<duration_seconds>
```
e.g. `fade=t=out:st=9.5:d=0.5` fades the last 0.5s of a 10s clip.

### Fade in from black at start
```
fade=t=in:st=0:d=0.5
```

### Dip to white (between clips)
```
[0:v][1:v]xfade=transition=fadewhite:duration=0.4:offset=<dur1-0.4>
```

---

## 8. Stabilisation (two-pass vidstab)

For shaky handheld footage. Requires ffmpeg compiled with `--enable-libvidstab` (Homebrew default includes it).

**Pass 1 — analyse:**
```bash
ffmpeg -y -i shaky.mp4 -vf vidstabdetect=stepsize=6:shakiness=8:accuracy=9:result=transforms.trf -f null -
```

**Pass 2 — apply:**
```bash
ffmpeg -y -i shaky.mp4 -vf vidstabtransform=input=transforms.trf:zoom=2:smoothing=20:interpol=bicubic,unsharp=5:5:0.8:3:3:0.4 \
  -c:v libx264 -pix_fmt yuv420p -crf 18 stabilised.mp4
```

`zoom=2` crops in 2% to hide edge artefacts from the stabilisation. Increase to 4–6% for very shaky footage.

`unsharp` re-sharpens after the smoothing.

---

## 9. End cards and text overlays

### drawtext (burned-in text, no extra files needed)
```bash
ffmpeg -y -i input.mp4 \
  -vf "drawtext=fontfile=/Library/Fonts/PlayfairDisplay-SemiBold.ttf:text='Made for the weekend':fontcolor=white:fontsize=72:x=(w-text_w)/2:y=h-200:enable='between(t,8,10)'" \
  -c:v libx264 -pix_fmt yuv420p -crf 18 output.mp4
```

Parameters:
- `fontfile=` — full path to a `.ttf` or `.otf` font file
- `text=` — single line of text (use `\\n` for newlines, escape colons as `\\:`)
- `enable='between(t,8,10)'` — only show between t=8s and t=10s
- `x`, `y` — position; `(w-text_w)/2` centres horizontally
- `box=1:boxcolor=black@0.5:boxborderw=10` — add a translucent background box

Multi-line text: use multiple drawtext filters chained, or compose a PNG card.

### PNG overlay (more flexible — design the card in Figma/Photoshop, save as transparent PNG)
```bash
ffmpeg -y -i input.mp4 -i end_card.png \
  -filter_complex "[0:v][1:v]overlay=enable='between(t,8,10)':x=(W-w)/2:y=(H-h)/2" \
  -c:v libx264 -pix_fmt yuv420p -crf 18 output.mp4
```

For an end card that holds for 2s after the last clip, append a static segment:
```bash
ffmpeg -y -i video.mp4 -loop 1 -t 2 -i end_card.png \
  -filter_complex "
[1:v]scale=1080:1920,format=yuv420p[card];
[0:v][card]concat=n=2:v=1:a=0[outv]
" -map "[outv]" -c:v libx264 -pix_fmt yuv420p -crf 18 -an output.mp4
```

### Where to find fonts
- macOS system fonts: `/Library/Fonts/` or `/System/Library/Fonts/`
- User fonts: `~/Library/Fonts/`
- Windows: `C:/Windows/Fonts/` (for example `C:/Windows/Fonts/seguibl.ttf`) or, for fonts installed
  for one user, `C:/Users/<you>/AppData/Local/Microsoft/Windows/Fonts/`. In `fontfile=` use forward
  slashes and escape the drive colon: `fontfile='C\:/Windows/Fonts/arialbd.ttf'`.
- Project-bundled fonts: check the project's `assets/` or `fonts/` directory
- Check the brand template and its `style.json` for the brand font file

---

## 10. Audio handling

### Strip audio entirely (default for ad creative)
```bash
ffmpeg -y -i input.mp4 -c:v copy -an output.mp4
```

### Replace with a music track (matched to video duration)
```bash
ffmpeg -y -i video.mp4 -i music.mp3 \
  -map 0:v -map 1:a -c:v copy -c:a aac -shortest \
  output.mp4
```

`-shortest` truncates the music if it's longer than the video. For longer music + short video, the music gets cut.

### Replace + fade in/out the music
```bash
ffmpeg -y -i video.mp4 -i music.mp3 \
  -map 0:v -map 1:a -c:v copy \
  -af "afade=t=in:st=0:d=0.5,afade=t=out:st=<video_dur-0.5>:d=0.5" \
  -shortest output.mp4
```

### Mix original audio with music (ducking the music when original audio is loud)
```bash
ffmpeg -y -i video.mp4 -i music.mp3 \
  -filter_complex "
[0:a]volume=1.0[a0];
[1:a]volume=0.3[a1];
[a0][a1]amix=inputs=2:duration=first[aout]
" -map 0:v -map "[aout]" -c:v copy -c:a aac -shortest output.mp4
```

For real ducking (music drops when voice is present), use the `sidechaincompress` filter:
```bash
[1:a][0:a]sidechaincompress=threshold=0.05:ratio=8:attack=20:release=250[ducked];
[ducked][0:a]amix=inputs=2:duration=first[aout]
```

### Honest limit
Claude cannot hear audio. After any audio operation, the user must verify perceived quality. Visual waveform inspection (`ffmpeg -i input.mp3 -filter_complex "showwavespic=s=1920x240" -frames:v 1 wave.png`) catches level issues but not perceived quality.

---

## 11. Speed adjustments

### Slow-mo (2× slower)
```
setpts=2.0*PTS
```
Doubles the playback duration. To also slow audio: `atempo=0.5`.

### Fast-forward (2× faster)
```
setpts=0.5*PTS
```
Audio: `atempo=2.0`.

### Frame interpolation for smooth slow-mo
```
minterpolate=fps=60:mi_mode=mci:mc_mode=aobmc
```
Use this when slowing down 30fps footage to 60fps so the slow-mo doesn't stutter. Render is slow (10–30× realtime).

### Time-remap a specific segment
```bash
ffmpeg -y -i input.mp4 -filter_complex "
[0:v]trim=0:5,setpts=PTS-STARTPTS[part1];
[0:v]trim=5:7,setpts=2.0*(PTS-STARTPTS)[part2];
[0:v]trim=7:10,setpts=PTS-STARTPTS[part3];
[part1][part2][part3]concat=n=3:v=1:a=0[outv]
" -map "[outv]" -c:v libx264 -pix_fmt yuv420p -crf 18 -an output.mp4
```

This plays 0–5s normally, slow-mos 5–7s to 4 seconds, then 7–10s normally.

---

## 12. Output specs reference

### Codec defaults
- **Video codec:** `libx264` (H.264). Compatible everywhere.
- **Pixel format:** `yuv420p`. Mandatory for browser/social playback.
- **Encoder preset:** `medium` for ad-ready quality. `slow` for archival masters; `ultrafast` for quick previews.
- **Quality:** `-crf 18` is visually lossless. `-crf 23` is the default and fine for social. `-crf 28` is acceptable for previews.

### Bitrate caps (for platform compliance)
- **Meta video ads:** ≤ 4 GB, ≤ 15 GB for high-fidelity. Most sub-15s 1080p ads land 2–15 MB.
- **TikTok:** ≤ 287 MB for ads. Aim < 30 MB.
- **YouTube Shorts:** ≤ 256 GB. Generous; don't worry.

### Resolution by aspect ratio
| Ratio | Common name | Dimensions |
|---|---|---|
| 9:16 | Reels / Stories / TikTok | 1080×1920 |
| 1:1 | Square Feed | 1080×1080 |
| 4:5 | Mobile Feed (highest engagement) | 1080×1350 |
| 16:9 | YouTube horizontal / desktop | 1920×1080 |
| 4:3 | Legacy / TV | 1440×1080 |
| 2:3 | Pinterest portrait | 1080×1620 |

### Frame rates
- 24fps — cinematic
- 25fps — European TV / many phone cameras
- 30fps — most US phone cameras / web video default
- 60fps — sport, smooth motion, gaming

For social, stick to 30fps unless the source is shot at 60fps and you want smooth motion (e.g. product close-ups, slow-mo).

### Audio (when keeping it)
- **Codec:** `aac`
- **Sample rate:** 44.1 or 48 kHz
- **Bitrate:** 128–192 kbps for ad use

---

## 13. Stream-copy vs re-encode — choose the right path

When attaching a new audio track (VO, music) to an **existing finished video** (e.g. a pre-edited mp4 from the user, or a previous render you're remixing), you can either stream-copy the video bytes or re-encode them. The decision affects render time by 60–100×.

### Decision rule

| Situation | Use | Render time (4K HEVC, 80s source) | Quality |
|---|---|---|---|
| VO fits within source duration, no visual changes | **Stream-copy** (`-c:v copy`) | ~10 seconds | **Lossless** — bytes copied verbatim |
| VO longer than source → need freeze-frame extension | **Re-encode** (must) | ~5–10 minutes | High but not lossless |
| Cropping, scaling, grading, captions, or any visual filter | **Re-encode** (must) | ~5–10 minutes | High but not lossless |

### Stream-copy pattern (fast, lossless)

```bash
ffmpeg -y -i source.mp4 -i new_vo.mp3 \
  -filter_complex "[1:a]adelay=200|200,volume=1.4[vo];\
[0:a]volume=0.18[bg];\
[vo][bg]amix=inputs=2:duration=longest:dropout_transition=0[a]" \
  -map 0:v -map "[a]" \
  -c:v copy \
  -c:a aac -b:a 192k \
  -t <source_duration> \
  output.mp4
```

Key flags: `-c:v copy` (no re-encode), `-map 0:v` (use original video stream), `-t <source_duration>` (cap to original length).

### Re-encode pattern (slow, used when video must change)

```bash
ffmpeg -y -i source.mp4 -i new_vo.mp3 \
  -filter_complex "[0:v]tpad=stop_mode=clone:stop_duration=3[v];\
[1:a]adelay=200|200,volume=1.4[vo];\
[0:a]volume=0.18,apad=pad_dur=3[bg];\
[vo][bg]amix=inputs=2:duration=longest:dropout_transition=0[a]" \
  -map "[v]" -map "[a]" \
  -c:v libx264 -pix_fmt yuv420p -preset medium -crf 19 \
  -c:a aac -b:a 192k \
  -t <new_total> \
  output.mp4
```

### Iteration-speed implications

If the user is iterating on script versions over the **same pre-edited video**, keep VO under the source video duration so every iteration uses stream-copy and renders in seconds. A 6-minute re-encode wait per word-change kills iteration.

**Warn the user about render time when you have to re-encode 4K HEVC.** Set expectations before starting.

### Practical examples (recent work)

- 74s VO over a 79s 4K source → stream-copy → done in 10 seconds, 4K preserved
- 81s VO over the same 79s source → freeze-frame extension required → re-encode → 6 minutes, file grew from 200MB to 234MB

---

## 14. Freeze-frame extension (when VO outruns the video)

If the VO is **1–5 seconds longer** than the source video, extend the video by holding the last frame using `tpad=stop_mode=clone:stop_duration=N`. This works well for natural CTA pauses at the end of testimonials and personal-brand pieces.

```bash
# Extend video by 3 seconds with a held final frame
ffmpeg -y -i source.mp4 -i vo.mp3 \
  -filter_complex "[0:v]tpad=stop_mode=clone:stop_duration=3[v];\
[1:a]adelay=200|200,volume=1.4[vo];\
[0:a]volume=0.18,apad=pad_dur=3[bg];\
[vo][bg]amix=inputs=2:duration=longest:dropout_transition=0[a]" \
  -map "[v]" -map "[a]" \
  -c:v libx264 -pix_fmt yuv420p -preset medium -crf 19 -c:a aac \
  -t <new_total> output.mp4
```

### Hard limit — 3 to 5 seconds maximum

Beyond ~5 seconds of held still frame at the end, the video reads as awkward — the audience notices the freeze and the video loses momentum. **If the VO needs more than 5s of padding past the source, find more footage instead of holding the last frame.** Cut a different beat into the end, or pick a different source video, or trim VO.

### Why this is expensive

Using `tpad` requires re-encoding the entire video (you can't stream-copy when the timeline is modified). For 4K HEVC sources, this is slow (5–10 minutes on consumer hardware). Always warn the user before committing.
