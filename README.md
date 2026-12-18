# Claude Skills for content teams

These are the Claude Skills, tools and workflows I built to run short-form video and social content with Claude, rewritten so that any brand can use them.

I made them while producing videos, ads and TikTok Shop posts across several accounts. Each one started as a job I was doing by hand over and over: cutting voice notes into videos, writing scripts that stay within the rules, placing text where the app won't hide it, checking a video before it goes out, and keeping a dozen Claude sessions organised. Each one turns that job into something Claude does reliably, and asks a person before anything costs money or goes public.

Every brand name, account, product, price and person has been removed. The skills ask the user about their own brand on first use instead.

## How it fits together

1. **You describe your brand once.** The `brand-template` skill interviews you in small groups of questions (what you sell, your voice, the claims you must never make, your colours and font) and writes one brand file.
2. **Every other skill reads that file** before it writes a caption, a script or a word on screen. Skills with strict rules, such as TikTok Shop policy or regulated health claims, also keep a short fill-in rules file. If a rule is missing, Claude asks rather than guessing.
3. **Claude stops at the points that matter.** It stops for approval before spending credits, before publishing and before anything that can't be undone. A separate reviewer agent checks finished videos with fresh eyes.

## The Claude features used

| Feature | What it is, in plain words | Where it is used |
|---|---|---|
| **Skills** | A folder of instructions (and sometimes scripts) that Claude loads when a task needs it, so it follows a tested method every time | Every item in `skills/` |
| **Claude Code** | Claude working directly on your computer: reading files, running scripts, editing video with ffmpeg | All of it |
| **Subagents** | A second Claude that checks the work without knowing how it was made, so it isn't biased | `agents/video-reviewer`, used by the TikTok Shop and regulated-brand skills |
| **MCP connectors** | Secure links from Claude to other services | ElevenLabs (voice), Higgsfield (AI images and video), Claude in Chrome (working in TikTok Studio) |
| **Scheduled tasks** | Claude running a job by itself at a set time | The optional morning summary in `weekly-planner` |

## What's inside

### Set-up and brand

| Item | The problem it solved | What it does | Claude features |
|---|---|---|---|
| [video-kit-setup](skills/video-kit-setup) | Installing video tools is where non-technical people give up | Walks a beginner through set-up on a Mac or PC and runs a test render | Skill |
| [brand-template](skills/brand-template) | Repeating a brand's voice, facts and banned claims in every chat | Interviews you once and writes the brand file every skill reads | Skill |
| [brand-content](skills/brand-content) | Content made before anyone checked the brand's rules | Loads the right brand's rules before any content task, for one brand or several | Skill |
| [regulated-brand-video](skills/regulated-brand-video) | Brands with strict claims (health, science, results) need every word checked | Picks the right video workflow and checks every word and frame against a fill-in claims file | Skill, subagent |

### Planning and editing video

| Item | The problem it solved | What it does | Claude features |
|---|---|---|---|
| [dynamic-thinking](skills/dynamic-thinking) | Cuts made before anyone worked out what the footage is saying | Transcribes and watches the footage locally, then writes an edit plan | Skill, local scripts |
| [voice-note-to-video](skills/voice-note-to-video) | A rambling voice note takes hours to edit | Cuts the ums, finds the hook and times your own b-roll to the exact word | Skill, ElevenLabs (optional) |
| [footage-editor](skills/footage-editor) | The same ffmpeg jobs every time, with defaults that get them subtly wrong | Short ads and voiceover montages from footage you already have | Skill |
| [batch-filming-cutter](skills/batch-filming-cutter) | Long batch-filmed takes to chop up by hand | Finds spoken labels ("Hook one") and builds every hook, middle and call-to-action combination | Skill, local scripts |
| [safe-zone-overlays](skills/safe-zone-overlays) | Text hidden under the app's buttons on a phone | Places text clear of TikTok's interface and draws a check picture | Skill, local scripts |
| [stock-footage-finder](skills/stock-footage-finder) | Missing shots and fiddly stock-site credits | Finds free portrait b-roll on Pexels and logs the credits | Skill |
| [unslop-video](skills/unslop-video) | AI-assisted edits that all look the same | Audits an edit for templated, AI-made signs and fixes the craft | Skill |

### Animation

| Item | The problem it solved | What it does | Claude features |
|---|---|---|---|
| [motion-styles](skills/motion-styles) | An animated insert takes an hour in an animation app | Renders 3 to 6 second insert clips from 12 templates in your brand's colours | Skill |
| `anim-*` (12 skills) | Remembering what each style needs | One shortcut per style (split-flap board, stat chart, headline, blueprint and more), each asking only for its words | Skills as slash commands |
| [clay-animation-promos](skills/clay-animation-promos) | A consistent animated character normally needs an animator | Writes, generates, animates and voices a short clay-character promo, showing the cost first | Skill, Higgsfield, ElevenLabs |

### AI ads and footage

