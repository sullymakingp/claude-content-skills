#!/usr/bin/env python3
"""Session Control: a live overview of every Claude Code session in the Claude desktop app.

Serves http://127.0.0.1:8765 (this computer only). Reads, never writes:
  - ~/Library/Application Support/Claude/claude-code-sessions/**/local_*.json
      the app's own record of each session: title, folder, archived, last
      activity, and its one-line status summary (postTurnSummary)
  - ~/.claude/projects/<folder>/<cliSessionId>.jsonl
      the session's transcript, only its modified time and its last prompt,
      to tell whether it is working right now

Version 2 adds actions. The page can queue a prompt, a rename, an archive or a
"suggest titles" job. The server only appends them to queue.jsonl; it never
touches a session itself. A Claude session running the control tower
(skill: session-control, tower mode; helper: tower.py) carries them out with the app's own
session tools and writes the outcome to results.jsonl.

Run: python3 server.py
Your queue, results and settings live in ~/.session-control (override with SESSION_CONTROL_HOME).
"""
import glob
import json
import os
import re
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HOST, PORT = "127.0.0.1", int(os.environ.get("SESSION_CONTROL_PORT", "8765"))
HERE = Path(__file__).resolve().parent
HOME = Path.home()
DATA = Path(os.environ.get("SESSION_CONTROL_HOME", HOME / ".session-control"))
DATA.mkdir(parents=True, exist_ok=True)


def _app_sessions():
    """Where the Claude desktop app keeps its session records (Mac, then Windows)."""
    env = os.environ.get("CLAUDE_APP_SESSIONS")
    candidates = [Path(env)] if env else []
    candidates.append(HOME / "Library/Application Support/Claude/claude-code-sessions")
    if os.environ.get("APPDATA"):
        candidates.append(Path(os.environ["APPDATA"]) / "Claude/claude-code-sessions")
    for c in candidates:
        if c.exists():
            return c
    return candidates[0]


APP_SESSIONS = _app_sessions()
PROJECTS = HOME / ".claude/projects"

QUEUE = DATA / "queue.jsonl"
RESULTS = DATA / "results.jsonl"
SUGGESTIONS = DATA / "suggestions.json"
TOWER = DATA / "tower.json"
STREAMS_FILE = DATA / "streams.json"
ALLOWED_ORIGINS = {f"http://127.0.0.1:{PORT}", f"http://localhost:{PORT}"}
KINDS = {"prompt", "rename", "archive", "suggest_titles"}

# A transcript written to this recently means the session is mid-turn.
WORKING_SECONDS = 90
# Sessions untouched for longer than this are listed as idle.
IDLE_DAYS = 3
# Older than this, and not starred, they are left off the page.
HIDE_DAYS = 21

# Streams group sessions on the page. By default a session's stream is its
# project folder (~/Documents/Acme/site -> "Acme"). To group differently, put a
# JSON object in ~/.session-control/streams.json mapping folder prefixes
# (relative to your home folder) to stream names, e.g.
#   {"Documents/Acme": "Client work", "Documents/Shop": "My shop"}
# The longest matching prefix wins.
CONTAINERS = {"desktop", "documents", "projects", "project", "code", "dev", "src", "repos", "github",
              "developer", "work", "sites", "onedrive", "dropbox"}


def load_streams():
    try:
        m = json.loads(STREAMS_FILE.read_text())
        return sorted(((k.strip("/"), v) for k, v in m.items() if isinstance(v, str)), key=lambda kv: -len(kv[0]))
    except (OSError, ValueError, AttributeError):
        return []


def stream_for(cwd, title=""):
    rel = (cwd or "").replace("\\", "/")
    home = str(HOME).replace("\\", "/")
    rel = rel[len(home):].lstrip("/") if rel.lower().startswith(home.lower()) else rel.lstrip("/")
    for prefix, name in load_streams():
        if rel == prefix or rel.startswith(prefix + "/"):
            return name
    parts = [p for p in rel.split("/") if p]
    while parts and parts[0].lower() in CONTAINERS and len(parts) > 1:
        parts = parts[1:]
    if not parts:
        return "Home"
    return parts[0]


