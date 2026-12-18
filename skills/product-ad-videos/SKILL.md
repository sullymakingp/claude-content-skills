---
name: product-ad-videos
description: Makes short product ad videos on Higgsfield (connector or CLI) by animating a starting frame that shows the real product, so the product stays exactly right from first frame to last. 5 to 8 second clips in 9:16 by default (1:1 and 4:5 on request), with a BRIEF.md audit trail and a cost check before anything is spent. Never launches ads. Use when someone says "make an ad video", "animate this product shot", "TikTok or Reels ad for this product", "product video with a slow push-in", "bring this ad image to life", or names a product plus a motion idea.
---

# Product ad videos

Makes brand-faithful short video ads with Higgsfield image-to-video, anchored to a starting frame that shows the actual product.

## Use it for

- "Make a 5 second Reels ad: slow push-in on the mug, steam rising"
- "Animate this ad image"
- "Hands open the gift box and lift the product out"

Do not use it for:
- Voiceover scripts, music or sound design (add separately; `footage-editor` can mix audio)
- Stitching several shots into one edit (one clip per generation; assemble with `footage-editor`)
- Talking-head testimonials
- Affiliate outfit videos (`ai-mirror-selfie-videos`, `faceless-treadmill-videos`)
- Launching or uploading ads anywhere

## Before you start

1. Read `~/.claude/video-kit/settings.md`. If it is missing, say so and run the `video-kit-setup` skill first. Note `Projects folder`, `Brand template` and the `Higgsfield` line.
2. Read the brand template in full: voice, audience, look, image rules and words never to use. They apply to video exactly as to images. If there is none, offer the `brand-template` skill first.
3. Check Higgsfield:
   - Connector (MCP): tools listed (`generate_video`, `media_upload`, `balance`, `models_explore`).
   - CLI: `higgsfield account status` works (if not signed in: `higgsfield auth login`).
   - Neither: point to `video-kit-setup` and stop.
4. A **starting frame** must exist: a lifestyle ad image, a packshot or a hero shot where the product is shown correctly. If there is none, make one with `product-ad-images` first.

## Spending credits

- Video costs much more than images. Before the first generation, say the model, duration, ratios and cost, and wait for a yes.
- Check prices with `higgsfield generate cost <model> --prompt "..." --start-image <frame> --aspect_ratio 9:16 --duration 5` (free; it may upload the frame) or the connector's cost/balance tools.
- Prices seen at the time of writing for one 5s clip: Kling 3.0 standard about 7.5 credits silent or 10 with sound; Kling 3.0 pro about 8.75; premium models (Seedance, Veo) cost more. Each extra ratio is another full clip. Check, prices change.
- Never spend more than half the remaining balance on one concept without an explicit OK.
- Never tell yourself a small spend does not matter. Consent, not the amount.

How to call Higgsfield by connector or CLI: `references/higgsfield-calls.md`.

## Rule zero: the product stays the exact product from the starting frame

**Every motion prompt must contain wording equivalent to:**

> "Preserve the exact [BRAND] [PRODUCT] from the starting frame throughout the entire clip. Every detail (colour, material, form, components) stays exactly as pictured. Do not regenerate, alter or invent any part of the product mid-clip."

The starting frame anchors the product. The video model's job is to animate the **scene around it** (camera, light, people, props), never to re-draw the product.

**Never in a motion prompt:**
- Any descriptor of the product's form, finish, materials or parts
- Anything that gives permission to change it: "transforms", "shifts", "shimmers into", "reveals as"
- "a [product] like this", "in this style"

**The product's identity is fixed; its natural physical motion is not.**
- **Allowed and expected:** a necklace sways as the wearer moves, a dress moves with her, a scarf drapes and settles, light glints, hands pick it up, a lid lifts, fingers run along it. Real objects move; the model should show that, not freeze the product.
- **Forbidden:** the product morphing: colours changing, parts appearing or vanishing, length or size changing, material shifting (silver to gold), the shape re-drawing. That is identity drift.

The test: in every frame, is this **the same physical object** as the starting frame, just a moment later? If yes, the motion is fine. If the object itself has changed in any way, that is the failure this rule prevents.

If the user wants motion that is hard to render without drift (a fast 360° spin of the product, an extreme close-up on one small part), suggest a camera move around a stiller product: same idea, less drift. A person naturally moving while wearing or holding the product is exactly what we want.

**A sparse prompt beats a pretty prompt when the product is at stake.** Re-read this rule before every generation. This is the number one failure.

## Other principles

- **Accuracy is locked at the starting frame.** Bad frame in, bad video out. Pick a frame where the product is clearly right.
- **Short.** 5 to 8 seconds. Performance ads rarely need longer. For 15s or more, confirm first; it is expensive.
- **Subtle beats dramatic** for premium brands: slow push-in, a glint, fabric drift, a hand reveal, a box opening. Avoid swirls, warps and fast pans; they also cause product drift.
- **Ratios:** 9:16 by default (Reels, TikTok, Stories). 1:1 and 4:5 for feed. Confirm; three ratios is three times the cost. Make the starting frame in the same ratio as the video.
- **Draft only.** Local files for review.

