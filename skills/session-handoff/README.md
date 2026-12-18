# Session handoff

**The problem.** Long pieces of work rarely finish in one Claude session. A new session starts with no
memory of the last one, so decisions get re-argued, dead ends get retried and important details (file
paths, IDs, what was deliberately not done) are lost.

**What it does.** At the end of a working session, Claude writes a single dated handoff document that a
fresh session can read to pick up cold. It scans the whole session, separates what is done from what is
open and from the rules that still apply, leads with the one thing that matters most, records each
decision with its reason, and lists the exact paths and commands needed. It never writes secrets; it
names where they are kept instead.

**Claude features it uses.** A Claude Code skill and Claude Code's file tools. It works alongside a
project's own memory files if it has them.
