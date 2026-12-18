---
name: anim-split-flap
description: Make a split-flap board animation: a 9:16 insert clip for TikTok. A departure-board sign whose flaps clatter through the letters and land on your words, then a caption fades in under it. 4.5 seconds. Asks only for the words it needs, renders locally for free and writes a sound-cue file. Use when someone says "make a split-flap animation", "departure board", "flip board", "airport board text", "/anim-split-flap".
---

# Split-flap board animation

A departure-board sign whose flaps clatter through the letters and land on your words, then a caption fades in under it. 4.5 seconds. 1080x1920, 30 fps, silent, ready to cut into a video as a hook or a beat. A thin
front door to the `motion-styles` skill, which holds the templates and the render script.

Letters, numbers and . , ' ! ? & - : % + $ # / work on the flaps; other characters show as blank.

## Before you start

1. Read `~/.claude/video-kit/settings.md`. If it is missing, say so and run the `video-kit-setup`
   skill first. Output goes in its Projects folder.
2. Read the brand template (path in settings) and write the words in its voice. The brand's
   colours and font come from `style.json` automatically.
3. Check that `~/.claude/skills/motion-styles/scripts/render_style.py` exists (if not, the
   `motion-styles` skill is missing: reinstall the kit), and the tools that skill needs: Node.js 22+
   (`node --version`) and ffmpeg. Name what is missing and stop.

Free: rendering happens on this computer. No credits are spent.

On Windows (Git Bash), type `python` instead of `python3` in the commands below.

## Steps

1. **Ask only for these** (skip anything the user already gave; offer a draft in the brand's voice
   if they want help):
   - **line1, line2**: The board text, max 10 characters per line, capitals ("NEXT STOP", "DAY 30").
   - **line3**: Optional third line.
   - **header**: Optional. Small label on the board ("Now arriving", "Departures").
   - **caption**: Optional. One line under the board (blank hides it).
2. **Render** into `<Projects folder>/<YYYY-MM-DD>_<short-name>/`:
   ```bash
   python3 ~/.claude/skills/motion-styles/scripts/render_style.py split-flap \
     -o "<folder>/split-flap.mp4" \
     --line1 "NEXT STOP" --line2 "DAY 30" --caption "The streak most people never reach"
   ```
   Every option: `python3 ~/.claude/skills/motion-styles/scripts/render_style.py --show split-flap`.
   Colours for this clip only: pass a colour variable from that list, such as `--accent "#2F6FED"`.
3. **Look before handing over.** Pull the last frame and read it:
   `ffmpeg -v error -sseof -0.3 -i "<folder>/split-flap.mp4" -frames:v 1 "<folder>/split-flap_end.png"`.
   Check the words, spelling and that nothing is cut off. Fix and re-render if needed.
4. **Sound (offer it).** Mix the suggested effects in with
   `python3 ~/.claude/skills/motion-styles/scripts/add_sfx.py "<folder>/split-flap.mp4" "<folder>/split-flap.cues.json"`
   (add `--allow-unverified` if the sounds have not been listened to yet).

## What you get

- `<folder>/split-flap.mp4`: the clip (silent audio track, so editors can add sound).
- `<folder>/split-flap.cues.json`: suggested sound effects and when they hit.
- `<folder>/split-flap_sfx.mp4` if sound was added.

## Common problems

| Problem | Fix |
|---|---|
| "is N characters; fits M at most" | Cut words; the limit keeps it readable on a phone. |
| A line is refused as too long | Ten characters per line, spaces included. Split it across line2 or line3. |
| Anything about Node, Chrome or rendering | See "Common problems" in the `motion-styles` skill. |
