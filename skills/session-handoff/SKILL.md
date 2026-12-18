---
name: session-handoff
description: Write a handoff document summarising what a working session achieved, changed, and left open, so the next Claude session can pick up cold. Use when the user asks to "write a handoff", "summarise this session", "recap what we did", "document our changes for the next session", "write session notes", or similar end-of-session wrap-ups. Also offer it proactively at the natural end of a long, multi-part working session.
---

# Session handoff

Produce a single Markdown file a **fresh Claude session with zero memory of this
conversation** can read to become fully up to speed. The reader has the codebase
and tools but none of the reasoning, decisions, or dead ends from this session.

## Where to write it

- If the project already uses handoff files (look for `SESSION_HANDOFF_*.md`,
  `HANDOFF*.md`, or similar in the repo root or a `docs/` folder), match that name
  and location exactly, dated `YYYY-MM-DD` from today.
- Otherwise write `SESSION_HANDOFF_<YYYY-MM-DD>.md` in the working directory root.
- Reference the prior handoff by filename if one exists, so the chain is followable.

## How to build it (do this in order)

1. **Scan the whole session, not just the end.** Identify every concrete change:
   files created/edited, live systems modified (sites, APIs, deploys), decisions
   made, things deliberately NOT done, and errors found or fixed. Prefer the actual
   diff/action over your memory of intent.
2. **Separate DONE from OPEN from CONSTRAINTS.** The three questions the next
   session actually needs answered are: *what state is everything in now, what
   should I do next, and what must I never do.*
3. **Lead with the single most important carry-forward** — one short section at the
   top ("THE ONE THING") that orients the reader before the detail.
4. **Record decisions with their reasoning**, one line each. A decision without its
   "why" gets re-litigated or reversed by the next session.
5. **Capture reversals and gotchas explicitly.** If this session discovered that an
   earlier belief was wrong, or that a tool behaves surprisingly, say so — that is
   the highest-value, least-recoverable knowledge in the whole document.
6. **List concrete paths, IDs, URLs, and commands.** The next session cannot re-derive
   these; a handoff full of prose but missing the actual file paths and identifiers
   forces a rediscovery it was meant to prevent.

## Required structure

```
# <Project> — Session Handoff (<date>)
<one line on span + pointer to prior handoff>

## THE ONE THING TO CARRY FORWARD
<the single most load-bearing fact/state, 2–4 sentences>

## WHAT WE BUILT / CHANGED
<grouped by area; every item states its resulting STATE, e.g. "LIVE", "draft",
 "deployed to the server", "reverted". Include reversals/gotchas inline.>

## OPEN ITEMS
<numbered, prioritised, and marked whose action each is (user vs Claude)>

## STANDING CONSTRAINTS
<the never-do rules still in force>

## KEY PATHS / IDS
<paths, prod locations, record IDs, scheduled tasks, credentials-by-name-not-value>
```

## Rules

- **Never write a secret** (API key, token, password) into the handoff. Reference
  credentials by their env-var name or location, never their value.
- Keep it scannable: short lines, state-first bullets, bold the status words.
  A handoff nobody rereads has failed; length is the enemy, selection is the skill.
- Faithful over flattering: record what failed, what was skipped, and what is
  unverified as plainly as what succeeded. The next session inherits reality.
- Don't restate what the repo already documents (code structure, git history,
  existing CLAUDE.md/AGENTS.md). Capture only what is non-obvious from the code.
- After writing, tell the user the filename and give a 3–5 line summary of what it
  covers — do not paste the whole document back into chat.

## If persistent memory exists

If the project uses a memory system (e.g. a `memory/` dir, `MEMORY.md`, or a
decisions log), the handoff and memory serve different jobs: memory holds durable
facts that outlive any one session; the handoff is a dated snapshot of *this*
session's work and immediate next steps. Put durable, reusable facts in memory
(and link them), and keep the handoff focused on state + next actions. If the
project has a "log a dated closure" style contract for its automated tooling,
honour it as part of the handoff.
