# Where the overlay look comes from

The overlay script uses the kit's `style.json`, the one the `brand-template` skill writes next to the
brand template. It looks in this order:

1. `--style-file path/to/style.json`
2. `style.json` in the same folder as the brand template named in `~/.claude/video-kit/settings.md`
3. `~/.claude/video-kit/style.json`
4. Built-in neutral defaults (white pills, near-black text, blue accent)

Check what will be used with `python3 overlays.py style`.

## How the kit's style.json is used

| style.json key (brand-template format) | Overlay use |
|---|---|
| `font` | Font for every overlay (local .ttf, .otf, .woff2) |
| `colours.accent` | Label pills (BEFORE, STEP 1) and end card buttons. Text on them is dark or light, picked by brightness. |
| `colours.accent_dark` | Caption text, small-line and footnote backgrounds, logo chip, end card background |
| `colours.light` | Caption pill background, text on dark backgrounds, end card title |
| `colours.text` | Hook titles (big shadowed text) |
| `colours.highlight` | Small text on the end card |
| `captions.uppercase` | Main lines in capitals |

## Extra keys only the overlays read (optional)

Add these to the same `style.json`; other skills ignore them.

```json
{
  "logo": "northwind-logo-light.svg",
  "overlays": {
    "caption_bg": "#FFFFFF",
    "caption_text": "#111111",
    "radius": 20
  }
}
```

- `logo`: the logo for the chip at 330 px and the end card. A relative path is read from the style
  file's folder. Use a light logo; it sits on the dark chip.
- `overlays`: fine-tune any single colour. Keys: `caption_bg`, `caption_text`, `sub_bg`, `sub_text`,
  `accent`, `accent_text`, `hook_text`, `footnote_bg`, `footnote_text`, `logo_chip_bg`, `end_bg`,
  `end_text`, `end_sub`, `font_family` (an installed font's name), `uppercase`, `radius` (pill corner
  roundness in pixels). Any CSS colour works here, including `rgba(...)` for see-through backgrounds.
