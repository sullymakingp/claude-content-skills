"""Turn catalog.py, the skill scan and the usage scan into an organised folder.

  python3 build.py [--verbose]

Writes into SKILLS_ORGANISER_OUT (default ~/skills-map, see config.py):
  01_.. 0n_       one folder per category, holding links to the live skills
  00_By-Brand/    per brand: its rule files, its own skills, the shared skills it uses
  00_To-Test/     skills you have not really used yet, with a TESTING.md checklist
  _backup-<date>/ real copies of your own skills
  README.md       a full table of every skill (anything above "## Full list" is kept)
  Skills Map.html an interactive map of skills, links between them and usage

Run scan.py and usage.py first (refresh.sh does all three). Without them the build
still works, it just has no links between skills and no usage dates.
"""
import json, os, re, shutil, glob, sys, datetime
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from config import OUT, DATA
import catalog as C

CATS, S, BRANDS = C.CATS, C.S, C.BRANDS
GROUPS = getattr(C, "GROUPS", {})
ALIASES = getattr(C, "ALIASES", {})
SKIP_PATH_PARTS = getattr(C, "SKIP_PATH_PARTS", [])
IGNORE_MISSING = set(getattr(C, "IGNORE_MISSING", []))
NOT_LINKS = set(getattr(C, "NOT_LINKS", []))
VERBOSE = "--verbose" in sys.argv

TODAY = datetime.date.today().isoformat()
ex = os.path.expanduser
catname = {c[0][:2]: c for c in CATS}
by_id = {s[0]: s for s in S}
os.makedirs(OUT, exist_ok=True)


def load(name, default):
    try:
        return json.load(open(os.path.join(DATA, name)))
    except FileNotFoundError:
        return default


def to_id(name):
    """Map a skill name (from disk or from the logs) to its catalogue id, or None."""
    for prefix, gid in GROUPS.items():
        if name.startswith(prefix):
            return gid
    if name in ALIASES:
        return ALIASES[name]
    return name if name in by_id else None


# ---- connections from the scan -------------------------------------------------
scan = load("skills.json", [])
canon = {}
for s in scan:
    if any(k in "/" + s["path"] + "/" for k in SKIP_PATH_PARTS):
        continue
    i = to_id(s["name"])
    if i:
        canon.setdefault(i, []).append(s)
missing = sorted({s["name"] for s in scan if not to_id(s["name"])} - IGNORE_MISSING)
if missing:
    print("NOT IN catalog.py YET (add a line for each):", ", ".join(missing))
names = sorted({s["name"] for s in scan}, key=len, reverse=True)
edges = set()
for i, lst in canon.items():
    for s in lst:
        for n in names:
            if n == s["name"] or len(n) < 5 or n in NOT_LINKS:
                continue
            if not re.search(r"(?<![\w-])" + re.escape(n) + r"(?![\w-])", s["text"]):
                continue
            t = to_id(n)
            if t and t != i:
                edges.add((i, t, "uses"))
for a, b, l in getattr(C, "EXTRA_EDGES", []):
    edges.add((a, b, l))
edges = {e for e in edges if e[0] in by_id and e[1] in by_id}
twins = {tuple(sorted((s[0], s[6]))) for s in S if s[6] and s[6] in by_id}


# ---- folders of links ------------------------------------------------------------
def link(target, where):
    target = ex(target)
    if os.path.exists(target) and not os.path.lexists(where):
        os.symlink(target, where)


def subskills(folder):
    return [p for p in sorted(glob.glob(ex(folder) + "/*")) if os.path.exists(os.path.join(p, "SKILL.md"))]


def link_name(sid):
    """Folder name for a catalogue id: drop counts like ' (3 styles)' and mark agents as .md files."""
    base = re.sub(r"\s*\(.*\)$", "", sid).replace("-*", "").strip()
    return base + (".md" if sid.endswith("(agent)") else "")


def skill_link(sid, where):
    """Link one catalogue entry into a folder: a single skill, a glob group, or a pack."""
    path = by_id[sid][4]
    full = ex(path)
    if "*" in path:
        sub = os.path.join(where, link_name(sid)); os.makedirs(sub, exist_ok=True)
        for p in sorted(glob.glob(full)):
            link(p, os.path.join(sub, os.path.basename(p)))
    elif os.path.isdir(full) and not os.path.exists(os.path.join(full, "SKILL.md")) and \
            (subskills(path) or subskills(path + "/skills")):
        sub = os.path.join(where, link_name(sid)); os.makedirs(sub, exist_ok=True)
        for p in subskills(path) or subskills(path + "/skills"):
            link(p, os.path.join(sub, os.path.basename(p)))
    else:
        link(path, os.path.join(where, link_name(sid)))


for c in CATS:
    d = os.path.join(OUT, c[0])
    if os.path.isdir(d):
        shutil.rmtree(d)
    os.makedirs(d)
