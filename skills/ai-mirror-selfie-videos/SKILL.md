---
name: ai-mirror-selfie-videos
description: Makes TikTok Shop affiliate videos with an AI model wearing a trending product, always shot as a mirror selfie with the face hidden behind the phone, so the AI tells (faces and hands) never show and it reads as a real outfit check. Finds a trending product if needed, generates the stills and motion clips on Higgsfield (connector or CLI), and multiplies 3 clips into 9 or more posts. Use when someone says "make a TikTok Shop video for this dress", "AI model wearing this outfit", "mirror selfie video", "find me a trending product to promote", "affiliate video without filming myself", "outfit check video", or "scale my TikTok Shop content".
---

# AI mirror-selfie videos

Makes TikTok Shop affiliate content with an AI model in a mirror selfie. The model wears the product; the face stays hidden behind the phone or hair. This is the most scalable, lowest-risk way to make convincing outfit content, because the mirror selfie plus hidden face hides the two biggest AI tells: uncanny faces and broken hands.

The finished cut (hook, captions, every order of the clips) is done by `tiktok-shop-editor`. This skill makes the clips and can also do a quick compose on its own.

## Use it for

- "Make me a TikTok Shop video for this linen co-ord"
- "Generate a mirror selfie of a model wearing this dress"
- "Find me a trending summer outfit and make content for it"
- "I want affiliate videos without filming myself"

Do not use it for:
- Videos where the user is on camera (`footage-editor`)
- Brand ads with real product photography (`product-ad-images`, `product-ad-videos`)
- The faceless treadmill format (`faceless-treadmill-videos`)
- Anything that puts words in a real person's mouth or makes a recognisable likeness of someone without consent

## Before you start

1. Read `~/.claude/video-kit/settings.md`. If it is missing, say so and run the `video-kit-setup` skill first. Note `Projects folder`, `Brand template` and the `Higgsfield` line.
2. Read the brand template. It sets the account's persona and voice, products or categories to avoid, and caption style.
3. Check the tools:
   - **Higgsfield**, one of:
     - Connector (MCP): the Higgsfield tools are listed (`generate_image`, `generate_video`, `media_upload`, `balance`). If they are not loaded, search for them with ToolSearch.
     - CLI: `higgsfield account status` works. If it says you are not signed in, the user runs `higgsfield auth login`.
     - Neither: say so, point to `video-kit-setup`, and stop.
   - `ffmpeg` and `ffprobe` (`brew install ffmpeg` if missing).
   - `python3 -c "import PIL"` for captions (`python3 -m pip install Pillow`).
   - On Windows (Git Bash): `winget install Gyan.FFmpeg` for ffmpeg, and type `python` instead of
     `python3` everywhere in this skill.

## Spending credits (read every time)

- Before any generation, say what you will make, how many, and the cost in credits, then wait for a yes. One yes covers the batch described. Anything extra needs a new yes.
- Check the price first: CLI `higgsfield generate cost <model> ...` (free, makes nothing), or the connector's cost/balance tools.
- Never tell yourself a small spend does not matter. The rule is consent, not the amount.
- If the user's Higgsfield plan includes unlimited generations for a model in the web app, they can make the clips there by hand for free using the prompts below, and drop the files into the job folder. Offer this.
- Stop after 2 failed generations of the same shot and ask. Do not loop.

Typical prices seen at the time of writing (check, they change):

| What | Model (CLI job type) | Credits |
|---|---|---|
| One still, 1k, 9:16 | Nano Banana 2 (`nano_banana_flash`) | ~1.5 |
| One still, 2k | Nano Banana 2 | ~2 |
| One 5s clip, silent, standard | Kling 3.0 (`kling3_0`, `--sound off`) | ~7.5 |
| One 5s clip, with sound | Kling 3.0 | ~10 |
| One 6s clip | Minimax Hailuo (`minimax_hailuo`, needs a start image) | check with `generate cost` |

A normal product (3 stills + 3 clips) is about 27 credits. Day-one setup (model + hook) is about 15 credits, once.

## How to call Higgsfield

Use whichever route settings says is connected. Full examples are in `references/higgsfield-calls.md`.

