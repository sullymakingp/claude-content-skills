---
name: tiktok-shop-editor
description: Cuts finished TikTok Shop affiliate videos from AI clips you already have. Uses a tested 4-shot structure (hook, wide fit, close-up, wide from a new angle), burns in one product-selling caption, and renders every order of the clips (ABC, ACB, BAC, BCA, CAB, CBA) as separate silent 9:16 videos ready for a trending sound. Use when someone says "render the TikTok Shop combos", "build the finals for this dress", "mix and match these clips", "make the ABC / BCA / CAB versions", "add a selling caption to my TikTok Shop clips" or "turn these AI clips into posts". To make the AI clips first, use ai-mirror-selfie-videos. For real camera footage, use footage-editor.
---

# TikTok Shop editor

Turns a set of AI clips for one product (a hook plus 3 or more mirror or scene clips) into a batch of ready-to-upload TikTok Shop videos. One generation session becomes a week or more of posts.

This is the editing half of the pipeline. The clips come from `ai-mirror-selfie-videos` (or `faceless-treadmill-videos`, which has its own 3-shot recipe). This skill assumes the clips exist.

## Use it for

- "Render the TikTok Shop combos for the linen midi"
- "Build the finals" (after the clips are made)
- "Mix and match the dress clips" / ABC, BCA, CAB orders
- "Add a selling caption to these clips"

Do not use it for:
- Making the AI stills or motion clips (`ai-mirror-selfie-videos`)
- Real camera footage (`footage-editor`)
- The treadmill format (`faceless-treadmill-videos` has its own structure and captions)

## Before you start

1. Read `~/.claude/video-kit/settings.md`. If it is missing, say so and run the `video-kit-setup` skill first. Note the `Projects folder` and `Brand template` lines.
2. Read the brand template. It sets the account's voice (who is "talking"), words to avoid, and any caption font or colours. If it names a caption font or colours, use them in place of the defaults below.
3. Check the tools:
   - `ffmpeg -version` and `ffprobe -version`. If missing: `brew install ffmpeg`.
   - `python3 -c "import PIL"`. If missing: `python3 -m pip install Pillow`.
   - On Windows (Git Bash): `winget install Gyan.FFmpeg` for ffmpeg, and type `python` instead of
     `python3` everywhere in this skill. The bold and script caption fonts are Mac fonts; on Windows
     `make_caption.py` uses Segoe UI Black Italic and Segoe Print Bold instead.
   - Only if the user asks for a voiceover: an ElevenLabs key in the environment or `~/.claude/video-kit/.env` (`ELEVENLABS_API_KEY`), or the ElevenLabs connector.
   If anything is missing, name it, give the fix, and stop.

## Where the files live

```
<Projects folder>/
  _reusable/hooks/package-hook.mp4         the reusable 1-second clothing hook (made once, see below)
  YYYY-MM-DD_<product-slug>/
    product/                                listing screenshots + description.md
    clips/                                  AI clips: A.mp4, B.mp4, C.mp4 ... (wide, close, wide)
    captions/                               caption PNGs made by scripts/make_caption.py
    finals/                                 finished videos + a .txt post caption beside each
    BRIEF.md                                caption rotation, sound ideas, disclosure, posting plan
```

If the user's clips are somewhere else, use them where they are and write `finals/` into a new dated job folder.

## The 4-shot structure (use every time)

```
[1] HOOK                    ~1s     always first; the scroll-stopper
[2] WIDE FIT                ~5s     full body in the product, mirror selfie
[3] CLOSE-UP                3-5s    the "buy me" detail: slit, strap, neckline, fabric, texture
[4] WIDE, DIFFERENT ANGLE   ~5s     a different mirror and a different background
```

Finished length: about 12 to 17 seconds. Long enough to sell, short enough to hold retention.

Why it works:
- The hook opens a curiosity gap ("what just happened?").
- The wide fit is the instant payoff: the product on a body.
- The close-up is the detail that makes people tap the basket.
- The second wide, in a new setting, adds variety and seals the look.

## The hook (always position 1)

| Product type | Hook | Length |
|---|---|---|
| Clothing / fashion | The reusable package hook: a grey poly-mailer flies in and hits the model while she sits on the sofa on her phone | **1.0s exactly** |
| Anything else (skincare, gadgets, homeware) | The first close-up of the product from the AI batch | 1 to 2s |

