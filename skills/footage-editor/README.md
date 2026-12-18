# footage-editor

## The problem

Raw clips need the same jobs every time (trim, join, reframe to 9:16, grade, add voiceover or music), and ffmpeg's defaults get them subtly wrong.

## What it does

Turns footage you already have into ready-to-post videos in two modes: short ad creatives (6 to 15 seconds) and voiceover-led montages (30 seconds to 3 minutes). Recipes cover frame-accurate cuts, HDR phone footage, captions and loudness.

## Claude features it uses

A Claude Code Skill with reference recipes Claude follows when it runs ffmpeg.

How to run it: install the folder into `~/.claude/skills/` and ask Claude in Claude Code. The full instructions Claude follows are in `SKILL.md`.