**Connector (MCP):** `media_upload` each reference image, then `generate_image` (model Nano Banana 2, aspect ratio 9:16, the uploaded IDs as image references) or `generate_video` (Kling 3.0, start image = the approved still, 9:16, 5s). Wait with `job_display` or the job tools, then save the file.

**CLI:**

```bash
# price check (free)
higgsfield generate cost nano_banana_flash --prompt "..." --aspect_ratio 9:16
# still from references (local paths upload automatically)
higgsfield generate create nano_banana_flash --prompt "$(cat prompt.txt)" \
  --image "<job>/product/listing.png" --image "<Projects folder>/_reusable/model/model_ref.png" \
  --aspect_ratio 9:16 --resolution 1k --wait
# motion clip from the approved still
higgsfield generate create kling3_0 --prompt "$(cat motion.txt)" --start-image "<job>/stills/A.png" \
  --aspect_ratio 9:16 --duration 5 --sound off --mode std --wait --wait-timeout 20m
```

`--wait` prints the result URL. Download it with `curl -L -o "<job>/clips/A.mp4" "<url>"`. Use `higgsfield model get <job_type>` to see every option a model accepts.

## One-time setup (only if missing)

### Make your model

Every video uses the same model so the account looks like one person. Faces are hidden, so her identity is her body shape, skin tone, hair, nails and phone.

If `<Projects folder>/_reusable/model/model_ref.png` does not exist:
1. Ask the user to describe the model (age range, build, skin tone, hair colour and length, nail style, phone and case). Offer a default if they have no view.
2. Generate 4 candidates with the model prompt in `references/prompts.md` (Nano Banana 2, 9:16, about 6 credits for 4).
3. The user picks one. Save it as `_reusable/model/model_ref.png` and write `_reusable/model/model.md` with the description, so every later prompt repeats the same details.

Never base the model on a real person.

### Make your reusable hook (clothing)

`tiktok-shop-editor` opens every clothing video with a 1-second hook: a grey poly-mailer flies in and hits the model on the sofa while she is on her phone. Make it once (about 9 credits):
1. Still: the model sitting on a sofa looking down at her phone (prompt in `references/prompts.md`).
2. Clip: Kling 3.0 from that still, 5s, with the package flying in from off-screen and hitting her.
3. Find the impact moment and cut exactly 1.0s around it:
   `ffmpeg -ss <start> -i hook_raw.mp4 -t 1.0 -c:v libx264 -crf 18 -an "<Projects folder>/_reusable/hooks/package-hook.mp4"`
4. Reuse it forever. Do not remake it per product.

## The core rule: mirror selfie, face hidden

Non-negotiable for every video:

- **Always mirror-selfie POV.** We see the model in the mirror, phone visible in her hand. The most-watched outfit format on TikTok and the most forgiving of AI artefacts.
- **Face hidden or rarely shown.** AI faces are the number one tell. Hide them by:
  - phone held in front of the face (most common)
  - hair falling over the face as she looks down
  - head turned away from the mirror
  - face cropped out at the top of the frame
  - looking down at the phone screen
- **Only the phone hand visible.** Hands are the number two tell. The other hand goes in a pocket, behind her back, holding a bag, or out of frame.
- **The outfit is the hero.** Clearly in frame, well lit, easy to identify.
- **The phone in the mirror is the proof of life.** It sells "real person, real outfit check" more than anything else.

## Workflow

### 1. Find the product

- **User names it.** Go to step 2.
- **User names a niche** ("trending summer outfits"). Search the web, for example: `TikTok Shop trending summer outfits women <year>`, `viral TikTok Shop products women clothing this week`. Report 3 to 5 options: brand, price, why it is trending (review count growth, hashtag activity), and whether it has an affiliate programme.
- **User says "you pick".** Propose one product with a reason: season, proven category.

Make the job folder `<Projects folder>/YYYY-MM-DD_<product-slug>/` and save into `product/`: 1 to 3 listing images, the product URL, and `description.md` (price, sale status, fabric, sizes, key features, affiliate link if given). Captions are written only from this file.

### 2. Plan the scenes

Use at least 2 different settings per product. Vary them across products so the account does not look like one set.

