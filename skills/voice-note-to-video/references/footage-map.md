# Building the user's footage map

The footage map is a Markdown file at `<Projects folder>/footage-map.md` (Projects folder from
`~/.claude/video-kit/settings.md`). It records what is actually in each clip, checked by looking,
so every video doesn't start by scanning the whole footage folder again. Filenames are a starting
point, not a map: clips get named after the wrong thing, and the good moment is often 60 seconds in.

Build it the first time voice-note-to-video (or footage-editor) runs and there's no map. Update it
whenever new footage arrives or you find a better in-point while editing. Date each update.

## 1. Inventory

List the Footage folder from settings, by subfolder. For each clip get the length, size,
orientation and colour:

```bash
FOOT="<Footage folder>"
find "$FOOT" -type f \( -iname '*.mov' -o -iname '*.mp4' -o -iname '*.m4v' \) | sort | while read -r f; do
  info=$(ffprobe -v error -select_streams v:0 -show_entries stream=width,height,color_transfer,color_primaries:stream_side_data=rotation:format=duration -of default=nw=1:nk=1 "$f" | tr '\n' ' ')
  echo "${f#$FOOT/} | $info"
done
```

- **Landscape (L):** width bigger than height with no 90/-90 rotation. When cropped to 9:16 the
  subject may fall out, so the map records the `cx` that keeps them in (0 = left, 0.5 = centre, 1 = right).
- **HDR:** `color_transfer` is `arib-std-b67` (iPhone HLG) or `smpte2084`. **P3:** `color_primaries`
  is `smpte432`. The build scripts convert both automatically; the map flags them so nobody is
  surprised by render time.
- Phone footage often says 3840x2160 with a rotation flag; a frame grab tells you the truth.

If the folder holds hundreds of clips, ask which folders matter most and map those first.

## 2. Look at every clip

Contact sheets, one folder at a time (more than 12 clips split over several sheets automatically):

```bash
python3 ~/.claude/skills/voice-note-to-video/scripts/contact_sheet.py \
  --out "<Projects folder>/_footage_map/<folder>.png" --dir "<Footage folder>/<folder>"
```

Read every sheet. For a promising clip, make a dense sheet of just that clip (`--cols 12`, or more)
to find the clean in-points. Note:

- what the clip shows, in plain words a person would search for ("sanding a table, white tee, workshop
  mirror behind"), not the filename
- the good in-points as second ranges ("3-6 s loading the bar")
- moments to avoid: setting the phone up, reaching for it, looking into the lens, walking to the
  camera, a shelf or phone mount at the frame edge, blur, darkness
- anything that must not appear in a video: other people's faces who didn't agree to be filmed,
  legible documents, screens with private details, other brands' logos, a wrong product, anything the
  brand template's footage rules forbid
- the subject's position in landscape clips (for `cx`)

## 3. Write the map

Use this layout. Group by topic (the things the user talks about), not by folder.

```markdown
# Footage map

Checked by looking on <date>. Paths are relative to <Footage folder> unless they start with ~.
**HDR** = iPhone HLG; **P3** = Display P3 (both converted automatically).
**L** = landscape; set `cx` to keep the subject in the 9:16 window.

## Never use

| Clip | Why |
|---|---|
| `kitchen/cooking_long.MOV` after 52 s | A bank letter is legible on the counter |
| `street/hi_vis_walk.MP4` | User vetoed it (bright jacket) |

## Workshop

| Clip | Good in-points | Notes |
|---|---|---|
| `workshop/sanding.MOV` | 1-16 s | Sanding a table top, fills 9:16 well. **HDR** |
| `workshop/tools_wall.MP4` | 3-6 s | **L**, `cx=0.1` or the tools are cut off on the left |

## Food

| Clip | Good in-points | Notes |
|---|---|---|
| `food/bread.MOV` | 2.5-6 s | Loaf out of the oven. Good for "fresh bread" lines |

## Gaps

Topics the user talks about with no footage yet, and the honest substitute:
- Cycling: none. Cover cycling lines with the street walk.
```

Keep it scannable: one row per clip, in-points first. Include the "Gaps" section: it stops a
future edit from faking a shot.

## 4. Check it with the user

Show the map (or a summary of it) and ask:
1. "Anything here I've described wrong?"
2. "Any clips, or moments, that must never be used?" Add every veto to **Never use** with the reason.
3. "Any topics you talk about a lot that have no footage?" Add them to **Gaps**, and suggest they
   film a few seconds of each next time.

## Keeping it current

- When editing a video finds a better in-point or a problem frame, update the row.
- When the user adds footage, map just the new files and add them.
- Never delete a Never use row unless the user says so.
