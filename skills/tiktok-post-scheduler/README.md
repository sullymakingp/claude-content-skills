# tiktok-post-scheduler: post or schedule in TikTok Studio

## The problem
Someone running more than one TikTok account (a personal page and a business page, say) has to post and schedule
videos through TikTok Studio by hand. Studio posts to whichever account the browser happens to be signed in to, so
it's easy to put a video on the wrong account, and posting is public and can't be undone.

## What it does
Claude uploads each finished video in the user's own Chrome, checks the account name in the preview before doing
anything else, pastes the caption that sits beside the video, adds any disclosure the account needs, and sets the
date and time. It stops and asks before pressing Post or Schedule, then confirms the post appears in the queue
before moving on. Each account's display name, caption rules and posting times are asked once and saved.

## Claude features it uses
- A Claude Code skill
- Claude in Chrome (browser tools) to work in TikTok Studio
- Account rules saved in the brand file the `brand-template` skill writes
