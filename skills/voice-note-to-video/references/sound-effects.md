# Setting up the sound-effect library

Sounds are not included in this repository. Build your own library in `~/.claude/video-kit/sfx/` from free,
CC0 or commercially licensed sounds (see "Where to get them" below); `build_sfx_library.py` writes the
`catalog.json`. Entries can carry `use_for`, `avoid_for`, `tags`, a `category` and an exact sync point.

The library is one `.wav` per sound plus `catalog.json`, which records each sound's length, where
its hit lands (`peak_at`), what it's for (`use_for`), where it came from (`source`) and whether it's
`verified`. `add_sfx.py` reads it. Pick sounds by their `use_for` and skip any whose `avoid_for` matches the moment (for example
"on top of speech"). Keep a short guide of on-screen moment → sound in the library folder as it grows; `peak_at` is the sync point, so a cue's time is when the hit should land. To add your own sounds, follow "Where to get them" and "Build the library".

## The starter set

| Name | Use it for |
|---|---|
| `pop` | a sticker, card, pill or picture-in-picture appearing |
| `whoosh_soft` | a section change; at most 3-4 a video |
| `click` | an app, dashboard, terminal or website on screen |
| `tick` / `chime` | a success beat: a ticked card, a personal best, a win |
| `camera` | a photo or screenshot moment |
| `typing` | under a keyboard or terminal shot |
| `impact` | a big title or stamp slamming in (use sparingly) |

## Where to get more

Pick one. Tell the user which licence applies and let them download the files themselves.

1. **Free sound sites.** Pixabay (Sound Effects section) and Mixkit (Free Sound Effects) let you use
   their sounds in your videos for free, including commercial videos, without credit. Freesound.org
   has many sounds marked CC0 (no conditions); other Freesound licences may need a credit, so filter
   by CC0. Search for "pop", "soft whoosh", "mouse click", "success chime", "camera shutter",
   "keyboard typing", "impact". The user downloads each one and renames it to the name in the table.
   (Licences change: the user should check the site's licence page; none of these allow reselling the
   sound files on their own.)
2. **ElevenLabs sound effects (paid).** With the ElevenLabs connector, the `text_to_sound_effects`
   tool makes a sound from a description ("a single soft UI pop, short, dry, no reverb"). It spends
   credits: say how many sounds you will make and wait for a yes. Check the user's plan allows
   commercial use of generated sounds.
3. **Their own.** A phone recording of a real click, a camera shutter or a weight plate is free and
   unique. Record a few takes, keep the cleanest.

## Build the library

Put the raw files in one folder, named as in the table (for example `~/Movies/VideoKit/sfx_raw/pop.mp3`), then:

```bash
python3 ~/.claude/skills/voice-note-to-video/scripts/build_sfx_library.py ~/Movies/VideoKit/sfx_raw
```

Each sound is trimmed so its hit sits at the start, faded at the tail, converted to 48 kHz stereo
and peaked at -3 dBFS. Re-run it any time you add sounds; it keeps the `verified` flags.

## Verify by ear (the user, once)

Claude can't hear, so every new sound starts as `"verified": false` and `add_sfx.py` refuses it.
Open the folder for the user (`open ~/.claude/video-kit/sfx`; Windows: `explorer "$(cygpath -w ~/.claude/video-kit/sfx)"`), ask them to play each file and say
which ones are good. Then set `"verified": true` (and a short `"use_for"`) for those in
`catalog.json`, and delete the rest. A sound that a tagger calls "outro jingle" or "music" is usually
too long or too musical for a cut; replace it.

Optional check without ears: `build_sfx_library.py --tag` asks ElevenLabs speech-to-text what each
sound is (for example "[mouse clicking]"). It spends credits, so only with the user's yes.

## Levels that work

The voice sits at about -14 LUFS. On the library files (peaked at -3 dBFS):

| Sound | Gain |
|---|---|
| pop | -8 dB |
| tick, camera | -9 dB |
| whoosh_soft, click, impact | -10 dB |
| typing | -14 dB |

That sits each effect 5-10 dB under the voice. -15 to -20 dB is inaudible on a phone speaker.
