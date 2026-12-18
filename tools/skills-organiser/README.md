# Skills organiser

**The problem.** After a few months of using Claude Code I had dozens of Claude Skills spread across different folders: some I wrote, some I downloaded, some old versions that were still loading. I could not see which ones I actually used, which brand each one served, or which were duplicates.

**What it does.** One command finds every skill on the computer, reads Claude Code's own session logs to see when each was last used, and builds:

- a folder per category (and per brand) holding links to the live skills,
- a README table of every skill, who made it, whether it loads and when it was last used,
- an interactive map (`Skills Map.html`) showing which skills call which, and fading the unused ones,
- a dated backup copy of your own skills and a "to test" checklist.

**Claude features it uses.** Built with Claude Code. It organises Claude Skills and counts how often each is called, including skills run as slash commands and subagents, using the session logs Claude Code keeps on your machine. Nothing is sent anywhere.

**How to set it up.**

1. Edit `catalog.py`: it ships with a made-up example (two example brands and a handful of skills). Replace them with your own, one line each.
2. Optionally set `SKILLS_ORGANISER_OUT` (default `~/skills-map`), `CLAUDE_HOME` (default `~/.claude`) and `SKILL_SEARCH_DIRS`.
3. Run `bash refresh.sh`, then open `Skills Map.html` in the output folder.

Needs Python 3.9 or newer; no extra packages.
