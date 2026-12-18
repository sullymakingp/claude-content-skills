---
name: anim-blueprint
description: Make a blueprint animation: a 9:16 insert clip for TikTok. Blueprint paper: the title types on, an isometric technical drawing draws itself line by line, then three numbered callouts point at its parts with a legend underneath. 5 seconds. Asks only for the words it needs, renders locally for free and writes a sound-cue file. Use when someone says "make a blueprint animation", "technical drawing animation", "anatomy of animation", "3-part framework animation", "/anim-blueprint".
---

# Blueprint animation

Blueprint paper: the title types on, an isometric technical drawing draws itself line by line, then three numbered callouts point at its parts with a legend underneath. 5 seconds. 1080x1920, 30 fps, silent, ready to cut into a video as a hook or a beat. A thin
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
   - **title**: The drawing title, max 30 characters ("Anatomy of a habit").
   - **label1, label2, label3**: The three parts, 1 to 3 words each.
   - **note**: Optional. A small line under the title.
2. **Render** into `<Projects folder>/<YYYY-MM-DD>_<short-name>/`:
   ```bash
   python3 ~/.claude/skills/motion-styles/scripts/render_style.py blueprint \
     -o "<folder>/blueprint.mp4" \
     --title "Anatomy of a habit" --label1 "Cue" --label2 "Routine" --label3 "Reward"
   ```
   Every option: `python3 ~/.claude/skills/motion-styles/scripts/render_style.py --show blueprint`.
   Colours for this clip only: pass a colour variable from that list, such as `--accent "#2F6FED"`.
3. **Look before handing over.** Pull the last frame and read it:
   `ffmpeg -v error -sseof -0.3 -i "<folder>/blueprint.mp4" -frames:v 1 "<folder>/blueprint_end.png"`.
   Check the words, spelling and that nothing is cut off. Fix and re-render if needed.
4. **Sound (offer it).** Mix the suggested effects in with
   `python3 ~/.claude/skills/motion-styles/scripts/add_sfx.py "<folder>/blueprint.mp4" "<folder>/blueprint.cues.json"`
   (add `--allow-unverified` if the sounds have not been listened to yet).

## What you get

- `<folder>/blueprint.mp4`: the clip (silent audio track, so editors can add sound).
- `<folder>/blueprint.cues.json`: suggested sound effects and when they hit.
- `<folder>/blueprint_sfx.mp4` if sound was added.

## Common problems

| Problem | Fix |
|---|---|
| "is N characters; fits M at most" | Cut words; the limit keeps it readable on a phone. |
| Labels look small | Long labels shrink to fit. Keep each to 1 or 2 words. |
| Anything about Node, Chrome or rendering | See "Common problems" in the `motion-styles` skill. |
