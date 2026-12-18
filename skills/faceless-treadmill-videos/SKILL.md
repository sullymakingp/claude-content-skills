---
name: faceless-treadmill-videos
description: Makes TikTok Shop affiliate videos in the faceless treadmill format. A figure in a matte black full-body suit walks on a treadmill in a white studio, with the product (a dress, top or set) layered over the suit, so the garment is the only realistic element and no face, hands or skin ever show. Same base in every video, only the garment changes, so the feed becomes recognisable in 2 or 3 posts. Includes the 4-beat sales caption system and renders all 6 orders per product. Use when someone says "put this dress on the treadmill", "treadmill video", "faceless walker", "black suit model", "TikTok Shop video without a face", or "make the treadmill combos".
---

# Faceless treadmill videos

A repeatable TikTok Shop format with no AI tells. The same faceless figure walks on the same treadmill in the same white studio in every video. She is covered head to toe in a tight matte black suit, so the viewer never sees a face, hair, hands or skin. The product is layered on top of the suit, so the garment is the only realistic element: exactly what TikTok Shop viewers came to see.

Every beat except the garment matches every other video, so the account becomes recognisable within 2 or 3 posts.

## Use it for

- "Put this dress on the treadmill"
- "Make a treadmill video for this top"
- "Faceless walker video" / "black suit model"
- "TikTok Shop video without showing a face"

Do not use it for:
- Mirror-selfie videos (`ai-mirror-selfie-videos` and `tiktok-shop-editor`)
- Non-clothing products (skincare, gadgets, homeware)
- Videos of the user (`footage-editor`)

## Before you start

1. Read `~/.claude/video-kit/settings.md`. If it is missing, say so and run the `video-kit-setup` skill first. Note `Projects folder`, `Brand template` and the `Higgsfield` line.
2. Read the brand template: account persona, words to avoid, any caption font or colour.
3. Check the tools:
   - **Higgsfield**: connector tools listed (`generate_image`, `generate_video`, `media_upload`), or CLI `higgsfield account status` works (if not signed in: `higgsfield auth login`). Neither: point to `video-kit-setup` and stop.
   - `ffmpeg` / `ffprobe` (`brew install ffmpeg`).
   - `python3 -c "import PIL"` (`python3 -m pip install Pillow`).
   - On Windows (Git Bash): `winget install Gyan.FFmpeg` for ffmpeg, and type `python` instead of
     `python3` everywhere in this skill.
4. Check the base asset exists: `<Projects folder>/_reusable/treadmill/treadmill_base.png`. If not, do **Step 0** first.

## Spending credits

- Before generating, say what you will make and the cost, and wait for a yes. One yes covers the batch described.
- Check the price first with `higgsfield generate cost ...` (free) or the connector's cost/balance tools.
- Never tell yourself a small spend does not matter. Consent, not the amount.
- If the user's Higgsfield plan includes unlimited generations for a model in the web app, they can run the same prompts there by hand for free.
- Stop after 2 failed attempts at the same shot and ask.

How to call Higgsfield by connector or CLI: `references/higgsfield-calls.md`.

## Step 0: make your base (one time)

Everything depends on one base image you make once and reuse forever. Never remake it per product: the format relies on visual repetition.

**0a. The base still** (Nano Banana 2, 9:16, 1k, about 1.5 credits each; make 4, about 6 credits):

```
Full-body photo of a woman of slim average build covered head to toe in a tight matte black
spandex morphsuit: head, face, hair, hands and feet all completely covered, zero skin visible,
no facial features showing through. She walks forward mid-stride on a matte black floor-level
treadmill in a stark white minimal infinity studio (seamless white cyc, no visible corners).
Single hard top-down spotlight. Camera straight on, slight low angle, full body head to feet with
a little space above and below. Editorial fashion campaign look, photorealistic, sharp.
No text, no logos, no props. 9:16 vertical.
```

