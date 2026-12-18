---
name: tiktokshop-playbook
description: The start-to-finish playbook for a batch of TikTok Shop affiliate videos made from real product footage, through to scheduled posts in TikTok Studio. Footage in (sort, tone-map, sharpness map) → product facts and listing → problem-first scripts → AI voiceover → shots and inserts → edit spec → 1080p render → checks (reviewer agent, still-frame policy, black last frame) → caption, headline and link name → schedule → results. Each step says which detailed skill to open and the rule behind it. Use this first whenever the user drops new product footage, says "make videos for [product]", "new batch", "fill the queue", "what's the process", or asks how a TikTok Shop video gets made; then follow the step it points to.
---

# TikTok Shop playbook

This is the order of work for a batch of TikTok Shop affiliate videos, and the reasons behind each step. It was
built from a few hundred posted videos and the corrections made along the way. The detail lives in other skills;
this file tells you which one to open at each step:

| Step | Detail skill |
|---|---|
| Scripts, hooks, lanes, tone, opening shots | `tiktokshop-scripts` (+ its `references/hooks.md`, `visual_hooks.md`) |
| Voice, edit, render, AI clips | `tiktokshop-product-videos` |
| Still-frame policy and violation notices | `tiktokshop-policy-check` |
| Upload, product link, headline, schedule, queue count | `tiktok-shop-upload` |
| Second-opinion quality check | the `video-reviewer` agent (`agents/` in this repo) |

## Before anything: settings and brand rules

1. Read `~/.claude/video-kit/settings.md` (projects folder, voice ID, Python command). If it is missing, run the
   `video-kit-setup` skill.
2. Read `~/.claude/video-kit/brand.md` (voice, look, words never to use). If it is missing, run `brand-template`.
3. Read [references/brand-rules.md](references/brand-rules.md) in full. Part 1 holds the general TikTok Shop
   rules every step follows. If any answer in Part 2 ("Your brand's rules") is still `____`, ask the user those
   questions now and write the answers into the file. Don't guess an account name, a claim or a voice.

The user's latest message beats the brand files; the brand files beat this skill.

## Where things live

Everything happens in one shop folder, `<your Projects folder>/tiktok-shop/` (below: `shop/`). Suggested layout:

```
shop/inbox/                       the user drops new clips here (any name). Empty it after sorting.
shop/products/<Product>/          one folder per product
    footage/                      the original clips, moved here from inbox
    official_description.txt      the brand's own wording: the only source of claims
    official_images/              the brand's product photos (reference only, never video content)
    BRIEF.md                      listing ID, price, link name, can/can't say, footage map
    SCRIPTS.md                    the batch's scripts with lane + hook ID
    PRODUCTS.md                   one row per video: lane, hook, length, headline, slot, status
shop/products/FILMING_LIST.md     what to film next and how (phone settings, shots)
shop/work/footage/<product>/      tone-mapped clips + sharpness maps (what edit specs cut from)
shop/work/vo/<TAG>/               voiceovers and word timings
shop/outputs/<Product>/           finals: <name>.mp4 + <name>.txt (caption) + <name>.headline.txt
shop/research/                    reference breakdowns, RESULTS.md, weekly reviews
```

If the user already has a layout, use theirs and note it in settings.md.

## Rules that hold at every step (and why)

The full list is Part 1 of [references/brand-rules.md](references/brand-rules.md). The ones that shape the process:

- **Truth.** Claims only from the brand's description and the listing that day; no invented testimonials; urgency
  only while it is live.
- **Problem first.** Every script opens on a real moment the buyer has lived, not on the product. *Why: in the
  batches this was built on (~140 posts reviewed), situation hooks ran 1.5 to 2.9 times a normal post; feature lists
  ran about a third of one.*
- **Every video is voiced, raw clip sound muted.** Text-only videos and muffled room sound both read as low quality.
- **No reposted footage, no still-frame content.** At least 80% real moving footage, real footage in the hook, no
  brand-photo pans. Footage is therefore the bottleneck: when the queue runs low, ask the user to film.
- **Picture.** 1080x1920, sharp frames only, no zoom past the source's detail (1080p clips about 1.06x at most, 4K up
  to about 1.9x), 3+ real moving shots per video, a background with depth.
- **What may be shown** (faces, hands, the home) comes from Part 2 of brand-rules.md.
- **Per-post choices** (slot times, link-name wording, product order) can be randomised by a small script seeded from
  the operating system and logged, rather than picked by Claude, so they don't fall into a pattern.
