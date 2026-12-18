---
name: stock-footage-finder
description: Find free stock video clips on Pexels to fill gaps in a 9:16 edit (b-roll, hooks, scene-setters), list candidates with length, size and orientation, download the chosen ones in portrait 1080x1920, and log every clip's source in a credits file. Uses the official Pexels API (free key) or, without a key, a browser search plus the public file link. Use when someone says "find stock footage", "get some b-roll", "Pexels clips", "I need a shot of...", "fill this gap with stock", "find a clip of someone typing at night", or an edit is missing a scene.
---

# Stock footage finder

Free clips from Pexels for the gaps in an edit. Portrait first, every clip credited.

## Before you start

1. Read `~/.claude/video-kit/settings.md`. If it is missing, say so and run the `video-kit-setup` skill first.
2. Read the brand template (path in settings) for the look the brand wants (people or no people,
   colour, mood). Stock that clashes with the brand is worse than no stock.
3. Check the tools: `python3`, `curl`, `ffmpeg` (for contact sheets and checks). Check whether
   `PEXELS_API_KEY` is set in the environment or in `~/.claude/video-kit/.env` (never print it).
   - Key set: use the **API route** (preferred).
   - No key: suggest getting one (free, two minutes, https://www.pexels.com/api/ ; add
     `PEXELS_API_KEY=...` to `~/.claude/video-kit/.env`). If the user would rather not, use the
     **browser route**.

## Rules

- **Licence.** Pexels clips are free to use and edit, for commercial use too, with no credit required.
  Not allowed: selling or redistributing unaltered clips, implying that people in a clip endorse the
  brand or product, and showing identifiable people in an offensive or misleading way. Details in
  `references/LICENCE.md`. When a clip shows a recognisable person next to a product claim, say so and
  suggest a clip where the person is not identifiable.
- **Credit.** Log every downloaded clip in `stock/CREDITS.md` (the script does it). Crediting the creator
  in the post is appreciated, not required; offer the credit line to the user.
- **Never get around bot checks.** If Pexels shows a CAPTCHA, a "verify you are human" page, or blocks
  the download, stop. Do not retry with other headers, other tools or proxies. Suggest the API key.
- **Portrait for 9:16.** Search with orientation portrait. A landscape clip cropped to 9:16 keeps only
  the middle third; use one only if the subject is centred, and say so.
- **Respect the API limits**: 200 requests an hour, 20,000 a month. Do not loop searches.
- Downloads go into the job folder only. Never post anything.

## Workflow

Script: `scripts/pexels.py` (run with `python3`; on Windows, `python`). Job folder: a dated folder inside the Projects folder
from settings, for example `<Projects folder>/2026-11-06_northwind-promo/`. Clips land in `<job>/stock/`.

1. **Describe the gap.** What must the shot show, for how long, and what is the voiceover or caption at
   that moment? Turn it into 2 or 3 short, concrete search phrases ("woman typing laptop night",
   "hands packing parcel", "city street rain"). Concrete nouns and actions beat moods.

### API route (preferred)

2. `pexels.py search "hands packing parcel" --job JOB --sheet --min-duration 5`
   Prints candidates (id, length, best portrait file size, fps, creator) and saves a contact sheet
   `stock/sheet_<query>.jpg`. Look at the sheet. Pick 2 to 4 that match the brand and have room for
   text in the top or lower-middle area. Add `--sizes` to see file sizes in MB.
3. Show the user the picks (sheet plus one line each) and agree which to download.
4. `pexels.py download 6189267 7480852 --job JOB`
   Gets the portrait file closest to 1080x1920 for each id, saves `stock/pexels_<id>.mp4`, and adds a
   row to `stock/CREDITS.md` (creator, Pexels page, file link, date).

### Browser route (no key)

2. With the browser tool, open `https://www.pexels.com/search/videos/<query>/?orientation=portrait`
   (spaces as `%20`). Plain `curl` to www.pexels.com is usually refused, so use the browser.
3. Read the result links and thumbnails from the page. Thumbnails are on `images.pexels.com`. Open a
   promising clip's page and find the file links in its HTML; they look like
   `https://videos.pexels.com/video-files/<id>/<id>-hd_1080_1920_<fps>fps.mp4`. Note the creator's name.
4. If a bot check or CAPTCHA appears at any point: stop and suggest the API key. Do not solve it.
5. Agree the picks with the user, then for each:
   `pexels.py download-url --job JOB --url <file link> --page <clip page> --author "<creator>"`
   This downloads it and logs the credit.

### Then

6. Check each clip: `ffprobe` for size and length, and a frame grab to confirm it looks like the
   thumbnail. Trim and crop happen in the edit (other kit skills take `stock/pexels_<id>.mp4` directly).
7. Tell the user what was downloaded, where, and the credit line: "Stock footage from Pexels" (plus
   creators' names if they want to credit them).

## Gotchas

- Clips shorter than the gap get slowed down in the edit; more than about 1.5x slower looks wrong.
  Search with `--min-duration` set to the gap length plus 2 seconds.
- Start a few seconds in: many stock clips have a slow first second.
- Avoid clips with visible logos, readable screens or brand names.
- Pick clips with a similar colour and light across one video, or grade them to match.
- The same popular clips appear in many ads. Go to `--page 2` or `3` for less-used ones.

## What you get

In `<job>/stock/`:
- `pexels_<id>.mp4`: the downloaded clips (portrait, about 1080x1920 where available).
- `CREDITS.md` and `credits.json`: every clip's creator, Pexels page, download link and date.
- `candidates.json` and `sheet_<query>.jpg`: what was searched and seen (API route).

## Common problems

| Problem | Fix |
|---|---|
| "PEXELS_API_KEY is not set" | Free key at https://www.pexels.com/api/ , add it to `~/.claude/video-kit/.env`, or use the browser route. |
| 401/403 from the API | Key copied wrong. Copy it again from your Pexels API page. |
| 429 rate limit | Wait an hour. Reuse `candidates.json` instead of searching again. |
| No portrait results | Try simpler words, or `--orientation landscape` and crop (subject must be centred). |
| Download blocked in the browser route | Stop. Use the API route. Do not work around it. |
| Clip looks soft | It was a 720p file. Pick another clip, or pass `--width 2160 --height 3840` for 4K where offered. |