CLI:
```bash
higgsfield generate create nano_banana_flash --prompt "$(cat base_prompt.txt)" \
  --aspect_ratio 9:16 --resolution 1k --wait
```

Pick the cleanest: no skin anywhere, natural proportions, treadmill clearly visible, studio pure white. Save it as `<Projects folder>/_reusable/treadmill/treadmill_base.png`.

**0b. Optional black-suit walk** (Kling 3.0, 5s, 9:16, sound off, about 7.5 credits). Only needed for the reveal variant below. Start image = `treadmill_base.png`:

```
The figure in the matte black morphsuit walks forward on the floor treadmill at a steady relaxed
runway pace, arms swinging naturally, treadmill belt visibly running under her feet. The suit
stays matte black with realistic fabric tension, no skin, no face. Camera locked off straight on,
white studio and lighting completely unchanged. No camera movement, no zoom, no warping, no morphing.
```

Save as `_reusable/treadmill/blacksuit_walk.mp4`.

Setup total: about 6 credits (or 13.5 with the walk).

## The 3-shot structure

```
[1] DRESSED CLIP A   4.5s   the figure already in the product, one of:
[2] DRESSED CLIP B   4.5s     D  plain walk
[3] DRESSED CLIP C   4.5s     K  blows a kiss mid-walk
                              H  makes heart hands mid-walk
```

Total **13.5s**. Silent. The user adds a trending sound at upload.

**The hook is the first frame.** The figure is already in the garment when the viewer arrives. No build-up to a reveal; that wastes the first 3 seconds, when retention is weakest.

Why it works:
- 0 to 1s: a faceless figure in a dress walking on a treadmill stops the scroll.
- Three different clips inside one video keep the viewer guessing the next cut.
- The gestures (kiss, heart hands) say "she loves it" without a face.

**Optional reveal variant (use sparingly).** Open with `blacksuit_walk.mp4`, then a 0.3s white flash into the dressed clips. About 18s. Off by default; only when the user asks for a reveal or is launching a new product line where the contrast adds intrigue.

## Per product (about 24 credits, about 10 minutes)

Job folder: `<Projects folder>/YYYY-MM-DD_<product-slug>/` with `product/` (clean product image + `description.md` with price, sale status, fabric, sizes, key features), `stills/`, `clips/`, `captions/`, `finals/`.

### 1. Dressed still (Nano Banana 2, about 1.5 credits)

Two references: `treadmill_base.png` first, the clean product image second (a flat-lay or single-model shot works best). Replace `<GARMENT_DESCRIPTION>`:

```
Take the woman from the FIRST reference image (the matte black morphsuit silhouette covering her
ENTIRE body including head, face, hair, hands and feet, on the floor treadmill in the white
infinity studio). She is STILL wearing the EXACT SAME full-body matte black morphsuit: her head,
face, hair, arms, hands, legs and feet remain ENTIRELY covered in tight matte black spandex with
zero skin visible anywhere. Now, layered ON TOP OF the morphsuit, she also wears
<GARMENT_DESCRIPTION> from the SECOND reference image. The garment sits OVER the black morphsuit.
Wherever the garment does NOT cover, the matte black morphsuit shows through with zero skin
visible. Keep the EXACT same scene: same matte black floor treadmill, same stark white minimal
infinity cyc, same single hard top-down spotlight, same camera angle (full body head to feet,
9:16 vertical, slight low angle, shot straight on), same relaxed mid-stride forward walking pose.
The garment is the photoreal hero of the frame; the matte black morphsuit underneath keeps the
figure faceless and skinless. Editorial fashion campaign aesthetic, photorealistic, no morphing,
no extra fingers, no text or logos, absolutely NO skin showing: only matte black morphsuit and
the garment visible.
```

CLI:
```bash
higgsfield generate create nano_banana_flash --prompt "$(cat dressed_prompt.txt)" \
  --image "<Projects folder>/_reusable/treadmill/treadmill_base.png" --image "<job>/product/product.png" \
  --aspect_ratio 9:16 --resolution 1k --wait
```

