"""EXAMPLE catalogue. Every brand, skill, path and note below is made up.

This file is the one part of the organiser you edit by hand. build.py reads it and
turns it into the organised folder, the README list and the interactive map.
Replace the examples with your own skills and brands, one line each.

Paths may start with ~ (your home folder). A path that does not exist on your
machine is simply skipped when the folder of links is built, so you can run
build.py against this example before changing anything.
"""

# Short names for folders you refer to a lot. Change these to match your machine.
G = "~/.claude/skills"           # skills that load in every Claude Code session
A = "~/.agents/skills"           # where some skill installers put things
X = "~/.claude/skills-archive"   # retired skills moved here so they stop loading
P = "~/Projects"                 # your project folders

# ---- Categories -------------------------------------------------------------------
# (folder name, display name, one-line description)
# The first two characters of the folder name are the category's key ("01", "02"...).
CATS = [
    ("01_Brands-and-Planning", "Brands & planning", "Brand rules and weekly planning"),
    ("02_Writing", "Writing", "Scripts, captions and blog posts"),
    ("03_Video-Editing", "Video editing", "Turning footage into finished short videos"),
    ("04_Posting", "Posting & scheduling", "Getting finished work onto social platforms"),
    ("05_Sessions-and-Workflow", "Sessions & workflow", "Running and handing over Claude sessions"),
    ("06_Project-Only", "Project-only skills", "Only load when Claude runs inside that project folder"),
    ("07_GitHub-Skills", "Downloaded from GitHub", "Other people's skill packs, one folder per GitHub repo"),
    ("08_Archived", "Archived", "Replaced skills, moved out of the way so they stop loading. Nothing deleted"),
]

# ---- Skills -----------------------------------------------------------------------
# (id, category key, owner, status, path, purpose, twin, [GitHub repo])
#   id       the skill's name as Claude sees it. For a group of related skills that
#            share a prefix, use "prefix-* (n skills)" and list it in GROUPS below.
#   owner    "yours" (you wrote it), "kit" (a pack you maintain for others to use)
#            or "third-party" (installed from someone else)
#   status   "global"        loads in every session
#            "project"       loads only inside its project folder
#            "not-installed" not anywhere Claude looks
#            "not-loaded"    installed, but somewhere Claude does not load it
#            "archived"      retired on purpose
#   path     the skill's folder; a glob such as ".../anim-*" for a group, or a
#            folder of skill folders for a pack
#   twin     the id of another version of the same skill (or None)
#   repo     optional "owner/name" on GitHub, for skills you downloaded
S = [
    # 01 brands & planning
    ("brand-content", "01", "yours", "global", f"{G}/brand-content",
     "Lists each brand and where its brand template lives. Read before making any brand content.", None),
    ("weekly-planner", "01", "yours", "global", f"{G}/weekly-planner",
     "Weekly plan and daily check-in from a planning folder.", None),
    # 02 writing
    ("caption-writer", "02", "yours", "global", f"{G}/caption-writer",
     "Writes post captions in the brand's voice from its template.", "caption-writer-v1"),
    ("script-hooks", "02", "yours", "global", f"{G}/script-hooks",
     "Short-video scripts with a three-second opening hook.", None),
    # 03 video editing
    ("video-editing", "03", "yours", "global", f"{G}/video-editing",
     "General ffmpeg editing: cuts, reframes, montages, slideshows.", None),
    ("safe-zone-captions", "03", "yours", "global", f"{G}/safe-zone-captions",
     "Places on-screen text clear of the app's buttons and captions.", None),
    ("anim-* (3 styles)", "03", "yours", "global", f"{G}/anim-*",
     "One skill per animated title style (example group: anim-type, anim-chart, anim-map).", None),
    # 04 posting
    ("social-scheduler", "04", "yours", "global", f"{G}/social-scheduler",
     "Uploads a finished video with its caption and stops before Post for a human to check.", None),
    # 05 sessions
    ("session-handoff", "05", "yours", "global", f"{G}/session-handoff",
     "Writes an end-of-session note so the next session can pick up cold.", None),
    ("video-reviewer (agent)", "05", "yours", "global", "~/.claude/agents/video-reviewer.md",
     "A subagent, not a skill: second-opinion PASS/FIX check on finished videos.", None),
    # 06 project-only
    ("brand-b-launch", "06", "yours", "project", f"{P}/brand-b/.claude/skills/brand-b-launch",
     "Launch-week content plan for Example Brand B. Loads only in that project.", None),
    # 07 from GitHub
    ("skill-creator", "07", "third-party", "global", f"{G}/skill-creator",
     "Anthropic's skill for writing and testing new skills.", None, "anthropics/skills"),
    # 08 archived
    ("caption-writer-v1", "08", "yours", "archived", f"{X}/caption-writer-v1",
     "First version of caption-writer, kept for reference.", "caption-writer"),
]

