# Video reviewer (subagent)

**The problem.** The person, or the AI, that made a video is the worst judge of it: they know what it is
meant to show, so they miss what it actually shows. Blurry frames, text hidden behind the app's buttons,
a misspelt product name or a claim the brand cannot make all slip through.

**What it does.** A separate Claude reviewer that has not seen how the video was made. It reads the
brand's own rules, builds an evidence pack for each finished vertical video (specs, loudness, silences,
a frame every half second with the platform's unsafe zones marked), then looks at the frames and returns
PASS or FIX for each video with exact timestamps, the evidence, and the fix. It is told to be fair rather
than harsh, so it flags what a viewer would notice, not every small imperfection.

**Claude features it uses.** A Claude Code subagent (its own instructions, tools and model, called by
another session), Claude's ability to read images (the frame sheets), and local scripts (ffmpeg, ffprobe
and a Python measuring script).
