# video-toolkit

A [Claude Skill](https://docs.claude.com/en/docs/agents-and-tools/agent-skills/overview)
for short-form video production: ffmpeg operations arranged as a pipeline with
human approval gates and automated publish checks, with delivery to Telegram.

## In plain words

- **The problem:** short videos for social media kept failing in ways nobody
  saw until after posting: too quiet, a second too long, text hidden behind the
  app's buttons, or a file too big to upload.
- **What it does:** Claude edits the video step by step, stops for a person to
  approve the plan, measures the result against each platform's rules, shows a
  person a preview still, and only then sends the file to their phone.
- **Claude features it uses:** a Claude Skill (`SKILL.md` tells Claude when and
  how to use the scripts and where it must stop for approval), run inside
  Claude Code. No API key is needed for the editing itself.
- **How to set it up:** install ffmpeg and Python, put this folder in your
  Claude skills folder, and copy `.env.example` to `.env` only if you want
  Telegram delivery. Full details below.

## The problem it solves

Running social content meant the same handful of jobs over and
over: cut the dead air off the front, reshape a landscape clip for a vertical
feed, burn captions in because autoplay is muted, then get the file under
whatever limit the destination enforces that week.

ffmpeg does all of this, but the defaults are wrong for the job often enough to
be a problem. Trimming with `-c copy` snaps the cut to the nearest keyframe, so
clips open a second late. Concatenating mismatched sources without `setsar=1`
produces a file that plays stretched after the first join. Compressing by
guessing at a CRF and checking afterwards either overshoots an upload limit or
wastes quality undershooting it.

The worse problem is further downstream. The expensive mistakes in content
production are not bad edits, they are good edits of the wrong thing, and files
that technically play but fail somewhere nobody looked: audio the platform
silently turns down, a caption sitting underneath the interface chrome, a clip
two seconds over the limit. None of that is visible while you are editing.

So this is not only a wrapper. It is a pipeline that stops twice for a person
and measures everything it can before anything is published.

```
plan  ->  [APPROVAL]  ->  build  ->  check  ->  [REVIEW]  ->  deliver
```

Nothing is generated before the plan is approved, because generation is the
expensive step. Nothing is delivered before the checks pass and a human has
looked at the safe-area still, because automated geometry cannot see text that
was burnt into the picture three steps earlier.

## What it does

| Operation | What it is for |
|---|---|
| `probe` | Duration, dimensions, frame rate and whether there is audio |
| `trim` | Frame-accurate cuts rather than keyframe-accurate ones |
| `concat` | Joins clips, copying streams when it can and normalising when it must |
| `reframe` | 9:16, 4:5, 1:1, 16:9 or an explicit size, by crop or blurred pad |
| `subtitles` | Burns an SRT into the picture so it survives muted autoplay |
| `compress` | Solves for the bitrate to land under a size limit, then verifies it |
| `audio` | Extracts the track as MP3 for transcription or a voiceover edit |
| `thumbnail` | Poster frame, defaulting away from the usual fade-from-black |
| `speed` | Speeds up or slows down, keeping audio in step and at pitch |
| `deliver` | Sends the finished file to a Telegram chat |

And the publish gates:

| Gate | What it catches |
|---|---|
| Frame size | An export that is the wrong shape for the target platform |
| Duration | A cut over the platform's limit |
| File size | A file that will be rejected or re-encoded on upload |
| Integrated loudness | A mix the platform will turn down, or one that sounds weak |
| True peak | Peaks that distort once the platform re-encodes |
| Safe area | An overlay underneath the interface chrome |
| Collisions | A logo sitting on top of the caption |

## Install

Needs Python 3.10 or newer and ffmpeg on PATH.

```bash
git clone https://github.com/<your-username>/<this-repo>.git
cd <this-repo>/tools/video-pipeline
pip install -r requirements.txt

# macOS
brew install ffmpeg
# Debian or Ubuntu
sudo apt install ffmpeg
```

To use it as a Claude Skill, drop the directory into your skills folder. Claude
reads `SKILL.md` and calls the scripts itself.

## A worked example

Landscape footage off a phone into a captioned vertical cut that Telegram will
accept, which is the pipeline the first evaluation case exercises:

```bash
# What are we starting with?
python3 scripts/video.py probe raw.mp4
```
```json
{
  "duration": 12.0,
  "width": 1920,
  "height": 1080,
  "fps": 30.0,
  "has_audio": true,
  "size_bytes": 352477
}
```

```bash
python3 scripts/video.py trim raw.mp4 1_cut.mp4 --start 2 --end 9
python3 scripts/video.py reframe 1_cut.mp4 2_vertical.mp4 --aspect 9:16 --mode pad
python3 scripts/video.py subtitles 2_vertical.mp4 3_captioned.mp4 --srt captions.srt
python3 scripts/video.py compress 3_captioned.mp4 final.mp4 --target-mb 2
```

Then the gate, before anything is delivered:

```bash
python3 scripts/checks.py report final.mp4 --platform tiktok \
    --overlays config/overlays.example.json
```
```
final.mp4 against tiktok
  [pass] frame size: 1080x1920 (wanted 1080x1920)
  [pass] duration: 7.0s (wanted at most 180s)
  [pass] file size: 1.96MB (wanted at most 287MB)
  [FAIL] integrated loudness: -21.8 LUFS (wanted -14.0 +/- 1.5 LUFS)
         Too quiet next to everything else in the feed.
  [pass] true peak: -9.6 dBTP (wanted at most -1.0 dBTP)
  [pass] key words inside safe area: (90, 1300) to (890, 1480)
  [pass] logo inside safe area: (640, 250) to (880, 360)
  [pass] key words clear of logo: no overlap

7/8 checks passed
```

It exits non-zero, so it can sit in front of delivery in a script. Here it has
caught a mix that was never normalised, which is inaudible in isolation and
obvious the moment the clip plays after someone else's in a feed.

Then the human review still, which is the thing geometry cannot do:

```bash
python3 scripts/checks.py safe-area final.mp4 preview.jpg --platform tiktok \
    --overlays config/overlays.example.json
python3 scripts/deliver.py final.mp4 --caption "Daily cut"
```

**Order matters.** Trim, then reframe, then caption, then compress last.
Compressing before another re-encode throws away quality you then pay for
twice, and captions burnt in before a reframe get cropped or stretched.

## Configuration

Only the delivery step needs any. Credentials are read from the environment and
never taken as arguments, so a token cannot end up in shell history or in a
stack trace.

```bash
cp .env.example .env   # then fill it in; .env is gitignored
```

- `TELEGRAM_BOT_TOKEN` from [@BotFather](https://t.me/botfather) via `/newbot`
- `TELEGRAM_CHAT_ID` from `https://api.telegram.org/bot<TOKEN>/getUpdates` after
  messaging your bot once

`--dry-run` exercises the whole delivery path, size checks included, without
credentials and without sending anything.

## Why rules live in config

`config/platforms.json` holds each platform's frame size, limits, loudness
target and safe-area margins. Margins are fractions of the frame rather than
pixels, so one definition covers every export size, because interface chrome
scales with the frame.

Adding a platform means editing that file, never special-casing in code.

The broader point is that anything a person has to remember will eventually be
forgotten at the wrong moment. A constraint that must hold every time belongs
in a file that a gate reads, not in a checklist that someone reads. That is the
whole argument for measuring rather than reviewing.

## Design notes

**Files over 20MB go as documents, not videos.** Telegram re-encodes inline
videos, which quietly undoes the compression pass you just ran. Sending as a
document preserves the file exactly.

**The upload ceiling is checked before the transfer, not after.** A 50MB POST
that is going to be rejected still costs the full upload first.

**Compression corrects itself.** Container overhead is close to fixed per file,
so it weighs far more heavily on a four second clip than a four minute one. A
margin wide enough to cover the worst case would waste quality on every long
clip, so the encoder measures what it produced and corrects by the ratio it was
out by instead. In practice one correction is enough.

**Errors say what to do next.** An unmeetable size target reports the bitrate it
would need and suggests trimming. An oversized upload names the limit and gives
the command to fix it.

**Nothing is shelled out through a string**, so filenames with spaces and quotes
are safe, which they are not in most ffmpeg wrappers.

## Tests

```bash
python3 -m unittest discover -s tests -v   # 53 unit tests
python3 tests/eval.py                      # 7 end-to-end scenarios
```

Fixtures are generated with ffmpeg rather than committed, so the tests exercise
real encoding and the repository stays small.

The two suites answer different questions. The unit tests check each operation
does what it says. The evaluation checks a realistic multi-step job produces
output a platform would accept, asserting against acceptance criteria rather
than exact bytes, because encoders are not reproducible across versions.

```
7/7 cases passed
```

The tests have earned their place twice already. They caught a compression
routine that overshot its target on short clips, and a loudness parser that was
reading a per-frame measurement instead of the final summary and so reported
every file as silent.

## Limitations

- Telegram's bot API caps uploads at 50MB. Larger files need the local Bot API
  server or a different transport.
- Two-pass compression decodes the input twice, so it is the slow operation
  here by some distance.
- Burning in subtitles needs an ffmpeg built with libass (the `subtitles`
  filter). Some minimal builds leave it out; `ffmpeg -filters | grep subtitles`
  shows whether yours has it.
- Subtitle styling is fixed beyond font size. Anything more wants an ASS file
  rather than an SRT.
- Hardware encoding is not wired up, so everything goes through libx264 on CPU.
- Safe-area checking is geometric, so it validates overlays whose coordinates
  are in the plan. Text burnt into the picture earlier needs the review still.
- Platform safe-area margins are a starting point rather than gospel, since
  interface chrome moves between app versions.

## Licence

MIT. See [LICENSE](LICENSE).
