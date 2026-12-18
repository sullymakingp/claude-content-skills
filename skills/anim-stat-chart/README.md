# anim-stat-chart

## The problem

An animated insert makes a short video feel produced, but building one by hand takes an hour.

## What it does

Makes a stat chart animation: a 9:16 insert clip for TikTok. A big number counts up while a line chart draws in underneath it; a chip with the final value pops on the last point. It asks only for the words it needs, renders for free on your own computer in your brand's colours, and writes a sound-cue file. It is one of 12 shortcut skills for the `motion-styles` engine.

## Claude features it uses

A Claude Code Skill (callable as a slash command) that hands the job to the `motion-styles` skill, which renders HyperFrames templates.