for s in S:
    sid, cat = s[:2]
    repo = s[7] if len(s) > 7 else None
    d = os.path.join(OUT, catname[cat][0])
    if repo:
        d = os.path.join(d, repo.replace("/", "_")); os.makedirs(d, exist_ok=True)
        when, how = getattr(C, "REPOS", {}).get(repo, ("unknown", "unknown"))
        with open(os.path.join(d, "SOURCE.md"), "w") as f:
            f.write(f"# {repo}\n\nhttps://github.com/{repo}\n\nInstalled: {when}\nHow: {how}\n")
    skill_link(sid, d)

# brand templates (not skills, but every brand skill reads them)
bt = os.path.join(OUT, CATS[0][0], "_brand-templates"); os.makedirs(bt, exist_ok=True)
for p in getattr(C, "BRAND_TEMPLATES", []):
    link(p, os.path.join(bt, os.path.basename(p)))

# ---- by-brand and to-test folders ---------------------------------------------------
for top in ("00_By-Brand", "00_To-Test"):
    d = os.path.join(OUT, top)
    if os.path.isdir(d):
        shutil.rmtree(d)
    os.makedirs(d)
for n, b in enumerate(BRANDS, 1):
    key, name, where, rules, heads, own, shared, gaps = b
    d = os.path.join(OUT, "00_By-Brand", f"{n:02d}_" + re.sub(r"[^A-Za-z0-9]+", "-", name.split(" (")[0]).strip("-"))
    for sub in ("1_Rules", "2_Brand-skills", "3_Shared-skills-it-uses"):
        os.makedirs(os.path.join(d, sub))
    for r in rules:
        nm = os.path.basename(r) if not r.endswith("SKILL.md") else os.path.basename(os.path.dirname(r)) + "_SKILL.md"
        link(r, os.path.join(d, "1_Rules", nm))
    for sid in own:
        if sid in by_id: skill_link(sid, os.path.join(d, "2_Brand-skills"))
    for sid in shared:
        if sid in by_id: skill_link(sid, os.path.join(d, "3_Shared-skills-it-uses"))
    link(where, os.path.join(d, "Project folder"))
    with open(os.path.join(d, "BRAND.md"), "w") as f:
        f.write(f"# {name}\n\nWork happens in: `{where}`\n\n## Rules\n\nFull rules are in `1_Rules/`:\n\n")
        f.write("".join(f"- `{r}`\n" for r in rules) or "- none yet\n")
        if heads:
            f.write("\nThe headline rules:\n\n" + "".join(f"- {h}\n" for h in heads))
        f.write("\n## Its own skills\n\n" + ("".join(f"- `{x}`\n" for x in own) or "- none\n"))
        f.write("\n## Shared skills it uses\n\n" + ("".join(f"- `{x}`\n" for x in shared) or "- none\n"))
        if gaps:
            f.write("\n## Gaps\n\n" + "".join(f"- {x}\n" for x in gaps))
TO_TEST, TESTED = getattr(C, "TO_TEST", []), getattr(C, "TESTED", [])
td = os.path.join(OUT, "00_To-Test")
for t in TO_TEST:
    if t[0] in by_id: skill_link(t[0], td)
with open(os.path.join(td, "TESTING.md"), "w") as f:
    f.write("# Skills to try out\n\nSkills you haven't really used yet. Try them, then tick the result: keep, change, or archive.\n\n")
    for pr, title in ((1, "Try first"), (2, "Maybe"), (3, "Probably skip")):
        f.write(f"## {title}\n\n| Skill | What it makes | Try saying | Needs | Result |\n|---|---|---|---|---|\n")
        for sid, what, say, needs, p_ in TO_TEST:
            if p_ == pr:
                f.write(f"| `{sid}` | {what} | \"{say}\" | {needs} | ☐ keep ☐ change ☐ archive |\n")
        f.write("\n")
    f.write("## Already tested\n\n| Skill | Date | What happened | Verdict |\n|---|---|---|---|\n")
    for sid, d_, what, verdict in TESTED:
        f.write(f"| `{sid}` | {d_} | {what} | {verdict} |\n")

# ---- backup of your own skills (real copies) ---------------------------------------
bk = os.path.join(OUT, f"_backup-{TODAY}")
if os.path.isdir(bk):
    shutil.rmtree(bk)
os.makedirs(bk)
copied = 0
for s in S:
    sid, cat, owner, status, path = s[:5]
    if owner == "third-party":
        continue
    for p in sorted(glob.glob(ex(path))):
        dst = os.path.join(bk, catname[cat][0], os.path.basename(p) if "*" in path else link_name(sid))
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        if os.path.isdir(p):
            shutil.copytree(p, dst, symlinks=False, ignore=shutil.ignore_patterns("node_modules", ".git", "__pycache__", "*.mp4", "*.mov"))
        else:
            shutil.copy(p, dst)
        copied += 1
with open(os.path.join(bk, "READ ME FIRST.txt"), "w") as f:
    f.write(f"A copy of your own skills taken on {TODAY}, kept as a backup.\n"
            "These copies are NOT the live skills. Claude never reads them, and editing them changes nothing.\n"
            "The live skills are the linked folders next to this one.\n")

