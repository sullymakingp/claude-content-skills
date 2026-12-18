#!/usr/bin/env python3
"""Telegram bot daemon: answers slash commands by sending the newest videos from a folder.

Each command in COMMANDS below maps to one or more folders. Typing that command
to your bot sends every video in those folders that is new, or re-rendered, since
the last time, followed by its caption (from a same-named .txt) as a separate
tap-to-copy message.

Built-in commands:
  /help    list the commands
  /reset   forget what has been sent (recent videos are sent again next time)

Only messages from TELEGRAM_CHAT_ID are answered; everyone else is ignored.
Settings are the same as send.py (TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID, .env).
Run it in the background with launchd, systemd or `nohup python3 bot_daemon.py &`.
"""
import html
import json
import os
import time
from pathlib import Path

import requests

import send as tg

# ── Your commands ───────────────────────────────────────────────────────
# command -> (label shown in the chat, [folders], search subfolders too?)
# These are examples: change them to your own folders. To keep them out of the
# code, put the same mapping in commands.json beside this script, e.g.
#   {"/brand": {"label": "Brand videos", "folders": ["~/Videos/brand/finished"], "recursive": true}}
COMMANDS = {
    "/brand": ("Brand videos", ["~/Videos/brand/finished"], True),
    "/vlog": ("Vlog videos", ["~/Videos/vlog/finished"], True),
    "/clients": ("Client videos", ["~/Videos/clients/ready", "~/Videos/clients/approved"], True),
}

# Only videos changed in the last RECENT_DAYS are offered, so a command never
# floods the chat with a folder's whole back catalogue.
RECENT_DAYS = 14
STATE_FILE = tg.STATE_DIR / "daemon_state.json"


def load_commands():
    f = Path(__file__).resolve().parent / "commands.json"
    if not f.exists():
        return COMMANDS
    raw = json.loads(f.read_text())
    return {cmd.lower(): (c.get("label", cmd), c.get("folders", []), c.get("recursive", True)) for cmd, c in raw.items()}


def state_load():
    return json.loads(STATE_FILE.read_text()) if STATE_FILE.exists() else {"last_update_id": 0}


def state_save(s):
    STATE_FILE.write_text(json.dumps(s))


def recent_videos(root, recursive=True):
    """Videos under root changed in the last RECENT_DAYS, skipping _archive-style and hidden folders."""
    root = Path(os.path.expanduser(root))
    if not root.exists():
        return []
    cutoff = time.time() - RECENT_DAYS * 86400
    found = [p for ext in tg.VIDEO_EXTS for p in (root.rglob(f"*{ext}") if recursive else root.glob(f"*{ext}"))]
    keep = [
        p for p in found
        if not any(part.startswith(("_", ".")) for part in p.relative_to(root).parts)
        and os.path.getmtime(p) >= cutoff
    ]
    return sorted(keep)


def cmd_help(commands):
    lines = [f"{c} — {html.escape(label)}" for c, (label, _, _) in commands.items()]
    tg.send_text(
        "<b>Commands</b>\n\n" + "\n".join(lines) +
        "\n/reset — forget what I've sent (re-send recent videos next time)\n/help — this menu\n\n"
        f"<i>Only new or re-rendered videos from the last {RECENT_DAYS} days get sent. "
        "Each video is followed by its caption on its own, tap to copy.</i>"
    )


def cmd_folder(label, folders, recursive):
    if not any(Path(os.path.expanduser(f)).exists() for f in folders):
        tg.send_text(f"📦 <b>{html.escape(label)}</b>: folder not found yet.")
        return
    files = tg.filter_new([p for f in folders for p in recent_videos(f, recursive)])
    if not files:
        tg.send_text(f"📦 <b>{html.escape(label)}</b>: no new files since last time.")
        return
    tg.send_batch(files, label)


def cmd_reset():
    tg.sent_save({})
    tg.send_text("🗑️ Memory cleared. The next command will re-send recent videos.")


def handle(text, commands):
    raw = text.strip()
    if not raw:
        return
    if not raw.startswith("/"):
        tg.send_text("This bot only sends videos. Try /help.")
        return
    cmd = raw.split()[0].lower().split("@")[0]
    if cmd in ("/start", "/help"):
        cmd_help(commands)
    elif cmd == "/reset":
        cmd_reset()
    elif cmd in commands:
        cmd_folder(*commands[cmd])
    else:
        tg.send_text(f"Unknown command: <code>{html.escape(cmd)}</code>. Try /help.")


def main():
    tg.load_settings()
    commands = load_commands()
    state = state_load()
    print(f"[daemon] starting with {len(commands)} commands", flush=True)
    while True:
        try:
            r = requests.get(
                f"{tg.API}/getUpdates",
                params={"offset": state["last_update_id"] + 1, "timeout": 30},
                timeout=40,
            )
            for u in r.json().get("result", []):
                state["last_update_id"] = u["update_id"]
                msg = u.get("message", {})
                if str(msg.get("chat", {}).get("id")) != str(tg.CHAT_ID):
                    continue   # ignore anyone who is not you
                text = msg.get("text") or msg.get("caption") or ""
                if text:
                    print(f"[daemon] command: {text.split()[0][:40]}", flush=True)
                    handle(text, commands)
            state_save(state)
        except Exception as e:
            # requests puts the full URL, token included, in its error text
            print(f"[daemon] error: {str(e).replace(tg.TOKEN, '<token>')}", flush=True)
            time.sleep(5)


if __name__ == "__main__":
    main()