Save as `<job>/stills/dressed.png`. Reject it if any skin shows, the garment differs from the product, or the scene changed.

### 2. Animate it three times (Kling 3.0, 3 × about 7.5 credits)

Always use the dressed still as the start image; without it the figure drifts. 5s each, 9:16, sound off. Start all three at once.

**D, plain walk** → `clips/D.mp4`
```
The figure walks forward on the floor treadmill at a steady relaxed fashion-runway pace.
The <GARMENT_DESCRIPTION> flows photorealistically with each step, fabric rippling naturally.
Underneath, the matte black spandex morphsuit stretches subtly with her body, the surface staying
matte black with realistic fabric tension. Her arms swing naturally, the treadmill belt visibly
running underneath her feet. Camera locked off straight on, lighting and the white infinity studio
stay completely unchanged. No camera movement, no zoom, no warping, no morphing, 5 seconds.
```

**K, blow a kiss** → `clips/K.mp4`: same prompt, plus "At about 2 seconds she raises her right black-clad hand to where her lips would be and gently blows a kiss outward, then carries on walking."

**H, heart hands** → `clips/H.mp4`: same prompt, plus "At about 2 seconds she brings both black-clad hands to chest height and forms a heart shape, then carries on walking."

CLI (one of three):
```bash
higgsfield generate create kling3_0 --prompt "$(cat walk_prompt.txt)" --start-image "<job>/stills/dressed.png" \
  --aspect_ratio 9:16 --duration 5 --sound off --mode std --wait --wait-timeout 20m
```

Never ask for more than 5s per clip; Kling 3.0 quality drops after that, especially on the gestures.

### 3. Write the 4 captions (see below), then render all 6 orders (free, about 30s)

Codes: **D** plain walk, **K** blow kiss, **H** heart hands. Orders: `DKH, DHK, KDH, KHD, HDK, HKD`.

```bash
python3 ~/.claude/skills/faceless-treadmill-videos/scripts/make_caption.py --style script --text "still haven't found a summer dress that fits?" --out <job>/captions/b1.png
python3 ~/.claude/skills/faceless-treadmill-videos/scripts/make_caption.py --style script --text "This one has a lined skirt and a slit in the right spot." --out <job>/captions/b2.png
python3 ~/.claude/skills/faceless-treadmill-videos/scripts/make_caption.py --style script --text "Not see-through and it runs true to size." --out <job>/captions/b3.png
python3 ~/.claude/skills/faceless-treadmill-videos/scripts/make_caption.py --style script --text "Linked below" --out <job>/captions/b4.png

python3 ~/.claude/skills/faceless-treadmill-videos/scripts/build_combos.py --clip D=<job>/clips/D.mp4 --clip K=<job>/clips/K.mp4 --clip H=<job>/clips/H.mp4 \
  --clip-dur 4.5 --trim-start 0.1 \
  --caption <job>/captions/b1.png:0:3.5 --caption <job>/captions/b2.png:3.5:7.5 \
  --caption <job>/captions/b3.png:7.5:11 --caption <job>/captions/b4.png:11:end \
  --prefix <Brand>_<ProductSlug> --tag TM --out-dir <job>/finals \
  --post-caption-file <job>/post_captions.txt
```

Reveal variant: add `--hook <Projects folder>/_reusable/treadmill/blacksuit_walk.mp4 --hook-dur 4.5 --flash 0.3` and shift every caption time by 4.5s.

Output: `<job>/finals/<Brand>_<ProductSlug>_TM<ORDER>.mp4`, each with a `.txt` post caption.

## The 4-beat caption system (every video)

Four captions burned in, one per beat of the 13.5s cut:

```
0.0 – 3.5s   PAIN POINT          during clip 1
3.5 – 7.5s   REASON TO BUY       into clip 2
7.5 – 11s    OBJECTION HANDLER   clip 2 into 3
11 – 13.5s   CTA                 the last beat
```

