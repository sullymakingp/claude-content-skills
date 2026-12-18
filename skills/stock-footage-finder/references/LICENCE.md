# Pexels licence and API rules, in plain English

Always check the current wording at https://www.pexels.com/license/ and
https://www.pexels.com/api/documentation/ ; Pexels can change it. Summary as used by this skill:

## You can

- Use clips for free, in personal and commercial videos, including ads.
- Edit them: trim, crop, colour grade, add text, combine with other footage.
- Use them without crediting anyone. Credit is appreciated.

## You can't

- Sell or redistribute unaltered copies (for example uploading the raw clip to another stock site,
  or selling it as a template on its own).
- Imply that identifiable people in a clip endorse your product, brand or message.
- Show identifiable people in a way that is offensive, misleading or harmful (for example as "before"
  in a health claim, or as a fake customer review).
- Use a clip's trademarks, logos or brands as if they were yours.

## API rules (when you use a key)

- Show a link back to Pexels where you use the content, and credit creators when you can. In a video
  workflow the `CREDITS.md` file keeps that record; a caption credit like
  "Stock footage from Pexels" (and the creator's name if you like) covers it in posts.
- Do not copy or replicate Pexels' core service (no building a rival stock library from the API).
- Rate limits: 200 requests an hour and 20,000 a month by default.
- Keep your key private. It lives in `~/.claude/video-kit/.env`, never in scripts or output files.

## Credit line examples

- Short, for a post caption: `Stock footage: Pexels`
- With creators: `Stock footage from Pexels (Jane Doe, Sam Lee)`
