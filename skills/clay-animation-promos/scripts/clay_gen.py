#!/usr/bin/env python3
"""Plan and run the Higgsfield generations for a clay-animation promo.

    clay_gen.py plan   --brief JOB/brief.json             show every prompt and command (free)
    clay_gen.py cost   --brief JOB/brief.json             ask Higgsfield for the credit estimate (free)
    clay_gen.py stills --brief JOB/brief.json [--yes]     make the clay stills (paid)
    clay_gen.py clips  --brief JOB/brief.json [--yes]     animate each still (paid)
    clay_gen.py extend --brief JOB/brief.json [--yes]     a second clip from each clip's last frame (paid)

Without --yes the paid commands only print what they would run and stop, so you can
ask the user first. Files are saved next to the brief: stills/<scene>.png,
clips/<scene>.mp4, clips/<scene>_2.mp4, and the job ids in generations.json.

Uses the Higgsfield CLI (`higgsfield`, signed in with `higgsfield auth login`).
If you use the Higgsfield MCP connector instead, run `plan` and use its prompts and
settings with the connector's image and video tools (see SKILL.md).

brief.json (see references/PROMPTS.md for a full example):
{
  "character": "a cheerful clay woman in her thirties with a messy bun and a mustard jumper",
  "scenes": [
    {"id": "before", "still": "<what we see>", "motion": "<what moves>"},
    {"id": "after", "ref": "before", "still": "<what we see>", "motion": "<what moves>"}
  ]
}
"""
import argparse, json, shutil, subprocess, sys, urllib.parse, urllib.request
from pathlib import Path

if sys.platform == "win32":  # Windows pipes use a legacy code page: keep emoji and accents printable
    for _s in (sys.stdout, sys.stderr):
        try:
            _s.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass

IMAGE_MODEL, VIDEO_MODEL = "nano_banana_pro", "kling3_0"
STYLE = ("Stop-motion claymation still, handmade plasticine clay character with visible fingerprints and soft "
         "clay texture, in the style of a charming British stop-motion film.")
SAME = ("Same clay character and same stop-motion claymation style as the reference image, handmade plasticine "
        "with visible fingerprints.")
TAIL = ("Miniature handmade set, shallow depth of field, vertical composition with the character in the lower two "
        "thirds and empty wall space at the top. No text, no letters, no numbers, no logos anywhere.")
MOTION = "Stop-motion claymation animation with slightly jerky handmade frame-by-frame movement. Static camera."
KEEP = "Keep the same character, clay texture and set throughout. No text appears."
# Rough credit guide from real runs; always confirm with the `cost` command.
ROUGH = "about 20-25 credits for 2 stills + 2 five-second pro clips; the clips are most of it"


def load(brief_path):
    p = Path(brief_path).expanduser().resolve()
    if not p.exists():
        sys.exit(f"Brief not found: {p}")
    b = json.loads(p.read_text(encoding="utf-8-sig"))
    if not b.get("scenes"):
        sys.exit("The brief needs a 'scenes' list.")
    ids = [s.get("id") for s in b["scenes"]]
    if None in ids or len(set(ids)) != len(ids):
        sys.exit("Every scene needs a unique 'id'.")
    for s in b["scenes"]:
        if s.get("ref") and s["ref"] not in ids:
            sys.exit(f"Scene {s['id']} refers to unknown scene {s['ref']!r}.")
    return p.parent, b


def still_prompt(b, s):
    if s.get("still_prompt"):
        return s["still_prompt"]
    if s.get("ref"):
        return f"{SAME} New scene: {s['still']} {TAIL}"
    return f"{STYLE} {b.get('character', '').strip()} {s['still']} {TAIL}".replace("  ", " ")


def motion_prompt(s, extend=False):
    m = s.get("motion_2") if extend and s.get("motion_2") else s.get("motion", "")
    return s.get("motion_prompt") or f"{MOTION} {m} {KEEP}"