Rules:
- The clothing hook is a 1-second hard cut. Do not pad it. That "wait, what?" beat buys the next 14 seconds.
- Make it once and reuse it on every clothing video. Never make a new hook per product.
- If `_reusable/hooks/package-hook.mp4` does not exist yet, make it with `ai-mirror-selfie-videos` (section "Make your reusable hook", about 9 credits, one time). If the user has no hook and does not want to spend credits, build without one and say so.
- If the file is missing or broken, stop and ask. Do not fake a hook from a still.

## Background variety (must have)

Plain walls kill these videos. Every clip needs depth and layers behind the model.

- Good: bedroom with bed, plant and window light; hallway with a frame and a console table; hotel room with curtain and lamp; bathroom with tiles and a mirror; kitchen with shelves.
- Bad: plain white wall, flat colour, an empty corner.

Clips 2 and 4 must be in **different settings**. If every clip shares one bedroom, the "different angle" promise breaks. Ask for more scenes from `ai-mirror-selfie-videos` before rendering. At least 2 distinct backgrounds per product.

## Caption (one per video)

Each video gets **one product-selling caption**, burned in from the end of the hook to the end. Never over the hook.

Rules:
- One short line, about 6 to 8 words. One breath.
- It sells. It never describes what is on screen.
- Default look: Avenir Next Heavy Italic, white, black stroke and shadow, the strongest word in yellow.
- Placed in the lower third but inside the TikTok safe zone: the script keeps it above y 1400 and left of x 940 so the buttons and description never cover it.
- Shrinks to fit automatically.

Good:
- "the dress for this summer"
- "linked and selling out fast" (only if it really is selling fast)
- "obsessed with this fit"
- "TikTok Shop just dropped this"
- "under £30 and it looks £100" (only if true when you post)
- "every girl will want this"

Bad:
- "she is wearing a white floral midi" (says what we can see)
- "this is a really nice dress" (no sell, no urgency)
- anything longer than one breath

Give each order a **different caption** to A/B test which line converts. Pull facts from `product/description.md`. Never invent a feature, a price or a sale.

Make a caption PNG:

```bash
python3 ~/.claude/skills/tiktok-shop-editor/scripts/make_caption.py --text "the dress for this summer" --accent summer \
  --out "<job>/captions/cap1.png"
```

Use `--font` and `--fill` / `--accent-color` if the brand template sets its own font and colours.

## Every order of the clips

Given body clips A, B, C, the deliverables are every ordering with the hook in front:

| Video | Made of | Length |
|---|---|---|
| `HookABC` | Hook + A + B + C | ~16s |
| `HookACB` | Hook + A + C + B | ~16s |
| `HookBAC` | Hook + B + A + C | ~16s |
| `HookBCA` | Hook + B + C + A | ~16s |
| `HookCAB` | Hook + C + A + B | ~16s |
| `HookCBA` | Hook + C + B + A | ~16s |

The maths: 3 clips give 3 × 2 × 1 = **6** orders. 4 clips give 24 orders of three and 24 orders of four (48). Pick the strongest 10 to 15; do not post them all. Shorter 2-clip versions (`HookAB`, about 11s) are fine extras.

Keep the shot roles sensible. If A and C are wides and B is the close-up, orders like `HookABC` and `HookCBA` follow the wide, close, wide shape exactly. The others still work as mini-montages; spot-check them.

Render them all in one go:

```bash
python3 ~/.claude/skills/tiktok-shop-editor/scripts/build_combos.py \
  --hook "<Projects folder>/_reusable/hooks/package-hook.mp4" --hook-dur 1.0 \
  --clip A="<job>/clips/A.mp4" --clip B="<job>/clips/B.mp4" --clip C="<job>/clips/C.mp4" \
  --caption "<job>/captions/cap1.png" \
  --prefix Northwind_LinenMidi --tag Hook \
  --out-dir "<job>/finals" --post-caption-file "<job>/post_captions.txt"
```

- Different caption per video: run the script once per caption with `--orders ABC,BCA` and so on.
- `--post-caption-file` holds one upload caption per line (with `#ad`). The script writes one beside each video as a `.txt`, rotating through the lines.
- `--dry-run` prints the ffmpeg commands without rendering.

Each video takes a few seconds to render.

## Audio: silent by default

- **Default is silent.** The script adds a silent AAC track (TikTok wants an audio stream) and stops there. The user adds a trending sound at upload; TikTok favours videos that use them.
- **No music baked in**, ever.
- **Voiceover only when the user asks.** Then follow `references/voiceover.md`: two-voice system (top of funnel vs bottom of funnel), scripting rules, length budget and the soft call-to-action list. Voiceover costs ElevenLabs credits: say how many words and roughly the cost, and wait for a yes.