| Scene | Feel | Fits |
|---|---|---|
| Bedroom full-length mirror | Cosy, casual | Sundresses, loungewear, casual-cool |
| Bathroom mirror, sink in frame | Getting ready | Going-out outfits |
| Wardrobe door mirror | Outfit of the day | Versatile pieces, work to evening |
| Hallway mirror | About to head out | Outerwear, statement pieces |
| Gym mirror, kit behind | Sporty | Activewear |
| Shop changing room | "Found this..." | Trending pieces |
| Hotel room mirror | Travel | Holiday wear |
| Flat with plants | Aspirational | Linen, neutrals |

Match scene to product: linen in a gym mirror reads wrong; the same outfit in a sunny flat reads right. Every background needs depth (furniture, plants, frames, window light). Never a plain wall.

For the `tiktok-shop-editor` structure, plan: **A** wide fit in scene 1, **B** close-up detail, **C** wide in scene 2.

### 3. Generate the stills

Nano Banana 2, 9:16, references: the product listing image(s) and `model_ref.png`. Use the still prompt in `references/prompts.md`. It must spell out:
1. Mirror selfie: "viewer sees the reflection, phone held by the model visible in the mirror"
2. Face hidden, explicitly: "face hidden behind the phone held at face height" (or hair / turned away)
3. Hands: only the phone hand; the other hand in a pocket or out of frame
4. The outfit, described exactly from the listing (fabric, colour, cut, fit, length)
5. The setting and light, with a few real details ("soft afternoon light through sheer curtains, plant lower left")
6. 9:16 portrait

Make 2 to 4 candidates per shot into `<job>/stills/`. Reject a still if:
- any of the face shows
- the hand is wrong (count: four fingers and a thumb)
- the phone in the hand does not match the phone in the mirror
- the outfit differs from the listing
- the body proportions look off
- the light looks "AI" (too even, too symmetrical, too cinematic)

### 4. Animate the stills

Kling 3.0 image-to-video, 5s, 9:16, sound off, start image = the approved still. Keep motion **small**. Use the motion prompt in `references/prompts.md`.

Avoid:
- big turns (they flash the face)
- hands moving near the face (extra fingers appear in motion)
- full body spins (impossible joints)
- walking (the gait looks off)

Save to `<job>/clips/A.mp4`, `B.mp4`, `C.mp4`.

### 5. Finish

Default: hand over to `tiktok-shop-editor` for the hook, caption and every order of the clips.

Quick compose without the editor (2 to 3 clips chained, 15 to 25s):
```bash
python3 ~/.claude/skills/ai-mirror-selfie-videos/scripts/build_combos.py --clip A=<job>/clips/A.mp4 --clip B=<job>/clips/B.mp4 \
  --clip C=<job>/clips/C.mp4 --grade --trim-start 0.1 --singles \
  --prefix <Brand>_<ProductSlug> --tag combo- --out-dir <job>/finals \
  --post-caption-file <job>/post_captions.txt
```
- `--grade` adds a light, natural grade (`eq=contrast=1.04:saturation=0.98:gamma=1.02`). Keep it natural; cinematic grades give AI away faster.
- Captions: make PNGs with `scripts/make_caption.py` and add `--caption`. Good beats: "obsessed with this set", "summer linen co-ord under £35" (only if true), "outfit linked", "selling out fast" (only if true).
- No music baked in. The user adds a trending sound at upload.

### 6. Stop

Write `<job>/BRIEF.md`: product link, affiliate link, the post caption per video (with `#ad`), suggested sounds if known, and the posting plan. Then stop. Do not post, and do not make more variations nobody asked for.

## Turn 3 clips into 9 or more posts

One session gives 3 or 4 short clips of the same product. Do not post each once and stop. Multiply them.

**The maths.** 3 clips A, B, C:
- 3 standalone posts (A, B, C, about 5 to 6s each)
- 6 orders of all three (ABC, ACB, BAC, BCA, CAB, CBA, about 15 to 18s each)
- = **9 posts** from one short session

4 clips: 4 standalone + 24 orders of three + 24 orders of four = **52 candidates**. Pick the strongest 10 to 15.

