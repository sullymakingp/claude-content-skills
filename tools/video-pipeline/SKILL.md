---
name: video-toolkit
description: Produce short-form video through a staged pipeline with human approval gates and automated publish checks. Use when the user wants to trim, join, resize or reframe a clip for social platforms, burn in subtitles, compress under an upload limit, extract audio, grab a thumbnail, change speed, check a cut against a platform's loudness and safe-area requirements, or deliver a finished file to Telegram.
---

# Video toolkit

Short-form video operations backed by ffmpeg, arranged as a pipeline with
approval gates, because the costly mistakes in content production are not bad
edits but good edits of the wrong thing, and files that technically play but
fail somewhere downstream.

## The pipeline

Work moves through stages. Two of them stop and wait for a person.

```
plan  ->  [APPROVAL]  ->  build  ->  check  ->  [REVIEW]  ->  deliver
```

1. **Plan.** Decide the cut, the platform and where any overlays will sit.
2. **Approval gate.** A person signs off the plan. Nothing is generated before
   this, because generation is the expensive step and reversing it is wasteful.
3. **Build.** Trim, reframe, caption, compress, in that order.
4. **Check.** Run the publish gates. Every one is measured, not assumed.
5. **Review gate.** A person looks at the safe-area still. Automated geometry
   cannot see text that was burnt into the picture earlier, so a human does.
6. **Deliver.** Only once the checks pass and the still is approved.

**Never skip a gate on the user's behalf.** If the user has not approved the
plan, do not build. If the checks fail, report the failures and stop rather
than delivering anyway. If a check fails and the user asks you to proceed, that
is their call to make and you should say which check you are overriding.

## Building

Check what you have first, since several operations depend on the duration or
on whether there is an audio track at all.

```bash
python3 scripts/video.py probe input.mp4
```

| Goal | Command |
|---|---|
| Cut a section out | `video.py trim in.mp4 out.mp4 --start 12 --end 34` |
| Join clips | `video.py concat a.mp4 b.mp4 --out joined.mp4` |
| Reshape for vertical | `video.py reframe in.mp4 out.mp4 --aspect 9:16 --mode pad` |
| Burn in captions | `video.py subtitles in.mp4 out.mp4 --srt captions.srt` |
| Get under a limit | `video.py compress in.mp4 out.mp4 --target-mb 45` |
| Pull out the audio | `video.py audio in.mp4 out.mp3` |
| Grab a poster frame | `video.py thumbnail in.mp4 thumb.jpg` |
| Speed up or slow down | `video.py speed in.mp4 out.mp4 --factor 1.5` |

**Order matters.** Trim, then reframe, then caption, then compress last.
Compressing before another re-encode throws away quality you then pay for
twice, and captions burnt in before a reframe get cropped or stretched.

## Checking

```bash
python3 scripts/checks.py report out.mp4 --platform tiktok --overlays plan.json
python3 scripts/checks.py safe-area out.mp4 preview.jpg --platform tiktok
python3 scripts/checks.py platforms
```

`report` exits non-zero if any gate fails, so it can sit in front of delivery.
It checks frame size, duration, file size, integrated loudness, true peak, and
whether each planned overlay sits inside the safe area without colliding with
another. Every verdict carries the measured value, the threshold and what to do
about it.

`safe-area` renders a still with the safe area drawn in green and each overlay
in cyan when inside it or red when not. Show this to the user at the review
gate. It is the only thing that catches captions burnt in during an earlier
step, which geometry cannot see because their coordinates are not in the plan.

Platform requirements live in `config/platforms.json`, as frame size, limits,
loudness target and safe-area margins expressed as fractions of the frame.
Margins are fractions rather than pixels so one definition covers every export
size. **Add a platform by editing that file rather than by special-casing in
code**, and treat the shipped margins as a starting point, since interface
chrome moves between app versions.

## Rules the pipeline enforces

Constraints that must hold every time belong in configuration, not in memory.
`config/platforms.json` holds the platform requirements, and an overlay plan
such as `config/overlays.example.json` holds where things sit. Anything a
person has to remember will eventually be forgotten at the wrong moment, which
is the whole argument for a gate that measures rather than a checklist someone
reads.

If a project adds its own rules, for example a fixed tone of voice, required
or forbidden wording, or how a brand mark may be placed, put them in a config
file in the same way and check them at the same gate.

## Synthetic voices

If the pipeline involves generated speech, two rules hold regardless of what
else the project specifies:

- **A synthetic stand-in for a real person is never presented as that person.**
  A generated voice used in place of someone's own is labelled as generated.
- **Read every transcript back before it is used.** Generated speech
  mispronounces names, numbers and technical terms in ways that are obvious on
  the page and easy to miss by ear.

## Delivery

```bash
python3 scripts/deliver.py out.mp4 --caption "Daily cut"
```

Reads `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID` from the environment and
never takes them as arguments, so they cannot land in shell history or in an
error message. Copy `.env.example` to `.env` and fill it in.

Files over 20MB go as documents rather than videos, because Telegram
re-encodes inline videos and that quietly undoes a compression pass. The bot
ceiling is 50MB, checked before the transfer starts rather than after.

`--dry-run` exercises the whole path, size checks included, without credentials
and without sending.

## Failure modes to expect

- **No audio stream.** `audio` and the loudness gate fail loudly; `trim`,
  `reframe` and `speed` detect it and carry on without one.
- **Mismatched inputs to `concat`.** Matching clips are stream-copied, which is
  near instant. Mixed inputs are normalised first, which is slower but is the
  only thing that works.
- **A compression target that cannot be met.** If the maths leaves under
  100kbps for video it refuses rather than producing something unwatchable.
- **Loudness far below target.** Usually means the mix was never normalised.
  The platform will leave it alone and it will sound weak next to everything
  around it.

## Reference

`references/ffmpeg-recipes.md` has the underlying invocations and the reasoning
behind each one, for cases this skill does not cover.
