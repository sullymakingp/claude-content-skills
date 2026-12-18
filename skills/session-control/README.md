# Session Control

**The problem.** When you run many Claude sessions at once (one per project or task), it is hard to see
which ones are waiting on you, which are still working and which have finished. Things sit unanswered
because you did not notice.

**What it does.** A small dashboard that runs only on your own computer and shows every Claude session in
the desktop app at a glance, grouped by project. Each session is a little character whose pose shows its
status: needs you, working (with a progress bar from its own step list), ready to review, done, waiting
or idle. Click one to see what it is doing and what it needs, and to send it a prompt, rename it or
archive it; those actions are carried out by a "control tower" session (see `session-tower`). It only
reads the app's own records, refuses requests from anywhere but your computer, and sends nothing out.

**Claude features it uses.** A Claude Code skill that sets it up, a local Python web server and page,
the Claude desktop app's session records, and the app's session management tools (through the control
tower) for the action buttons.
