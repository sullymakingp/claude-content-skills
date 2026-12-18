# Clay promo prompt templates

These are the prompt blocks `clay_gen.py` uses. They are built from runs that worked. Change the
middle (character and scene), keep the wrappers: the wrappers are what keep the clay look and the
character the same from scene to scene.

## The wrappers (keep these)

**Style, for the first still (sets the character):**
> Stop-motion claymation still, handmade plasticine clay character with visible fingerprints and soft
> clay texture, in the style of a charming British stop-motion film.

**Same-character opener, for every later still (sent with the first still as a reference image):**
> Same clay character and same stop-motion claymation style as the reference image, handmade
> plasticine with visible fingerprints. New scene: ...

**Tail, for every still:**
> Miniature handmade set, shallow depth of field, vertical composition with the character in the
> lower two thirds and empty wall space at the top. No text, no letters, no numbers, no logos anywhere.

The "empty wall space at the top" leaves room for the hook text at 470 px. "No text..." stops the model
painting fake words onto screens and signs.

**Motion opener and closer, for every clip:**
> Stop-motion claymation animation with slightly jerky handmade frame-by-frame movement. Static camera.
> ... Keep the same character, clay texture and set throughout. No text appears.

## The character line

One sentence, the same in every brief for a series. Age, hair, one item of clothing with a colour,
one prop or accessory. Plain and concrete:

- "A friendly clay woman in her thirties with a messy bun, round glasses and a mustard knitted jumper."
- "A cheerful clay man in his forties with a short grey beard, a flat cap and a navy apron."
- "A clay teenager with curly red hair, freckles and an oversized green hoodie."

Avoid real people, famous characters, and brand names on clothes.

## Before and after (2 scenes, about 12 to 16 seconds with the end card)

| Scene | Still: what we see | Motion: what moves |
|---|---|---|
| before | The character struggling with the problem: posture (hunched, head in hand), the mess around them, cold or gloomy light. One clear prop that shows the problem. | Small tired actions: sighs, rubs forehead, a pile wobbles, a screen flickers. |
| after (`"ref": "before"`) | Same place or a better one, bright and tidy, warm daylight. Relaxed and smiling. The same prop, now sorted (pans clean, food boxed). | Small happy actions: smiles, waves, sips a drink, sunlight shifts. Add `"extend": true` and a `motion_2` for a second clip if the voice line is long. |

Lighting is half the story: cool blue and dim before, warm sunny after.

## Explainer (3 or 4 scenes, about 18 to 25 seconds)

| Scene | Purpose | Example still |
|---|---|---|
| problem | The pain, as above | Character staring at a sink full of washing-up |
| turn (`ref: problem`) | The moment they find the fix | Character holding up a phone, eyebrows raised, light brightening |
| result (`ref: problem`) | Life after | Character relaxing, kitchen clean and tidy |
| (optional) proof (`ref: problem`) | One concrete detail | Close-up of the character ticking a checklist |

Always reference the first still (the one that set the character), not the scene before. A chain of
references drifts; one anchor does not.

## Voiceover lines (one per scene, plus the end card)

| Line | Job | Length |
|---|---|---|
| 1 | The "before" pain, said plainly | 4 to 8 words (about 2 to 3 seconds) |
| 2 | The "after", with the specific change | 8 to 14 words (about 3 to 5 seconds) |
| 3 | Who makes it happen (the brand) | 8 to 12 words |
| 4 | What to do now (call to action) | 4 to 8 words |

A clip is 5 seconds. A line much longer than that makes the clip play in slow motion; either shorten
the line, use `"tempo": 1.1` on that scene, or add an extend clip.

## On-screen text (per scene)

- Before: label pill `BEFORE`, one huge line with the pain in numbers if you have them, a small line.
- After: label pill `AFTER`, one huge line with the result. Any claim gets an asterisk and a footnote.
- End card: brand, two-line promise, a button ("Order your first box", "Link in bio").

## Full example

See `examples/brief.json`, `examples/vo_lines.txt` and `examples/promo.json` (a made-up brand,
"Northwind Kitchen", a weekly meal-prep delivery).