def short_folder(cwd):
    return (cwd or "").replace(str(HOME) + "/", "~/")


def transcript_path(cwd, cli_id):
    if not cli_id:
        return None
    slug = re.sub(r"[^A-Za-z0-9]", "-", cwd or "")
    p = PROJECTS / slug / f"{cli_id}.jsonl"
    if p.exists():
        return p
    hits = glob.glob(str(PROJECTS / "*" / f"{cli_id}.jsonl"))
    return Path(hits[0]) if hits else None


def last_prompt(path, max_bytes=262144):
    """The most recent 'last-prompt' entry near the end of a transcript."""
    try:
        size = path.stat().st_size
        with open(path, "rb") as f:
            f.seek(max(0, size - max_bytes))
            tail = f.read().decode("utf-8", "replace").splitlines()
    except OSError:
        return ""
    for line in reversed(tail):
        if '"last-prompt"' not in line:
            continue
        try:
            d = json.loads(line)
        except ValueError:
            continue
        if d.get("type") == "last-prompt":
            return (d.get("lastPrompt") or "").strip()
    return ""


_PROGRESS_CACHE = {}


def plan_progress(path):
    """Steps done / total from the session's own task list (TodoWrite or
    TaskCreate/TaskUpdate), plus when your latest message arrived. Cached by
    file size and modified time, because transcripts can be large."""
    try:
        st = path.stat()
    except OSError:
        return None, None
    key = (str(path), st.st_size, st.st_mtime)
    if key in _PROGRESS_CACHE:
        return _PROGRESS_CACHE[key]
    todo, tasks, last_kind, turn_start = None, {}, None, None
    try:
        with open(path, "rb") as f:
            for raw in f:
                if b'"TodoWrite"' not in raw and b'"TaskCreate"' not in raw and b'"TaskUpdate"' not in raw \
                        and b'"type":"user"' not in raw:
                    continue
                try:
                    d = json.loads(raw)
                except ValueError:
                    continue
                msg = d.get("message") or {}
                content = msg.get("content")
                if d.get("type") == "user":
                    if isinstance(content, str) or (isinstance(content, list) and any(
                            isinstance(c, dict) and c.get("type") == "text" for c in content)):
                        turn_start = d.get("timestamp") or turn_start
                    continue
                if not isinstance(content, list):
                    continue
                for c in content:
                    if not isinstance(c, dict) or c.get("type") != "tool_use":
                        continue
                    name, inp = c.get("name"), c.get("input") or {}
                    if name == "TodoWrite" and isinstance(inp.get("todos"), list):
                        todo = [t.get("status") for t in inp["todos"] if isinstance(t, dict)]
                        last_kind = "todo"
                    elif name == "TaskCreate":
                        tasks[str(len(tasks) + 1)] = "pending"
                        last_kind = "task"
                    elif name == "TaskUpdate" and inp.get("taskId") in tasks and inp.get("status"):
                        tasks[inp["taskId"]] = inp["status"]
                        last_kind = "task"
    except OSError:
        return None, None
    statuses = todo if last_kind == "todo" else [v for v in tasks.values() if v != "deleted"] if last_kind == "task" else []
    prog = {"done": sum(1 for v in statuses if v == "completed"), "total": len(statuses)} if statuses else None
    ts = None
    if turn_start:
        try:
            from datetime import datetime
            ts = datetime.fromisoformat(turn_start.replace("Z", "+00:00")).timestamp()
        except ValueError:
            ts = None
    _PROGRESS_CACHE[key] = (prog, ts)
    return prog, ts


