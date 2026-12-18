---
name: clay-animation-promos
description: Make short 9:16 promo videos with a stop-motion clay character and an AI voiceover, such as a "before and after" or a 3 to 4 scene explainer. Generates consistent clay stills on Higgsfield (nano_banana_pro), animates them (kling3_0), voices the script with ElevenLabs, then assembles everything with ffmpeg, safe-zone text and an end card. Always shows the cost and asks before spending credits. Use when someone says "clay animation", "claymation promo", "stop-motion style ad", "before and after video with a cartoon character", "animated explainer with a voiceover", or "make a promo without filming".
---

# Clay animation promos

A clay character, two to four scenes, a voiceover and text: a promo with no filming. The look is
handmade plasticine stop-motion. Consistency comes from making one "anchor" still first and using it as
the reference for every other still.

Pipeline: brief -> clay stills (Higgsfield `nano_banana_pro`) -> check -> clips (Higgsfield `kling3_0`,
image to video) -> voiceover (ElevenLabs) -> assembly (ffmpeg + `safe-zone-overlays`).

## Before you start

1. Read `~/.claude/video-kit/settings.md`. If it is missing, say so and run the `video-kit-setup` skill first.
2. Read the brand template (path in settings). The script, captions and end card follow its voice,
   claims rules and colours.
3. Check the tools:
   - `ffmpeg -version` and `python3 --version` (`brew install ffmpeg` if missing).
     On Windows (Git Bash): `python --version`, `winget install Gyan.FFmpeg`, and type `python` instead
     of `python3` in the commands below.
   - Higgsfield: settings say "connected (CLI)" or "connected (MCP)". For the CLI, `higgsfield account status`
     shows the account and credits (run `higgsfield auth login` if signed out). For MCP, check the
     connector's balance tool answers.
   - `ELEVENLABS_API_KEY` in the environment or `~/.claude/video-kit/.env` (check it is set; never print
     it), and an "ElevenLabs voice ID" in settings.
   - The `safe-zone-overlays` skill installed next to this one, and Google Chrome (for the text).
   Name anything missing and how to fix it, then stop.

## Costs (ask before spending)

| Step | Service | Rough cost |
|---|---|---|
| 2 stills, 2K | Higgsfield `nano_banana_pro` | a few credits |
| 2 clips, 5 s, pro mode | Higgsfield `kling3_0` | most of the total |
| 2 stills + 2 clips together | Higgsfield | about 20 to 25 credits in our runs |
| Each extra (extend) clip | Higgsfield | about the same as one clip |
| 4 voice lines, about 200 characters | ElevenLabs | about 200 credits on multilingual models |

Prices change. Get Higgsfield's own estimate with `clay_gen.py cost` (CLI) before asking. Say what will
be made, how many, and the estimate, then wait for a yes. One yes covers the batch you described;
anything extra (a redo, an extra scene) needs a new yes.

## Workflow

Scripts are in `scripts/`. Make a job folder inside the Projects folder from settings, for example
`<Projects folder>/2026-11-06_northwind-clay/`. Start from the files in `references/examples/`.

1. **Brief.** Agree with the user: the story (before/after or explainer), the character (one sentence),
   each scene's still and motion, and the four voice lines. Use `references/PROMPTS.md`. Write
   `brief.json` and `vo_lines.txt` into the job folder. No real people, no brand names on props, no
   claims the brand template does not allow.
2. **Plan (free).** `clay_gen.py plan --brief JOB/brief.json` prints every prompt. Read them once for
   sense. With the CLI, `clay_gen.py cost --brief JOB/brief.json` asks Higgsfield for the estimate.
3. **Ask**, with the costs above. Then make the **stills** first (cheap):
   `clay_gen.py stills --brief JOB/brief.json --yes`
   The anchor scene (no `ref`) is made first; the others use it as their reference.
4. **Check the stills** (open them). Same character in every still? Clay look? No stray text? Room at
   the top for text? If not, fix the prompt and redo that one scene with `--only <id> --force`
   (needs a yes). A redone still costs far less than a bad clip.
5. **Clips:** `clay_gen.py clips --brief JOB/brief.json --yes`. If a scene has `"extend": true`, then
   `clay_gen.py extend --brief JOB/brief.json --yes` makes a second clip that starts from the last frame
   of the first (smooth continuation). Watch every clip; look for melting hands, a face that changes,
   or text appearing.
