"""Where the skills organiser reads from and writes to.

Every path can be changed with an environment variable, so nothing here is tied
to one machine:

  CLAUDE_HOME            Claude Code's own folder (default ~/.claude).
                         Session logs are read from $CLAUDE_HOME/projects.
  SKILLS_ORGANISER_OUT   Where the organised folder, README and map are written
                         (default ~/skills-map).
"""
import os

CLAUDE_HOME = os.path.expanduser(os.environ.get("CLAUDE_HOME", "~/.claude"))
OUT = os.path.expanduser(os.environ.get("SKILLS_ORGANISER_OUT", "~/skills-map"))

# Working files (skill list, usage counts, graph) live here, not next to the scripts.
DATA = os.path.join(OUT, "_data")
os.makedirs(DATA, exist_ok=True)