Facts come only from `product/description.md`. Never invent a feature, a size range, a return policy or a sale.

### Beat 1: pain point (the big-fish rule)

**Cast the widest net first, then narrow in beat 2.** The opener must be broad enough that almost any scroller recognises themselves, not just people already shopping for this exact item. You catch a big fish (a broad audience), then filter down to the buyer in the next beats.

Skincare example (spot serum):

| | Caption | Who stops |
|---|---|---|
| Small fish (narrow) | "hate the spots on your face?" | only people with breakouts right now |
| Big fish (broad) | "want skin that looks good without trying?" | anyone who cares how they look |

Then beat 2 "this serum is made for breakouts", beat 3 "it's gentle enough for sensitive skin", beat 4 "Linked below" (each only if the listing supports it).

Fashion example (floral midi dress):

| | Caption |
|---|---|
| Small fish | "every floral dress looks the same?" (only people shopping for floral dresses) |
| Big fish | "still haven't found a summer dress that fits?" (anyone dress shopping) |

Rules:
1. **It must be a question.** A direct question makes the viewer answer "yes" in their head before they realise they are engaging. That small commitment stops the scroll. Statements do not pull the same way.
2. **Snappy: 10 words or fewer.** It is the first thing they read; it has to land in one glance.

Patterns:
- "still haven't found X that actually [does Y]?"
- "every Y impossible to actually [do Z]?"
- "still scrolling for Z that looks good on you?"
- "want one Y that does everything?"
- "still trying to find a Y that [does Z]?"

Bad (statement): "every floral dress looks the same". Bad (too long): "still haven't found a comfortable pair of trousers that don't look like pyjamas when you put them on?" (18 words). Good: "still haven't found comfy trousers that don't look like pyjamas?" (10 words).

### Beat 2: reason to buy

1. **10 words or fewer.** On screen for about 4 seconds; one glance.
2. **A sentence, not a list.** "feature · feature · feature" reads like a cold spec sheet.
3. **Accurate**, from `description.md`.
4. **Never put a specific price in.** Prices change; the video stays up. Say "on sale", "discounted" or "under £X", and "on sale" only if it really is on sale right now.

Bad (list): "wide-leg · high-waist · drawstring · linen-look". Bad (stale price): "It's £29.50 down from £55". Good: "These joggers are linen-look but high-waisted and actually polished." Good: "On sale right now with built-in shorts and real pockets."

### Beat 3: objection handler

1. **12 words or fewer.**
2. **A sentence, not a list.**
3. **No specific prices.**
4. **One objection only**: the one most likely to kill the sale.

Where objections live:
- Fashion: see-through, sizing, returns, fit, rides up, needs ironing
- Skincare: sensitive skin, side effects, "does it actually work"
- Electronics: delivery time, warranty, fake reviews
- Any TikTok Shop product: "is this just an ad"

Bad (list): "not see-through · fits XS to L · free returns". Bad (too long): "They're wrinkle-resistant so you can pull them on without ironing, and they don't go see-through, and they fit true to size." Good: "Wrinkle-resistant, so no ironing, and not see-through." (8 words)

### Beat 4: CTA (only two allowed)

| CTA | When |
|---|---|
| **"These sell out quick"** | Popular, trending products that genuinely do sell out. Soft urgency, no fake countdown. |
| **"Linked below"** | The affiliate link or TikTok Shop product tag is attached. Works for almost anything. |

Banned:
- "tap the basket icon" (feels like an ad)
- "<brand> on TikTok Shop" (a brand plug feels promotional)
- "shop now" (generic ad copy)
- "limited stock", "today only", "X% off" (invented urgency)
- "swipe up" (wrong platform)
- "link in bio" (dated; TikTok links work in the post)

### Caption look