**Why TikTok treats them as different videos.** The recommender weighs cuts and visual flow, not raw frames, so a new order is a new video. Viewers see your latest post and maybe one before it; they do not notice yesterday's was the same clips reordered. Change the sound and caption each time and every post is distinct.

`scripts/build_combos.py --singles` renders the 3 standalones and all 6 orders in one go (about a minute).

**Posting plans:**
- Plan A, daily for 9 days: A, B, C standalone on days 1 to 3, then ABC, BCA, CAB, ACB, BAC, CBA.
- Plan B, twice a day for 4 to 5 days: a short standalone in the morning, a combo in the evening. Never the same clip in both posts on one day.

Rotate captions and trending sounds on every post.

**When not to multiply:**
- The clips are nearly identical. Remake one or two with bigger motion differences first.
- Poses clash between clips (one ends facing left, the next starts facing right). Spot-check before rendering the lot.
- High-ticket products (large commission per sale). Fewer posts, more craft.

## AI tells to check before approving anything

- Any face visible, even for a moment
- Wrong finger count (zoom in on the hand)
- Phone in hand not matching the phone in the mirror (same case, same angle)
- Floating or impossible jewellery: bracelets through skin, earrings on hidden ears, watches on the wrong wrist
- Perfectly lit, symmetrical faces where any face shows
- Plastic-smooth skin (real phone photos show texture)
- Background physics: plants through walls, impossible frames, shadows going different ways
- A "mirror" that shows a different room instead of what is in front of it
- Fabric patterns that visibly tile

When in doubt, generate more and choose strictly.

## Disclosure rules (hard, tell the user)

Put these in every `BRIEF.md`, not in the video:
- **The upload caption carries `#ad` or `#affiliate`**, visible without tapping "more" (UK ASA, US FTC and TikTok rules).
- **Turn on TikTok's "AI-generated content" label.** The model is AI-generated.
- **No misleading claims.** Do not say "skin-perfecting" if the product is not proven to be.
- **No fake reviews.** The AI model is not a customer. No voiceover pretending she bought it or has worn it for weeks.
- **Prices must be live** when posted.
- **Scarcity must be true.** "Selling out" only if it really is.

Affiliate accounts get banned for breaking these.

## What you get

- `<Projects folder>/_reusable/model/model_ref.png` and `model.md` (once)
- `<Projects folder>/_reusable/hooks/package-hook.mp4` (once, for clothing)
- `<job>/product/`: listing images and `description.md`
- `<job>/stills/`: the generated stills (approved and rejected)
- `<job>/clips/A.mp4, B.mp4, C.mp4`: 5s motion clips
- `<job>/finals/`: quick-compose videos with a `.txt` post caption beside each (if you composed here)
- `<job>/BRIEF.md`: links, captions with `#ad`, sounds, posting plan, disclosure reminder

## Common problems

| Problem | Fix |
|---|---|
| Face keeps showing | Put the face-hiding line first in the prompt and name one method ("phone held directly in front of her face"). Remove words like "smiling" or "looking at the camera". |
| Extra fingers or melted hands | Only the phone hand in frame. Regenerate the still; never try to fix hands in motion. |
| Outfit is not the product | Pass the listing image as a reference and describe fabric, colour, cut and length exactly. Use a clean listing shot, not a busy collage. |
| Motion clip flashes the face | Motion too big. Use the small-motion prompt; ban head turns. |
| The model looks different in every video | Always pass `model_ref.png` and repeat the details from `model.md`. |
| CLI says "not logged in" | The user runs `higgsfield auth login`. |
| CLI error "Invalid types" | Check the option names and types with `higgsfield model get <job_type>`. Option names use underscores, for example `--aspect_ratio`. |
| Hailuo error "start_image required" | Pass `--start-image <still>`. |
| Clip has sound you did not want | Kling 3.0 defaults to sound on. Add `--sound off` (it is also cheaper). |
| Combos all look the same | Clips too alike. Make one with a new scene or bigger motion. |
| Render never ends | A looped caption PNG without `-t`. Use the script; it always bounds the input. |

## Scripts

- `scripts/build_combos.py`: renders standalones and every order, with optional hook, captions, grade and silent audio. `--help`.
- `scripts/make_caption.py`: caption PNG inside the TikTok safe zone. `--help`.
