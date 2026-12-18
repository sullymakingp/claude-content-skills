---
name: product-ad-images
description: Makes static product ad images on Higgsfield (connector or CLI), locked to a reference photo of the real product so the product looks exactly right. Produces the three Meta and TikTok ratios (1:1, 4:5, 9:16) by default, cheap 1k drafts first and 4k finals once approved, with a BRIEF.md audit trail. Never launches ads. Use when someone says "make an ad image", "static ad for this product", "new creative concept", "product shot in a kitchen scene", "lifestyle image of my product", "ad creative for Meta / TikTok", or names a product plus a scene.
---

# Product ad images

Makes brand-faithful static ads with Higgsfield's Marketing Studio Image model, using a photo of the real product as the reference so the product is depicted exactly.

## Use it for

- "Make an ad image for the linen lamp shade, cosy evening living room"
- "Static ad for our candle, gift-giving angle"
- "Three new creative concepts for this product"
- A starting frame for `product-ad-videos`

Do not use it for:
- Ad copy, headlines or text on the image (add text afterwards, see below)
- Video (`product-ad-videos`)
- AI models wearing affiliate products (`ai-mirror-selfie-videos`)
- Launching or uploading ads anywhere

## Before you start

1. Read `~/.claude/video-kit/settings.md`. If it is missing, say so and run the `video-kit-setup` skill first. Note `Projects folder`, `Brand template` and the `Higgsfield` line.
2. Read the brand template in full: voice, audience, look and mood, colours, image rules (backdrops to avoid, words never to use, model and audience rules, anything about materials or finishes), and any listed products. Re-read the image rules before every generation. Drift kills brand consistency. If there is no brand template, offer to run the `brand-template` skill first, or carry on with the user's brief and note the risk.
3. Check Higgsfield:
   - Connector (MCP): the Higgsfield tools are listed (`generate_image`, `media_upload`, `balance`).
   - CLI: `higgsfield account status` works (if not signed in: `higgsfield auth login`).
   - Neither: point to `video-kit-setup` and stop.
4. Check the product reference photo exists (see step 2 below).

## Spending credits

- Before any generation, say what you will make (concepts × ratios × resolution) and the cost, and wait for a yes. One yes covers that batch.
- Check prices with `higgsfield generate cost marketing_studio_image --prompt "..." --aspect_ratio 4:5 --resolution 1k` (free) or the connector's cost/balance tools.
- Prices seen at the time of writing: about **2 credits per image at 1k** and **4 at 4k**. Three ratios at 1k is about 6 credits; three 4k finals about 12. Check, prices change.
- Never spend more than about 30 credits on one concept without saying so first. If the balance is below the projected cost, say so before spending.
- Never tell yourself a small spend does not matter. Consent, not the amount.

How to call Higgsfield by connector or CLI: `references/higgsfield-calls.md`.

## Rule zero: the product must be the exact product in the reference photo

**Every prompt must open with wording equivalent to:**

> "The exact [BRAND] [PRODUCT] as shown in the reference image. Preserve every detail (colour, material, form, components) exactly as pictured. Do not invent, alter, add or remove any part of the product."

**Never in a prompt:**
- Any adjective about the product's form, finish, materials, components, fabric or shape
- "a [product] like this", "similar to", "in this style", "inspired by", or anything that lets the model improvise
- Any description that could contradict the reference photo

The prompt only describes the **scene around** the product: light, backdrop, props, hands, model, mood. The product is locked by the reference.

**A sparse prompt beats a pretty prompt when the product is at stake.** Re-read this rule before every generation. This is the number one failure and the most important rule here.

## Other principles

- **Accuracy comes from the reference photo, not the prompt.** Always pass it as an image reference.
- **Follow every image rule in the brand template**, every time.
- **No text in the image.** Image models draw lettering badly. Generate clean; add headline, price or logo afterwards in Canva or Figma, or ask Claude to set it with Pillow.
- **All three ratios by default** (1:1, 4:5, 9:16) unless the user names one. Each ratio is a separate generation.
- **Two passes.** 1k for drafts (concept tests, prompt tuning, accuracy checks, cheap). The brand template's production resolution (usually 4k) for approved finals only. Never ship a 1k image as the final ad. Default to 1k unless the user says "final", "production" or names a resolution.
- **Draft only.** Never upload or launch. Output is local files for review.

## Workflow

### 1. Brief

Ask only for what is missing:
- **Product**: which one
- **Concept**: one line (for example "gift reveal on a birthday morning", "self-treat after a long week", "getting ready for a wedding")
- **Audience**: who it targets (tunes the mood)
- **Placement**: Meta feed, Reels, TikTok, or all (default all → 3 ratios)
- **Ratios**: override if needed
- **Reference photo**: usually the standard hero shot

