# TikTok Shop playbook

## The problem
Selling products through TikTok Shop videos means doing a dozen jobs in the right order: sorting footage, checking
product facts, writing scripts, recording a voiceover, editing, checking quality and policy, and scheduling posts.
Skip a step and a video gets rejected, or TikTok removes its product links. Doing all of it by hand for 25 posts a
day is not possible for one person.

## What it does
It is the master checklist Claude follows for a batch of videos, from raw phone clips to scheduled posts. Each step
says which specialist skill to open and why the rule exists, learned from a few hundred real posts. On first use it
asks a short set of questions about your brand (account name, voice, what may be shown, claims, posting times) and
saves the answers, so every later batch follows your rules. It includes a quality-check script that measures blur,
caption placement, loudness and still-frame content before anything is posted.

## Claude features it uses
- A Claude Code skill that links to other skills in the set
- A subagent (the video reviewer) that checks finished videos with fresh eyes
- MCP connectors: ElevenLabs for voiceovers, Claude in Chrome for TikTok Studio
- Python scripts that Claude Code runs to measure each video