## Workflow

### 1. Brief

- **Product**
- **Motion idea**: what moves ("slow push-in on the mug on a linen cloth, sunlight moving across it", "hands lift the box lid and take the candle out")
- **Duration**: default 5s
- **Ratios**: default 9:16
- **Audio**: out of scope (silent clip; add sound later)
- **Starting frame**: a file, or make one with `product-ad-images` first

### 2. Starting frame

If the user gives one, confirm it exists and look at it: is the product correct and clearly visible? If not, make one with `product-ad-images` and save it into the same dated folder as the video.

### 3. Pick the model

- Connector: `models_explore` (recommend, type video, describe the motion and that it starts from one frame). Check its ratios and durations before committing.
- CLI: `higgsfield model list --video`, then `higgsfield model get <job_type>` for ratios and durations.
- A safe default: Kling 3.0 (`kling3_0`), 5s, `--mode std`, `--sound off`. Kling 3.0 supports 9:16, 1:1 and 16:9 only. For 4:5 pick a model that lists it, or render 1:1 and crop.

### 4. Write the motion prompt

```
[Camera: slow push-in / static / gentle orbit / tilt up]. [Subject motion: hand enters frame /
lid lifts / steam rises]. [Light: sun moves across / shadow softens]. [Mood: calm, romantic,
anticipatory]. Premium [BRAND] look. Preserve the exact [BRAND] [PRODUCT] from the starting frame
throughout the entire clip; do not alter its form, materials or composition.
```

Short and concrete. Video models invent things when prompts get poetic.

Example (made-up brand "Northwind Studio"):
```
Static camera with a very slow push-in. Steam rises gently from the mug and a hand slides in from
the right to lift it a few centimetres. Morning sun shifts slightly across the counter. Calm,
unhurried. Premium Northwind Studio look. Preserve the exact Northwind Studio stoneware mug from
the starting frame throughout the entire clip; do not alter its form, materials or composition.
```

### 5. Generate

Connector:
1. Upload the starting frame with `media_upload` (if not already).
2. `generate_video` with the chosen model, the frame as start image, the prompt, ratio and duration.
3. `job_display` (or the job tools) for the result; download it.
4. Each extra ratio is a separate generation and cost.

CLI:
```bash
higgsfield generate cost kling3_0 --prompt "$(cat motion.txt)" --start-image "<job>/starting_frame.png" \
  --aspect_ratio 9:16 --duration 5 --sound off
higgsfield generate create kling3_0 --prompt "$(cat motion.txt)" --start-image "<job>/starting_frame.png" \
  --aspect_ratio 9:16 --duration 5 --sound off --mode std --wait --wait-timeout 20m
curl -L -o "<job>/video_9x16.mp4" "<url printed above>"
```

### 6. Save

```
<Projects folder>/YYYY-MM-DD_<concept-slug>/
  starting_frame.png
  video_9x16.mp4
  video_1x1.mp4     (if asked)
  video_4x5.mp4     (if asked)
  video_9x16.txt    suggested post or ad caption (one beside each video)
  BRIEF.md          prompt, model, starting frame path, duration, ratios, credits spent, status
```

Write the caption `.txt` in the brand template's voice. No claims the product cannot back up.

### 7. Report back

- Concept, duration and ratios made
- Files saved (full paths)
- Credits spent and balance left
- Quality flags: warping, product drift mid-clip, odd motion
- Next step: re-generate, a different motion idea, a longer cut, or an end card

## What you get

- `<Projects folder>/YYYY-MM-DD_<concept-slug>/video_<ratio>.mp4`: 5 to 8s silent clips
- A `.txt` caption beside each video
- `starting_frame.png` and `BRIEF.md` (prompt, model, settings, cost, status)

## Common problems

| Problem | Fix |
|---|---|
| Product warps mid-clip | Motion too aggressive or the frame was unclear. Use a cleaner frame; reduce motion; prefer a camera move around a still product. |
| Colours or parts change mid-clip | The model is re-drawing the product. Strip product descriptors and keep the "preserve the exact product" line. |
| Wrong aspect ratio, or the model refuses it | Some models only support certain ratios (Kling 3.0: 9:16, 1:1, 16:9). Check `higgsfield model get <job_type>` or `models_explore` before committing. |
| Edges of the product cut off | Starting frame in a different ratio from the video. Make the frame in the same ratio. |
| Unwanted sound | Kling 3.0 defaults to sound on. Add `--sound off`. |
| Cost higher than expected | Multiple ratios and longer durations multiply. Run `generate cost` first. |
| Job still running after 10 minutes | Use `--wait-timeout 20m`, or `higgsfield generate wait <job_id> --timeout 20m`. |
| CLI "not logged in" | `higgsfield auth login`. |
| CLI "Invalid types" | Check option names and types with `higgsfield model get <job_type>` (underscores, e.g. `--aspect_ratio`). |
