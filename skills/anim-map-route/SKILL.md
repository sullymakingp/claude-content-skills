---
name: anim-map-route
description: Make a map route animation: a 9:16 insert clip for TikTok. An illustrated map of a made-up town: a route draws from start to end while a pin travels along it, the camera pulls out and the destination label pops. 5 seconds. Asks only for the words it needs, renders locally for free and writes a sound-cue file. Use when someone says "make a map route animation", "route on a map", "journey animation", "from A to B animation", "/anim-map-route".
---

# Map route animation

An illustrated map of a made-up town: a route draws from start to end while a pin travels along it, the camera pulls out and the destination label pops. 5 seconds. 1080x1920, 30 fps, silent, ready to cut into a video as a hook or a beat. A thin
front door to the `motion-styles` skill, which holds the templates and the render script.

The map is illustrative, not a real place, and says so in small print. For a real city or a real route use real map footage instead.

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
   - **from, to**: Start and end names, short (max 20 characters each).
   - **title**: The card at the top ("The long way round").
   - **detail**: Optional. A small line on the card, such as time or distance.
2. **Render** into `<Projects folder>/<YYYY-MM-DD>_<short-name>/`:
   ```bash
   python3 ~/.claude/skills/motion-styles/scripts/render_style.py map-route \
     -o "<folder>/map-route.mp4" \
     --from "Home" --to "The studio" --title "The long way round" --detail "18 min walk"
   ```
   Every option: `python3 ~/.claude/skills/motion-styles/scripts/render_style.py --show map-route`.
   Colours for this clip only: pass a colour variable from that list, such as `--accent "#2F6FED"`.
3. **Look before handing over.** Pull the last frame and read it:
   `ffmpeg -v error -sseof -0.3 -i "<folder>/map-route.mp4" -frames:v 1 "<folder>/map-route_end.png"`.
   Check the words, spelling and that nothing is cut off. Fix and re-render if needed.
4. **Sound (offer it).** Mix the suggested effects in with
   `python3 ~/.claude/skills/motion-styles/scripts/add_sfx.py "<folder>/map-route.mp4" "<folder>/map-route.cues.json"`
   (add `--allow-unverified` if the sounds have not been listened to yet).

## What you get

- `<folder>/map-route.mp4`: the clip (silent audio track, so editors can add sound).
- `<folder>/map-route.cues.json`: suggested sound effects and when they hit.
- `<folder>/map-route_sfx.mp4` if sound was added.

## Common problems

| Problem | Fix |
|---|---|
| "is N characters; fits M at most" | Cut words; the limit keeps it readable on a phone. |
| Someone wants their real street | This style draws a made-up town. Use screen recordings of a real map app for real places. |
| Anything about Node, Chrome or rendering | See "Common problems" in the `motion-styles` skill. |
