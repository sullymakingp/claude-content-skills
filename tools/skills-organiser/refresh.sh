#!/usr/bin/env bash
# Rebuilds the organised skills folder: finds every SKILL.md, re-links the category folders,
# takes a dated backup of your own skills and redraws "Skills Map.html".
# New skills must be added to catalog.py first (one line each), or they won't appear;
# build.py prints any it finds that are missing.
#
# Settings (all optional):
#   CLAUDE_HOME            Claude Code's folder            (default ~/.claude)
#   SKILLS_ORGANISER_OUT   where the result is written      (default ~/skills-map)
#   SKILL_SEARCH_DIRS      space-separated folders to search for SKILL.md
#                          (default "$CLAUDE_HOME/skills $HOME/.agents/skills")
#                          Add your project folders here to pick up project-only skills.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
CLAUDE_HOME="${CLAUDE_HOME:-$HOME/.claude}"
OUT="${SKILLS_ORGANISER_OUT:-$HOME/skills-map}"
SEARCH="${SKILL_SEARCH_DIRS:-$CLAUDE_HOME/skills $HOME/.agents/skills}"
export CLAUDE_HOME SKILLS_ORGANISER_OUT="$OUT"
mkdir -p "$OUT/_data"

# shellcheck disable=SC2086  # SEARCH is a list of folders on purpose
find $SEARCH -name SKILL.md -not -path "*/node_modules/*" -not -path "*/.git/*" 2>/dev/null \
  | sed 's|/SKILL.md$||' | sort > "$OUT/_data/skillpaths.txt" || true

cd "$HERE"
python3 scan.py "$OUT/_data/skillpaths.txt" > /dev/null
python3 usage.py
python3 build.py
echo "Done: open \"$OUT/Skills Map.html\""
