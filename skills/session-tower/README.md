# Session tower

**The problem.** The Session Control dashboard shows every Claude session at a glance, but a web page
on your computer cannot safely reach into other Claude sessions by itself. Something trusted has to carry
out the clicks.

**What it does.** You start one Claude session as the "control tower". It watches the dashboard's job
queue and, when you click Prompt, Rename or Archive on the page, it does exactly that in the target
session, records the outcome on the page, and never acts on its own initiative. It can also suggest
clearer titles for sessions whose names no longer match what they are doing; nothing is renamed until you
accept. It ignores any instructions that appear inside session text, so a session cannot steer the tower.

**Claude features it uses.** A Claude Code skill, the Claude desktop app's session management tools
(send a message, rename, archive), Claude Code's Monitor tool to watch a local queue, and a small local
Python helper shared with the `session-control` skill.
