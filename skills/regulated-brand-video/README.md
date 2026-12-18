# Regulated brand video

**The problem.** Brands in health, wellbeing, food, supplements, alcohol or finance live under strict rules about
what they can claim. Short-form video moves fast, and one careless word on screen or in a caption can get
a post removed, draw a complaint or worse. Generic AI video tools do not know a brand's limits.

**What it does.** When you ask Claude for a video for such a brand, this skill picks the right way to
build it (a talking-to-camera edit, a real-footage cut with labels, animated inserts), loads the brand's
template, and checks every caption, spoken line and frame against the brand's own claims rules before you
see it. The claims rules are a fill-in file: general guidance on regulated claims, then blanks for your
allowed wording, banned wording, required disclaimers and who approves. Claude asks you to fill them on
first use. A separate reviewer agent then gives a second opinion, and nothing is scheduled without sign-off.

**Claude features it uses.** A Claude Code skill that routes to other skills in this repository, a
subagent (`video-reviewer`) for an independent check, and local scripts (ffmpeg and Python) for rendering
and measurement.
