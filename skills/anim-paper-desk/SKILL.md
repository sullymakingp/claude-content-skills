---
name: anim-paper-desk
description: Make a paper desk animation: a 9:16 insert clip for TikTok. A green cutting mat: a printed bar chart is taped down, a handwritten note slides in and writes itself, a sticky note saying "THE HOOK" slaps on, and a red marker circles one line. 5.5 seconds. Asks only for the words it needs, renders locally for free and writes a sound-cue file. Use when someone says "make a paper desk animation", "sticky note animation", "handwritten notes animation", "planning desk", "the hook sticky note", "/anim-paper-desk".
---

# Paper desk animation

A green cutting mat: a printed bar chart is taped down, a handwritten note slides in and writes itself, a sticky note saying "THE HOOK" slaps on, and a red marker circles one line. 5.5 seconds. 1080x1920, 30 fps, silent, ready to cut into a video as a hook or a beat. A thin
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
   - **sticky**: Sticky note text, 1 to 3 short words. Default: THE HOOK.
   - **note1, note2, note3**: Three short handwritten lines (max 26 characters each). note2 gets circled, so make it the key point. note3 is optional.
   - **chart_title**: Optional. The printed chart's title.
   - **points**: Optional. 3 to 9 bar values, comma separated; the last bar is red.
2. **Render** into `<Projects folder>/<YYYY-MM-DD>_<short-name>/`:
   ```bash
   python3 ~/.claude/skills/motion-styles/scripts/render_style.py paper-desk \
     -o "<folder>/paper-desk.mp4" \
     --sticky "THE HOOK" --note1 "First 2 seconds:" --note2 "show the result" --note3 "then explain it"
   ```
   Every option: `python3 ~/.claude/skills/motion-styles/scripts/render_style.py --show paper-desk`.
   Colours for this clip only: pass a colour variable from that list, such as `--accent "#2F6FED"`.
3. **Look before handing over.** Pull the last frame and read it:
   `ffmpeg -v error -sseof -0.3 -i "<folder>/paper-desk.mp4" -frames:v 1 "<folder>/paper-desk_end.png"`.
   Check the words, spelling and that nothing is cut off. Fix and re-render if needed.
4. **Sound (offer it).** Mix the suggested effects in with
   `python3 ~/.claude/skills/motion-styles/scripts/add_sfx.py "<folder>/paper-desk.mp4" "<folder>/paper-desk.cues.json"`
   (add `--allow-unverified` if the sounds have not been listened to yet).

## What you get

- `<folder>/paper-desk.mp4`: the clip (silent audio track, so editors can add sound).
- `<folder>/paper-desk.cues.json`: suggested sound effects and when they hit.
- `<folder>/paper-desk_sfx.mp4` if sound was added.

## Common problems

| Problem | Fix |
|---|---|
| "is N characters; fits M at most" | Cut words; the limit keeps it readable on a phone. |
| The handwriting looks like a plain font | It uses handwriting fonts already on the computer (Noteworthy or Marker Felt on a Mac, Segoe Print or Ink Free on Windows). |
| Anything about Node, Chrome or rendering | See "Common problems" in the `motion-styles` skill. |