def status_of(rec, transcript_mtime, now):
    """working / needs_you / review / done / idle, plus whether it is unseen."""
    last_ms = max(rec.get("lastActivityAt") or 0, rec.get("lastTurnEdgeAt") or 0)
    # The app's own activity time. Transcript files get touched when old
    # sessions are loaded, so their modified time only counts while working.
    last = last_ms / 1000 or (transcript_mtime or 0)
    summary = rec.get("postTurnSummary") or {}
    cat = (summary.get("status_category") or "").lower()
    edge = (rec.get("lastTurnEdgeAt") or 0) / 1000
    focused = (rec.get("lastFocusedAt") or 0) / 1000
    unseen = bool(edge and edge > focused + 2)

    if transcript_mtime and now - transcript_mtime < WORKING_SECONDS and not (
        edge and edge >= transcript_mtime - 2
    ):
        state = "working"
    elif cat in ("blocked", "needs_input", "needs_action", "waiting", "question"):
        state = "needs_you"
    elif cat in ("review_ready", "review"):
        state = "review"
    elif cat in ("completed", "done"):
        state = "done"
    elif summary.get("needs_action"):
        state = "needs_you"
    else:
        state = "waiting"
    # Anything untouched for days is idle, even if it was left waiting on you:
    # the top of the page is for what is live now.
    if state == "working":
        last = max(last, transcript_mtime or 0)
    elif now - last > IDLE_DAYS * 86400:
        state = "idle"
    return state, unseen, last


def collect():
    now = time.time()
    out = []
    for f in glob.glob(str(APP_SESSIONS / "*" / "*" / "local_*.json")):
        try:
            rec = json.loads(Path(f).read_text())
        except (OSError, ValueError):
            continue
        if rec.get("isArchived"):
            continue
        cwd = rec.get("cwd") or rec.get("originCwd") or ""
        tpath = transcript_path(cwd, rec.get("cliSessionId") or rec.get("lastAssistantCliSessionId"))
        tmtime = tpath.stat().st_mtime if tpath else None
        state, unseen, last = status_of(rec, tmtime, now)
        starred = bool(rec.get("isStarred"))
        if now - last > HIDE_DAYS * 86400 and not starred:
            continue
        summary = rec.get("postTurnSummary") or {}
        sid = rec.get("sessionId", "")
        out.append({
            "id": sid,
            "title": rec.get("title") or "Untitled session",
            "stream": stream_for(cwd, rec.get("title")),
            "folder": short_folder(cwd),
            "state": state,
            "unseen": unseen,
            "starred": starred,
            "automation": bool(rec.get("scheduledTaskId")),
            "detail": summary.get("status_detail") or "",
            "needs": summary.get("needs_action") or "",
            "lastPrompt": last_prompt(tpath) if tpath else "",
            "last": last,
            "link": f"claude://claude.ai/epitaxy/{sid}" if sid.startswith("local_") else "",
        })
        if state != "idle" and tpath:
            prog, turn = plan_progress(tpath)
            out[-1]["progress"], out[-1]["turnStart"] = prog, turn
    out.sort(key=lambda s: s["last"], reverse=True)
    return {"generated": now, "sessions": out}


def read_jsonl(path):
    try:
        lines = path.read_text().splitlines()
    except OSError:
        return []
    out = []
    for line in lines:
        try:
            out.append(json.loads(line))
        except ValueError:
            pass
    return out


def jobs_view():
    """Every queued job with its outcome, newest last."""
    results = {r.get("job"): r for r in read_jsonl(RESULTS)}
    out = []
    for j in read_jsonl(QUEUE):
        r = results.get(j.get("job"))
        out.append({**j, "status": r.get("status") if r else "pending",
                    "note": r.get("note", "") if r else "", "doneAt": r.get("ts") if r else None})
    return out


def tower_view():
    try:
        t = json.loads(TOWER.read_text())
    except (OSError, ValueError):
        return {"online": False, "seen": None}
    seen = t.get("seen") or 0
    return {"online": time.time() - seen < 75, "seen": seen}


