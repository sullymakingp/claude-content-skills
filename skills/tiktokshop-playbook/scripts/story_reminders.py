#!/usr/bin/env python3
"""Telegram reminders for TikTok stories that are posted by hand.

Every run sends any reminder whose time has come and that hasn't been sent yet: a header message, the video (if it
exists) and the story text as a separate message, so one tap copies it. Marks each reminder sent in its JSON file.

Reminder file (any name, e.g. story_reminders_batch1.json):
    {"account": "your account name",
     "reminders": [{"when": "2026-01-15 18:30", "file": "/abs/path/video.mp4", "text": "Story text to paste"}]}

Credentials: TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID, from the environment or from ~/.claude/video-kit/.env
(KEY=value lines). Never print them.

usage:
    python3 story_reminders.py reminders/*.json
Run it every 10 minutes with cron (crontab -e:  */10 * * * * python3 /path/story_reminders.py /path/reminders/*.json)
or a launchd agent on a Mac. Reminders more than 6 hours late are skipped, not sent.
Needs: pip install requests"""
import json
import os
import sys
from datetime import datetime
from pathlib import Path

import requests

ENV_FILE = Path.home() / ".claude/video-kit/.env"
MAX_VIDEO_BYTES = 49 * 1024 * 1024        # Telegram bot uploads are capped at 50 MB


def creds():
    vals = {}
    if ENV_FILE.exists():
        for line in ENV_FILE.read_text().splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                k, v = line.split("=", 1)
                vals[k.strip()] = v.strip().strip('"').strip("'")
    tok = os.environ.get("TELEGRAM_BOT_TOKEN") or vals.get("TELEGRAM_BOT_TOKEN")
    chat = os.environ.get("TELEGRAM_CHAT_ID") or vals.get("TELEGRAM_CHAT_ID")
    if not tok or not chat:
        sys.exit("Set TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID (environment or ~/.claude/video-kit/.env).")
    return tok, chat


def send_text(tok, chat, text):
    r = requests.post(f"https://api.telegram.org/bot{tok}/sendMessage",
                      json={"chat_id": chat, "text": text}, timeout=20)
    return r.ok


def send_video(tok, chat, path):
    with open(path, "rb") as f:
        r = requests.post(f"https://api.telegram.org/bot{tok}/sendVideo", data={"chat_id": chat},
                          files={"video": (Path(path).name, f, "video/mp4")}, timeout=300)
    return r.ok


def main(files):
    if not files:
        sys.exit(__doc__)
    tok, chat = creds()
    now = datetime.now()
    for f in files:
        d = json.loads(Path(f).read_text())
        account = d.get("account", "your account")
        changed = False
        for r in d["reminders"]:
            if r.get("sent"):
                continue
            due = datetime.strptime(r["when"], "%Y-%m-%d %H:%M")
            if due > now:
                continue
            if (now - due).total_seconds() > 6 * 3600:
                r["sent"] = "skipped (more than 6 h late)"
                changed = True
                continue
            label = f"Story reminder ({r['when'][11:]}): post this on the {account} story"
            video = r.get("file")
            if video and Path(video).exists() and Path(video).stat().st_size <= MAX_VIDEO_BYTES:
                ok = send_text(tok, chat, label) and send_video(tok, chat, video) and send_text(tok, chat, r["text"])
            else:
                ok = send_text(tok, chat, f"{label}\nThe video isn't ready (or is over 49 MB), so share today's post "
                                          f"to your story instead.\n\n{r['text']}")
            r["sent"] = datetime.now().strftime("%Y-%m-%d %H:%M") if ok else "failed: telegram error"
            changed = True
        if changed:
            Path(f).write_text(json.dumps(d, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main(sys.argv[1:])