- **The user's go-ahead** before Post or Schedule. Never sign in or out, solve CAPTCHAs or change Studio defaults.
- **Credits:** real footage costs nothing. Paid AI generation (images, clips) only when the user OKs it for the batch.

## The process

### 0. Check where we are (2 min)
- Count the Studio queue (JS in `tiktok-shop-upload` → "Checking the whole schedule"). The cap is 50 scheduled
  posts; the posting rate comes from brand-rules.md.
- Note when the queue runs out and which products are in it, so a new batch doesn't sit next to the same product.
- Read the newest review in `shop/research/`: which products and hook types are winning.

### 1. Footage in (10 min per product)
1. Look at every clip in `inbox/`, work out which product it shows, and move it to `products/<Product>/footage/`
   (new product → make the folder). Nothing stays in the inbox.
2. Tone-map phone HDR clips (iPhone HLG looks washed out in most editors). On a Mac:
   `avconvert -s <in.MOV> -o work/footage/<product>/<Name>.mov -p Preset1920x1080 --replace`
   (4K clips: `-p Preset3840x2160`, which keeps the detail for punch-ins). Elsewhere, an ffmpeg build with zscale
   and a tone-map filter does the same job.
3. Measure sharpness per frame (Laplacian variance with OpenCV, or `review_kit.py` on the clip) and note the sharp
   stretches. Handheld glides and fast hand moves smear.
4. Make 1 to 4 fps labelled contact sheets and write the **footage map** in BRIEF.md: sharp time ranges, what each
   range shows (pour, label to camera, line-up, in hand, point-down), where hands are, plain-wall shots to avoid,
   label legibility. Specs are written from this map, so be exact.

### 2. Product facts (15 min, new product only)
- Find the listing in Studio's product showcase (a throwaway upload draft gets you to the picker; discard it after).
  Note the product ID, stock and the 30-character link name. Read the price on the public product page, not the picker.
- Brand site: many are Shopify, so `https://<store>/products/<handle>.js` gives the description, variants, prices and
  every image. Save `official_description.txt` and `official_images/`.
- Write BRIEF.md: listing, link name, **can say / can't say** (from brand-rules.md plus the description), footage map.

### 3. Scripts (open `tiktokshop-scripts`)
- Usually 6 per product: 2 price, 2 emotion, 2 blend lanes, each with a hook ID.
- Problem-first shape: the buyer's problem (0–3 s) → feel it → the turn → 2–3 proofs that fix it → price as
  permission → soft close back to the moment. Run the swap test and the truth checks.
- Length: write for about 17–25 s after the edit (thin footage → shorter).
- For each script also write 4–8 burned-in caption lines (6 words or fewer, the first reads as the hook with the
  sound off), a 2–5 word TikTok headline and the post caption.
- Save to `products/<Product>/SCRIPTS.md`. Show the user before voicing when it's a new product or a new lane.

### 4. Voice (5 min for 6)
- ElevenLabs `text_to_speech` (MCP connector) with the voice ID from brand-rules.md / settings.md, on a model that
  reads audio tags such as `[excited]`. A good starting point: stability 0.5, similarity 0.8, style 0.5. Fire all
  calls in one message, `output_directory` `work/vo/<TAG>`.
- Get word timings (ElevenLabs `speech_to_text`, or local Whisper) and tighten the gaps between lines so there is
  no dead air. Save the timings as words.json beside the audio.
- Listen to the first second of every file. If a first consonant is clipped, add a little padding before the first
  word and redo the tightening.

### 5. Shots and inserts
- **Shot presets** come from the footage map: each is (clip, in-point, max seconds, caption height, moving or not).
- **No brand-photo push-ins** in a shop video (still-frame policy). When footage is thin, ask the user to film.
- **Inserts** (free, local): kinetic type for the price, comic book for "me checking the price", from the
  `motion-styles` skill, in the brand's colours from `~/.claude/video-kit/style.json`. One insert per video at
  most, 2.5 s or shorter, never the opening shot. Prefer laying the price over real footage.

### 6. Edit spec
- Write one spec per video: the voiceover, a list of shots each cued on a spoken word from words.json, and the
  caption lines with the word each appears on. Keep a small generator script per product so a batch of six is
  one run.
- Cue on what the transcription heard (it may spell a product name oddly), use `word#2` when a word appears twice,
  and remember "the", "so" and "one" appear early in most scripts.
- Check every shot's length before rendering: under 0.6 s is too short (merge or re-cue); a shot that would need
  slowing below 0.6x needs more footage. Keep shots 1.2 s or longer.

