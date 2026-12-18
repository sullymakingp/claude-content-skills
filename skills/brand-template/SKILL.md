---
name: brand-template
description: Interview the user about their brand and write their brand template (voice, facts never to get wrong, on-screen text, colours, font, look, footage rules, sound, posting) to ~/.claude/video-kit/brand.md, plus a style.json beside it that sets the colours, font and caption look of every video the kit makes. Every other kit skill reads these before writing captions, scripts or on-screen text. Use when the user says "set up my brand", "make my brand template", "change my brand colours", "update my font", "my captions should look like...", "add this to my brand rules", "never say X in my videos", or when another kit skill finds no brand template. Also use to read the brand template back to the user or update one section.
---

# Brand template

Writes the one file every kit skill checks before it writes a caption, a script or a word on
screen, so videos come out in the user's own voice and look. It has two halves:

- `brand.md`: the brand in plain words. Read by Claude before any content task.
- `style.json`: colours, font and caption look, in a form the animation code reads
  (`voice-note-to-video`'s `animkit.py`). Format: `references/style-json.md`.

Both live together, by default in `~/.claude/video-kit/`. The user's latest message always beats
the template; the template beats older notes.

## Before you start

1. Read `~/.claude/video-kit/settings.md`. If it is missing, say so and run the `video-kit-setup`
   skill first. Use its **Brand template** path (default `~/.claude/video-kit/brand.md`);
   `style.json` goes in the same folder.
2. If a brand template already exists there, read it in full. Ask whether to **update a section**
   or **start again**. Updating is the default; never overwrite a filled template without a yes.
   Before rewriting it, copy it to `brand_<YYYY-MM-DD>.md` in the same folder.
3. Check python3 with Pillow (`python3 -c "import PIL"`). Only the font finder and the checks
   need it; the interview works without it. On Windows (Git Bash) type `python` instead of
   `python3`, and open files with `start "" <file>` instead of `open <file>`.

## The interview

Use the blank in `references/brand-template-blank.md` as the shape. Ask in small groups of two
or three questions, in plain words, and offer examples so the user can say "like that". Most
users are creators, not marketers. Skip what doesn't apply (a personal account has no prices).

**First, collect what already exists.** Ask for any of: their website or shop link, a few posts
or videos they're proud of (and ones they hated), an existing brand guide, their bio. Read what
they give you and pre-fill answers, marking each *(guess)*. Then ask only what's left. This
halves the interview.

Then go section by section:

1. **The brand in one minute.** What do you make or sell, who is it for, what should a viewer
   feel, why you over others, which creators or brands you'd like to feel like (and not like),
   and exactly how the name is written.
2. **Facts never to get wrong.** Product names, prices, materials, timings, anything legal. Then
   the **Never say** list: claims they can't back, words a regulator or the platform would object
   to (health, money and results claims especially), competitors, private people. Ask how they
   disclose paid partners or their own business in captions.
3. **Voice.** Read one of their captions back and ask what's right and wrong with it. Get: tone,
   words they use and never use, UK or US spelling, emoji and hashtag rules, how captions end.
   Ask which names or words get misheard by transcription (brand names, product names, slang):
   these go in `spellings`.
4. **On-screen text and font.** Do they have a brand font? Find the file with
   `python3 ~/.claude/skills/brand-template/scripts/style_tool.py fonts "<name>"`. If it isn't
   installed, they install it first (free fonts: fonts.google.com; double-click the file, then
   Install). No font? Suggest two or three heavy, readable options that suit the brand (for example
   a bold sans such as Inter, Poppins or Archivo Black from Google Fonts) and let them pick. Then
   caption style: show both styles (word on a coloured box, or word turns colour) and ask; all caps
   or not.
5. **Colours.** Ask for hex codes if they have them. If not, take them from their logo, website or
   a screenshot they share (read the image and pick the values), and confirm. You need the six roles
   in `references/style-json.md`: accent, accent dark, highlight, light, text, outline. Fill the
   ones they don't care about from the accent (a deep shade for accent dark, a lighter tint for
   highlight, an off-white for light, white text, near-black outline).
