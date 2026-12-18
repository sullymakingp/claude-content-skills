---
name: motion-styles
description: The engine behind the kit's animation styles. Renders polished 9:16 insert clips (1080x1920, 30 fps, 3 to 6 seconds, silent) from ready-made HyperFrames templates, with your words, numbers and brand colours, plus a sound-cue file for each clip. Twelve styles: a newspaper headline with a highlighter sweep, a count-up stat with a line chart, a split-flap board, kinetic type, a paper desk with a sticky note, a route on a map, a blueprint drawing, a retro VHS title, a comic panel, a neon sign, a paper-cutout landscape and ASCII art. Use when someone says "make an animation", "make an insert clip", "animated stat", "animated title card", "list the animation styles", "render all the styles", "batch these animations", "add a new animation style", or when one of the anim-* skills calls it.
---

# Motion styles

Short animated clips an editor cuts into a TikTok: as the hook, a stat moment, a chapter card or a
reveal. Each style is a HyperFrames project (HTML and GSAP rendered to video, locally and free) that
takes its words and numbers as variables. One script renders any style.

The thin `anim-*` skills (`/anim-headline`, `/anim-stat-chart` and so on, one per style) are the
friendly front door: each asks only for its own words and calls this skill's script. Use this skill directly for a
batch, for a style that has no anim- skill yet, or to change or add a style.

## Before you start

1. Read `~/.claude/video-kit/settings.md`. If it is missing, say so and run the `video-kit-setup`
   skill first. Output goes in the Projects folder from settings.
2. Read the brand template (path in settings) when you write the words: use its voice. The look
   comes from `style.json` next to the brand template, which the script reads by itself (see
   "Colours and font" below).
3. Check the tools: `node --version` must be 22 or newer (`brew install node` if missing or older),
   `ffmpeg -version` must work (`brew install ffmpeg`), and `npx hyperframes doctor` must say Chrome
   is ready (if not: `npx hyperframes browser ensure`). Name what is missing and stop.
   On Windows (Git Bash): `winget install OpenJS.NodeJS.LTS` and `winget install Gyan.FFmpeg`, and
   type `python` instead of `python3` in the commands below.

No paid calls: HyperFrames renders on this computer. Nothing is uploaded and no credits are spent.
The first run downloads the HyperFrames tool and a headless Chrome (a few hundred MB, once).

## The styles

| Style | What it looks like | Best used for | Variables (`--name "value"`) | Length |
|---|---|---|---|---|
| `headline` | A newspaper page on a desk pushes in to fill the frame; one phrase of the headline gets a yellow highlighter sweep | Quoting a claim, news-style framing, "they said it" hooks | `headline` (max 80), `highlight` (a phrase inside the headline), `kicker`, `subhead`, `masthead`, `dateline` | 5 s |
| `stat-chart` | A huge number counts up while a smooth line chart draws underneath; an end-value chip pops on the last point | Results, growth, "the number that surprised me" | `value` (e.g. 48, 2.5, 12,000), `prefix`, `suffix`, `label`, `sublabel`, `points` (4 to 12 values, comma separated), `x_start`, `x_end`, `source` | 5 s |
| `split-flap` | A departure-board sign: every flap clatters through the letters and lands on your words, then a caption fades in | Countdowns, "day 30", a destination or result reveal | `line1`, `line2`, `line3` (max 10 characters each; line3 optional), `header`, `caption` | 4.5 s |
| `kinetic-type` | A short phrase as a poster: each line scaled to full width slams in, then one word gets an accent box | Hooks, bold opinions, one-line takeaways, chapter cards | `phrase` (2 to 7 words), `accent_word` | 4 s |
| `paper-desk` | A cutting mat: a printed chart taped down, a handwritten note slides in and writes itself, a "THE HOOK" sticky note slaps on, a red marker circles one line | Planning and process content, breaking down a hook or framework | `sticky`, `note1`, `note2` (gets circled), `note3` (optional), `chart_title`, `points` | 5.5 s |
| `map-route` | An illustrated, made-up town map; the route draws while a pin travels it, the camera pulls out, the destination label pops | Journeys, "how I got here", A-to-B stories | `from`, `to`, `title`, `detail` | 5 s |
| `blueprint` | Blueprint paper; the title types on, an isometric technical drawing draws itself line by line, three numbered callouts point at its parts | "The anatomy of...", a 3-part framework, how something is built | `title`, `note`, `label1`, `label2`, `label3` | 5 s |
| `retro-vhs` | Blue VCR screen, then a faded sunset "home video" with a chromatic-split title, scanlines, noise, a tracking band, a camcorder date stamp and a ticking tape counter | Throwbacks, origin stories, "how it started" | `title` (max 16), `subtitle`, `date_stamp`, `time_stamp`, `osd` | 4.5 s |
| `comic-book` | A comic page: caption box, a burst panel where a huge sound word slams in on a starburst with a page shake, then a speech bubble pops and fills word by word | Surprises, plot twists, reactions | `sfx_word` (max 8), `bubble` (max 44), `caption` | 4.5 s |
| `neon-glow` | A neon sign on a dark brick wall; the tubes flicker as they warm up, then glow steady with light spilling on the wall | Moody or night hooks, "open for..." announcements, one-line offers | `line1` (max 14), `line2` (max 24) | 4 s |
| `paper-cutout` | Paper-craft landscape: cut-paper hills rise in layers, the sun comes up, clouds slide in, a torn paper label with the title drops and wobbles in | Calm topics, routines, intros, seasonal or travel moments | `title` (max 22), `subtitle` | 4.5 s |
| `ascii` | A terminal: a command types itself, a word appears as big ASCII art decoding out of scrambled characters, a caption types underneath | Tech, AI and coding topics, a one-word reveal | `word` (1 or 2 words, max 8 characters), `prompt`, `caption` | 4.5 s |

