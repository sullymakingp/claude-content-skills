#!/usr/bin/env python3
"""Find and download free Pexels stock videos for a 9:16 edit, and log credits.

    pexels.py search "woman typing laptop night" --job JOB [--sheet]
    pexels.py download 6189267 7480852 --job JOB
    pexels.py download-url --job JOB --url https://videos.pexels.com/video-files/<id>/<file>.mp4
                           --page https://www.pexels.com/video/<slug>-<id>/

search      asks the official Pexels API (free key, PEXELS_API_KEY) for portrait clips and
            lists candidates: id, length, best portrait file size, frame rate, creator.
            --sheet also saves a contact sheet of thumbnails to look at before choosing.
download    downloads the chosen ids (API route), picking the portrait file closest to
            1080x1920, and adds each clip to JOB/stock/CREDITS.md.
download-url  for the no-key route: a file link you found on pexels.com in a browser.
            Only pexels.com hosts are accepted. Also logged in CREDITS.md.

The key is read from PEXELS_API_KEY in the environment or ~/.claude/video-kit/.env and
is never printed. Get one free at https://www.pexels.com/api/ .
Pexels licence: free to use and edit, credit appreciated, do not sell unaltered copies,
do not imply people shown endorse you. See references/LICENCE.md.
"""
import argparse, json, os, re, shutil, subprocess, sys, tempfile, urllib.error, urllib.parse, urllib.request
from datetime import date
from pathlib import Path

if sys.platform == "win32":  # Windows pipes use a legacy code page: keep emoji and accents printable
    for _s in (sys.stdout, sys.stderr):
        try:
            _s.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass

KIT = Path.home() / ".claude" / "video-kit"
API = "https://api.pexels.com/videos"
UA = "VideoKit-StockFinder/1.0 (+https://www.pexels.com/api/)"
ALLOWED_HOSTS = ("videos.pexels.com", "www.pexels.com", "pexels.com", "images.pexels.com")


def api_key(required=True):
    k = os.environ.get("PEXELS_API_KEY")
    if not k and (KIT / ".env").exists():
        for line in (KIT / ".env").read_text(encoding="utf-8-sig").splitlines():
            line = line.strip()
            if line.startswith("PEXELS_API_KEY="):
                k = line.split("=", 1)[1].strip().strip('"').strip("'")
    if not k and required:
        sys.exit("PEXELS_API_KEY is not set. Get a free key at https://www.pexels.com/api/ and add\n"
                 "PEXELS_API_KEY=... to ~/.claude/video-kit/.env, or use the browser route in SKILL.md.")
    return k


def get_json(url, key):
    req = urllib.request.Request(url, headers={"Authorization": key, "User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            left = r.headers.get("X-Ratelimit-Remaining")
            data = json.loads(r.read().decode())
            if left is not None and left.isdigit() and int(left) < 20:
                print(f"note: only {left} Pexels API requests left this period.", file=sys.stderr)
            return data
    except urllib.error.HTTPError as e:
        if e.code in (401, 403):
            sys.exit("Pexels refused the key (401/403). Check PEXELS_API_KEY.")
        if e.code == 429:
            sys.exit("Pexels rate limit reached (200 an hour, 20,000 a month). Wait and try again.")
        sys.exit(f"Pexels API error {e.code}: {e.reason}")
    except urllib.error.URLError as e:
        sys.exit(f"Could not reach Pexels: {e.reason}")


def best_file(video, want_w=1080, want_h=1920):
    files = [f for f in video.get("video_files", []) if f.get("link") and f.get("width") and f.get("height")]
    if not files:
        return None
    portrait = [f for f in files if f["height"] > f["width"]]
    pool = portrait or files
    # Closest to 1080x1920; ties go to the larger file; avoid 4K when a 1080p file exists.
    return min(pool, key=lambda f: (abs(f["height"] - want_h) + abs(f["width"] - want_w), -f["height"]))


def human(n):
    if not n:
        return "?"
    for u in ("B", "KB", "MB", "GB"):
        if n < 1024:
            return f"{n:.0f}{u}"
        n /= 1024
    return f"{n:.1f}TB"


def head_size(url):
    try:
        req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=15) as r:
            return int(r.headers.get("Content-Length") or 0)
    except Exception:
        return 0


def check_host(url):
    host = urllib.parse.urlparse(url).hostname or ""
    if host not in ALLOWED_HOSTS:
        sys.exit(f"Only Pexels links are accepted, not {host!r}.")


def curl_download(url, dest):
    check_host(url)
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + ".part")
    r = subprocess.run(["curl", "-fL", "--retry", "2", "-A", UA, "-o", str(tmp), url])
    if r.returncode != 0 or not tmp.exists() or tmp.stat().st_size < 10_000:
        tmp.unlink(missing_ok=True)
        sys.exit(f"Download failed for {url}. If Pexels shows a check or blocks the download, stop and use the API route; do not try to get around it.")
    tmp.replace(dest)  # replace, not rename: Windows refuses to rename over an existing file