6. **Look.** Colour grade (natural, warm, bright, moody), backdrops, how the product must look,
   people and privacy rules (faces, children, other people's permission).
7. **Animation and motion.** Snappy or calm, how often a graphic appears, moves they like or hate
   (emoji stickers, stamps, boards), how videos end.
8. **Footage.** Where their footage lives (the Footage folder in settings), anything that must
   never be used (clips, people, places, other brands, private documents), whether stock footage
   and AI images or video are allowed.
9. **Sound.** Own voice or cloned voice, music source (must be licensed for their use), sound
   effects yes or no.
10. **What works.** Their best and worst posts and any numbers they know.
11. **Posting.** Platforms, times, who approves before anything goes out.

Don't invent facts. Anything the user hasn't confirmed stays marked *(guess)* and goes in the
"Still to fill in" list at the end.

## Write the files

1. **brand.md** at the Brand template path: the blank's sections filled in, in the user's words
   where possible, short and scannable (tables and bullets, not essays). Put the date at the top.
   End with "Still to fill in": the open questions.
2. **style.json** beside it, in exactly the format in `references/style-json.md`. Colours as hex,
   the font as the full path that `style_tool.py fonts` printed (or starting with `~`), the
   caption settings, and the `spellings` from the voice section (keys in lower case). Keep the
   colours and font in brand.md section 4-5 and style.json identical.
3. **Check it:**
   ```bash
   python3 ~/.claude/skills/brand-template/scripts/style_tool.py check "<folder>/style.json"
   ```
   Fix every PROBLEM. Mention any contrast note to the user with a suggested fix (usually a darker
   accent dark or a lighter light).
4. **Show it.** If `voice-note-to-video` is installed, render a preview card and show it:
   ```bash
   python3 ~/.claude/skills/voice-note-to-video/scripts/animkit.py --swatch "<Projects folder>/style_preview.png"
   ```
   Read the PNG, describe it, and open it for the user (`open <file>`). Adjust until they like it.
   `animkit.py --show-style` confirms which style.json is being read.
5. If the Brand template path in settings.md is blank or different from where you saved, update
   that line.

## Updating later

When the user changes a rule in conversation ("never say 'cheap'", "make the captions yellow",
"we've dropped that product"), update brand.md first, and style.json too if it's about colours,
font, captions or spellings. Re-run the check. Tell them what changed in one line.

## How other kit skills use it

Every kit skill that writes captions, scripts or on-screen text reads `brand.md` in its "Before
you start" step, and applies sections 2-4 to every word it writes. The animation layer reads
`style.json` automatically. Nothing else needs setting.

## What you get

| File | Where | What |
|---|---|---|
| `brand.md` | Brand template path in settings (default `~/.claude/video-kit/brand.md`) | The brand in plain words, 11 sections plus "Still to fill in" |
| `style.json` | Same folder | Colours, font, caption look and spellings for the animation code |
| `brand_<date>.md` | Same folder | Backup of the previous template, when one was replaced |
| `style_preview.png` | Projects folder | Preview card of the look (if voice-note-to-video is installed) |

## Common problems

| Problem | Fix |
|---|---|
| Videos still show the old colours or font | `python3 ~/.claude/skills/voice-note-to-video/scripts/animkit.py --show-style` shows which style.json it found. It looks beside the Brand template path in settings.md, then `~/.claude/video-kit/style.json`. Make sure the file is there and valid JSON. |
| "font file not found" | The path is wrong or the font isn't installed. Install it, then run `style_tool.py fonts "<name>"` and copy the exact path. |
| Text looks thin | A static font file at a light weight. Point `font` at the Black, ExtraBold or Bold file. |
| ✓ or → shows as a box | The brand font lacks that symbol. animkit draws ✓ ✗ → ← ↑ ↓ • from the system font automatically; other symbols need a font that has them. |
| Caption box text is hard to read | The accent is too light for light text, or too dark for dark text. Run the check; adjust `accent` or `light`. |
| The brand name is misspelled in captions | Add it to `spellings`: the misheard version in lower case as the key, the right spelling as the value. |
| The user has several brands | Keep one brand per template. Save each in its own folder (for example `~/.claude/video-kit/brands/<name>/brand.md` plus style.json) and point the Brand template line in settings.md at the one in use. |
