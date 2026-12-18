---
name: unslop-video
description: Unslop for video. Turns a short-form edit that looks AI-made or templated into one with its own character. Audits a finished or planned 9:16 video against the known tells (every word popping in a pill, emoji captions, heavy caps everywhere, a zoom punch and a whoosh on every cut, stock b-roll that doesn't match the words, text over faces, hype hooks, music drowning the voice), sets a direction from the creator's own world, then fixes rhythm, colour, emoji, on-screen words, type, placement, details, footage, and motion and sound in that order. Use when someone says "unslop this video", "this edit looks AI", "make it look less like a template", "polish this edit", "my captions look cheap", "/unslop-video", or before posting an edit that was built mostly by Claude.
license: CC-BY-4.0
metadata:
  adapted-from: unslop by Damir Sokolovsky (@heydamir), https://heydamir.design/unslop
---

# Unslop for video

Adapted from **unslop** by Damir Sokolovsky ([@heydamir](https://x.com/heydamir)), who started the Unslopping series on X. unslop does this for app and web screens; this skill applies the same method to short-form video. Both are licensed CC BY 4.0, so keep this credit in any copy or adaptation.

Edits made by AI fail in the same predictable ways. Every word pops in a coloured pill, every line has an emoji, every cut gets a zoom punch and a whoosh, the hook shouts, the b-roll is a stock laptop that has nothing to do with the sentence, and the music sits on top of the voice. Unslopping fixes the craft and keeps the video. What the person says, the order of their points and their footage stay. What changes is that every cut, word on screen, colour, sound and movement becomes deliberate.

Removing slop is only half the job. An edit that is clean but could belong to any creator is the next template. Every run ends with a video only this person could have posted.

The difference between slop and craft is where the richness goes. Slop spreads effects over everything: every caption, every cut, every transition. Craft keeps the captions and cuts quiet and puts the richness into one or two moments the viewer remembers: the number that matters drawn as a chart, the reveal, the real screen, the funniest line.

## What good looks like

- **One or two moments.** Each video has one or two beats that carry the colour, motion and sound: the hook, a payoff number, a reveal. Everything around them is quiet, so they land.
- **Quiet chrome.** Captions are readable, one accent colour, no boxes on every word. Graphics appear only where they add something the voice doesn't.
- **True b-roll.** Every shot shows what is being said at that moment, from the creator's own footage first. You could mute the video and still follow it.
- **Text on calm space.** On-screen text sits where the frame leaves room: never over a face, never under the platform buttons.
- **A clear idea.** You can say in one sentence what the video is about and why this person is the one saying it.

## Before you start

1. Read `~/.claude/video-kit/settings.md` (missing → run `video-kit-setup` first) and the brand template (path in settings, default `~/.claude/video-kit/brand.md`) for voice, facts, colours and fonts. If the project names its own brand file (its CLAUDE.md or README), that one wins.
2. Get the video: the finished file, or the edit's working files (shot list, animation spec, sound cues, captions) if it was built with the kit. With working files you can fix and re-render; with only a finished file you write the fixes as a plan.
3. Check ffmpeg and python3 are installed. Name anything missing and how to install it, then stop.

## Run it

1. **Watch and listen.** Run the edit director's analysis (free, local):
   ```bash
   python3 ~/.claude/skills/dynamic-thinking/scripts/analyze.py "<video.mp4>"
   ```
   (`python` on Windows.) Read `transcript.txt`, look at `sheet.png`, and note `cuts_per_10s`, pauses and loudness from `analysis.json`. Then pull a frame at every graphic and every cut, plus a few seconds of audio around the hook and the busiest moment, and listen for the music level and how many sounds there are. Judge what the viewer sees and hears, not only the files.
2. **Audit.** Go through [references/signs.md](references/signs.md) and list every sign you find, one line each, with its time in the video.
3. **Decide how much to change.**
   - **Heavy slop**, signs across type, motion, sound and footage: run every pass below.
   - **Light slop**, a designed edit with a few signs left: polish mode. Fix only what the audit found, keep the brand's fonts and colours, and put bigger ideas (a missing moment, a better hook shot) in the report as suggestions.
   - **No slop:** say so plainly, suggest two or three small refinements with exact values, and stop. Never change a good edit just to make it different.
4. **Set the direction and stop.** Write the five lines below and show them with the audit. Wait for a yes before changing anything, since a new direction means redoing the passes. Skip the wait only if the person already said "just do it".
5. **Fix in nine passes, in order.** Finish a pass across the whole video before the next. Rhythm comes first because everything reads differently once the pacing is right. Words come before type and placement because the length of a line decides its size and where it fits. Footage and motion come last because they should fit an edit that already works without them.
6. **Check.** Re-render (or re-plan), run the checklist at the end, and compare against the audit list. Anything still on it gets fixed.
7. **Report.** The direction, a few lines per pass on what changed (with times), and a before/after frame sheet of the three biggest changes.

Keep a run quick: render at most three times. Exact values for every pass are in [references/tokens.md](references/tokens.md).

## Direction

Five short lines, derived from what the person says, who they are and who watches. Never from what is trending.

- **Creator.** Who they are and what this video is for, in one plain sentence.
- **Character.** Two or three concrete words, like `dry, honest, a bit chaotic` or `calm, exact, nerdy`. Banned: clean, modern, sleek, aesthetic, premium, viral, engaging, dynamic. They describe every template.
- **World.** The place and material their videos belong to: a home gym at 6am, a kitchen table with a laptop, a clinic corridor, a van full of stock. This sets the grade, the b-roll and the textures.
- **Moments.** The one or two beats that get the rich treatment, chosen from what is said: the number on the screen, the before and after, the punchline. Write what they are and at what time.
- **Signature.** One small detail only this creator would have, used the same way every time: a stamp style, a sound, a recurring shot, a way of marking numbers. One detail, not five.

If the person has a real brand (fonts, a colour, a logo) that is not slop, keep it and build the direction around it. Neon, gradients and glow are slop even inside a logo unless they say otherwise.

## 1. Rhythm

- Cut on words, not on a timer. A shot changes when the sentence moves to a new thing, so shot lengths vary with the speech.
- No dead air: trim pauses longer than about half a second, but let the one line that matters breathe for a beat.
- No flash shots under about 0.6 s unless it's a deliberate burst on a list.
- Graphics follow the meaning, not a quota. "Something new every 2 seconds" is a template rule. A graphic appears when it adds what the voice doesn't (a number, a list, a name, a place) and stays long enough to read (see tokens).
- The hook lands in the first 1 to 2 seconds with the clearest shot of the subject, not a logo or a slow push-in.
- The end doesn't trail off into silence or a black frame. The last line and the last shot end together.

## 2. Colour and grade

- One grade across the whole video: the clips should look shot on the same day. Match exposure and white balance between cuts before anything else.
- Phone HDR (iPhone HLG or Display P3) is tone-mapped to SDR, or it looks washed out next to normal clips.
- No teal-and-orange LUT, crushed blacks or heavy vignette as a "cinematic" default.
- One accent colour for on-screen text, from the brand. Everything else is white, off-white or dark ink.
- No gradient text, glowing text, neon outlines, rainbow captions or a different colour per word.

## 3. Emoji and icons

- No emoji in captions, pills or titles: 🔥 💯 🚀 ✨ 👇 😱 go. A plain word does the job.
- No sparkle ✨ for anything AI.
- Arrows, ticks and crosses only where they explain something (a checklist, a before/after), in the caption font or one simple icon set.

## 4. Words on screen

- The hook says something specific about this video: a number, a place, a stake. Not "You won't believe this", "Wait for it", "POV:" or "Watch till the end".
- On-screen text adds information; it doesn't repeat the caption word for word. A label for the number, the name of the place, the step.
- No exclamation marks, no "!!", no hype words (insane, crazy, game-changer, unlock, level up, secret hack, mind-blowing).
- Numbers come from the footage, the person's words or their screens. Unknowns stay unknown ("???", "result soon"). Never invent a figure for a counter or a chart.
- The post caption is one to three plain sentences in the person's voice. No hashtag stuffing (#fyp #viral #foryou), no emoji strings.
- Captions match the speech exactly, including names and brand spellings.

## 5. Type

- Two typefaces at most: one for captions and small text, one display face for titles and stamps. From the brand template, or chosen for the character in the direction.
- The default creator-template look is a heavy geometric sans in all caps with a thick outline and a coloured box behind every word. Pick something with more character, or at least drop the boxes.
- The word being spoken is marked one way only: a colour change, or an underline, or a box. Not colour plus box plus scale plus shake.
- Captions sit in one place at one size for the whole video. Two to four words at a time.
- Readable on a phone: captions about 70 to 80 px tall at 1080 wide, with a thin dark outline or soft shadow, never both thick.
- All caps for short display lines only (titles, stamps). Longer lines and labels in sentence case.

## 6. Placement

- Keep text out of the platform's buttons and captions (safe zone in tokens).
- Never put text over a face. Check each graphic against the shot under it: if the face is in the top third, graphics move down to the band above the captions.
- One text element at a time beside the captions. Title, pill and stamp stacked together read as clutter.
- Graphics share one or two fixed positions, so the eye knows where to look. They don't wander around the frame.
- Picture-in-picture is a plain square cut-out in one corner. No white phone frame, thick border or drop shadow.

## 7. Details

- Corners are consistent: boxes and stamps share one radius. Not everything is a full pill.
- Flat fills. No outline-plus-shadow-plus-glow on the same element.
- Counters and charts: one accent on the number that matters, the rest neutral. A chart draws in once and holds still.
- Progress bars, follow buttons and subscribe animations go unless the person really wants them.
- The signature detail appears where it belongs and nowhere else.

## 8. Footage

- The person's own footage first. Stock only to fill a real gap, shown as picture-in-picture, never full-screen as if it were them.
- Every shot matches the words over it. A generic laptop, a city timelapse or a handshake under a specific sentence is slop.
- No AI-generated filler (robots, glowing brains, holograms) unless the video is about that.
- A still image gets at most one slow move, and at most one or two stills per video. The rest is real movement.
- Screens are real: the actual app, the actual result. No fake UI, no blurred placeholder dashboards.
- Repeated clips across a batch use different moments, not the same in-point.

## 9. Motion and sound

- Hard cuts by default. No spin, glitch, swipe or zoom-blur transition presets.
- Camera shake and punch-ins only on the one or two moments from the direction. Not on every cut.
- Text enters once with a short ease-out (pop or rise) and leaves with a quick fade. No bouncing, wobbling or looping text.
- Sound effects mark meaning, not cuts: one per graphic entrance at most, a soft whoosh only on a change of section, and none on most cuts. They sit 6 to 10 dB under the voice.
- No stock riser-and-boom on every hook.
- Music sits under the voice: you hear it, but every word stays clear. Instrumental under speech.
- An AI voice keeps a steady accent and pace. Re-make lines that drift, sound flat or read like a script (see the brand template's voice rules).

## Do not

- Do not change what the person says, the order of their points, or their facts.
- Do not replace removed effects with new effects, or swap one trend for another (film grain, VHS, glitch, neon).
- Do not invent numbers, results, places or claims.
- Do not give every creator the same look. The direction decides.

## Checklist

- [ ] The direction is written and every pass follows it
- [ ] Shots change on words; no flash shots; no dead air; the hook lands in 2 seconds
- [ ] One grade across the clips, HDR tone-mapped, one accent colour
- [ ] No emoji anywhere on screen or in the post caption
- [ ] The hook is specific; no hype words, no exclamation marks, no invented numbers
- [ ] Two typefaces at most; the spoken word is marked one way; caps only on short display lines
- [ ] Nothing over a face or in the platform's button zone; one text element at a time beside the captions
- [ ] Consistent corners, flat fills, PiP is a plain cut-out
- [ ] Every shot matches its words; own footage first; stock only as PiP
- [ ] Hard cuts; shake and punch-ins only on the moments; sounds mark meaning and sit under the voice; music audible but never over a word
- [ ] Template check: if you put another creator's name on this video, would it still fit? If yes, push the direction harder in the hook, the moments and the signature

## What you get

- `unslop/audit.md`: every sign found, with its time, and the direction.
- The fixed edit (re-rendered from its working files), or `unslop/fix_plan.md` when only a finished file was given.
- `unslop/before_after.png`: the three biggest changes side by side.
- The caption `.txt` beside the video, cleaned the same way.

## Common problems

- **Only a finished video, no working files.** You can't remove burned-in captions cleanly. Write the fix plan and re-edit from the original footage with the kit's editing skills.
- **The brand itself uses a template font.** Say so once in the audit and offer two alternatives on a real frame. Change it only if they agree.
- **"Make it pop more."** That usually means a stronger moment, not more effects everywhere. Push the moments from the direction.
- **Music too loud or too quiet.** If music is added in the TikTok app, its volume slider is relative to the track's own level; test once by ear and write the number into the brand template.

---

Adapted from unslop by Damir Sokolovsky ([@heydamir](https://x.com/heydamir)), CC BY 4.0. Keep this credit in copies and adaptations.
