#!/usr/bin/env python3
"""Control tower helper for Session Control.

The dashboard page queues jobs in queue.jsonl. A Claude session running the
session-control skill in tower mode watches for them with this script and carries them out with
the app's session tools (send_message, set_session_title, archive_session).

  python3 tower.py watch            stream each pending job as one JSON line
                                    and keep the "tower online" heartbeat fresh
  python3 tower.py pending          print the jobs still waiting
  python3 tower.py result JOB STATUS [NOTE]
                                    record an outcome: done, failed or skipped
  python3 tower.py sessions         the session list the page shows, as JSON,
                                    trimmed for writing title suggestions
  python3 tower.py suggest < file   save title suggestions (JSON list of
                                    {id, current, suggested, why})
  python3 tower.py offline          mark the tower offline (when the session stops)
"""
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import server  # noqa: E402  (same folder; reuses the readers)

QUEUE, RESULTS, SUGGESTIONS, TOWER = server.QUEUE, server.RESULTS, server.SUGGESTIONS, server.TOWER


def beat(online=True):
    TOWER.write_text(json.dumps({"seen": time.time() if online else 0}))


def pending():
    return [j for j in server.jobs_view() if j["status"] == "pending"]


def watch():
    emitted = set()
    last_beat = 0
    while True:
        now = time.time()
        if now - last_beat > 20:
            beat()
            last_beat = now
        for j in pending():
            if j["job"] in emitted:
                continue
            emitted.add(j["job"])
            print(json.dumps({k: j[k] for k in ("job", "kind", "id", "title", "text")}), flush=True)
        time.sleep(1)


def result(job, status, note=""):
    if status not in ("done", "failed", "skipped"):
        sys.exit("status must be done, failed or skipped")
    known = {j["job"] for j in server.jobs_view()}
    if job not in known:
        sys.exit(f"no such job: {job}")
    with open(RESULTS, "a") as f:
        f.write(json.dumps({"job": job, "status": status, "note": note, "ts": time.time()}) + "\n")
    print("recorded")


def sessions():
    out = []
    for s in server.collect()["sessions"]:
        if s["automation"]:
            continue
        out.append({k: s[k] for k in ("id", "title", "stream", "state", "detail", "needs", "lastPrompt")})
        out[-1]["lastPrompt"] = out[-1]["lastPrompt"][:300]
    print(json.dumps(out, indent=1))


def suggest():
    items = json.load(sys.stdin)
    clean = [{"id": i["id"], "current": i.get("current", ""), "suggested": i["suggested"][:120],
              "why": i.get("why", "")[:200]} for i in items if i.get("id") and i.get("suggested")]
    SUGGESTIONS.write_text(json.dumps({"generated": time.time(), "items": clean, "dismissed": []}, indent=1))
    print(f"saved {len(clean)} suggestions")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "watch":
        watch()
    elif cmd == "pending":
        print(json.dumps(pending(), indent=1))
    elif cmd == "result" and len(sys.argv) >= 4:
        result(sys.argv[2], sys.argv[3], " ".join(sys.argv[4:]))
    elif cmd == "sessions":
        sessions()
    elif cmd == "suggest":
        suggest()
    elif cmd == "offline":
        beat(False)
    else:
        print(__doc__)