If the brief is vague, propose 2 or 3 distinct concepts and let the user pick before spending anything.

### 2. Find the product reference

Look in this order:
1. A path the user gives.
2. A product list in the brand template that names a hero image.
3. `<Projects folder>/_reusable/products/<product-slug>/hero.png`.

If none exists, ask for one. Best results: the real product, sharp, evenly lit, plain background, the whole product in frame. Save it to `_reusable/products/<product-slug>/hero.png` so next time it is found. Confirm the file exists with `ls`. If it does not, stop.

### 3. Write the prompt

Template (the lock clause is mandatory and goes first):

```
The exact [BRAND] [PRODUCT NAME] as shown in the reference image. Preserve every detail
(colour, material, form, components) exactly as pictured. Do not invent, alter, add or remove
any part of the product.

Scene: [light, backdrop, props, hands, following the brand template's look].
Model (if any): [matches the brand template's audience].
Composition: [framing for this ratio; leave clear space where text will go later].
Mood: [cues from the brand template].
```

Example (made-up brand "Northwind Studio", product "stoneware mug"):

```
The exact Northwind Studio stoneware mug as shown in the reference image. Preserve every detail
(colour, material, form, components) exactly as pictured. Do not invent, alter, add or remove
any part of the product.

Scene: early morning kitchen counter, low warm sun from a window on the left, a folded linen
cloth and an open book beside it, steam rising. A woman's hands wrap around the mug.
Composition: mug in the lower third, soft empty wall above for a headline.
Mood: slow, calm, quietly premium.
```

Check before submitting:
1. Is the lock clause at the top, word for word?
2. Is there **any** descriptor of the product anywhere else? Strip it.
3. Have you re-read the brand template's image rules? If not, do it now.

### 4. Upload the reference and generate

Connector:
1. `media_upload` the reference photo; keep the media ID.
2. `generate_image` with model `marketing_studio_image`, the prompt, the media ID in `medias` with `roles: ["image"]`, and the `aspect_ratio`.
3. Wait with `job_display` (or the job tools), then download.
4. Repeat per ratio.

CLI:
```bash
for R in 1:1 4:5 9:16; do
  higgsfield generate create marketing_studio_image --prompt "$(cat prompt.txt)" \
    --image "<Projects folder>/_reusable/products/<product-slug>/hero.png" \
    --aspect_ratio "$R" --resolution 1k --wait
done
```
Download each printed URL with `curl -L -o <file> "<url>"`.

### 5. Save

```
<Projects folder>/YYYY-MM-DD_<concept-slug>/
  ratio_1x1.png
  ratio_4x5.png
  ratio_9x16.png
  BRIEF.md
```

`BRIEF.md` is the audit trail for every generation: the exact prompt, model, resolution, reference photo path, upload/media ID, ratios, audience, placement, credits spent and status ("draft, for review"). It makes small variations cheap to re-run.

### 6. Report back

- Concept in one line
- Files saved (full paths)
- Credits spent and balance left
- Any flags (model warnings, wrong ratio, brand-rule edge cases, product drift)
- Next step: variations, a text pass, a 4k final, or a new concept

## Iterating

- **Same concept, new ratio**: re-run step 4 with the new ratio, same prompt and reference.
- **Same concept, prompt tweak**: re-run into a `_v2` subfolder.
- **New concept**: new dated folder.
- **Approved**: re-run the chosen prompt at the production resolution (usually 4k) into a `final/` subfolder.

## What you get

- `<Projects folder>/YYYY-MM-DD_<concept-slug>/ratio_1x1.png`, `ratio_4x5.png`, `ratio_9x16.png` (1k drafts, or `final/` at 4k)
- `BRIEF.md` with prompt, settings, reference, cost and status
- `<Projects folder>/_reusable/products/<product-slug>/hero.png` saved for next time

## Common problems

| Problem | Fix |
|---|---|
| The product looks generic or different | The reference was not passed, or not as an image reference. Check the upload worked and that `--image` (CLI) or `roles: ["image"]` (connector) was set. |
| Details drift (colour, shape, parts) | The prompt described the product. Strip every product word except the lock clause. |
| Backdrop in the brand's graphic colour or a banned setting | Re-read the brand template's backdrop rules. A very common mistake. |
| Text or fake logos in the image | The prompt mentioned words, a sign or a label. Remove them. Add text afterwards. |
| Wrong shape image | Pass `--aspect_ratio` (CLI) or `aspect_ratio` (connector) for every ratio; each is its own job. |
| CLI "not logged in" | `higgsfield auth login`. |
| CLI "Invalid types" or unknown option | Check `higgsfield model get marketing_studio_image`; options use underscores. |
| Model not found | Names change. `higgsfield model list --image` and pick the current Marketing Studio or product model. |
| Draft looks soft | It is 1k. Re-run the approved prompt at 4k for the final. |
