# style.json: the machine-readable half of the brand

`brand.md` is for reading; `style.json` is what the kit's animation code reads. The
`brand-template` skill writes both, side by side, in `~/.claude/video-kit/` (or wherever the
"Brand template:" line in `~/.claude/video-kit/settings.md` points: style.json always sits next to
brand.md). Whenever the colours, font or caption look change in brand.md, update style.json to match
in the same step.

Read by `voice-note-to-video/scripts/animkit.py` (captions, titles, pills, boards, cards). Other
kit skills that draw text may read it too: use the same keys.

## Format

```json
{
  "brand": "Northwind Studio",
  "font": "~/Library/Fonts/Inter-Black.ttf",          # Windows: "C:/Users/<you>/AppData/Local/Microsoft/Windows/Fonts/Inter-Black.ttf"
  "font_bold": "",
  "colours": {
    "accent":      "#2F6FED",
    "accent_dark": "#14213D",
    "highlight":   "#7FB2FF",
    "light":       "#F5F1E8",
    "text":        "#FFFFFF",
    "outline":     "#111111"
  },
  "captions": {
    "style": "box",
    "y": 1500,
    "size": 76,
    "max_words": 3,
    "uppercase": false
  },
  "spellings": {
    "north wind": "Northwind"
  }
}
```

Use the real path of the font file on this Mac: a full path, or one starting with `~`.
`style_tool.py fonts "<name>"` finds it.

| Key | Meaning | Default if missing |
|---|---|---|
| `brand` | Brand name, for reference only | |
| `font` | Font file (.ttf, .otf, .ttc) for captions, titles and graphics. A variable font gets its weight set per element; a static file is used at its one weight, so pick a heavy one (Black, ExtraBold or Bold) | system font (San Francisco on a Mac, Segoe UI Black on Windows) |
| `font_bold` | Optional lighter file for small card text (Medium/Semibold/Bold elements) | uses `font` |
| `colours.accent` | Active caption word box (or colour), title payoff box, pills, stamps, counters | `#2F6FED` |
| `colours.accent_dark` | Backgrounds of cards, split-flap boards, picture-in-picture labels | `#14213D` |
| `colours.highlight` | Ticks, bar fills, chart labels, "?" on boards | `#7FB2FF` |
| `colours.light` | Text on accent boxes and dark cards, light pills | `#F5F1E8` |
| `colours.text` | Caption and title text | `#FFFFFF` |
| `colours.outline` | Outline around caption and title text, darkening behind full-screen cards | `#111111` |
| `captions.style` | `"box"`: the word being spoken sits on an accent box. `"colour"`: the word being spoken turns the accent colour | `"box"` |
| `captions.y` | Caption centre height on the 1080x1920 frame. 1500 for b-roll; about 1520 for talking heads so they sit below the mouth | 1500 |
| `captions.size` | Caption font size in px | 76 |
| `captions.max_words` | Words per caption line | 3 |
| `captions.uppercase` | All caps captions | false |
| `spellings` | Caption fixes: what the transcriber writes (lower case, 1-3 words, no punctuation) -> how it must appear | none |

## Choosing colours that work on video

- **Accent:** the brand's strongest colour. If it is very light (yellow, pastel), use the
  `"colour"` caption style or expect dark text on the box; the code picks dark or light text by
  brightness automatically.
- **Accent dark:** a deep shade of the accent or a near-black; cards sit on busy footage, so it
  must be dark enough for light text.
- **Light:** an off-white that suits the brand (cream, cool white).
- Check readability with `python3 ~/.claude/skills/brand-template/scripts/style_tool.py check`.
  Aim for 4.5:1 between `light` and `accent`, and at least 3:1.
- Preview it: `python3 ~/.claude/skills/voice-note-to-video/scripts/animkit.py --swatch ~/style_preview.png`,
  then open the PNG and show the user.