def opts(b):
    v = b.get("video", {})
    return {"resolution": b.get("image_resolution", "2k"), "duration": str(v.get("duration", 5)),
            "mode": v.get("mode", "pro"), "sound": v.get("sound", "off")}


def higgsfield_exe():
    # Full path, so Windows can run npm's higgsfield.cmd shim (subprocess only finds .exe by bare name).
    return shutil.which("higgsfield") or "higgsfield"


def still_cmd(job, b, s, verb="create"):
    o = opts(b)
    cmd = [higgsfield_exe(), "generate", verb, IMAGE_MODEL, "--aspect_ratio", "9:16", "--resolution", o["resolution"]]
    if s.get("ref"):
        cmd += ["--image-references", str(job / "stills" / f"{s['ref']}.png")]
    for extra in s.get("extra_refs", []):
        cmd += ["--image-references", str((job / extra).resolve())]
    cmd += ["--prompt", still_prompt(b, s)]
    return cmd


def clip_cmd(job, b, s, start_image, extend=False, verb="create"):
    o = opts(b)
    return [higgsfield_exe(), "generate", verb, VIDEO_MODEL, "--aspect_ratio", "9:16", "--duration", o["duration"],
            "--mode", o["mode"], "--sound", o["sound"], "--start-image", str(start_image),
            "--prompt", motion_prompt(s, extend)]


def find_url(d):
    """Pull the first result URL out of the CLI's JSON, whatever its exact shape."""
    if isinstance(d, dict):
        for k in ("result_url", "url", "output_url"):
            if isinstance(d.get(k), str) and d[k].startswith("http"):
                return d[k]
        for v in d.values():
            u = find_url(v)
            if u:
                return u
    elif isinstance(d, list):
        for v in d:
            u = find_url(v)
            if u:
                return u
    return None


def run_job(cmd, dest, log, key, timeout):
    print(f"running: {' '.join(cmd[:4])} ... -> {dest.name}", flush=True)
    r = subprocess.run(cmd + ["--wait", "--wait-timeout", timeout, "--json"], capture_output=True, text=True, encoding="utf-8", errors="replace")
    try:
        d = json.loads(r.stdout)
    except json.JSONDecodeError:
        sys.exit(f"Higgsfield did not return JSON for {dest.name}:\n{(r.stdout + r.stderr)[-600:]}")
    url = find_url(d)
    log[key] = d
    if not url:
        sys.exit(f"No result link for {dest.name}. Response saved in generations.json.")
    dest.parent.mkdir(parents=True, exist_ok=True)
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "VideoKit/1.0"}), timeout=300) as resp:
        dest.write_bytes(resp.read())
    print(f"  saved {dest}")