def suggestions_view(jobs):
    try:
        sug = json.loads(SUGGESTIONS.read_text())
    except (OSError, ValueError):
        return []
    gen = sug.get("generated") or 0
    # A suggestion is settled once a rename for that session was queued after it.
    settled = {j["id"] for j in jobs if j.get("kind") == "rename" and (j.get("ts") or 0) >= gen}
    settled |= set(sug.get("dismissed") or [])
    return [i for i in sug.get("items") or [] if i.get("id") not in settled]


def dismiss_suggestion(sid):
    try:
        sug = json.loads(SUGGESTIONS.read_text())
    except (OSError, ValueError):
        return
    sug.setdefault("dismissed", []).append(sid)
    SUGGESTIONS.write_text(json.dumps(sug, indent=1))


class Handler(BaseHTTPRequestHandler):
    def _send(self, code, body, ctype):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        # Only answer requests addressed to this computer, so another website
        # cannot read the session list through the browser.
        host = (self.headers.get("Host") or "").split(":")[0]
        if host not in ("127.0.0.1", "localhost"):
            return self._send(403, b"forbidden", "text/plain")
        if self.path.startswith("/api/sessions"):
            payload = collect()
            jobs = jobs_view()
            payload["jobs"] = jobs[-60:]
            payload["tower"] = tower_view()
            payload["suggestions"] = suggestions_view(jobs)
            body = json.dumps(payload).encode()
            return self._send(200, body, "application/json")
        if self.path in ("/", "/index.html"):
            return self._send(200, (HERE / "index.html").read_bytes(), "text/html; charset=utf-8")
        return self._send(404, b"not found", "text/plain")

    def do_POST(self):
        # Writes are guarded three ways: the Host must be this computer (stops DNS
        # rebinding), the Origin must be this page, and a custom header must be
        # present, which a cross-site form or fetch cannot send without a
        # preflight that this server never approves.
        host = (self.headers.get("Host") or "").split(":")[0]
        origin = self.headers.get("Origin") or ""
        if host not in ("127.0.0.1", "localhost") or origin not in ALLOWED_ORIGINS \
                or self.headers.get("X-SC") != "1":
            return self._send(403, b"forbidden", "text/plain")
        if self.path != "/api/action":
            return self._send(404, b"not found", "text/plain")
        try:
            n = int(self.headers.get("Content-Length") or 0)
            if n > 16384:
                raise ValueError("too big")
            req = json.loads(self.rfile.read(n) or b"{}")
        except ValueError:
            return self._send(400, b"bad request", "text/plain")
        kind = req.get("kind")
        sid = req.get("id") or ""
        text = (req.get("text") or "").strip()
        if kind == "dismiss_suggestion":
            dismiss_suggestion(sid)
            return self._send(200, b'{"ok":true}', "application/json")
        if kind not in KINDS:
            return self._send(400, b"unknown action", "text/plain")
        known = {s["id"]: s for s in collect()["sessions"]}
        if kind != "suggest_titles" and sid not in known:
            return self._send(400, b"unknown session", "text/plain")
        if kind == "prompt" and not (0 < len(text) <= 8000):
            return self._send(400, b"empty or too long", "text/plain")
        if kind == "rename" and not (0 < len(text) <= 120):
            return self._send(400, b"empty or too long", "text/plain")
        job = {"job": uuid.uuid4().hex[:12], "kind": kind, "id": sid,
               "title": known[sid]["title"] if sid in known else "",
               "text": text, "ts": time.time()}
        with open(QUEUE, "a") as f:
            f.write(json.dumps(job) + "\n")
        return self._send(200, json.dumps({"ok": True, "job": job["job"]}).encode(), "application/json")

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    print(f"Session Control on http://{HOST}:{PORT}", flush=True)
    ThreadingHTTPServer((HOST, PORT), Handler).serve_forever()