- Default: Bradley Hand Bold (a macOS font; Windows uses Segoe Print Bold), hot pink `#FF1B7E`, black stroke and soft shadow. Handwritten and friendly, made for a women's audience. Use the brand template's font and colour if it sets them.
- **Top of the frame**, so the figure and the garment are never covered (the whole point of the format). The script starts the text at y 300, below TikTok's top bar.
- Fits 920 px wide, up to 3 lines, shrinks automatically from 110 pt.
- 0.25s fade in and out (the build script does this).

### The infinite-loop bug (critical)

A caption PNG fed to ffmpeg with `-loop 1` **must** have `-t <video length>` next to it. Without `-t`, ffmpeg makes frames forever and one render can burn CPU for hours.

```bash
-loop 1 -i caption.png              # wrong: never ends
-loop 1 -t 13.5 -i caption.png      # right: stops at 13.5s
```

`build_combos.py` always bounds the input. Use `-preset fast` and CRF 20 for caption burns: the encoder is the bottleneck, not quality. About 5 seconds per captioned video.

## Brand voice

Use the persona in the brand template. If it has none, default to: a woman aged 22 to 30, casual, slightly sarcastic, never preachy. Trending sound at upload. `#ad` in the upload caption, never burned in.

## What not to do

- Never show skin, even for a frame. It defeats the format.
- Never remake `treadmill_base.png` or `blacksuit_walk.mp4` per product. They are reused forever.
- Never run Kling without the dressed still as the start image.
- Never ask for clips longer than 5s.
- Never change the room, treadmill or lighting per product.
- No voiceover. Silent format.
- Never post. The user uploads.

## Disclosure (tell the user every time)

- `#ad` or `#affiliate` in the upload caption, visible without tapping "more".
- Turn on TikTok's "AI-generated content" label.
- "These sell out quick" only when it is true. No prices that may go stale.

## What you get

- Once: `<Projects folder>/_reusable/treadmill/treadmill_base.png` (and optionally `blacksuit_walk.mp4`)
- Per product, in `<Projects folder>/YYYY-MM-DD_<product-slug>/`:
  - `stills/dressed.png`
  - `clips/D.mp4`, `K.mp4`, `H.mp4` (5s each)
  - `captions/b1.png` to `b4.png`
  - `finals/<Brand>_<ProductSlug>_TM<ORDER>.mp4`: 6 videos, 13.5s, 1080×1920, silent AAC, 4 captions burned in
  - `finals/<same name>.txt`: upload caption with `#ad`
  - `BRIEF.md`: captions used, sound ideas, posting plan, disclosure reminder

## Common problems

| Problem | Fix |
|---|---|
| Skin or a face shows through | Regenerate the dressed still; keep the "zero skin" lines word for word. Never animate a still with skin. |
| Garment does not match the product | Use a cleaner product image (flat-lay or one model, plain background) as the second reference and describe the garment exactly. |
| The scene changed (grey studio, different treadmill) | `treadmill_base.png` must be the FIRST reference, and the "keep the EXACT same scene" line must stay. |
| Gestures look broken | Clips longer than 5s, or no start image. Keep 5s and always use the dressed still. |
| Render never finishes | A looped caption PNG without `-t`. Kill it (Ctrl+C) and use the script. |
| Captions cover the garment | Use `--style script` (top position). Do not move them to the bottom. |
| Captions under the TikTok top bar | Older versions placed text at y 192. The script starts at y 300. |
| Clips have sound | Kling 3.0 defaults to sound on. Add `--sound off`. |
| First frame of a clip stutters | Keep `--trim-start 0.1`. |
| CLI "Invalid types" error | Check option names with `higgsfield model get <job_type>` (they use underscores, e.g. `--aspect_ratio`). |

## Scripts

- `scripts/make_caption.py`: caption PNG in the safe zone; `--style script` for this format. `--help`.
- `scripts/build_combos.py`: renders all 6 orders with timed captions and silent audio. `--help`.
