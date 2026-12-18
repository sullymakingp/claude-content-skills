# Edit playbook

The detail behind Step 4. Use it as a set of good defaults, not rules to apply blindly: the material and the brief win.

## Choosing the hook

Look through the whole transcript for these, best first:
1. **A surprising number or result** said plainly ("I sold twelve").
2. **A contradiction** with what people expect ("it's mostly free").
3. **High stakes or a clear before/after** ("this used to take my whole Sunday").
4. **A direct question to the viewer** that they can't answer without watching.
5. **A cold open**: the most dramatic visual moment, then rewind.

Move the line to the start if it was said later; trim it so it lands inside 2 seconds. Offer one alternative hook in the plan for testing.

Avoid as hooks: greetings, "so today I'm going to…", context the viewer doesn't care about yet.

## Reading tone from the analysis

| Signal in `analysis.json` | Likely means |
|---|---|
| words_per_minute above ~190 | energetic, rapid; keep cuts fast, don't add pauses |
| words_per_minute under ~140 | calm or thoughtful; let shots breathe |
| loudness jumps 6 dB+ for 1–2 s | emphasis, laughter or a punchline: put the visual change exactly there |
| a pause over 1 s after a sentence | deliberate emphasis (keep it) or dead air (cut to 0.3 s) — read the line to tell which |
| many short pauses mid-sentence | searching for words: tighten, keep one |
| low speech_share | music-led or text-led video: the edit follows the beat and on-screen text |
| reference `cuts_per_10s` | the pace they like; match it within about 30% |

Words tell you too: hedges ("I think", "to be honest") = honest, diary tone; imperatives ("do this", "stop") = coach tone; lots of "and then" = story.

## Picture

- **Their own footage first.** Stock only when nothing of theirs shows the idea, and then as a small picture-in-picture rather than pretending it's them.
- **Change the picture on the word** the new picture illustrates, not at the start of the sentence.
- **Match cut** where two shots share a shape or movement; it hides the cut.
- **Punch in** (1.1–1.3x) on the key line of a talking head instead of cutting away.
- Screens (apps, dashboards): hold long enough to read the important line; put graphics low so the screen text stays readable.

## Animation styles (motion-styles)

| Style | Use when the words… | Avoid when |
|---|---|---|
| headline | state a claim, a news-like fact, a quote | it's a personal feeling |
| stat-chart | give a number that changed over time | there's no real number |
| split-flap | reveal a single word, score, time or "before → after" pair | the text is longer than ~16 characters |
| kinetic-type | carry the hook or a list | the speaker's face is the point of that moment |
| paper-desk | compare, plan or annotate ("here's the plan") | high-energy hype |
| map-route | mention places, a journey, steps from A to B | no real places or route |
| blueprint | explain how something works or is built | emotional beats |
| retro-vhs | look back ("back in 2019…", throwbacks) | anything current |

At most one style per 4–6 seconds; never two styles back to back unless it's a list.

## Sound

Pick from your sound library (`~/.claude/video-kit/sfx/catalog.json`) by `use_for`, ruling out any whose `avoid_for` fits the moment. For a moment the list below doesn't cover, pick by the moment's job (list items appearing → a rising series of short tones; a logo → a short sting; a swipe → a swipe sound).
- Pop: something appears. Tick or chime: a success lands. Click: an app or screen. Whoosh_soft: a new section (3–4 a video at most). Impact: one big title. Typing: under a keyboard shot. Camera: a photo moment.
- Put the sound on the visible event (its `peak_at` lines the hit up), never on every cut.
- Serious or emotional beats: no effects.
- Leave trending music to the person (added in the app); the edit stays music-ready.

## Captions

- Word-by-word, low in the frame, inside the safe zone.
- Emphasise 1–2 meaning-carrying words per sentence (a number, the twist, the product).
- Fix spellings the transcript got wrong, using the brand template's spelling list.

## Endings

- The ending matches the meaning: a question if the message is open, a clear action if they want one.
- Never promise a part 2, a launch date or a result the person hasn't confirmed.
- Last 1–2 seconds: a pill or end card with the one action (follow, link in bio, a question to answer in the comments).
- Only use "comment WORD and I'll send it" when the person has a DM automation set up (for example ManyChat on Instagram). TikTok has no built-in comment-to-DM automation, so on TikTok use "link in bio" instead.

## Worked example (short)

Brief: *"Make it punchy, show that I failed first, end with follow."*
Material: a 26 s voice clip — "I baked 200 cookies… sold twelve… so now I'm teaching the recipe instead…"

- Message: *Failing at the market stall showed me the better idea was to share the recipe, not the cookies.* Feel: amused, then curious. Do: follow.
- Tone: honest, chatty, slightly self-mocking; ~200 wpm; loudness peak on "twelve".
- Hook: "I baked 200 cookies…" + kinetic "200 COOKIES" (number hook). Alt hook: "I sold twelve."
- "twelve": hold half a beat of silence before it, stamp "12", pop after.
- Pivot line: split-flap "OLD: I BAKE → NEW: I TEACH".
- Ending: pill "FOLLOW: THE RECIPE IS NEXT" — no launch date promised.