# Groups of skills that share a name prefix and are shown as one entry.
# prefix -> catalogue id
GROUPS = {
    "anim-": "anim-* (3 styles)",
}

# Skill names that may appear in the session logs under a different name.
# logged name -> catalogue id
ALIASES = {
    "video-reviewer": "video-reviewer (agent)",
}

# Paths containing any of these are ignored when matching scanned skills to the
# catalogue (old copies, duplicates, vendored packs).
SKIP_PATH_PARTS = ["/old-copies/", "/node_modules/"]

# Skills found on disk that you are happy to leave out of the catalogue.
IGNORE_MISSING = ["docx", "pdf", "pptx", "xlsx"]

# Words that look like skill names in SKILL.md text but should not draw a link.
NOT_LINKS = []

# ---- Extra links the text scan cannot see -------------------------------------------
# (from id, to id, label). build.py already links skills whose SKILL.md names another.
EXTRA_EDGES = [
    ("social-scheduler", "video-reviewer (agent)", "uses"),
    ("caption-writer", "brand-content", "uses"),
]

# ---- Where each GitHub pack came from -------------------------------------------
# repo -> (when installed, how)
REPOS = {
    "anthropics/skills": ("1 Jan 2026", "copied from Anthropic's public skills repo into ~/.claude/skills"),
}

# ---- Skills you used once that no longer exist ----------------------------------
# (name, last used, replaced by)
RETIRED = [
    ("old-thumbnail-maker", "2026-01-15", "video-editing"),
]

# ---- Skills to try out -------------------------------------------------------------
# (id, what it makes, try saying, what it needs or costs, priority 1 try first / 2 maybe / 3 probably skip)
TO_TEST = [
    ("script-hooks", "Three opening hooks for a short video", "write three hooks for our new product video", "Free.", 1),
    ("session-handoff", "A handoff note at the end of a long session", "write a handoff", "Free.", 2),
]

# ---- Already tested ------------------------------------------------------------------
# (id, date, what happened, verdict)
TESTED = [
    ("safe-zone-captions", "2026-01-20", "Checked three frames of a test video; all text clear of the app's buttons.", "Keep."),
]

# ---- Use the log scan cannot see -------------------------------------------------
# Skills run through another skill or a build script never appear in the logs.
# id -> (last used, number of sessions)
MANUAL_USE = {
    "anim-* (3 styles)": ("2026-01-18", 2),
}

# ---- Brands ------------------------------------------------------------------------
# (key, name, project folder, [rule files], [headline rules], [its own skills],
#  [shared skills it uses], [gaps])
BRANDS = [
    ("brand-a", "Example Brand A (clothing)", f"{P}/brand-a",
     [f"{P}/brand-a/BrandABrand.md"],
     ["Replace with your brand's own headline rules, e.g. tone of voice and colours",
      "Replace with any claims your brand must never make"],
     [], ["brand-content", "caption-writer", "video-editing", "safe-zone-captions", "social-scheduler"],
     []),
    ("brand-b", "Example Brand B (skincare)", f"{P}/brand-b",
     [f"{P}/brand-b/BrandBBrand.md"],
     ["Replace with your brand's own headline rules"],
     ["brand-b-launch"], ["brand-content", "script-hooks", "video-editing"],
     ["No posting skill set up for this brand yet"]),
]

# Brand template files, linked into the first category folder under _brand-templates.
BRAND_TEMPLATES = [f"{P}/brand-a/BrandABrand.md", f"{P}/brand-b/BrandBBrand.md"]
