---
name: tiktokshop-scripts
description: Write the voiceover scripts and opening shots for TikTok Shop affiliate videos (beauty, gift sets, cosy and seasonal products, anything sold through a product link). Every batch rotates three lanes — price (shout the deal), emotion (gift relief, treat-yourself, cold dark nights) and blend (emotion hook, price as the payoff) — every script is written problem first (the buyer's real moment → feel it → the product as the fix → price as permission → soft close), and every script is paired with a visual hook for the first 3 seconds that stops the scroll. Also breaks down reference videos the user sends into the hook bank. Use whenever a TikTok Shop video needs a script or hook, when the user says "write scripts for [product]", "new hooks", "emotional script", "stop the scroll", "break down this video", "here are some top performers", or before voicing any TikTok Shop voiceover. The editing and posting steps live in tiktokshop-product-videos and tiktok-shop-upload.
---

# TikTok Shop scripts and visual hooks

> Part of the `tiktokshop-playbook` (the whole process, in order, with the rules behind it). Start there for a new batch.

The brief this skill answers: selling emotion and the price both matter, and the first 3 seconds of every video
have to stop the scroll. Applies to **new** videos only: don't rewrite anything already made or scheduled.

## Before writing

1. Read `~/.claude/video-kit/brand.md` (voice, audience, words never to use) and
   `~/.claude/skills/tiktokshop-playbook/references/brand-rules.md`. If the "Voice and words", "Claims" or "What may
   and may not be shown" answers in its Part 2 are still `____`, ask the user those questions first and save the
   answers there. Scripts depend on them.
2. Read the product's `official_description.txt` and the listing (facts), the hook bank
   [references/hooks.md](references/hooks.md), the visual hook menu [references/visual_hooks.md](references/visual_hooks.md),
   and the user's `research/BREAKDOWNS.md` if there is one (patterns from top performers; newest wins).

## 1. Pick the lane mix for the batch

Top performers on TikTok Shop shout the price, so price stays in the rotation. Emotion goes in alongside it, and the
results show which lane sells for this account.

| Lane | Hook is about | Price appears | Share of a batch |
|---|---|---|---|
| **Price** | The deal: "under £25 for 6 products", "half price", "I'd return it if you paid full price" | In the hook and again before the close | ~1/3 |
| **Emotion** | A feeling or a moment: gift panic, her face on Christmas morning, cold dark nights, you deserve a night off | Once, lightly, or not at all | ~1/3 |
| **Blend** | Emotion hook, then the price lands as the permission or the punchline: "…and it's under thirty pounds" | Once, as the payoff in the second half | ~1/3 |

(Prices in this file are made-up examples. Use the listing's real price on the day.)

For 6 videos: 2 / 2 / 2. For 15: 5 / 5 / 5. Tag each script with its lane and hook ID (e.g. `E-GIFT-3`) in the
spec name and in the PRODUCTS.md log, so results can be compared later (section 6).

## 2. Pick who it's talking to

Take the audience from brand.md. Each script speaks to one person, in the second person ("you"). For gift and
treat products, these three work:

- **Buying for a partner or family member:** the emotion is relief and looking good: "sorted", "they'll think you
  actually thought about it". Plain, a little funny.
- **Buying for yourself:** permission and comfort. "You need to treat yourself this winter", "a night in that's just
  for you", "you've carried everyone all year".
- **Buying for someone else in your life:** mum, best friend, sister, Secret Santa, a colleague. Being the one who
  gets it right; one box that suits everyone.

## 3. The emotions that sell gifts and treats (and how to say them)

| Emotion | What it sounds like | Watch out |
|---|---|---|
| **Relief** (gift sorted) | "Struggling to find a gift for your girlfriend, your mum, your daughter? Sorted." | Name real people, not "loved ones" |
| **Anticipation** (picture the moment) | "Imagine her face when she opens this on Christmas morning" | Describe what she'll see and smell |
| **Pride** (the thoughtful one) | "The gift that makes it look like you actually planned ahead" | Light, not smug |
| **Permission / self-worth** | "You need to treat yourself this winter" · "you deserve a proper night off" | Never guilt or shame |
| **Comfort / escape** | "Sick of the cold, dark, miserable winter nights? Run a bath, lock the door…" | Pair with cosy footage |
| **Belonging / social proof** | "Over [10,000] people have bought this box" (real listing count only) | Only numbers shown on the listing today |
| **FOMO / urgency** | "Sale price", "the deal ends when the badge goes" | **Only while it's true on TikTok today**; never invent stock limits |
| **Playful secret** | "Buy one for her and one for you. I won't tell." | Keep it a joke, not a claim |

Sensory words do the selling in the middle of the script: what it smells like (vanilla, coconut), feels like
(whipped, buttery, soft), looks like (pink, glossy). Say what each item *does for you*, not just its name.

## 3b. Sale-week override (big sales such as Black Friday)
For deal videos during a major sale week: **loud and bottom of funnel, not soft and problem first.** Open with an
excited or shouted line ("It's Black Friday!", "STOP scrolling if you've been eyeing up X"), keep the energy through
the body, and give only closing reasons: price, price per item, free gift while it lasts, free delivery, "use your
TikTok Shop vouchers at checkout", the real end date, the sold count, "it's linked below". People already know the
product from ads; the job is to make them buy. No voucher %, "was" price or % off unless the listing shows it for
that product.

## 4. Script shape: problem first — 25–34 s, 60–80 words

Write from **the buyer's problem**, not from the product or the footage: connect with their emotion, describe the
problem, then show how the product solves it. The evidence from the batches this skill was built on: a hand-warmer
hook about numb hands on the walk to work ran 1.5 to 2.9 times a normal post, while a skincare script that listed
three products and their features ran at about a third of one. Situation hooks won and feature lists lost across
~140 posts.

1. **0–3 s, the problem, in the buyer's words (under 10 words).** One specific moment they have lived, not a
   category: "your hands go numb on the walk to work", not "stay warm this winter"; "three people on your list and
   forty quid", not "great gift idea". Said with energy (an `[excited]` tag works on most voices; check the banned
   tags in brand-rules.md). Over the visual hook (section 5); it must read with the sound off, as it's also the first
   burned-in caption. Price lane: the problem *is* the price ("you've seen this box for eighty pounds…").
2. **3–8 s, feel it.** One more detail that makes them nod: "and you're still thawing out at your desk at ten". This
   is the beat that usually gets skipped. No product yet.
3. **The turn (~8 s).** The voice lifts: "so this is what I'd do" / "this fixed that". The product arrives as the
   answer to *that exact* problem.
4. **8–22 s, proof.** Only the 2–3 things that fix the problem, each with a sensory or "for you" phrase. Anything that
   doesn't fix it is cut from the voiceover, even if it's in the footage. Never read out the full product list.
5. **22–28 s, price as permission.** "…and it's under a tenner", "three gifts… thirty-five pounds". Price lane says it again here.
6. **28–32 s, soft close, back to the moment.** "That's your walk to work sorted. I've linked it below." No "buy now",
   no "run". Urgency only if the badge is live.

Problem checks (all must pass before voicing):
- **Swap test:** put a different product in the script. If the hook still works, it isn't the buyer's problem yet;
  make it more specific.
- **Real problem:** something the buyer actually feels this time of year (cold, dark nights, gift list, budget, no
  time to themselves, the present that looks thoughtful).
- **The listing fixes it:** the fix uses only the brand's own description. Skincare and supplements: the problem is
  the buyer's *situation* (gift list, budget, a night to themselves, a shelf that needs a refresh), **never their skin
  or body**, because then the product would have to "fix" it, which is a claim you can't make.
- **Problems by product type:** cosy/winter → cold hands, cold bed, heating bill, dark walk home; gift sets → gift
  panic, budget, "what do I get my mum"; beauty treats → no time for yourself, a bad week, wanting a night in;
  deals → paying full price elsewhere.

Before / after (a made-up skincare brand running an "any 3 for £35" deal):
- Before (product list): "Three products, 35 pounds. That's the deal right now. Pick any three… I went for the
  balm, the eye cream and the night serum…"
- After (problem first): "[excited] Your mum, your sister and your work bestie all on one Christmas list, and you've
  got… thirty-five pounds. This is how I'd do it. They let you pick ANY three from the range, so it's three proper gifts,
  one each, and you choose who gets what. Three products… thirty-five pounds. [warmly] I've linked it below."

Writing rules:
- Write to one person in the second person ("you", "your mum"), in words they'd say to a friend: "numb", "freezing",
  "forty quid", "sorted"; not ad words ("elevate", "luxurious", "must-have"). Add the brand's own words from brand.md.
- One continuous thought joined with and / but / so / because; full stops make the voice sound announced.
- Keep the subject: "I'm obsessed with this", not "Obsessed with this". No hyphens. Prices as words for the voice.
- One expression tag at the hook and one mid-script, from the tags brand-rules.md allows.
- Real-footage videos carry burned-in captions: write 4–8 caption lines (6 words or fewer) that follow the voice.
- Post caption: plain, hashtags only if brand-rules.md allows them, ending as brand-rules.md says.
- TikTok headline: one line, 2–5 words, the deal or the hook ("Any 3 for £35", "Gift for mum, sorted"), saved as
  `<video>.headline.txt`. It's added in Studio's Text tool for the first 4–5 s so TikTok reads it as text.

Tone (viewers buy when they believe the voice):
- Each line has ONE word that carries the meaning; write it in CAPITALS so the voice stresses it ("this is the ONE
  I'd gift"). Never more than one per line, or nothing stands out.
- "…" before the payoff (the price, the reveal) gives a beat.
- One expression tag per beat, matched to the lane: price → [excited]; emotion → [warmly]; close → [warmly].
- Default: open loud and keep the energy up through the beats. Whispered or sighing tags ([softly], [sighs],
  [whispers]) tended to sound flat in testing; use them only if brand-rules.md says they suit the voice.
- New hook formulas: voice two takes stressing different words and keep the more believable one.

Truth rules (hard; full list in brand-rules.md Part 1):
- Only claims in the brand's own description, plus any extra claims brand-rules.md allows. No medical or
  skin-result claims ("cures dry skin").
- The voice never says it has used the product for weeks or that it changed anything. Describing what's in the box
  and what it's like (smell, texture, look) is fine; invented testimonials are not.
- Numbers (sold count, % off, price) must match the listing on the day of posting. Re-voice if the price changes.

## 5. The visual hook (first 3 seconds)

Every script names its opening shot. The rule: **frame 1 is already moving and already interesting**. No slow
fade-in, no static box on a table, no logo.

- **Price lane:** product in frame 1: toss it into frame, rip the parcel mid-action, set the box down hard, a
  stop-motion box build, a fast 3-item flash at 0.3 s each.
- **Emotion lane:** open on the moment for 1–2 s (rain on a dark window, fairy lights and a blanket, a bath running,
  a wrapped present under the tree, a hand writing a gift tag), then the product slides or drops in by about 3 s.
  Most high-earning TikTok Shop videos open on the feeling, not the product.
- **Blend:** the moment and the product together: the box lifted out of a stocking, a bow pulled tight on it, the
  box opened by candlelight.

Picture rules: background with depth (bed, lamp, plant, tree, window; never a plain wall), daylight or warm lamp
light, sharp frames only, and the face/hands rules from brand-rules.md. The full menu and what to film is in
[references/visual_hooks.md](references/visual_hooks.md).

## 6. Test and learn

- Log each post's lane + hook ID with its slot in `products/<Product>/PRODUCTS.md`.
- After 48–72 h, pull views, 2-second / average watch time and product clicks/orders from TikTok Studio analytics, and
  write a line per hook in `research/RESULTS.md`.
- Make more of the hooks that win; retire ones that lose twice. Rotate hook wording every 2–3 weeks so the same line
  doesn't go stale.

## 7. Breaking down reference videos

The user sends top performers, or videos that already break them down. Drop zone: `research/` (videos, links,
screenshots). For each one:
1. Transcribe: local file → ElevenLabs `speech_to_text` (or local Whisper); TikTok link → a video-watching tool that
   returns frames and a transcript, if one is installed.
2. Grab frames at 0.0, 0.5, 1, 2, 3 s and every cut after that.
3. Add an entry to `research/BREAKDOWNS.md`: hook words, first-frame visual, lane, emotion, who it talks to, beat
   timings, when the price is said, closing words, length, words per minute, what to borrow and what not to (face to
   camera, claims you can't make).
4. New hook patterns go into [references/hooks.md](references/hooks.md) with the source noted (no creator handles in
   files that will be shared); new opening shots into [references/visual_hooks.md](references/visual_hooks.md) and, if
   they need filming, `products/FILMING_LIST.md`.

## 8. Hand-off

Show the user the scripts (lane, hook, opening shot, full voiceover) before voicing when it's a new product or a new
lane; repeat batches of a proven formula can go straight to voicing. Then voice and edit with
`tiktokshop-product-videos`, and post with `tiktok-shop-upload`.

## Sources
Agency blogs, so treat their numbers as rough: posts on scroll-stopping openers and on formulas drawn from high-earning
TikTok Shop videos (hooks need a pattern interrupt, an implied payoff and an emotional charge; most open on a feeling
and bring the product in later; soft call to action), posts on TikTok Shop gift hooks (name a real type of person;
affiliates shouldn't claim use), on the psychology of holiday marketing (nostalgia, generosity, FOMO only when real),
on self-gifting (treat-yourself permission, "one for her, one for you"), and on visual hooks (start mid-action, slide
the product in, bold first-frame text, a messy first frame). Plus a read of the shop's top performers: they shout the price.
