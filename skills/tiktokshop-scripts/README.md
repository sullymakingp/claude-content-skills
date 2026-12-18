# TikTok Shop scripts

## The problem
Most product videos open by listing what's in the box, and viewers scroll past. The ones that sell open on a moment
the viewer recognises (cold hands on the walk to work, a long gift list and a small budget), then show the product
as the answer. Writing that well, six times per product, while staying inside what the brand is allowed to claim,
takes time and judgement.

## What it does
It writes the voiceover scripts and opening shots for each batch of videos. Scripts rotate across three styles
(price-led, emotion-led and a blend of the two) so results can be compared, and each follows a tested structure:
the problem, the feeling, the product as the fix, the price, a soft close. Every script must pass a set of checks
before it is recorded, including a "swap test" and the brand's truth rules. It also keeps a bank of proven hooks and
breaks down successful videos the user sends into new patterns.

## Claude features it uses
- A Claude Code skill with reference files (hook bank, opening-shot menu)
- Brand rules read from a file the user fills in on first use
- MCP connector: ElevenLabs, for transcribing reference videos