def last_frame(clip, out):
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-sseof", "-0.15", "-i", str(clip), "-frames:v", "1", "-update", "1",
                    str(out)], check=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("step", choices=["plan", "cost", "stills", "clips", "extend"])
    ap.add_argument("--brief", required=True, help="brief.json in the job folder")
    ap.add_argument("--only", action="append", help="only these scene ids (repeatable), e.g. to redo one")
    ap.add_argument("--yes", action="store_true", help="the user has agreed to spend the credits")
    ap.add_argument("--force", action="store_true", help="make it again even if the file exists")
    a = ap.parse_args()

    job, b = load(a.brief)
    scenes = [s for s in b["scenes"] if not a.only or s["id"] in a.only]
    log_path = job / "generations.json"
    log = json.loads(log_path.read_text(encoding="utf-8-sig")) if log_path.exists() else {}

    if a.step == "plan":
        print(f"Job folder: {job}\nImage model {IMAGE_MODEL} (9:16), video model {VIDEO_MODEL} (9:16, {opts(b)['duration']}s, "
              f"{opts(b)['mode']}, sound {opts(b)['sound']}).\nRough cost: {ROUGH}.\n")
        for s in scenes:
            print(f"== scene {s['id']}" + (f" (character reference: {s['ref']})" if s.get("ref") else " (sets the character)"))
            print(f"still prompt:\n  {still_prompt(b, s)}")
            print(f"motion prompt:\n  {motion_prompt(s)}")
            if s.get("extend"):
                print(f"extend prompt (from last frame):\n  {motion_prompt(s, True)}")
            print()
        print("Order: stills for scenes without 'ref' first, then the rest, then clips, then extends.")
        return

    if not shutil.which("higgsfield"):
        sys.exit("The higgsfield CLI was not found. Install it and run `higgsfield auth login`, "
                 "or use the Higgsfield MCP connector with the prompts from `plan`.")
    if a.step == "cost":
        for s in scenes:
            for label, cmd in (("still", still_cmd(job, b, s, "cost")),
                               ("clip", clip_cmd(job, b, s, job / "stills" / f"{s['id']}.png", verb="cost"))):
                if "--image-references" in cmd or "--start-image" in cmd:
                    needed = [cmd[i + 1] for i, x in enumerate(cmd) if x in ("--image-references", "--start-image")]
                    if not all(Path(n).exists() for n in needed):
                        # Estimate without the image if it does not exist yet.
                        for flag in ("--image-references", "--start-image"):
                            while flag in cmd:
                                i = cmd.index(flag); del cmd[i:i + 2]
                r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
                print(f"{s['id']} {label}: {(r.stdout or r.stderr).strip()}")
        return

    # Paid steps.
    todo = []
    if a.step == "stills":
        order = sorted(scenes, key=lambda s: bool(s.get("ref")))
        for s in order:
            dest = job / "stills" / f"{s['id']}.png"
            if dest.exists() and not a.force:
                print(f"skip {dest.name} (exists)")
                continue
            todo.append((s, dest, None))
        kind, timeout = "still", "10m"
    elif a.step == "clips":
        for s in scenes:
            st = job / "stills" / f"{s['id']}.png"
            dest = job / "clips" / f"{s['id']}.mp4"
            if dest.exists() and not a.force:
                print(f"skip {dest.name} (exists)")
                continue
            if not st.exists():
                sys.exit(f"Missing still {st}. Run the stills step first.")
            todo.append((s, dest, st))
        kind, timeout = "clip", "15m"
    else:
        for s in scenes:
            if not s.get("extend"):
                continue
            src = job / "clips" / f"{s['id']}.mp4"
            dest = job / "clips" / f"{s['id']}_2.mp4"
            if dest.exists() and not a.force:
                print(f"skip {dest.name} (exists)")
                continue
            if not src.exists():
                sys.exit(f"Missing clip {src}. Run the clips step first.")
            todo.append((s, dest, src))
        kind, timeout = "clip", "15m"
    if not todo:
        print("Nothing to make.")
        return
    print(f"This will make {len(todo)} {kind}(s): {', '.join(d.name for _, d, _ in todo)}.")
    print(f"Rough cost: {ROUGH}. Run `clay_gen.py cost` for Higgsfield's own estimate.")
    if not a.yes:
        print("\nNothing generated. Ask the user, then run again with --yes.")
        sys.exit(3)
    for s, dest, src in todo:
        if a.step == "stills":
            if s.get("ref") and not (job / "stills" / f"{s['ref']}.png").exists():
                sys.exit(f"Scene {s['id']} needs stills/{s['ref']}.png first.")
            run_job(still_cmd(job, b, s), dest, log, f"still:{s['id']}", timeout)
        elif a.step == "clips":
            run_job(clip_cmd(job, b, s, src), dest, log, f"clip:{s['id']}", timeout)
        else:
            lf = job / "stills" / f"{s['id']}_last.png"
            last_frame(src, lf)
            run_job(clip_cmd(job, b, s, lf, extend=True), dest, log, f"extend:{s['id']}", timeout)
        log_path.write_text(json.dumps(log, indent=2), encoding="utf-8")
    print("Done. Look at every file before the next step.")


if __name__ == "__main__":
    main()
