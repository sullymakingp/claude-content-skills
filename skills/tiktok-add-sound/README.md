# tiktok-add-sound: add a sound in TikTok Studio

## The problem
Voiceover videos often sound better with quiet music underneath, and TikTok's own sound library is the safe place to
get it. But TikTok Studio's volume control is easy to misread: "0 dB" means the track at full strength, so a setting
that looks quiet can drown the voice, and a setting that looks sensible can make the music disappear.

## What it does
Claude uploads each video in the user's own Chrome, adds the chosen sound in Studio's Sounds editor, sets the volume
and fades, then reopens the editor to check the settings really stuck before captioning and scheduling. On first use
it asks which sound and volume to use, has the user listen to the first video, and saves the setting they approve so
later batches match. It also handles the "Your brand" disclosure for posts about the user's own business, and stops
for the user's go-ahead before anything is scheduled.

## Claude features it uses
- A Claude Code skill built on the `tiktok-post-scheduler` skill
- Claude in Chrome (browser tools) to work in TikTok Studio's editor
- Settings saved in the brand file the `brand-template` skill writes
