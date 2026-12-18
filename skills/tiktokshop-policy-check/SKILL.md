---
name: tiktokshop-policy-check
description: TikTok Shop content-policy rules learned from real violation notices, and the check to run before any shop video is shown, scheduled or posted. Covers the still-frame / slideshow ban (product links removed from a video made of brand photos with slow pans plus an animated price card), how to audit the Studio queue for posts that break a rule, and what to do when a new violation notice arrives. Use whenever the user sends a TikTok Shop violation screenshot, says "we got a violation", "video got flagged", "products removed from video", "check nothing else like this is scheduled", before scheduling a shop batch, or when building shop videos from photos, stills, push-ins or animated text.
---

# TikTok Shop policy check

Rules here come from real violation notices. Each one has the notice, what went wrong and the check that stops it
happening again. The general rules live in Part 1 of
`~/.claude/skills/tiktokshop-playbook/references/brand-rules.md`; this account's own notices are logged there under
"Lessons from your own notices". Read that file at the start. If its Part 2 still has `____` blanks that matter here
(the account name, claims), ask the user and fill them in.

## Rule 1: no still-frame content

**Notice** (Violation details; penalty "Removal of all video products", meaning the product links were pulled off
the video, within minutes of posting):
> TikTok Shop does not allow static visuals like screenshots, slideshows, or animated text with little movement…
> Please use dynamic content with clear motion.

**What went wrong:** the video had no filmed footage at all. It was the brand's product photos with slow pans and
push-ins, plus an animated price card. The motion was a flat image sliding or scaling, which TikTok's checker reads
as a slideshow. A brand photo over a blurred copy of itself with a gentle push-in counts as the same thing.

**The rule (every TikTok Shop video):**
- At least **80% of the runtime is real moving footage**: a hand lifting or turning the product, a filmed camera move,
  a pour, a swipe. AI clips of a hand moving the product passed; photo push-ins did not.
- **The hook (first shot) is real footage**, never a photo or a text/graphic card.
- **No brand photos at all**: no push-ins, Ken Burns pans, slideshows, scrolling screenshots or listing screenshots.
  This includes brand photos rendered out to an mp4 with a drift: when a clip wasn't filmed, open a frame of it, and
  if it's a photo it's still a photo.
- **Animated text/graphic inserts: at most one, 2.5 s or shorter**, never first. Better: put the price as a caption
  over real footage.
- A video that can't meet this because there's no footage is **not made**. Ask the user to film.

**Check:**
1. `python3 ~/.claude/skills/tiktokshop-playbook/scripts/review_kit.py <video.mp4> ... --out <dir>` prints a
   still-frame verdict per video (share of runtime in moving shots, whether the hook is near-static, the longest
   near-static shot). CHECK means look closer.
2. The measure is a first pass: a photo with a slow push-in can still register as "moving". So for every video that
   used anything not filmed, and for every CHECK, look at frames 0.3 s apart (`ffmpeg -i v.mp4 -vf
   fps=3,scale=270:-2,tile=9x1 strip.jpg`). A photo only scales or slides as one flat image, with no parallax, hand
   motion or light change.
3. The `video-reviewer` agent treats still-frame content as a must-fix.

**Known gap:** a spec or edit list can look fine while the render froze (one frame held with a slow push-in after the
first shot). Checks that read only the edit spec miss this; frame checks catch it. Never clear a video on its spec
alone.

## Auditing what's already scheduled

1. List every post still to go out (the user's posting plan or log, or the Studio queue from
   `tiktok-shop-upload` → "Checking the whole schedule") and run the check above on each file.
2. Sort into **certain** (fully still-frame, made the same way as the flagged video) and **borderline** (mostly real
   footage but over a threshold).
3. Show the user both lists with times and get a yes before deleting anything from Studio. Deleting scheduled posts
   removes them from the queue; the mp4s stay on disk.
4. Delete in Studio through Claude in Chrome (tiktokstudio/content → the post's ⋯ menu → Delete), then recount the
   queue with the JS in `tiktok-shop-upload`.
5. Live posts made the same way are at risk of the same penalty: list them for the user too.

## New violation

1. Read the notice: reason, penalty, the video and when it was posted. Match the video to its file through the
   posting log (time + caption) and its edit spec.
2. Work out what in the edit triggered it (look at frames, not just the spec).
3. Add a "Rule N" section here (notice, what went wrong, rule, check), add a line under "Lessons from your own
   notices" in brand-rules.md, and, if the check can be automated, add it to `review_kit.py`. Tell the reviewer agent
   (`agents/video-reviewer.md`) about it too.
4. Audit the queue as above.
5. Appeals: only the user decides whether to appeal, in the TikTok app.