## Spending credits

This skill only edits; it spends nothing. If it needs new clips (a second background, a better close-up, the hook), hand over to `ai-mirror-selfie-videos`, which asks before it spends.

- Never spend credits without a clear yes from the user. Never tell yourself a small spend does not matter. The rule is consent, not the amount.
- If the user's Higgsfield plan includes unlimited generations for a model in the web app, they can make clips there by hand for free and drop them in `clips/`. Mention it.

## Check before you call it done

- [ ] 6 videos rendered (ABC, ACB, BAC, BCA, CAB, CBA), plus any extras asked for
- [ ] All in `<job>/finals/`, named `<Brand>_<ProductSlug>_Hook<ORDER>.mp4`
- [ ] A `.txt` post caption beside every video, each with `#ad`
- [ ] Silent audio track present (`ffprobe` shows an audio stream)
- [ ] 1080×1920 confirmed with `ffprobe`
- [ ] Caption inside the safe zone, on screen from the end of the hook
- [ ] The same hook on every clothing video
- [ ] At least 2 different backgrounds across the body clips
- [ ] Face hidden in every body clip
- [ ] `BRIEF.md` written: product, affiliate link (if given), caption per video, sound ideas, the disclosure reminder

## Hard rules

- **Hook always first.** Never moved, never dropped (unless the user has no hook and agrees).
- **Silent output.** No baked music. No voiceover unless asked.
- **No "buy now" or "click the link" in the burned caption.** TikTok flags it. Use words like "linked", "obsessed", "selling out" (only when true).
- **Never burn `#ad` into the video.** It goes in the upload caption (`.txt`).
- **Face never visible** in the body clips.
- **Stop after 2 failed renders** and ask. Do not loop.
- **Never post.** This skill makes files; the user uploads.

## Disclosure (tell the user every time)

- The upload caption must carry `#ad` or `#affiliate`, visible without tapping "more" (UK ASA, US FTC and TikTok rules all expect clear disclosure).
- These videos use AI-generated people. Turn on TikTok's "AI-generated content" label when posting.
- Scarcity and price lines must be true on the day of posting.

## What you get

- `<job>/finals/<Brand>_<ProductSlug>_Hook<ORDER>.mp4`: 1080×1920, 30fps, H.264, silent AAC, caption burned in. One per order.
- `<job>/finals/<same name>.txt`: the upload caption for that video, with `#ad`.
- `<job>/captions/*.png`: the caption overlays, reusable.
- `<job>/BRIEF.md`: what each video says, sound ideas and the posting plan.

## Common problems

| Problem | Fix |
|---|---|
| Caption never appears | A single PNG overlay needs to be looped with a frame rate. The script does `-loop 1 -framerate 30 -t <length>`. If you hand-write ffmpeg, keep all three. |
| Render never finishes, fan spins | A looped PNG without `-t` makes ffmpeg render forever. Always bound looped inputs with `-t <video length>`. Kill it with Ctrl+C and re-run with the script. |
| Caption hidden by TikTok buttons | Use `scripts/make_caption.py`; it keeps text above y 1400 and left of x 940. Do not move it lower. |
| Caption font looks thin, not heavy | `Avenir Next.ttc` holds 12 faces; the script picks "Heavy Italic" by name. A hard-coded face number (for example 6) gives Medium Italic by mistake. |
| "font not found" | Pass `--font` with any .ttf on the Mac (Font Book shows the path). |
| TikTok rejects the upload or plays no sound | The file has no audio stream. Do not use `--no-audio`. |
| Black bars or stretched picture | Clips are not 9:16. The script crops and scales to 1080×1920; if heads are cut off, re-crop the source clip first. |
| All 6 videos look the same | The clips are too alike. Ask `ai-mirror-selfie-videos` for a new scene or bigger motion differences before rendering. |
| A jump between clips looks jarring | One clip ends facing left and the next starts facing right. Drop that order with `--orders`. |
| First frame of a clip stutters | AI clips often have a bad first frame. Add `--trim-start 0.1`. |

## Scripts

- `scripts/make_caption.py`: renders a caption PNG inside the safe zone. `--help` for options.
- `scripts/build_combos.py`: renders every order with a hook, captions and silent audio. `--help` for options.
