---
name: batch-filming-cutter
description: Turn three long batch-filming takes (one of hooks, one of middles, one of calls to action, each attempt started with a spoken label like "Hook one") into many finished 9:16 videos. Transcribes with word timings, finds the spoken labels, cuts each attempt with dead air trimmed, then builds every hook x middle x CTA combination (or a chosen number) with crossfaded joins and an optional safe-zone caption. Use when someone says "I batch filmed", "cut my hooks", "split my takes", "I filmed hooks, middles and CTAs", "make all the combinations", "mix and match my hooks", "turn my batch into videos", or asks how to film a batch.
---

# Batch filming cutter

The creator films three long, continuous takes and says a label out loud before each attempt:

- Take 1: "Hook one" ... "Hook two" ... "Hook three" ...
- Take 2: "Middle one" ... "Middle two" ...
- Take 3: "Call to action one" ... "Call to action two" ...

This skill finds those labels in the transcript, cuts every attempt into its own clip, and joins them
into finished videos: 5 hooks x 2 middles x 3 CTAs = 30 videos from one session. The filming guide
for the creator is `references/FILMING_GUIDE.md`; give it to them before they film.

## Before you start

1. Read `~/.claude/video-kit/settings.md`. If it is missing, say so and run the `video-kit-setup` skill first.
2. Read the brand template (path in settings) if you will write on-screen captions or post captions.
3. Check the tools: `ffmpeg -version`, `python3 --version`, and `ELEVENLABS_API_KEY` in the environment
   or in `~/.claude/video-kit/.env` (check it is set; never print it). For captions, the
   `safe-zone-overlays` skill must be installed next to this one, plus Google Chrome.
   Name anything missing and how to fix it, then stop.
   On Windows (Git Bash): `winget install Gyan.FFmpeg` for ffmpeg, and type `python` instead of
   `python3` in the commands below.

## Workflow

Scripts are in `scripts/` (run with `python3`). Make one job folder per session inside the Projects
folder from settings, for example `<Projects folder>/2026-11-06_northwind-batch/`. Leave the original
takes where they are; the scripts only read them.

1. **Find the takes.** Usually in the Footage folder from settings. Confirm which files are the hook,
   middle and CTA takes (order does not matter; the labels decide). Note their lengths with `ffprobe`.

2. **Transcribe (paid).** Run once without `--yes` to get the minutes:
   `transcribe.py TAKE1 TAKE2 TAKE3 --out JOB`
   It prints the total minutes and stops. Tell the user: "This sends N minutes of audio to ElevenLabs
   speech-to-text, which uses N minutes of your plan's allowance. OK?" After a clear yes, run it again
   with `--yes`. Takes already transcribed are skipped and cost nothing.

3. **Find the labels (free).** `cut_takes.py --job JOB TAKE1 TAKE2 TAKE3 --dry-run`
   Read the list back to the user in plain words: how many hooks, middles and CTAs, how long each is,
   and the first words of each. Flag:
   - "sound-alike" matches (for example "book one" heard as "hook one"): check them.
   - Missing numbers (hooks 1, 2, 4 found: hook 3 was probably misheard). Open
     `JOB/transcripts/<take>.words.json` and search near that time to see what was heard.
   - Repeats: a label said twice means a retake; the last attempt is kept (`--keep first` to change).
   - If nothing is found, try `--loose` (labels said without a pause before them).

4. **Cut (free).** Run the same command without `--dry-run`. Clips land in `JOB/segments/`
   (`hook_1.mp4`, `middle_2.mp4`, `cta_1.mp4` ...) with `segments.json`. Dead air before the first word
   and after the last word is trimmed, a stray "okay" or "um" after a pause at the end is dropped,
   and pauses over 0.9 s inside an attempt are cut down to 0.35 s (`--max-gap 0` keeps every pause).
   Watch two or three clips before going on.

5. **Choose how many.** `assemble.py --job JOB --list` shows the clips and the number of combinations.
   Ask the user: all of them, a number (`--count 10` spreads the picks so every clip is used), or
   exact ones (`--pick 1,2,1`).

6. **Caption (optional).** Write a short hook caption in the brand's voice, 2 to 5 words a line,
   "|" between lines. One for every video (`--caption "STOP EDITING|AT MIDNIGHT"`) or one per hook
   (`--hook-caption 3="3 THINGS|I WISH I KNEW"`). It shows during the hook only. Default position is
   `top` (470 px); use `--caption-pos low` if the face is high in frame.

7. **Assemble (free).** `assemble.py --job JOB --count 10 --caption "..."`. Each video is hook, middle,
   CTA with 0.2 s crossfades (`--fade 0` for hard cuts) and loudness set to about -14 LUFS for social.
   Each gets a `.txt` post caption beside it: the spoken hook, unless you pass `--post-caption`.
   Rewrite those `.txt` files in the brand's voice with hashtags if the user wants.

8. **Check.** Run the `safe-zone-overlays` check on one finished video at 1 s:
   `overlays.py check --input JOB/finals/<one>.mp4 --at 1 --out JOB/check.png` and look at it.
   Show the user the list of finished files. Never post anything.

## Rules that matter

- The labels are cut out. If a clip starts with "...one" or ends with "Hook", the label was misheard;
  fix it with the dry run before cutting, not after.
- Hooks must work on their own: the first word of the hook is the first frame of the video.
- Every middle must make sense after every hook, and every CTA after every middle. The filming guide
  tells the creator how; if a middle refers to one hook ("like I said about the dress..."), only pair
  them with `--pick`.
- Takes filmed in landscape are cropped to fill 9:16. Ask the creator to film vertically.

## What you get

In the job folder:
- `transcripts/<take>.words.json`: word timings (reused next time, no extra cost).
- `segments/hook_N.mp4`, `middle_N.mp4`, `cta_N.mp4` and `segments.json`: every attempt, trimmed.
- `finals/<name>_H1_M2_C1_9x16.mp4`: finished 1080x1920 videos, each with a `.txt` post caption.

## Common problems

| Problem | Fix |
|---|---|
| "ELEVENLABS_API_KEY is not set" | Add it to `~/.claude/video-kit/.env` (the `video-kit-setup` skill shows how). |
| No labels found | Check the transcript has words. Try `--loose`. If the creator used other words ("intro one"), rename them in a copy of words.json or ask them to use the guide's words next time. |
| A label is missed | Look in words.json near that time. Common mishearings: "hook won", "hook to" (handled when a pause follows), "look one" (accepted only with a pause after). |
| An attempt includes a false start | Use the dry run to see the text; if the creator restarted without a new label, re-cut by hand or film with the label again next time. |
| Clip ends mid-word | Raise `--post` (default 0.3 s). Clip starts with a breath: lower `--pre`. |
| Choppy speech inside a clip | Raise `--max-gap` to 1.5, or `--max-gap 0` to keep every pause. |
| "too short for a crossfade" | A clip is very short; use `--fade 0.1` or `--fade 0`. |
| Caption missing | Install `safe-zone-overlays` next to this skill and Google Chrome. |
| Sound level jumps between parts | The takes were recorded at different volumes; the loudness pass evens the whole video but not each part. Film all three takes with the same mic and distance. |
