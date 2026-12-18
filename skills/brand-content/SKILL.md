---
name: brand-content
description: Load the brand's template before making ANY content for it (videos, stories, posts, captions, on-screen text, animations, blogs, ads, emails). Finds the right template when the user has one brand or several, and if none exists yet, interviews the user and saves one. Use whenever a content task names a brand, says "for my brand", or the user asks to "make a brand template", "set up a new brand" or "what are my brand rules".
---

# Brand content

Before writing a line of copy or building a frame for a brand, read that brand's template in full.
It is the source of truth for facts, voice, on-screen text, look, motion, footage, sound, posting and
approval. Order of authority: the user's latest message, then the template, then older notes.

## 1. Find the template

1. Read `~/.claude/video-kit/settings.md` if it exists and take its **Brand template** path
   (default `~/.claude/video-kit/brand.md`).
2. If the user has several brands, each has its own folder:
   `~/.claude/video-kit/brands/<brand-name>/brand.md` (with its `style.json` beside it).
   Pick the one the task names. If the task does not say which brand, and there is more than one,
   ask: "Which brand is this for?" Never guess between brands.
3. A brand's own project folder may also hold a template (`<BrandName>Brand.md` at its root, or a
   `CLAUDE.md` or `AGENTS.md`). If it does, read it too; where it disagrees with the kit copy, ask which
   is current and fix the older one.
4. If the brand handles claims that a regulator or platform cares about (health, science, money,
   results, age-restricted products), also read its safety rules: `references/safety-rules.md` in this
   skill, or the copy saved beside its `brand.md`.

## 2. No template yet? Make one before any content

Do not write content from guesses. Say in one line that there is no template for this brand yet, then:

- If the `brand-template` skill is installed, run it. It interviews the user in small groups of
  questions and writes `brand.md` and `style.json` to the kit folder.
- If it is not installed, copy `BRAND_TEMPLATE_BLANK.md` from this folder to the brand's path and fill
  it with the user:
  1. Ask first for anything that already exists: website or shop link, a few posts they are proud of
     (and ones they hated), an existing brand guide, their bio. Read what they give you and pre-fill
     answers, marking each *(guess)*.
  2. Ask only what is left, two or three questions at a time, in plain words, with examples.
  3. Never invent a fact. Anything not confirmed stays marked *(guess)* and goes in "Still to fill in".
- If the brand makes regulated claims (see step 4 above), copy `references/safety-rules.md` beside the
  new `brand.md` and fill its blanks with the user before writing anything public.

Then carry on with the content task, using the new template.

## 3. While making the content

- Apply the template's "Product truth" and "Never say" sections to every word: captions, scripts,
  on-screen text, file names that might be seen, alt text.
- Use the template's fonts, colours and safe zones for anything on screen.
- Follow its approval rule: if something needs sign-off before it goes out, stop and ask for it.
- If the user corrects something ("never say cheap", "we've dropped that product"), update the template
  first, then the content, and tell them in one line what changed.

## 4. Keep the list of brands tidy

Keep a short list of the user's brands in `~/.claude/video-kit/brands.md` so any session can find them:

| Brand | Template | Project folder | Video pipeline |
|---|---|---|---|
| *Example: Acme Candles* | `~/.claude/video-kit/brands/acme-candles/brand.md` | `~/Work/acme-candles` | `footage-editor` for real footage, `motion-styles` for inserts |

Add a row when a new brand is set up. Remove a row only when the user says the brand is finished.

## Related skills in this kit

`brand-template` (writes the template), `dynamic-thinking` (plans an edit from the footage and brief),
`motion-styles` and the `anim-*` styles (animated inserts), `safe-zone-overlays` (on-screen text clear
of platform buttons), `footage-editor`, `voice-note-to-video`, `batch-filming-cutter`,
`stock-footage-finder`, `unslop-video` and the `video-reviewer` agent. Their shared settings, per-brand
colours and sound library live in `~/.claude/video-kit/` (read `settings.md` there first; the
`video-kit-setup` skill creates it).
