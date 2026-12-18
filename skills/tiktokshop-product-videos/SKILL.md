---
name: tiktokshop-product-videos
description: Make TikTok Shop affiliate videos for packaged products (beauty, gift sets, bundles, anything held in a hand). Research the listing, pull the brand's own product images, voice the scripts with ElevenLabs, then build the videos either from the user's real footage (preferred) or from label-accurate AI hand-held stills and short AI clips (Higgsfield, with Nano Banana Pro and Kling), with burned-in captions, a price line and optional motion inserts, then write captions and hand over for scheduling. Use when the user says "make videos for [product]", "do the same for these products", "new TikTok Shop product", "make 3 videos each", "reuse the clips with new voiceovers", or names a TikTok Shop product and price. Not for mirror-selfie outfit videos or general editing of the user's own footage.
---

# TikTok Shop product videos (hand-held, price-led)

> Part of the `tiktokshop-playbook` (the whole process, in order, with the rules behind it). Start there for a new batch.

Two routes, both proven over a few hundred posts: **real footage** (the user films the product; costs nothing and
passes TikTok Shop's still-frame policy most easily) and **AI clips** (hand-held stills and 3-second clips generated
from the brand's product photos; costs credits). Prefer real footage; use AI clips when the user OKs credits for
that batch.

## Before you start
1. Read `~/.claude/video-kit/settings.md` (projects folder, voice ID, Higgsfield status) and
   `~/.claude/video-kit/brand.md` (voice, look, colours).
2. Read `~/.claude/skills/tiktokshop-playbook/references/brand-rules.md`. If any answer in Part 2 is still `____`,
   ask the user those questions and save the answers there before making anything.
3. Folders follow the playbook's layout (`<your Projects folder>/tiktok-shop/`).

## Rules (don't break)
- Paid AI credits only when the user OKs them for the batch, and **save credits**: one big item per still,
  3-second clips, no more than 2 retries on the same shot (then change the shot).
- Every generation prompt ends "filmed on an iPhone". No faces unless brand-rules.md allows them; no phone in frame.
- **Never let AI invent label text.** Check every label you can read; tiny unreadable print is OK.
- Only claims in the brand's own description (plus any brand-rules.md allows). No fake testimonials, no invented stats.
- "Was" price and urgency ("before the sale's gone") **only if the strike-through is live on TikTok today**.
- **No brand photos as video content** (no push-ins, pans or slideshows): TikTok Shop treats them as still-frame
  content and removes the product links. See `tiktokshop-policy-check`.
- Never use another creator's footage.
- Never press Post or Schedule without the user's go-ahead for that batch.

## 0. Set up the product (ask the user only for what's missing)
Folder: `products/<Product>/` with `listing_screens/` (screenshots from the TikTok app: price, strike-through,
product ID, variant shown), `official_description.txt`, `official_images/`, `BRIEF.md`. Add a row to
`products/<Product>/PRODUCTS.md` (TikTok price, was-price, product ID, seller).
- **Brand images:** many brand stores are Shopify. `https://<store>/search/suggest.json?q=<name>&resources[type]=product`
  finds the handle; `https://<store>/products/<handle>.js` lists every image (`media[].src`, `alt` = variant) and
  variants with prices. Download to `official_images/<variant>/`.
- **Match the exact variant on the TikTok listing.** Brands often sell near-identical variants (e.g. a plain and a
  decorated edition of the same set); generating the wrong one wastes credits. Compare against the listing
  screenshot before generating.
- Bundles with flavours or shades: pick one, list its exact contents from the description, check its price with the user.

## 1. Scripts and voice
- **Write scripts with the `tiktokshop-scripts` skill first.** It rotates price / emotion / blend lanes and pairs every
  script with a first-3-seconds visual hook.
- Typically 3–6 scripts per product, 45–80 words. Item mentions in the order the shots will show them. End: "I've
  linked it below" (+ urgency only if the strike-through is live).
- ElevenLabs MCP `text_to_speech` with the voice ID from brand-rules.md (or settings.md), on a model that reads audio
  tags, starting from stability 0.5, similarity 0.8, style 0.5, one expression tag at the hook and one mid-script,
  `output_directory` `work/vo/<TAG>`. Write prices as words ("twenty-four pounds").
- Word timings: ElevenLabs `speech_to_text` (or local Whisper) on each file → words.json. Tighten the gaps between
  sentences so there's no dead air, and check the first consonant isn't clipped.

## 2. Real footage route (preferred)
- Tone-map phone HDR clips first (`avconvert ... -p Preset1920x1080` on a Mac).
- Map moments with 1–4 fps labelled contact sheets and note exact in-points: drops into frame, hands-free close-up
  pans, wide line-ups, the point-down at the end.
- Measure sharpness per frame and use only sharp stretches (handheld glides and fast hand moves smear).
- Build each video from an edit spec: shots cued on spoken words from words.json, captions in big boxes synced to the
  words, each shot's caption placed where it won't cover the product. Clip sound muted; the voiceover is the only
  soundtrack.
- Prefer hands-free close-ups for item mentions; check every frame with hands in it against brand-rules.md and swap
  shots where an arm shows above a caption.
- Cue words: words.json is what the transcription heard, so cue on that spelling and check "#n" counts ("the"
  appears early in most scripts).
- **Motion pass:** give locked-off shots a gentle camera move (smooth push-ins, never past the source's detail, so no
  fuzzy zoom), and leave real moving shots with just a soft settle. Every video needs 3+ real moving clips; still
  shots and push-ins only now and then, because stills read as low quality on TikTok Shop.
- Render with the user's editor (`footage-editor` in this repo, or their own) at 1080x1920.

## 3. AI clip route (Higgsfield; credits)

### 3a. References in
Load the Higgsfield tools: generate_image_batch, generate_video_batch, jobs_wait, media_import_url, media_upload,
media_confirm, balance.
- Brand CDN images: `media_import_url` (no upload step). Local crops: `media_upload` → PUT → `media_confirm`.
- Record media IDs and job IDs in the product's BRIEF.md.

### 3b. Stills (Nano Banana Pro, 9:16)
Shot list per product (5–7): each item held big in a hand · one or two texture beats (cream on a fingertip, foam in
a palm, a scoop of scrub, a lip-oil wand) · one line-up of 3–4 large items at most. Skip: lid lifts, open-box
interiors, full-set line-ups with 6+ items (they always garble).

Prompt template (hand and setting are examples; take them from brand.md and brand-rules.md):
"A hand with a <nail/skin description> holds the <Brand> <Item> in <Variant> close to the camera, upright with the
label facing the camera: <colour/shape/lettering>, copied exactly from the reference image. Behind, out of focus,
<a setting with depth: a wooden side table, a linen curtain with soft daylight and a vase of dried flowers>. Only the hand
and wrist are visible: no face, no body, no phone in the picture. Do not invent, change or add any text; where small
print cannot be copied exactly leave it soft rather than misspelled. Casual vertical phone photo, slight handheld
imperfection, realistic, filmed on an iPhone."

QC: download, contact sheet, then zoom-crop every label next to the official image. Reject invented words,
misspelled brand names, invented products or food in boxes. Clear lids can show print twice (a real reflection),
which isn't a garble.

### 3c. Motion (Kling, standard, 3 s, sound "off", 9:16)
Prompt template: "<small motion: tilt a few degrees / lift toward camera / turn and back / wand lowers / fingertip
lifts cream>. The <item> is rigid and keeps its exact shape; the label stays still and readable, no morphing, no new
text. Natural handheld phone movement: slight shake, gentle drift, breathing wobble, as if filmed on an iPhone.
Filmed on an iPhone."
- Pass sound as the string `"off"`: a boolean false was once read as "on" and charged extra.
- QC: `ffmpeg -vf fps=2,tile` strips, and zoom any frame where a label turns. Labels usually garble when an item
  turns side-on, comes very close, or a hand rubs cream. Trim clean ranges to `<clip>_clean.mp4`
  (`ffmpeg -t <s> -an`). Low-resolution models garble labels; don't retry a failed shot type twice.
- Hand-held clips of a hand moving the product passed TikTok Shop's still-frame check; brand photos with a push-in
  did not.

### 3d. Edit
Same spec idea as the real-footage route: segments cut on spoken words, one price line on screen (wording varies per
video, e.g. "£24 for ALL of this" / "instead of £70?!" — example prices; no urgency words if there's no live sale),
optional item cards. Keep every segment on the same colour tags and timescale, or ffmpeg rebuilds filters mid-video
and drops overlays after an insert. Stretch a clip at most 1.4x, then hold.

## 4. Inserts (free, local)
From the `motion-styles` skill, in the brand's colours from `~/.claude/video-kit/style.json`:
- kinetic type: `--phrase "£19.99 instead of £45" --accent-word "£19.99"` (example prices)
- comic book: `--caption "Me checking the price" --sfx-word "£24?!" --bubble "Instead of £70?!"`
- split-flap: `--line1 "WAS £70" --line2 "NOW £24"` (check the font has a £ glyph; otherwise drop the symbol)
At most one insert per video, 2.5 s or shorter, never first. In zsh, pass flags with spaces through arrays.

## 5. Check, caption, hand over
- Run the playbook's step 8 checks (reviewer agent, still-frame share, black last frame, contact sheet, ffprobe).
- `<video>.txt` beside each mp4: plain, product + price + what's inside, ending as brand-rules.md says, different
  wording per video. `<video>.headline.txt`: 2–5 words.
- Show the user one of each style, then hand over to `tiktok-shop-upload` on their go-ahead. Mix products
  through the day so the same one isn't back to back, and keep sale-price videos inside the sale.

## Volume mode (10–25 videos from clips you already have)
1. Write N scripts (vary the formula: 3 reasons, don't-buy, gift-for-X, routine, Secret Santa, stocking filler,
   round-up of several products). Price-only hooks (no "was" or urgency) stay true if a sale ends.
2. Fire the ElevenLabs calls in parallel (10 per message), then get word timings for all of them in one loop.
3. Keep a per-product "clip pool": item → clips + caption text, hook shots, fillers, end shot. A small script can
   then build specs from a recipes file (name, product, voice tag, style, price line, seed): it cuts on item words,
   rotates clips by seed, never repeats a clip back to back, and puts any insert after the last item.
4. Render in the background, one or two at a time, then make a contact sheet per video and check every row (caption
   on the right product, price line on throughout, insert present where expected).
5. Captions in one Python dict → `.txt` files.

## Costs (example, late 2026; check `balance` before and after)
Nano Banana Pro about 2 credits per still · Kling standard 3 s about 4.5 credits · inserts and edits free · ElevenLabs
per voiceover. Typical: 35–40 credits per product for 3 videos, about 13 per video. Real footage: free.
