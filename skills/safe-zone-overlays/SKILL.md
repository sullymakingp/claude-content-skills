---
name: safe-zone-overlays
description: Put captions, hook titles, logo chips, footnotes and end cards on 9:16 videos, placed clear of TikTok's buttons, top bar and caption area. Renders transparent PNG overlays with headless Chrome (works even when ffmpeg has no drawtext), burns them on with ffmpeg at set times, and draws the unsafe zones over a frame so you can see them. Use when someone says "add a caption", "put text on this video", "add a hook title", "add my logo", "make an end card", "is my text in the safe zone", "check the safe zones", "text is hidden behind the TikTok buttons", or another skill needs on-screen text.
---

# Safe-zone overlays

On-screen text for 1080x1920 videos that never sits under TikTok's interface. Each piece of text is
a transparent PNG made by headless Chrome, then laid over the video with ffmpeg between a start and
end time. Chrome is used because many ffmpeg builds (including Homebrew's default on some Macs) have
no `drawtext` filter.

## Before you start

1. Read `~/.claude/video-kit/settings.md`. If it is missing, say so and run the `video-kit-setup` skill first.
2. Read the brand template (path in settings). Use its voice for the words on screen and its colours
   and font for the style. The script reads the kit's `style.json` (written by the `brand-template`
   skill next to the brand template) automatically; see `references/STYLE.md`.
3. Check the tools: `ffmpeg -version` and Google Chrome (or Chromium, Edge or Brave). If ffmpeg is
   missing: `brew install ffmpeg`. If no Chrome: install Google Chrome, or set `CHROME_PATH` to another
   Chromium browser. Name what is missing and stop.
   On Windows (Git Bash): ffmpeg is `winget install Gyan.FFmpeg`, Microsoft Edge is used automatically
   when Chrome is not installed, and type `python` instead of `python3` in the commands below.

## The safe zone (1080x1920)

| Area | Rule |
|---|---|
| Top 280 px | Never. Status bar, "Following / For You" tabs. |
| Below 1440 px | Never. Username, post caption, sound name. |
| Right of x 950, lower half | Never. Like, comment, share and profile buttons. |

Known-good places, tested on real posts:

| Item | Top edge |
|---|---|
| Logo chip | 330 px, centred |
| "Top" caption | 470 px, centred |
| "Low" caption | 1000 px, centred |
| Footnote / small print | 1370 px, 44 px from the left |

Use `top` when the subject's face or product is low in the frame, `low` when it is high. The script
shrinks any line that is too wide, keeps lower-half text within 820 px wide (so it stays left of the
buttons) and warns if anything still lands in an unsafe zone.

## Workflow

The script is `scripts/overlays.py` (run with `python3`). All outputs go into the job's folder inside
the Projects folder from settings, for example `<Projects folder>/2026-11-06_northwind-hooks/overlays/`.

1. **Write the words.** Short. Two to five words per line, one to three lines. Captions repeat or
   sharpen what is said, they do not transcribe it.
2. **Render each overlay.**
   - Caption on pills: `card --out o1.png --big "STOP EDITING" --big "AT MIDNIGHT" --small "film once a week" --pos low`
   - Hook title (big shadowed text, optional label pill): `card --out o2.png --style hook --label BEFORE --big "8 HOURS A DAY" --small "filming and editing" --pos top`
   - Logo chip: add `--with-logo` (uses the style's logo) or `--logo path/to/logo.png` to any card.
   - Footnote: `card --out o3.png --footnote "*Results vary"` (or add `--footnote` to a caption card).
   - End card (solid, full screen): `endcard --out end.png --title "Film once." --title "Post all week." --button "Link in bio" --small "northwind.example"`
   Add `--strict` to stop on any safe-zone problem.
3. **Check before burning.** `check --input clip.mp4 --at 1.5 --overlay o1.png --out check.png`, then
   look at `check.png`. Red is unsafe; green lines are the known-good positions. Also check that the
   text does not cover the face or the product.
4. **Burn.** `burn --video in.mp4 --out out.mp4 --overlay o1.png@0-3.2 --overlay o3.png@3.2-end`.
   Times are seconds. The video is scaled and cropped to fill 1080x1920; audio is kept.
5. **Show the user** a `check` frame from the finished video before calling it done.
6. For an end card as its own scene, use the PNG as a still in the edit (other kit skills do this), or
   with ffmpeg: `ffmpeg -loop 1 -framerate 30 -t 2.5 -i end.png ...`.
7. If the job makes a finished video, write its post caption to a `.txt` with the same name beside it.

Other skills (`batch-filming-cutter`, `clay-animation-promos`) call this script for their text, so keep
this skill installed alongside them.

## Gotchas we learned the hard way

- Text that reads fine on a laptop is hidden on a phone. Always run `check` on a frame of the real video.
- Bright scenes eat white text. Use the pill style (`caption`) over busy or bright footage; the `hook`
  style needs a darker or plain area.
- Very long single words can't wrap; the script shrinks them instead. If the size drops below about
  50 px, rewrite the line.
- Leave room at the top of AI-generated or filmed shots (empty wall or sky) if you plan a top caption.
- A footnote is needed whenever a caption makes a claim with an asterisk ("up to 150 videos*").
- Keep the same position for the same kind of text across a series; viewers learn where to look.

## What you get

- Overlay PNGs (1080x1920, transparent) and end card PNGs (solid) in the job's `overlays/` folder.
- Burned videos where you point `--out`, plus a `.txt` post caption beside each finished video.
- `check.png` frames showing the unsafe zones.

## Common problems

| Problem | Fix |
|---|---|
| "No Chrome found" | Install Google Chrome, or `export CHROME_PATH="/Applications/Brave Browser.app/Contents/MacOS/Brave Browser"` (Windows: `export CHROME_PATH="C:/Program Files/BraveSoftware/Brave-Browser/Application/brave.exe"`). |
| Chrome error about the profile | Close nothing; the script uses its own temporary profile. Run again; if it repeats, update Chrome. |
| SAFE-ZONE WARNING | Shorten the line, switch `--pos`, or pass a smaller `--size`. |
| Logo missing on the chip | Check the `logo` path in `style.json` (relative paths are read from the style file's folder). SVG and PNG both work. |
| Brand font not used | Set `font` in `style.json` to the font file's full path (the `brand-template` skill's `style_tool.py fonts` finds it). |
| Overlay shows for the wrong time | Times are seconds from the start of the input video. `END` can be `end`. |
| Video looks squashed | It is not squashed; it is scaled to fill and cropped to 9:16. Re-frame the source if the crop cuts the subject. |
