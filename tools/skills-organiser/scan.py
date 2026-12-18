"""Read every SKILL.md listed in a file and record its name, description, size and age.

  python3 scan.py <skill-folder-list.txt> [<out.json>]

Each line of the list is one skill folder (the folder that holds SKILL.md), either
absolute, starting with ~, or relative to your home folder. refresh.sh makes the list.
"""
import os, re, json, hashlib, sys, datetime
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import DATA

H = os.path.expanduser("~")
src = sys.argv[1]
dst = sys.argv[2] if len(sys.argv) > 2 else os.path.join(DATA, "skills.json")


def show(full):
    """Paths are stored relative to home so the catalogue reads the same on any machine."""
    return os.path.relpath(full, H) if full.startswith(H + os.sep) else full


paths = [l.strip() for l in open(src) if l.strip()]
out = []
for p in paths:
    full = os.path.expanduser(p) if p.startswith("~") else p if os.path.isabs(p) else os.path.join(H, p)
    sk = os.path.join(full, "SKILL.md")
    if not os.path.isfile(sk):
        continue
    txt = open(sk, errors="ignore").read()
    m = re.match(r"^---\n(.*?)\n---", txt, re.S)
    fm = m.group(1) if m else ""
    name = re.search(r"^name:\s*(.+)$", fm, re.M)
    desc = re.search(r"^description:\s*(.*?)(?=^\w[\w-]*:|\Z)", fm, re.M | re.S)
    files = [os.path.join(r, f) for r, _, fs in os.walk(full) for f in fs]
    mt = max((os.path.getmtime(f) for f in files if os.path.exists(f)), default=os.path.getmtime(sk))
    out.append(dict(path=show(full), name=(name.group(1).strip().strip("\"'") if name else os.path.basename(full)),
                    desc=(re.sub(r"\s+", " ", desc.group(1)).strip().strip("\"'>|- ") if desc else ""),
                    files=len(files), lines=txt.count("\n"), mtime=datetime.date.fromtimestamp(mt).isoformat(),
                    hash=hashlib.md5(txt.encode()).hexdigest()[:8], text=txt))
json.dump(out, open(dst, "w"), indent=1)
for o in out:
    print(f"{o['hash']} {o['mtime']} {o['lines']:5} {o['path']}")
