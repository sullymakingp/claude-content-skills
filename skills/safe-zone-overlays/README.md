# safe-zone-overlays

## The problem

Text that looks fine on a laptop ends up hidden under TikTok's buttons and caption on a phone.

## What it does

Makes captions, titles, footnotes and end cards that sit clear of the app's interface, burns them on at set times, and draws the covered areas over a real frame so you can check before posting.

## Claude features it uses

A Claude Code Skill with a Python script that uses headless Chrome to draw text and ffmpeg to burn it in.

How to run it: install the folder into `~/.claude/skills/` and ask Claude in Claude Code. The full instructions Claude follows are in `SKILL.md`.
