# batch-filming-cutter

## The problem

Filming one video at a time is slow; batch filming leaves you with long takes to chop up by hand.

## What it does

You film three takes (hooks, middles, calls to action) and say "Hook one", "Hook two" before each attempt. It transcribes the takes, finds the spoken labels, trims each attempt and builds every hook x middle x call-to-action combination as a finished vertical video.

## Claude features it uses

A Claude Code Skill with Python scripts for word-timed transcription and ffmpeg cutting.

How to run it: install the folder into `~/.claude/skills/` and ask Claude in Claude Code. The full instructions Claude follows are in `SKILL.md`.