`python3 scripts/render_style.py --show <style>` prints every variable of a style with its limit and
default, including its colour variables. `--list` prints the styles.

All key text sits inside the TikTok safe zone (nothing in the top 280 px, nothing below y 1440,
nothing right of x 950 in the lower half). Long text shrinks to fit; text over a variable's limit is
refused with a message saying to cut words, because squeezing makes it unreadable on a phone.

## Render one

The script is `scripts/render_style.py` (in this skill's folder, normally
`~/.claude/skills/motion-styles/scripts/render_style.py`).

1. **Get the words.** Ask only for the variables the style needs (the table above). Keep them short:
   a headline of 5 to 9 words, a kinetic phrase of 3 to 6 words, split-flap lines of 10 characters
   or fewer. Numbers must be real and from the user: never invent a stat. If the user has no real
   data for a chart, label it as an example (`--source "Example data"`, the default).
2. **Pick the output.** `<Projects folder>/<YYYY-MM-DD>_<short-name>/<style>.mp4`, for example
   `~/Movies/VideoKit/2026-11-06_saves-stat/stat-chart.mp4`.
3. **Render.**
   ```bash
   python3 ~/.claude/skills/motion-styles/scripts/render_style.py headline \
     -o "<folder>/headline.mp4" \
     --headline "Nobody reads past the first line" --highlight "the first line" --kicker "Opinion"
   ```
   Any variable works as `--<name> "value"` (hyphens or underscores), as `--set name=value`, or from
   a JSON file with `--vars values.json`. A render takes about 6 to 10 seconds on an 8 GB Mac.
4. **Look at it.** Pull a frame near the end and look before you hand it over:
   `ffmpeg -v error -sseof -0.3 -i "<folder>/headline.mp4" -frames:v 1 "<folder>/headline_end.png"`.
   Check the words are right and nothing is cut off.
5. **Add sound (optional).** Every render writes `<name>.cues.json` beside the clip: suggested
   effects from the kit's sound library, timed to the motion. To mix them in:
   ```bash
   python3 ~/.claude/skills/motion-styles/scripts/add_sfx.py "<folder>/headline.mp4" "<folder>/headline.cues.json"
   ```
   (Add `--allow-unverified` if the user has not yet marked the sounds as listened to.) Or leave the
   clip silent and let the editor use the cue list as a guide.

Options: `--quality draft|looks|delivery` (default `looks`; `delivery` for a final), `--workers 2`
(the default; each worker is a Chrome of about 256 MB, so keep 2 on an 8 GB machine), `--keep` to
keep the HyperFrames project (open it with `npx hyperframes preview` in that folder to edit by hand),
`--no-brand` to ignore style.json.

## Render a batch

Write a jobs file and render them one after another (never in parallel on an 8 GB machine):

```json
[
  {"style": "kinetic-type", "output": "~/Movies/VideoKit/2026-11-06_week/hook.mp4",
   "vars": {"phrase": "Plan the week on Sunday", "accent_word": "Sunday"}},
  {"style": "stat-chart", "output": "~/Movies/VideoKit/2026-11-06_week/stat.mp4",
   "vars": {"value": "3", "suffix": "h", "prefix": "", "label": "Saved every week", "points": "1,1,2,2,3"}}
]
```

```bash
python3 ~/.claude/skills/motion-styles/scripts/render_style.py --batch jobs.json
```

