#!/usr/bin/env python3
"""Push files (video / image / document) to your phone through a Telegram bot.

Usage:
  python3 send.py <file_or_folder> [<more> ...]
  python3 send.py --label "Approved batch" <files...>
  python3 send.py --force <file>
  python3 send.py --caption "Post text here" <video>

Settings (environment variables, or a .env file beside this script):
  TELEGRAM_BOT_TOKEN    from @BotFather (/newbot)
  TELEGRAM_CHAT_ID      the chat to deliver into (see README)
  PHONE_DELIVERY_ENV    optional path to a different .env file
  PHONE_DELIVERY_STATE  folder for the "already sent" record (default ~/.config/phone-delivery)

Captions:
  After each video, its caption is sent as a separate message in monospace, so
  one tap copies it for pasting into the social apps. The caption comes from
  --caption (single video only) or from a .txt file with the same name beside
  the video (clip.mp4 + clip.txt). A .txt used this way is not also sent as a file.

Supported file types:
  - Videos (.mp4, .mov)            -> sendVideo (streams in chat)
  - Images (.png/.jpg/.jpeg/.webp/.heic/.gif)
                                   -> sendDocument by default (keeps full quality)
                                      Pass --photo to use sendPhoto instead
                                      (Telegram compresses to web size, max 10MB)
  - PDFs, anything else            -> sendDocument

Notes:
  - Folders are searched recursively for all supported types.
  - Skips anything already sent (same path + modified time). --force overrides.
  - Hard caps: 50MB for sendVideo/sendDocument, 10MB for sendPhoto.
  - On API rejection or size cap, raises (no silent failures).
"""
import argparse
import html
import json
import os
import sys
from pathlib import Path

import requests

HERE = Path(__file__).resolve().parent
STATE_DIR = Path(os.path.expanduser(os.environ.get("PHONE_DELIVERY_STATE", "~/.config/phone-delivery")))
SENT_FILE = STATE_DIR / "sent_files.json"

VIDEO_EXTS = {".mp4", ".mov"}
IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".heic", ".gif"}
DOC_EXTS = {".pdf", ".zip", ".csv", ".txt", ".md", ".json"}
SUPPORTED = VIDEO_EXTS | IMAGE_EXTS | DOC_EXTS

SKIP_PATTERNS = ("_old", "_OLD", ".DS_Store", "/.")

TOKEN = CHAT_ID = API = None


def load_settings():
    """Read the token and chat id from the environment, falling back to a .env file.

    The token is never printed or logged."""
    global TOKEN, CHAT_ID, API
    env_file = Path(os.path.expanduser(os.environ.get("PHONE_DELIVERY_ENV", str(HERE / ".env"))))
    values = {}
    if env_file.exists():
        for line in env_file.read_text().splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                values[k.strip()] = v.strip().strip("\"'")
    TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN") or values.get("TELEGRAM_BOT_TOKEN")
    CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID") or values.get("TELEGRAM_CHAT_ID")
    if not TOKEN or not CHAT_ID:
        sys.exit("Set TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID (environment or .env). See .env.example.")
    API = f"https://api.telegram.org/bot{TOKEN}"
    STATE_DIR.mkdir(parents=True, exist_ok=True)


def sent_load():
    return json.loads(SENT_FILE.read_text()) if SENT_FILE.exists() else {}


def sent_save(d):
    SENT_FILE.write_text(json.dumps(d, indent=2))


def collect(paths, include_old=False):
    """Walk inputs -> sorted list of supported files. Filters _old variants by default."""
    out = []
    for p in paths:
        p = Path(p)
        if p.is_file() and p.suffix.lower() in SUPPORTED:
            out.append(p)
        elif p.is_dir():
            for ext in SUPPORTED:
                out.extend(sorted(p.rglob(f"*{ext}")))
                out.extend(sorted(p.rglob(f"*{ext.upper()}")))
    out = sorted(set(out))
    # A .txt beside a video is that video's caption, sent as text, not as a file.
    videos = {p.with_suffix("") for p in out if p.suffix.lower() in VIDEO_EXTS}
    out = [p for p in out if not (p.suffix.lower() == ".txt" and p.with_suffix("") in videos)]
    if not include_old:
        out = [p for p in out if not any(s in str(p) for s in SKIP_PATTERNS)]
    return out


def filter_new(paths):
    """Keep files never sent, or changed (re-rendered) since they were sent."""
    sent = sent_load()
    return [p for p in paths if sent.get(str(p)) != os.path.getmtime(p)]


def send_text(text):
    requests.post(
        f"{API}/sendMessage",
        json={"chat_id": CHAT_ID, "text": text, "parse_mode": "HTML"},
        timeout=30,
    )


