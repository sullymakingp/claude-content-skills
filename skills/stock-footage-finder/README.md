# stock-footage-finder

## The problem

Edits often miss one shot, and searching stock sites, picking portrait files and recording credits is fiddly.

## What it does

Searches free Pexels footage for the gap, lists candidates with length and orientation, downloads the chosen clips in 1080x1920, and logs each clip's source in a credits file.

## Claude features it uses

A Claude Code Skill with a script for the Pexels API (free key), or a browser search when there is no key.

How to run it: install the folder into `~/.claude/skills/` and ask Claude in Claude Code. The full instructions Claude follows are in `SKILL.md`.
