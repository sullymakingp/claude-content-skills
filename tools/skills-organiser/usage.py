"""Work out when each skill was last used, from Claude Code's own session logs.

  python3 usage.py [<out.json>]

Reads every $CLAUDE_HOME/projects/*/*.jsonl (Claude Code writes one per session) and
counts a skill as used when a session:
  - called it with the Skill tool, or as a subagent,
  - ran it as a slash command (/skill-name),
  - ran one of its scripts, or
  - opened or edited its SKILL.md (recorded separately as "read" / "edited").
Nothing is sent anywhere; the logs are only read.
"""
import os, json, re, sys, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import CLAUDE_HOME, DATA, OUT

root = os.path.join(CLAUDE_HOME, "projects")
dst = sys.argv[1] if len(sys.argv) > 1 else os.path.join(DATA, "usage.json")
# Skip sessions run inside the organiser's own folder: they read skills to catalogue them, not to use them.
THIS = os.path.basename(OUT.rstrip("/"))

SK = re.compile(r'([^"\s]*skills/([A-Za-z0-9_.-]+))/SKILL\.md')
SCR = re.compile(r"skills/([A-Za-z0-9_.-]+)/(?:scripts|templates|assets|bin|lib|tools)/")
CMD = re.compile(r"<command-name>/?([A-Za-z0-9_:.-]+)</command-name>")
HOME_PREFIX = re.compile(r"^-(?:Users|home)-[^-]+-")   # log folders are named after the project path

paths = collections.defaultdict(set)
ev = collections.defaultdict(list)   # skill -> [(date, how, project, session)]
for dp, _, fs in os.walk(root):
    for f in fs:
        if not f.endswith(".jsonl"):
            continue
        parts = os.path.relpath(dp, root).split(os.sep)
        proj = HOME_PREFIX.sub("", parts[0])
        sid = parts[1] if len(parts) > 1 else f[:-6]   # subagent logs count toward their parent session
        if THIS and THIS in parts[0]:
            continue
        with open(os.path.join(dp, f), "rb") as fh:
            for raw in fh:
                if not any(k in raw for k in (b'"Skill"', b"skills/", b"subagent_type", b"SKILL.md", b"<command-name>")):
                    continue
                try:
                    d = json.loads(raw)
                except Exception:
                    continue
                ts = (d.get("timestamp") or "")[:10]
                msg = d.get("message") or {}
                content = msg.get("content")
                if d.get("type") == "assistant" and isinstance(content, list):
                    for c in content:
                        if not isinstance(c, dict) or c.get("type") != "tool_use":
                            continue
                        inp = c.get("input") or {}
                        if c.get("name") in ("Agent", "Task") and inp.get("subagent_type"):
                            ev[inp["subagent_type"]].append((ts, "invoked", proj, sid))
                        elif c.get("name") == "Skill":
                            ev[inp.get("skill", "?")].append((ts, "invoked", proj, sid))
                        else:
                            s = json.dumps(inp)
                            how = "edited" if c.get("name") in ("Edit", "Write", "MultiEdit") else "read"
                            if c.get("name") == "Bash":
                                for m in set(SCR.findall(s)):
                                    ev[m].append((ts, "script", proj, sid))
                            for full, m in SK.findall(s):
                                ev[m].append((ts, how, proj, sid))
                                paths[m].add(full)
                elif d.get("type") == "user":
                    if isinstance(content, str):
                        s = content
                    elif isinstance(content, list) and not any(isinstance(x, dict) and x.get("type") == "tool_result" for x in content):
                        s = json.dumps(content)
                    else:
                        s = ""
                    for m in CMD.findall(s):
                        ev[m].append((ts, "slash", proj, sid))

USED = ("invoked", "slash", "script")
out = {}
for k, v in ev.items():
    out[k] = dict(paths=sorted(paths[k])[:4],
                  used_sessions=len({x[3] for x in v if x[1] in USED}),
                  used_last=max([x[0] for x in v if x[1] in USED] or [""]),
                  last=max(x[0] for x in v), first=min(x[0] for x in v),
                  sessions=len({x[3] for x in v}), events=len(v),
                  how=dict(collections.Counter(x[1] for x in v)),
                  projects=dict(collections.Counter(p for p, _ in {(x[2], x[3]) for x in v})),
                  months=dict(collections.Counter(d[:7] for d, _ in {(x[0], x[3]) for x in v})))
json.dump(out, open(dst, "w"), indent=1)
print(f"{len(out)} skills seen in the session logs")
