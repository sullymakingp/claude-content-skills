# Render queue

**The problem.** Video renders are heavy. With several Claude Code sessions working at once, each starting its own render, a small laptop ran out of memory and crashed.

**What it does.** `render-remote` sends the render to a rented server instead. It copies the project folder up, puts the job in a queue so only one render runs at a time, waits for it, then copies the finished files back. Any number of sessions can submit work; they simply wait their turn. `render-remote --queue` shows what is running.

**Claude features it uses.** Claude Code: sessions call it from the terminal as part of a video skill, so moving rendering off the laptop needed no change to the skills themselves. It can also log which Claude Code session asked for each job, so a dashboard can show who is waiting on what.

**How to set it up.**

1. Rent a small Linux server and install `rsync` and `task-spooler` on it.
2. Set up SSH access from your computer, then set `RENDER_HOST` (and optionally `RENDER_SSH_KEY`, `RENDER_REMOTE_ROOT`). All settings are listed at the top of the script.
3. Put `render-remote` on your PATH and run, for example:
   `render-remote ~/Projects/my-video "python3 build_video.py"`

Needs bash, ssh and rsync on your computer. No passwords or keys are stored in the script.
