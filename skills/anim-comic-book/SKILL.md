---
name: anim-comic-book
description: Make a comic book animation: a 9:16 insert clip for TikTok. A comic page: a caption box, a burst panel where a huge sound word slams in on a starburst and the page shakes, then a speech bubble pops in and fills word by word. 4.5 seconds. Asks only for the words it needs, renders locally for free and writes a sound-cue file. Use when someone says "make a comic book animation", "comic panel", "BOOM animation", "speech bubble animation", "/anim-comic-book".
---

# Comic book animation

A comic page: a caption box, a burst panel where a huge sound word slams in on a starburst and the page shakes, then a speech bubble pops in and fills word by word. 4.5 seconds. 1080x1920, 30 fps, silent, ready to cut into a video as a hook or a beat. A thin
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
   - **sfx_word**: The big sound word, max 8 characters ("Boom!", "Wait", "Pow!").
   - **bubble**: What the speech bubble says, max 44 characters.
   - **caption**: Optional. The caption box at the top ("Meanwhile...", "Day 3").
2. **Render** into `<Projects folder>/<YYYY-MM-DD>_<short-name>/`:
   ```bash
   python3 ~/.claude/skills/motion-styles/scripts/render_style.py comic-book \
     -o "<folder>/comic-book.mp4" \
     --sfx-word "Boom!" --bubble "Wait... it actually worked?" --caption "Meanwhile..."
   ```
   Every option: `python3 ~/.claude/skills/motion-styles/scripts/render_style.py --show comic-book`.
   Colours for this clip only: pass a colour variable from that list, such as `--accent "#2F6FED"`.
3. **Look before handing over.** Pull the last frame and read it:
   `ffmpeg -v error -sseof -0.3 -i "<folder>/comic-book.mp4" -frames:v 1 "<folder>/comic-book_end.png"`.
   Check the words, spelling and that nothing is cut off. Fix and re-render if needed.
4. **Sound (offer it).** Mix the suggested effects in with
   `python3 ~/.claude/skills/motion-styles/scripts/add_sfx.py "<folder>/comic-book.mp4" "<folder>/comic-book.cues.json"`
   (add `--allow-unverified` if the sounds have not been listened to yet).

## What you get

- `<folder>/comic-book.mp4`: the clip (silent audio track, so editors can add sound).
- `<folder>/comic-book.cues.json`: suggested sound effects and when they hit.
- `<folder>/comic-book_sfx.mp4` if sound was added.

## Common problems

| Problem | Fix |
|---|---|
| "is N characters; fits M at most" | Cut words; the limit keeps it readable on a phone. |
| The sound word is small | Long words shrink. Keep it to one short word. |
| Anything about Node, Chrome or rendering | See "Common problems" in the `motion-styles` skill. |