| Item | The problem it solved | What it does | Claude features |
|---|---|---|---|
| [product-ad-images](skills/product-ad-images) | AI images that get the product wrong | Static ads locked to a photo of the real product, drafts first | Skill, Higgsfield |
| [product-ad-videos](skills/product-ad-videos) | AI video where the product drifts | Short ad clips that keep the real product right from first frame to last | Skill, Higgsfield |
| [ai-mirror-selfie-videos](skills/ai-mirror-selfie-videos) | AI people give themselves away through faces and hands | Outfit videos shot as mirror selfies with the phone hiding the face | Skill, Higgsfield |
| [faceless-treadmill-videos](skills/faceless-treadmill-videos) | Clothing videos need a recognisable look without a person | The same faceless studio base every time, with only the garment changing | Skill, Higgsfield |

### TikTok Shop and posting

| Item | The problem it solved | What it does | Claude features |
|---|---|---|---|
| [tiktokshop-playbook](skills/tiktokshop-playbook) | A batch of affiliate videos has many steps and many ways to break the rules | The start-to-finish method, from footage to scheduled post, pointing to the right skill at each step | Skill, subagent, ElevenLabs |
| [tiktokshop-scripts](skills/tiktokshop-scripts) | Scripts that sound like adverts and hooks that don't stop the scroll | Problem-first scripts in three tested styles, each paired with a 3-second opening shot | Skill |
| [tiktokshop-product-videos](skills/tiktokshop-product-videos) | Packaged products with no footage of their own | Listing research, product shots and voiceover into a finished video | Skill, Higgsfield, ElevenLabs |
| [tiktokshop-policy-check](skills/tiktokshop-policy-check) | Videos removed for breaking platform rules | Rules learned from real violation notices, checked before anything is posted | Skill, Claude in Chrome |
| [tiktok-shop-editor](skills/tiktok-shop-editor) | Testing many versions of one product video | Renders every order of a 4-shot structure as separate videos | Skill |
| [tiktok-shop-upload](skills/tiktok-shop-upload) | Uploading, captioning and linking products by hand | Uploads in TikTok Studio, adds the caption and product link, then stops for a yes | Skill, Claude in Chrome |
| [tiktok-post-scheduler](skills/tiktok-post-scheduler) | Posting to several accounts and getting the wrong one | Checks which account is signed in, then posts or schedules after a yes | Skill, Claude in Chrome |
| [tiktok-add-sound](skills/tiktok-add-sound) | Adding a sound at the right volume in the app | Adds a saved sound under a voiceover video in TikTok Studio | Skill, Claude in Chrome |

### Running Claude well

| Item | The problem it solved | What it does | Claude features |
|---|---|---|---|
| [video-reviewer](agents) | Checking your own work misses things | A reviewer agent that returns PASS or FIX with timestamps and evidence | Subagent |
| [weekly-planner](skills/weekly-planner) | Too many projects and no clear next step | A weekly planner and daily check-in in plain files, with caps so the week stays realistic | Skill, scheduled tasks |
| [session-control](skills/session-control) and [session-tower](skills/session-tower) | Lost track of a dozen Claude sessions | A local dashboard of every session, plus a "control tower" that carries out what you click | Skills |
| [session-handoff](skills/session-handoff) | A new session starting from nothing | Writes a handoff note so the next session can pick up cold | Skill |
| [skills-organiser](tools/skills-organiser) | Dozens of skills with no overview of what is used or connected | Finds every skill, reads session logs for when each was used, and draws a clickable map by brand | Claude Code session logs |
| [video-pipeline](tools/video-pipeline) | Good edits of the wrong thing, and files that fail after upload | An ffmpeg pipeline that stops twice for a person and checks size, length and safe areas before delivery | Skill, with tests |
| [render-queue](tools/render-queue) | Several sessions rendering at once crashed a small laptop | Sends heavy renders to a remote server, one job at a time | Claude Code |
| [phone-delivery](tools/phone-delivery) | Finished videos stuck on the laptop | Sends videos to your phone with the caption ready to copy | Claude Code |

## Getting started

1. Install [Claude Code](https://claude.com/claude-code).
2. Copy the folders you want from `skills/` into `~/.claude/skills/`, and `agents/video-reviewer.md` into `~/.claude/agents/`.
3. Ask Claude to "set up my video kit", then "make my brand template". Every other skill will then use your brand.
4. For any key a skill needs, copy `.env.example` to `.env` and fill it in. `.env` is never committed.

## Privacy and safety

- There are no real keys, tokens, chat IDs, customer data or brand files in this repository. The settings are placeholders, and `.gitignore` keeps `.env`, brand files and media out of git.
- Skills that spend credits show the cost and ask first. Skills that publish stop before the final click. None of them launch ads.
- The repository was started fresh, with no earlier history, and scanned with [gitleaks](https://github.com/gitleaks/gitleaks) before publishing.

See [CREDITS.md](CREDITS.md) for third-party work this builds on.