6. **Voiceover:** `voiceover.py --lines JOB/vo_lines.txt --out JOB/vo` shows the character count; after
   a yes, run it again with `--yes`. Listen to each line.
7. **Assemble (free):** write `JOB/promo.json` (example in `references/examples/`), then
   `assemble_promo.py JOB/promo.json --plan` for the timings and `assemble_promo.py JOB/promo.json` to build.
   Each scene lasts as long as its voice lines plus short pauses; the clip is slowed to fit, never sped up.
8. **Check** the `_check.jpg` contact sheet it writes, and watch the video. Text clear of the face and
   inside the safe zone? Voice in sync with the scene it describes? Show the user. Never post anything.

### Using the Higgsfield MCP connector instead of the CLI

Run `clay_gen.py plan` for the prompts, then use the connector's tools (names vary a little between
versions; match them by purpose):
- Balance: check credits before and after.
- Upload: upload the anchor still to get a media id for references and start images.
- Generate image: model `nano_banana_pro`, aspect ratio 9:16, resolution 2k, the still prompt, and for
  later scenes the anchor still's media id as the image reference.
- Generate video: model `kling3_0`, aspect ratio 9:16, duration 5, mode pro, sound off, the still as the
  start image, the motion prompt.
- Show or wait for the job, then download the result into `JOB/stills/<id>.png` or `JOB/clips/<id>.mp4`
  (same names the script uses, so assembly works unchanged). For an extend clip, take the last frame
  with `ffmpeg -sseof -0.15 -i clips/<id>.mp4 -frames:v 1 stills/<id>_last.png` and use it as the start image.

## Gotchas we learned the hard way

- Make and check the stills before any video. Video is where the credits go.
- Reference the first (anchor) still for every later scene, never a chain; chains drift.
- Keep "No text, no letters, no numbers, no logos anywhere" in every still prompt. The models love
  painting fake words on laptop screens and signs.
- Ask for "empty wall space at the top" so the hook text has somewhere to sit. If a still has the head
  too high, set `"shift": 130` on that scene: the picture moves down and the top is filled with a soft
  blurred strip.
- Clips are 5 seconds. A long voice line slows the clip; past about 1.6x it looks wrong. Shorten the
  line, use `"tempo": 1.1` on that scene, or add an extend clip.
- Some voices come out quieter. Use `"voice_gain_db": 3.5` in `promo.json` if the voice sounds low next
  to other videos.
- Sound off on the clips; the voiceover and an optional music bed (`"music"`, `"music_db": -20`) are added
  in assembly.
- Put an asterisk and a footnote on any claim ("five meals a box*").

## What you get

In the job folder:
- `brief.json`, `vo_lines.txt`, `promo.json`: the plan, reusable for the next version.
- `stills/<scene>.png`, `clips/<scene>.mp4`, `clips/<scene>_2.mp4`: generated media.
- `generations.json`: Higgsfield job responses (ids and links) for the record.
- `vo/line1.mp3` ...: voice lines.
- `finals/<name>_9x16.mp4` with `<name>_9x16.txt` (post caption) and `<name>_9x16_check.jpg`.

## Common problems

| Problem | Fix |
|---|---|
| "higgsfield CLI was not found" | Install the Higgsfield CLI and run `higgsfield auth login`, or use the MCP connector route. |
| Character looks different in the "after" still | Make the character line more specific, keep `"ref"` pointing at the anchor scene, and redo that still with `--only after --force`. |
| Clip has melting or extra fingers | Redo that clip (new yes). Simpler motions ("smiles and waves") fail less than complex ones. |
| Text appears in the still or clip | Keep the "No text..." lines; remove any prompt words that invite text (signs, posters, screens with words). |
| "No voice ID" | Add "ElevenLabs voice ID" to settings (the `video-kit-setup` skill), or pass `--voice`. |
| ElevenLabs 401 | The key is wrong or expired. Update `~/.claude/video-kit/.env`. |
| Scene too slow (x1.6 or more warning) | Shorter line, `"tempo": 1.1`, or an extend clip. |
| Text missing in the final | Install `safe-zone-overlays` next to this skill, and Google Chrome. |
