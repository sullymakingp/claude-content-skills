---
name: regulated-brand-video
description: Make or edit a social video (TikTok, Reels, Shorts, Facebook, stories) for a brand with strict claims rules, such as health, wellbeing, food, supplements, finance, alcohol or anything a regulator watches. Picks the right video pipeline for the request, loads the brand template, and checks every caption, line and frame against the brand's own claims rules before anything is shown. Use whenever a video, reel, story, end card, hook or caption is being built or changed for a brand whose claims need care, or the user says "make a compliant video", "check this video's claims" or "set up my claims rules".
---

# Regulated brand video

For brands where one wrong word on screen can mean a removed post, a complaint or a fine. The craft is
the same as any short-form video; the difference is that every word and frame is checked against the
brand's claims rules before the user sees it.

## 0. Before anything: the brand and its rules

1. **Brand template.** Load it with the `brand-content` skill (facts, voice, captions, on-screen text,
   footage, sound, posting and approval). Read it in full.
2. **Claims rules.** Read `claims-rules.md` beside the brand's `brand.md` (default
   `~/.claude/video-kit/claims-rules.md`, or `~/.claude/video-kit/brands/<brand>/claims-rules.md` when
   there are several brands).
   - **Missing?** Copy `references/claims-rules.md` from this skill to that place and fill the
     "Your brand's rules" section with the user before making anything. Ask the questions in brackets,
     two or three at a time. Do not fill a blank with a guess.
   - **Has empty blanks?** Ask just those questions now.
   - **Older than six months** (its "Last checked" line)? Ask the user to confirm it is still current.

## 1. Pick the pipeline

| The request | Pipeline |
|---|---|
| A person on camera with words landing on their line, kinetic type, product footage with text | Plan with `dynamic-thinking`, animated inserts with `motion-styles` / `anim-*`, text placed with `safe-zone-overlays` |
| A voice note or talking-to-camera recording to turn into a video in their own voice | `voice-note-to-video` |
| A real-footage cut over a voiceover, with labels and an end card | `footage-editor` (ad mode for 6 to 15 s, montage mode for longer) |
| Several hooks, middles and calls to action filmed in one batch | `batch-filming-cutter` |
| A gap in the edit that needs a scene-setter | `stock-footage-finder` (check the claims rules on stock first) |
| A finished edit that looks templated or AI-made | `unslop-video` |

If the brand has its own pipeline (a project template or build script), the brand template names it in
its video pipeline line: use that instead. If none fits, say which is closest and ask.

## 2. Footage

Use the footage folders named in the brand template. Prefer the user's own real footage over stock,
and stock over AI. Keep a short list of which clips were used, so a claim can be traced to its shot.

## 3. Check every render before the user sees it

1. **Technical check:** size 1080x1920, voice around -14 LUFS, no black first or last frame, nothing in
   the platform's unsafe zones. Look at frames, not just numbers.
2. **Claims check:** go through every caption, on-screen word, voiceover line and the post caption
   against `claims-rules.md`. List any line that is not on the allowed list or that comes close to a
   banned one, with its time. Check every frame for anything on the "Never shown on screen" list.
   Add the required disclaimers where the rules say.
3. **Second opinion:** hand the finished files to the `video-reviewer` agent, which has not seen how
   the video was made. Fix what it flags.
4. Only then show the user, with the claims check summary: "Claims: all lines on the allowed list" or
   the lines that need their decision.

## 4. Deliver

Save each finished video with a caption `.txt` beside it, named the same. The person named under
"Who approves" in the claims rules signs off each video before it is scheduled. Never post or schedule
without that sign-off.

## Craft rules that hold for any brand

- Real footage first. AI only in small pieces, never an obviously AI scene.
- Open on the person or the hook line in the very first frame. Text never covers a face.
- Every voice cut sits in a measured pause. Transcription timestamps often run a little early (around
  0.3 s); cutting exactly on them clips words, so check the waveform.
- End on a held payoff shot with a calm end card, never an abrupt stop. Vary the call to action.
- End cards and labels never cross the product. Centre the crop on the product.
- Music: none, or licensed music ducked well under the voice (a bed around -24 LUFS). None on posts
  that use a trending sound.
- Never show documents, statements, private messages or another person's face unless the claims rules say it is
  allowed and permission is on file.
- The brand template's spelling, punctuation and hashtag rules apply to every word on screen and in
  the post caption.