# ---- usage from session logs ---------------------------------------------------------
U = {}
for n, o in load("usage.json", {}).items():
    i = to_id(n)
    if not i:
        continue
    u = U.setdefault(i, dict(called=0, called_last="", opened_last="", edited_last=""))
    u["called"] += o["used_sessions"]
    u["called_last"] = max(u["called_last"], o["used_last"])
    if o["how"].get("read"):    # last date it was opened, without being called
        u["opened_last"] = max(u["opened_last"], o["last"])
    if o["how"].get("edited"):
        u["edited_last"] = max(u["edited_last"], o["last"])
for i, (d, n) in getattr(C, "MANUAL_USE", {}).items():
    u = U.setdefault(i, dict(called=0, called_last="", opened_last="", edited_last=""))
    u["called"] = max(u["called"], n); u["called_last"] = max(u["called_last"], d)


def band(u):
    if not u or not u["called_last"]:
        return "opened" if u and u["opened_last"] else "never"
    days = (datetime.date.fromisoformat(TODAY) - datetime.date.fromisoformat(u["called_last"])).days
    return "30" if days <= 30 else "90" if days <= 90 else "old"


for s in S:
    U.setdefault(s[0], None)

g = {"brands": [dict(key=b[0], name=b[1], where=b[2], rules=b[3], heads=b[4], own=b[5], shared=b[6], gaps=b[7]) for b in BRANDS],
     "totest": [dict(id=t[0], what=t[1], say=t[2], needs=t[3], pr=t[4]) for t in TO_TEST],
     "tested": [dict(id=t[0], date=t[1], what=t[2], verdict=t[3]) for t in TESTED],
     "skills": [dict(id=s[0], cat=s[1], owner=s[2], status=s[3], path=s[4], purpose=s[5], twin=s[6],
                     repo=(s[7] if len(s) > 7 else None), usage=U[s[0]], band=band(U[s[0]])) for s in S],
     "retired": getattr(C, "RETIRED", []), "repos": getattr(C, "REPOS", {}),
     "cats": [dict(key=c[0][:2], folder=c[0], name=c[1], blurb=c[2]) for c in CATS],
     "edges": sorted(edges), "twins": sorted(twins)}
json.dump(g, open(os.path.join(DATA, "graph.json"), "w"), indent=1)
print(f"{len(S)} skills, {len(edges)} links, {len(twins)} twin pairs, {copied} backed up")
if VERBOSE:
    for e in sorted(edges):
        print("  ", e)

# ---- map page ---------------------------------------------------------------------
t = open(os.path.join(HERE, "map_template.html")).read()
t = t.replace("__DATA__", json.dumps(g)).replace("__DATE__", datetime.date.today().strftime("%d %b %Y").lstrip("0")) \
     .replace("__COUNT__", str(len(g["skills"])))
open(os.path.join(OUT, "Skills Map.html"), "w").write(t)

# ---- full list at the bottom of README.md ------------------------------------------
O = {"yours": "You", "kit": "Your pack", "third-party": "Others"}
STL = {"archived": "Archived", "global": "Every session", "project": "Project folder only",
       "not-installed": "**Not loading**", "not-loaded": "**Not loading**"}
uses = {}
for a, b, _ in g["edges"]:
    uses.setdefault(a, set()).add(b)


def lastused(s):
    u = s["usage"]
    if u and u["called_last"]:
        return f'{datetime.date.fromisoformat(u["called_last"]).strftime("%d %b").lstrip("0")} ({u["called"]})'
    return "only opened" if u and u["opened_last"] else "never"


rows = ["## Full list\n\nLast used = last session that used it, from the session logs Claude Code still keeps, "
        "with the number of sessions in brackets.\n"]
for c in g["cats"]:
    rows.append(f"\n### {c['folder']} — {c['name']}\n{c['blurb']}.\n\n| Skill | Made by | Loads | Last used | What it does | Links to |\n|---|---|---|---|---|---|")
    for s in [x for x in g["skills"] if x["cat"] == c["key"]]:
        l = sorted(uses.get(s["id"], []))
        if s["twin"] and s["twin"] not in l:
            l.append(f"*other version:* {s['twin']}")
        what = s["purpose"] + (f" From github.com/{s['repo']}." if s["repo"] else "")
        rows.append(f"| `{s['id']}` | {O[s['owner']]} | {STL[s['status']]} | {lastused(s)} | {what} | {', '.join(l)} |")
rp = os.path.join(OUT, "README.md")
txt = open(rp).read() if os.path.exists(rp) else "# My Claude skills\n\nOrganised by skills-organiser. Open `Skills Map.html` for the map.\n\n"
txt = txt[:txt.index("## Full list")] if "## Full list" in txt else txt + "\n"
open(rp, "w").write(txt + "\n".join(rows) + "\n")
print(f"Wrote {OUT}/README.md and Skills Map.html")
