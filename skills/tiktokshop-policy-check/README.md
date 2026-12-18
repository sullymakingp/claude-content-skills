# TikTok Shop policy check

## The problem
TikTok Shop removes the product links from videos that break its content rules, which means the video can no longer
sell anything. Repeat problems put the whole shop account at risk. One rule that catches people out: videos built
from product photos with slow zooms count as "still-frame content", even when they look like video.

## What it does
It holds the policy rules learned from real violation notices, and the check that stops each one happening again.
Before a batch is scheduled it measures how much of each video is real moving footage and flags anything that needs
a closer look. When a notice arrives, it works out what caused it, audits every post still in the queue for the same
problem, shows the user what's at risk, and writes the lesson into the brand's rules so later batches avoid it.

## Claude features it uses
- A Claude Code skill that turns each violation into a written rule and a check
- A Python script that Claude Code runs to measure motion in each video
- Claude in Chrome, to audit and (with the user's yes) remove scheduled posts in TikTok Studio
- The video reviewer subagent, which treats still-frame content as a must-fix