## Colours and font

- **From the brand:** if `style.json` exists (written by the `brand-template` skill next to the
  brand template, usually `~/.claude/video-kit/style.json`), each style maps its own colours to the
  brand's: for example the stat-chart background takes `accent_dark`, the number takes `light`, the
  chart line takes `highlight`, and the route on the map takes `accent`. The brand `font` file is
  copied into the render and used for the style's main text (each style says which in its
  `template.json`). The script prints which brand colours it applied.
- **For one clip:** pass the colour variable, for example `--accent "#2F6FED"` or
  `--set marker=#7FB2FF`. `--show <style>` lists a style's colour variables. A flag beats the brand.
- **Readable text on colour:** the accent box, end chip and VHS tape choose near-black or white text
  by contrast automatically.
- **Change the brand for good:** edit style.json with the `brand-template` skill, not the templates.
- Without a style.json each style uses its own designed palette.

## Add a new style

1. Copy the closest style: `cp -R templates/stat-chart templates/<new-name>`.
2. Edit `templates/<new-name>/index.html`. Keep the contract the other styles follow:
   - 1080x1920, `data-duration` of 3 to 6 seconds on `#root`, one paused GSAP timeline registered as
     `window.__timelines["main"]`, built inside `document.fonts.ready.then(build)` so text is
     measured with the real font.
   - Every word and number is a variable in `data-composition-variables` (with a `maxLength` that
     fits the layout); colours are `type: "color"` variables.
   - Nothing random or clock-based: anything that changes per frame (counters, flaps, noise) is a
     pure function of time, driven by a GSAP tween on an object property setter (see split-flap or
     retro-vhs). `onUpdate` callbacks do not run when the renderer seeks.
   - Key text inside the safe zone; a `fit()` loop shrinks text to its box.
   - Put `<!-- KIT:BRAND-FONT -->` before `</head>` so the brand font can be injected.
3. Write `templates/<new-name>/template.json`: `summary`, `best_for`, `duration`, `brand_colours`
   (variable id to style.json colour key), `brand_font` (`css_var` and `fallback`), `cues`
   (`t` is when the sound's hit should land; names from the kit's `sounds/library/catalog.json`),
   and `example`.
4. In the template folder: `npx hyperframes check --json` until it reports no errors, then render it
   with the script, pull 4 frames with ffmpeg and look at them (text cut off, safe zone, does the
   motion happen).
5. Add a row to the table above and make a thin `anim-<new-name>` skill (copy `anim-headline`).

## What you get

- `<folder>/<style>.mp4`: 1080x1920, 30 fps, H.264, 3 to 6 seconds, with a silent audio track (no
  sound baked in; the track is there so editors and `add_sfx.py` can add sound).
- `<folder>/<style>.cues.json`: suggested sound effects with times, for `add_sfx.py`.
- With `add_sfx.py`: `<folder>/<style>_sfx.mp4` with the effects mixed in.
- No caption `.txt`: these are insert clips cut into a bigger video, not posts on their own.

## Common problems

| Problem | Fix |
|---|---|
| "is N characters; fits M at most" | Cut words. The limit is what stays readable on a phone. |
| "has no variable" | Run `--show <style>` for the exact names. |
| Highlight does not sweep the phrase you wanted | `--highlight` must appear word for word inside `--headline`; otherwise the last three words are highlighted. |
| Render fails with a Chrome error | `npx hyperframes browser ensure`, then `npx hyperframes doctor`. |
| `npx` or Node errors | Node 22 or newer is needed: `brew install node` (or `brew upgrade node`); Windows: `winget install OpenJS.NodeJS.LTS` (or `winget upgrade OpenJS.NodeJS.LTS`). |
| Very slow, or the Mac freezes | Keep `--workers 2` and render one clip at a time. Close other heavy apps. |
| The brand font is not used | style.json's `font` must be the full path to a .ttf or .otf that exists. The script prints a warning if it cannot find it. |
| Handwriting in paper-desk looks plain | It uses fonts already on the computer (Noteworthy or Marker Felt on a Mac, Segoe Print or Ink Free on Windows). A machine without any of these falls back to a plain font. |
| add_sfx says a sound is unverified | Listen to it, then set `"verified": true` in the sound library's catalog.json, or add `--allow-unverified`. |
| Cue times feel off after changing the words | Cues fit the example copy. Kinetic-type pops are one per line; with more or fewer lines, nudge the `t` values in the cues.json before mixing. |
| Want to tweak one clip by hand | Render with `--keep`, then `npx hyperframes preview` in the kept folder opens the editor. |
