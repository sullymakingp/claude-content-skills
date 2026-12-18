---
name: anim-ascii
description: Make an ASCII art animation: a 9:16 insert clip for TikTok. A terminal: a command types itself, then your word appears as big ASCII art, decoding left to right out of scrambled characters, and a caption types underneath. 4.5 seconds. Asks only for the words it needs, renders locally for free and writes a sound-cue file. Use when someone says "make an ASCII animation", "terminal animation", "hacker text", "ASCII art title", "/anim-ascii".
---

# ASCII art animation

A terminal: a command types itself, then your word appears as big ASCII art, decoding left to right out of scrambled characters, and a caption types underneath. 4.5 seconds. 1080x1920, 30 fps, silent, ready to cut into a video as a hook or a beat. A thin
front door to the `motion-styles` skill, which holds the templates and the render script.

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
   - **word**: 1 or 2 short words, max 8 characters in all ("SHIP IT", "V2"). Two words go on two lines.
   - **prompt**: Optional. The command typed at the top.
   - **caption**: Optional. The line typed under the art, max 34 characters.
2. **Render** into `<Projects folder>/<YYYY-MM-DD>_<short-name>/`:
   ```bash
   python3 ~/.claude/skills/motion-styles/scripts/render_style.py ascii \
     -o "<folder>/ascii.mp4" \
     --word "SHIP IT" --prompt "render --style ascii" --caption "done is better than perfect"
   ```
   Every option: `python3 ~/.claude/skills/motion-styles/scripts/render_style.py --show ascii`.
   Colours for this clip only: pass a colour variable from that list, such as `--accent "#2F6FED"`.
3. **Look before handing over.** Pull the last frame and read it:
   `ffmpeg -v error -sseof -0.3 -i "<folder>/ascii.mp4" -frames:v 1 "<folder>/ascii_end.png"`.
   Check the words, spelling and that nothing is cut off. Fix and re-render if needed.
4. **Sound (offer it).** Mix the suggested effects in with
   `python3 ~/.claude/skills/motion-styles/scripts/add_sfx.py "<folder>/ascii.mp4" "<folder>/ascii.cues.json"`
   (add `--allow-unverified` if the sounds have not been listened to yet).

## What you get

- `<folder>/ascii.mp4`: the clip (silent audio track, so editors can add sound).
- `<folder>/ascii.cues.json`: suggested sound effects and when they hit.
- `<folder>/ascii_sfx.mp4` if sound was added.

## Common problems

| Problem | Fix |
|---|---|
| "is N characters; fits M at most" | Cut words; the limit keeps it readable on a phone. |
| The art is hard to read | Fewer, wider letters read best. Keep the word to 2 to 6 letters. |
| Anything about Node, Chrome or rendering | See "Common problems" in the `motion-styles` skill. |
