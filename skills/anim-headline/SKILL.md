---
name: anim-headline
description: Make a headline animation: a 9:16 insert clip for TikTok. A newspaper page lying on a desk pushes in to fill the frame, then one phrase of the headline gets a yellow highlighter sweep. 5 seconds. Asks only for the words it needs, renders locally for free and writes a sound-cue file. Use when someone says "make a headline animation", "newspaper headline", "highlight a headline", "news style hook", "/anim-headline".
---

# Headline animation

A newspaper page lying on a desk pushes in to fill the frame, then one phrase of the headline gets a yellow highlighter sweep. 5 seconds. 1080x1920, 30 fps, silent, ready to cut into a video as a hook or a beat. A thin
front door to the `motion-styles` skill, which holds the templates and the render script.

Never put a real newspaper's name in `--masthead` or dress up an invented claim as real news: the default masthead is made up, keep it that way or use the brand's name.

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
   - **headline**: The headline, 5 to 9 words (max 80 characters). Sounds like a real article headline, in the brand's voice.
   - **highlight**: The phrase to highlight. It must appear word for word in the headline. Usually the last 2 to 4 words, the payoff.
   - **kicker**: Optional. Section label above it, one or two words (Opinion, Explainer, Analysis). Default: Opinion.
   - **subhead**: Optional. One short line under the headline.
2. **Render** into `<Projects folder>/<YYYY-MM-DD>_<short-name>/`:
   ```bash
   python3 ~/.claude/skills/motion-styles/scripts/render_style.py headline \
     -o "<folder>/headline.mp4" \
     --headline "Nobody reads past the first line" --highlight "the first line" --kicker "Opinion"
   ```
   Every option: `python3 ~/.claude/skills/motion-styles/scripts/render_style.py --show headline`.
   Colours for this clip only: pass a colour variable from that list, such as `--accent "#2F6FED"`.
3. **Look before handing over.** Pull the last frame and read it:
   `ffmpeg -v error -sseof -0.3 -i "<folder>/headline.mp4" -frames:v 1 "<folder>/headline_end.png"`.
   Check the words, spelling and that nothing is cut off. Fix and re-render if needed.
4. **Sound (offer it).** Mix the suggested effects in with
   `python3 ~/.claude/skills/motion-styles/scripts/add_sfx.py "<folder>/headline.mp4" "<folder>/headline.cues.json"`
   (add `--allow-unverified` if the sounds have not been listened to yet).

## What you get

- `<folder>/headline.mp4`: the clip (silent audio track, so editors can add sound).
- `<folder>/headline.cues.json`: suggested sound effects and when they hit.
- `<folder>/headline_sfx.mp4` if sound was added.

## Common problems

| Problem | Fix |
|---|---|
| "is N characters; fits M at most" | Cut words; the limit keeps it readable on a phone. |
| The wrong words are highlighted | The highlight phrase must be copied exactly from the headline (capitals do not matter). |
| Anything about Node, Chrome or rendering | See "Common problems" in the `motion-styles` skill. |