def caption_for(path):
    """Caption text from a same-named .txt beside a video, or None."""
    path = Path(path)
    if path.suffix.lower() not in VIDEO_EXTS:
        return None
    txt = path.with_suffix(".txt")
    if not txt.exists():
        return None
    return txt.read_text(errors="replace").strip() or None


def send_caption(text):
    """Send a caption on its own in monospace, so one tap copies it."""
    r = requests.post(
        f"{API}/sendMessage",
        json={"chat_id": CHAT_ID, "text": f"<pre>{html.escape(text[:3900])}</pre>",
              "parse_mode": "HTML"},
        timeout=30,
    )
    if not r.ok or not r.json().get("ok"):
        raise RuntimeError(f"Telegram rejected the caption message: {r.status_code}")


def _post(endpoint, path, file_field, extra_data=None, cap_mb=49):
    size_mb = os.path.getsize(path) / 1024 / 1024
    if size_mb > cap_mb:
        raise RuntimeError(
            f"{path.name} is {size_mb:.1f}MB; Telegram's cap is {cap_mb}MB on /{endpoint}. "
            f"For video: compress with ffmpeg (-crf 24 -preset slow). "
            f"For an image: use --photo for compressed delivery, or shrink it first."
        )
    data = {"chat_id": CHAT_ID, "parse_mode": "HTML"}
    if extra_data:
        data.update(extra_data)
    with open(path, "rb") as f:
        r = requests.post(f"{API}/{endpoint}", data=data, files={file_field: f}, timeout=300)
    if not r.ok or not r.json().get("ok"):
        # Never include the request URL: it contains the token.
        raise RuntimeError(f"Telegram rejected {path.name} on /{endpoint}: {r.status_code} {r.text[:300]}")


def send_file(path, caption, as_photo=False):
    """Route a file to the right Telegram endpoint."""
    path = Path(path)
    ext = path.suffix.lower()
    if ext in VIDEO_EXTS:
        _post("sendVideo", path, "video", extra_data={"caption": caption, "supports_streaming": "true"})
    elif ext in IMAGE_EXTS and as_photo:
        _post("sendPhoto", path, "photo", extra_data={"caption": caption}, cap_mb=10)
    else:
        _post("sendDocument", path, "document", extra_data={"caption": caption})


def send_batch(files, label, as_photo=False, caption=None):
    """Send files with a header and footer message, recording each one as sent."""
    n = len(files)
    send_text(f"📦 <b>{html.escape(label)}</b>: {n} file{'s' if n != 1 else ''} incoming…")
    sent = sent_load()
    for i, p in enumerate(files, 1):
        print(f"  [{i}/{n}] {Path(p).name}")
        send_file(p, caption=f"{i}/{n} — <code>{html.escape(Path(p).name)}</code>", as_photo=as_photo)
        cap = (caption if Path(p).suffix.lower() in VIDEO_EXTS else None) or caption_for(p)
        if cap:
            send_caption(cap)
        sent[str(p)] = os.path.getmtime(p)
        sent_save(sent)   # save after each file, so a crash does not cause re-sends
    send_text(f"✅ <b>{html.escape(label)}</b> done: {n} ready to save.")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("paths", nargs="+", help="Files or folders to send")
    ap.add_argument("--label", default="Approved batch", help="Header label")
    ap.add_argument("--force", action="store_true", help="Send even if already sent")
    ap.add_argument("--photo", action="store_true",
                    help="Send images as compressed inline photos (max 10MB) "
                         "instead of full-quality documents (max 50MB)")
    ap.add_argument("--caption",
                    help="Post caption for a single video, sent after it as a "
                         "separate tap-to-copy message (overrides a .txt beside it)")
    ap.add_argument("--include-old", action="store_true",
                    help="Include files with '_old' in their path (default: skip)")
    args = ap.parse_args()
    load_settings()

    all_files = collect(args.paths, include_old=args.include_old)
    if args.caption and sum(p.suffix.lower() in VIDEO_EXTS for p in all_files) != 1:
        sys.exit("--caption needs exactly one video. For several, put a .txt with "
                 "the same name beside each video.")
    files = all_files if args.force else filter_new(all_files)
    skipped = len(all_files) - len(files)

    if not files:
        print(f"Nothing new to send ({len(all_files)} found, {skipped} already sent)")
        send_text(f"📦 <b>{html.escape(args.label)}</b>: nothing new ({skipped} already sent).")
        return

    print(f"Sending {len(files)} file(s), skipping {skipped} already sent...")
    send_batch(files, args.label, as_photo=args.photo, caption=args.caption)
    print("Done.")


if __name__ == "__main__":
    main()