### 7. Render
- Use the user's editor (`footage-editor` in this repo, or their own pipeline). Output 1080x1920, voiceover as the
  only soundtrack, true peak around -1 dBTP, under the upload size the user's posting route allows.
- Captions inside TikTok's safe zone (about 800 px wide at most, bottom edge no lower than about 1420 px; see
  `safe-zone-overlays`).
- Heavy renders can go to a remote machine if the user has one; run one render at a time on a small laptop.

### 8. Checks (all must pass)
0. **Reviewer agent.** Spawn a fresh agent with only `agents/video-reviewer.md` and the mp4 paths (not how
   they were made), so its read isn't anchored on yours. It runs `scripts/review_kit.py` (frames with TikTok's unsafe
   zones tinted, blur, zoom judder, pacing, captions against the safe zone, loudness, still-frame share) and returns
   PASS / FIX per video with times. Fix every must-fix and re-render before anything is shown to the user or
   scheduled. Typical catches: captions under TikTok's buttons, an arm in view, a soft closing shot, audio over
   -0.5 dBTP, a caption naming the wrong product.
1. **Still-frame policy** (`tiktokshop-policy-check`): `review_kit.py` prints a still-frame share per video; anything
   flagged gets a frame-by-frame look. A FAIL is re-cut with real footage, never posted.
2. `python3 scripts/trim_black_end.py <final.mp4> ...` on the finals: a black last frame flashes when TikTok loops.
3. A contact sheet per video (`ffmpeg -i v.mp4 -vf fps=1,scale=200:-2,tile=20x1 sheet.jpg`) and a look at every shot:
   the product is in frame, labels readable and correct, no arm above a caption, captions match the voice, nothing
   over a plain wall for long.
4. `ffprobe`: 1080x1920, under the size cap. Listen to the start and the end.

### 9. Captions, headline, log
- `<name>.txt` beside each mp4: plain sentences, product + price + why, ending as brand-rules.md says, hashtags only
  if brand-rules.md allows them. `<name>.headline.txt`: 2–5 words, written with the line break you'll use
  ("Stocking filler / under £10"), so a price never splits.
- Add a row per video to `products/<Product>/PRODUCTS.md` (lane, hook ID, length, headline, status).
- Show the user one or two finished videos and ask for the go-ahead to schedule.

### 10. Schedule (open `tiktok-shop-upload`, ~3 min per video)
- On the user's go-ahead only. Per video: upload, check the preview shows the account name from brand-rules.md,
  paste the caption, add the product link (check ID and price; link name 30 characters or fewer, no "+"), add the
  headline in the Text tool, set the date and time, click Schedule through the checking gate, confirm in Posts.
- Slots: spread through the window in brand-rules.md, the same product never twice in a row, sale-price videos
  inside the sale. Stay under 50 in the queue.
- Update PRODUCTS.md with each slot, and the queue total and end time.

### 11. Learn (48–72 h later, and weekly)
- Per post: views, 2-second and average watch time, product clicks and orders (some of these only show in the
  TikTok app's Creator Center; ask the user for screenshots).
- Write a line per hook in `research/RESULTS.md`; make more of what wins, retire hooks that lose twice.
- Weekly: compare each post with the same day's median, by product and by hook, and save the review in `research/`.
- When the user corrects something, add it to the right skill and, if it's a rule, to brand-rules.md.

## Timing for a 6-video product batch (real footage)
Footage in 10 min · facts 15 min · scripts 20 min · voice 5 min · inserts 10 min · spec 15 min · render 15 min
(background) · checks 15 min · captions 10 min · schedule ~20 min. About two hours end to end.

## Known pitfalls
- "Leave site?" when navigating away from a Studio upload page with a draft: open a new tab for the Posts list and
  upload into the same page's file input.
- A Studio Add can hit "NETWORK ERROR" with the dialog still open: screenshot after Add and press it again.
- Time-picker refs move between pages: always `find` the hour and minute options, never reuse old refs.
- `sed` with `#` in a pattern: use `|` as the delimiter.
- The clipboard can hold the user's private data: never read or use it.
- After re-voicing a line, check the new audio file is the one the render picks up (a cached older copy once gave
  three videos the old, shorter voice and a silent tail).
- Check finals by absolute path. Relative paths through synced folders can land on a lower-resolution working copy.

## Story reminders (optional)
`scripts/story_reminders.py` sends a reminder to the user's phone (Telegram) when it is time to post a story by hand,
with the video and the story text. Reminders live in a JSON file; run the script every 10 minutes with cron or
launchd. Bot token and chat ID come from `~/.claude/video-kit/.env` (see the script's docstring).
