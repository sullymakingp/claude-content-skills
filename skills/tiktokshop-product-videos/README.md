# TikTok Shop product videos

## The problem
An affiliate seller needs several fresh videos for every product, each with a voiceover, captions, the right price
and accurate product labels. Filming and editing each one by hand doesn't scale, and AI-generated product shots
often get the label text wrong, which misrepresents the product.

## What it does
It turns a product listing into finished videos. It gathers the brand's own description and photos, has the scripts
voiced, then builds each video from the user's real footage (preferred) or from AI hand-held shots generated to match
the real packaging. Every label is checked against the brand's photo, every claim against the brand's description,
and every video against TikTok Shop's rules before it is handed over for scheduling. A volume mode turns existing
clips into 10–25 videos in one pass.

## Claude features it uses
- A Claude Code skill that works with the scripts, policy and posting skills
- MCP connectors: ElevenLabs (voiceover and transcripts) and Higgsfield (AI images and clips)
- Brand rules read from a file the user fills in on first use
- ffmpeg and Python, run by Claude Code, for editing and checks
