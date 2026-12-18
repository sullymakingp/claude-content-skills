---
name: anim-stat-chart
description: Make a stat chart animation: a 9:16 insert clip for TikTok. A big number counts up while a line chart draws in underneath it; a chip with the final value pops on the last point. 5 seconds. Asks only for the words it needs, renders locally for free and writes a sound-cue file. Use when someone says "make a stat animation", "animate this number", "count-up stat", "stat with a chart", "growth chart animation", "/anim-stat-chart".
---

# Stat chart animation

A big number counts up while a line chart draws in underneath it; a chip with the final value pops on the last point. 5 seconds. 1080x1920, 30 fps, silent, ready to cut into a video as a hook or a beat. A thin
front door to the `motion-styles` skill, which holds the templates and the render script.

Never invent a statistic. If the user has no real number, ask for one or say it must be labelled as an example.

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
   - **value**: The number, as it should read (48, 2.5, 12,000). Max 9 characters.
   - **prefix / suffix**: What goes before or after it: +, $, %, x, k, h. Pass `--prefix ""` for none (the default prefix is +).
   - **label**: What the number is, a few words ("More saves per post").
   - **sublabel**: Optional. A small line under the number ("after eight weeks").
   - **points**: Optional. 4 to 12 chart values, comma separated, oldest first. Only real data; otherwise keep the example shape and the "Example data" source line.
   - **x_start / x_end / source**: Optional. Chart start and end labels, and the source line (blank hides it).
2. **Render** into `<Projects folder>/<YYYY-MM-DD>_<short-name>/`:
   ```bash
   python3 ~/.claude/skills/motion-styles/scripts/render_style.py stat-chart \
     -o "<folder>/stat-chart.mp4" \
     --value 312 --prefix + --suffix % --label "More saves per post" --sublabel "after eight weeks" --points "4,5,5,7,9,8,12,16"
   ```
   Every option: `python3 ~/.claude/skills/motion-styles/scripts/render_style.py --show stat-chart`.
   Colours for this clip only: pass a colour variable from that list, such as `--accent "#2F6FED"`.
3. **Look before handing over.** Pull the last frame and read it:
   `ffmpeg -v error -sseof -0.3 -i "<folder>/stat-chart.mp4" -frames:v 1 "<folder>/stat-chart_end.png"`.
   Check the words, spelling and that nothing is cut off. Fix and re-render if needed.
4. **Sound (offer it).** Mix the suggested effects in with
   `python3 ~/.claude/skills/motion-styles/scripts/add_sfx.py "<folder>/stat-chart.mp4" "<folder>/stat-chart.cues.json"`
   (add `--allow-unverified` if the sounds have not been listened to yet).

## What you get

- `<folder>/stat-chart.mp4`: the clip (silent audio track, so editors can add sound).
- `<folder>/stat-chart.cues.json`: suggested sound effects and when they hit.
- `<folder>/stat-chart_sfx.mp4` if sound was added.

## Common problems

| Problem | Fix |
|---|---|
| "is N characters; fits M at most" | Cut words; the limit keeps it readable on a phone. |
| The chart goes down but the number is positive | That is fine: the number and the chart are separate. For a fall, use a minus prefix or a word like "fewer" in the label. |
| Anything about Node, Chrome or rendering | See "Common problems" in the `motion-styles` skill. |
