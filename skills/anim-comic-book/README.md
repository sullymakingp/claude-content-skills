# anim-comic-book

## The problem

An animated insert makes a short video feel produced, but building one by hand takes an hour.

## What it does

Makes a comic book animation: a 9:16 insert clip for TikTok. A comic page: a caption box, a burst panel where a huge sound word slams in on a starburst and the page shakes, then a speech bubble pops in and fills word by word. It asks only for the words it needs, renders for free on your own computer in your brand's colours, and writes a sound-cue file. It is one of 12 shortcut skills for the `motion-styles` engine.

## Claude features it uses

A Claude Code Skill (callable as a slash command) that hands the job to the `motion-styles` skill, which renders HyperFrames templates.
