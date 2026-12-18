# anim-ascii

## The problem

An animated insert makes a short video feel produced, but building one by hand takes an hour.

## What it does

Makes an ASCII art animation: a 9:16 insert clip for TikTok. A terminal: a command types itself, then your word appears as big ASCII art, decoding left to right out of scrambled characters, and a caption types underneath. It asks only for the words it needs, renders for free on your own computer in your brand's colours, and writes a sound-cue file. It is one of 12 shortcut skills for the `motion-styles` engine.

## Claude features it uses

A Claude Code Skill (callable as a slash command) that hands the job to the `motion-styles` skill, which renders HyperFrames templates.
