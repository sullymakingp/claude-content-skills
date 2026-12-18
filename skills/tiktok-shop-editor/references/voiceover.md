# Voiceover for TikTok Shop videos (only when the user asks)

Default output is silent. Use this only when the user asks for a voiceover version.

## Cost and consent

ElevenLabs bills by characters. Before generating, say how many words the script is and roughly what it costs on their plan, and wait for a yes. One yes covers the batch they described.

Read the key from the environment or `~/.claude/video-kit/.env` (`ELEVENLABS_API_KEY`). Never print it or write it into a file. If the ElevenLabs connector is connected, you can use its text-to-speech tool instead.

## Pick the voice by funnel stage

Start with the `ElevenLabs voice ID` and `Default voice settings` in `settings.md`. If the user wants the two-voice system, use these voice types:

| Stage | Job | Voice type | Model | Settings |
|---|---|---|---|---|
| **Top of funnel** (discovery: "wait, what's this?") | Hook-led, bright | Light, clear, warm young female voice | `eleven_multilingual_v2` | stability 0.4, similarity 0.85, style 0.35 |
| **Bottom of funnel** (conversion: "here's why it's good") | Trust-led, more weight | Warm, clear, modern voice that sounds like a 25 to 30 year old friend | `eleven_v3` | stability 0.3, similarity 0.75, style 0.6 |

Finding voices: search the ElevenLabs Voice Library with the words in the "Voice type" column
(for example "light", "clear", "warm", "young British"), audition three of each, and save the chosen
voice IDs in your brand file. Never commit voice IDs for a cloned voice.

Why two voices: top of funnel is "look at this!" and wants a lighter delivery. Bottom of funnel is "here's why it's worth it" and needs weight and trust. The v3 model with low stability and high style adds natural breaths and emphasis that v2 cannot match.

## Scripting rules (hard)

The voiceover should sound like a 22 to 30 year old talking to a friend on FaceTime, not a TV ad.

1. **One continuous thought, not stacked sentences.** Join clauses with "and", "but", "so", "because", "which". Full stops become real pauses; three or four short sentences in a row sound clipped.
2. **No hyphens or dashes.** They read as pauses and break the flow.
3. **Keep the pronoun.** "I'm not going back", not "Not going back". Dropped pronouns sound like ad copy.
4. **Read it out loud first.** If it feels off, it is off:
   - "the bundle is flash sale" → "the bundle is on flash sale"
   - "if yours pills" (jargon) → "if yours rolls off under makeup"
   - "perfect for skin types of all kinds" → "works on every skin type"
5. **Length budget:**
   - v2 voice at style 0.35: about 14 syllables a second. About 13s of speech for a 15s video.
   - v3 voice at style 0.6: about 10 syllables a second. Write about 30% shorter: 30 to 35 words for a 15s video. The breaths eat 2 to 3 seconds.
   - Unsure? Generate one short sample first. One re-render is cheaper than a clipped call to action.
6. **Do not chop a script that already flows.** Tightening gaps between lines is for choppy multi-sentence scripts. A one-thought script sounds worse if you squash it.
7. **Show the user the final script before generating.** One "does this sound right?" saves three re-generations.
8. **Stay honest.** The person on screen is AI-generated. Do not script them as a real customer ("I've worn this every day for a month"). Only use "I" claims the account owner can truthfully stand behind, and never fake a review.

Worked example (same pitch, two lengths, made-up product):
- v2 length (about 40 words): "Two tubes for under twenty which isn't a typo because this sunscreen is normally double, but the bundle is on flash sale right now and it sits really light under makeup, so I've linked it for you."
- v3 length (about 32 words): "Two tubes for under twenty, which honestly isn't a typo because it's normally double, but the bundle's on flash sale right now, and I've left it linked if you want to grab one too."

Only mention a sale or a price if it is true on the day of posting.

## Soft call to action (bottom of funnel only)

End bottom-of-funnel scripts with an invitation, not a command. The link is simply there.

Approved:
- "and I've popped it in my links if you fancy trying it"
- "and I've left it linked if you want to grab one too"
- "and I've left it linked if you want to see it"
- "and the link's there if you're curious"
- "and I've linked it in case anyone else wants to try"
- "and I've dropped it in my links"

Banned:
- "buy it now"
- "run, don't walk"
- "before it sells out" (urgency belongs in the caption, and only when true)
- "trust me, get it"
- "you NEED this"

Top-of-funnel scripts need no call to action. End on the product benefit.

## Putting it on the video

Render the silent videos first with `scripts/build_combos.py`, then add the voice:

```bash
ffmpeg -y -i video.mp4 -i vo.mp3 -filter_complex "[1:a]apad[a]" -map 0:v -map "[a]" \
  -c:v copy -c:a aac -b:a 160k -shortest video_vo.mp4
```

`apad` pads the voice with silence so the video keeps its full length when the voice is shorter.

If the voice is longer than the video, shorten the script. Do not speed up the audio.