def probe(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                        "stream=width,height:format=duration", "-of", "json", str(p)], capture_output=True, text=True, encoding="utf-8", errors="replace")
    try:
        d = json.loads(r.stdout)
        s = d["streams"][0]
        return s["width"], s["height"], float(d["format"]["duration"])
    except Exception:
        return None


def log_credit(job, entry):
    stock = job / "stock"
    stock.mkdir(parents=True, exist_ok=True)
    jf = stock / "credits.json"
    items = json.loads(jf.read_text(encoding="utf-8-sig")) if jf.exists() else []
    items = [i for i in items if i.get("file") != entry["file"]] + [entry]
    jf.write_text(json.dumps(items, indent=2), encoding="utf-8")
    lines = ["# Stock footage credits", "",
             "Videos from [Pexels](https://www.pexels.com), used under the Pexels licence "
             "(https://www.pexels.com/license/). Credit line for posts: \"Stock footage from Pexels\".", "",
             "| File | Creator | Pexels page | Downloaded from | Date |", "|---|---|---|---|---|"]
    for i in items:
        who = f"[{i['author']}]({i['author_url']})" if i.get("author_url") else (i.get("author") or "unknown")
        lines.append(f"| {Path(i['file']).name} | {who} | {i['page']} | {i['source_url']} | {i['date']} |")
    (stock / "CREDITS.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


# ---------------------------------------------------------------- commands
def cmd_search(a):
    key = api_key()
    q = {"query": a.query, "orientation": a.orientation, "per_page": a.per_page, "page": a.page}
    if a.size:
        q["size"] = a.size
    data = get_json(f"{API}/search?{urllib.parse.urlencode(q)}", key)
    vids = data.get("videos", [])
    rows = []
    for v in vids:
        d = v.get("duration") or 0
        if a.min_duration and d < a.min_duration:
            continue
        if a.max_duration and d > a.max_duration:
            continue
        f = best_file(v)
        if not f:
            continue
        orient = "portrait" if f["height"] > f["width"] else "landscape" if f["width"] > f["height"] else "square"
        size = f.get("size") or (head_size(f["link"]) if a.sizes else 0)
        rows.append({"id": v["id"], "duration": d, "width": f["width"], "height": f["height"], "fps": f.get("fps"),
                     "orientation": orient, "size": size, "page": v.get("url"), "thumb": v.get("image"),
                     "author": (v.get("user") or {}).get("name"), "author_url": (v.get("user") or {}).get("url"),
                     "file_link": f["link"]})
    print(f'{len(rows)} candidate(s) for "{a.query}" ({a.orientation}), page {a.page} '
          f'of about {max(1, (data.get("total_results", 0) + a.per_page - 1) // a.per_page)}:')
    print(f"{'#':>2}  {'id':>10}  {'len':>4}  {'file':>9}  {'fps':>5}  {'size':>6}  creator")
    for n, r in enumerate(rows, 1):
        fps = f"{r['fps']:.0f}" if isinstance(r["fps"], (int, float)) else "?"
        print(f"{n:>2}  {r['id']:>10}  {r['duration']:>3}s  {r['width']}x{r['height']:<4}  {fps:>5}  {human(r['size']):>6}  {r['author'] or '?'}")
        if r["orientation"] != "portrait":
            print(f"{'':>16}^ {r['orientation']}: will be cropped hard to fill 9:16")
    if a.job:
        job = Path(a.job).expanduser()
        out = job / "stock" / "candidates.json"
        out.parent.mkdir(parents=True, exist_ok=True)
        prev = json.loads(out.read_text(encoding="utf-8-sig")) if out.exists() else {}
        prev[a.query] = rows
        out.write_text(json.dumps(prev, indent=2), encoding="utf-8")
        print(f"\nsaved to {out}")
        if a.sheet and rows:
            make_sheet(rows, job / "stock" / f"sheet_{re.sub(r'[^a-z0-9]+', '-', a.query.lower()).strip('-')}.jpg")
    elif a.sheet:
        print("--sheet needs --job (to know where to save it).")


def make_sheet(rows, out):
    if not shutil.which("ffmpeg"):
        print("ffmpeg not found; skipping the contact sheet.")
        return
    with tempfile.TemporaryDirectory() as td:
        thumbs = []
        for n, r in enumerate(rows, 1):
            if not r.get("thumb"):
                continue
            url = r["thumb"].split("?")[0] + "?auto=compress&w=300"
            check_host(url)
            p = Path(td) / f"{n:02d}.jpg"
            if subprocess.run(["curl", "-sfL", "-A", UA, "-o", str(p), url]).returncode == 0:
                thumbs.append(p)
        if not thumbs:
            print("No thumbnails could be downloaded.")
            return
        cols = 5
        rows_n = (len(thumbs) + cols - 1) // cols
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-framerate", "1", "-pattern_type", "glob", "-i", f"{td}/*.jpg",
                        "-vf", f"scale=240:426:force_original_aspect_ratio=increase,crop=240:426,tile={cols}x{rows_n}:padding=6:color=white",
                        "-frames:v", "1", str(out)], check=True)
    print(f"contact sheet: {out}  (left to right, top to bottom = #1, #2, ...)")


def cmd_download(a):
    key = api_key()
    job = Path(a.job).expanduser()
    for vid in a.ids:
        if not str(vid).isdigit():
            sys.exit(f"Pexels ids are numbers, not {vid!r}.")
        v = get_json(f"{API}/videos/{vid}", key)
        f = best_file(v, a.width, a.height)
        if not f:
            print(f"{vid}: no downloadable file, skipped.")
            continue
        dest = job / "stock" / f"pexels_{vid}.mp4"
        if dest.exists():
            print(f"{vid}: already downloaded -> {dest}")
        else:
            curl_download(f["link"], dest)
        info = probe(dest) if shutil.which("ffprobe") else None
        log_credit(job, {"file": str(dest), "pexels_id": int(vid), "page": v.get("url"), "source_url": f["link"],
                         "author": (v.get("user") or {}).get("name"), "author_url": (v.get("user") or {}).get("url"),
                         "date": date.today().isoformat(), "route": "api"})
        extra = f" {info[0]}x{info[1]}, {info[2]:.1f}s" if info else ""
        warn = "  (landscape: will be cropped to 9:16)" if info and info[0] > info[1] else ""
        print(f"{vid}: {dest.name}{extra}{warn}")
    print(f"credits: {job / 'stock' / 'CREDITS.md'}")


def cmd_download_url(a):
    job = Path(a.job).expanduser()
    check_host(a.url)
    check_host(a.page)
    m = re.search(r"/video-files/(\d+)/", a.url) or re.search(r"-(\d+)/?$", a.page)
    vid = m.group(1) if m else "clip"
    dest = job / "stock" / f"pexels_{vid}.mp4"
    if not dest.exists():
        curl_download(a.url, dest)
    info = probe(dest) if shutil.which("ffprobe") else None
    log_credit(job, {"file": str(dest), "pexels_id": int(vid) if vid.isdigit() else None, "page": a.page,
                     "source_url": a.url, "author": a.author, "author_url": a.author_url,
                     "date": date.today().isoformat(), "route": "browser"})
    extra = f" {info[0]}x{info[1]}, {info[2]:.1f}s" if info else ""
    print(f"{dest}{extra}\ncredits: {job / 'stock' / 'CREDITS.md'}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("search", help="list candidate clips (needs PEXELS_API_KEY)")
    s.add_argument("query")
    s.add_argument("--job", help="job folder; saves candidates.json (and the sheet) in <job>/stock/")
    s.add_argument("--orientation", choices=["portrait", "landscape", "square"], default="portrait")
    s.add_argument("--size", choices=["large", "medium", "small"], help="minimum size: large=4K, medium=Full HD, small=HD")
    s.add_argument("--min-duration", type=int, help="seconds")
    s.add_argument("--max-duration", type=int, help="seconds")
    s.add_argument("--per-page", type=int, default=15, help="up to 80 (default 15)")
    s.add_argument("--page", type=int, default=1)
    s.add_argument("--sizes", action="store_true", help="look up each file's size in MB (one extra request each)")
    s.add_argument("--sheet", action="store_true", help="save a thumbnail contact sheet (needs --job and ffmpeg)")
    d = sub.add_parser("download", help="download chosen Pexels ids (needs PEXELS_API_KEY)")
    d.add_argument("ids", nargs="+")
    d.add_argument("--job", required=True)
    d.add_argument("--width", type=int, default=1080, help="preferred width (default 1080)")
    d.add_argument("--height", type=int, default=1920, help="preferred height (default 1920)")
    u = sub.add_parser("download-url", help="download a Pexels file link found in the browser (no key)")
    u.add_argument("--url", required=True, help="the video file link (videos.pexels.com/...)")
    u.add_argument("--page", required=True, help="the clip's page on pexels.com (for the credits)")
    u.add_argument("--author", help="creator's name as shown on the page")
    u.add_argument("--author-url", help="creator's Pexels profile link")
    u.add_argument("--job", required=True)
    a = ap.parse_args()
    if a.cmd != "search" and not shutil.which("curl"):
        sys.exit("curl not found.")
    {"search": cmd_search, "download": cmd_download, "download-url": cmd_download_url}[a.cmd](a)


if __name__ == "__main__":
    main()
