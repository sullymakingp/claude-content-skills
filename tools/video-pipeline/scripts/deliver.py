"""Deliver a finished file to Telegram.

Credentials are read from the environment and never from an argument, so a
token cannot end up in shell history, in a log line or in a stack trace. Copy
.env.example to .env, fill it in, and keep .env out of version control.

    export TELEGRAM_BOT_TOKEN=...
    export TELEGRAM_CHAT_ID=...
    python3 scripts/deliver.py out.mp4 --caption "Daily cut"

Pass --dry-run to exercise the whole path, including the size checks, without
credentials and without sending anything.
"""

from __future__ import annotations

import argparse
import os
import sys
import time
from pathlib import Path

import requests

API_ROOT = "https://api.telegram.org"

# Telegram's documented ceiling for a bot upload. Worth checking before the
# upload rather than after, because a 50MB POST that is going to be rejected
# still costs the full transfer first.
MAX_UPLOAD_MB = 50.0

# Anything above this is sent as a document instead, which skips Telegram's
# re-encode and preserves the file exactly as produced.
INLINE_VIDEO_MB = 20.0

RETRYABLE_STATUS = {429, 500, 502, 503, 504}


class DeliveryError(RuntimeError):
    """Raised when a file cannot be delivered, with the reason spelled out."""


def _credentials() -> tuple[str, str]:
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = os.environ.get("TELEGRAM_CHAT_ID", "").strip()

    missing = [
        name for name, value in
        (("TELEGRAM_BOT_TOKEN", token), ("TELEGRAM_CHAT_ID", chat_id))
        if not value
    ]
    if missing:
        raise DeliveryError(
            f"{' and '.join(missing)} not set. "
            "Copy .env.example to .env and fill it in, or export the variables."
        )
    if token.startswith("your-") or chat_id.startswith("your-"):
        raise DeliveryError(
            "The credentials still hold the placeholder values from .env.example. "
            "Replace them with a real bot token and chat id."
        )
    return token, chat_id


def _redact(message: str, token: str) -> str:
    """Strip the token out of anything on its way to a log or an exception."""
    return message.replace(token, "<token>") if token else message


def deliver(path: str | Path, caption: str | None = None,
            dry_run: bool = False, max_retries: int = 3) -> dict:
    """Send a file to the configured chat, returning Telegram's response.

    Large files go as documents rather than videos. Telegram re-encodes inline
    videos, which quietly undoes the work of compressing to a target size, so
    anything substantial is better sent as a document and downloaded intact.
    """
    path = Path(path)
    if not path.is_file():
        raise DeliveryError(f"No such file: {path}")

    size_mb = path.stat().st_size / 1024 / 1024
    if size_mb > MAX_UPLOAD_MB:
        raise DeliveryError(
            f"{path.name} is {size_mb:.1f}MB and the bot upload limit is "
            f"{MAX_UPLOAD_MB:.0f}MB. Run it through "
            f"`video.py compress {path.name} out.mp4 --target-mb 45` first."
        )

    as_document = size_mb > INLINE_VIDEO_MB or path.suffix.lower() not in {".mp4", ".mov"}
    method = "sendDocument" if as_document else "sendVideo"
    field = "document" if as_document else "video"

    if dry_run:
        return {
            "ok": True,
            "dry_run": True,
            "method": method,
            "file": path.name,
            "size_mb": round(size_mb, 2),
            "caption": caption,
        }

    token, chat_id = _credentials()
    url = f"{API_ROOT}/bot{token}/{method}"
    data = {"chat_id": chat_id}
    if caption:
        # Telegram truncates silently past 1024 characters, so do it visibly.
        data["caption"] = caption[:1021] + "..." if len(caption) > 1024 else caption

    last_error = ""
    for attempt in range(1, max_retries + 1):
        try:
            with path.open("rb") as handle:
                response = requests.post(
                    url, data=data, files={field: (path.name, handle)}, timeout=120
                )
        except requests.RequestException as error:
            last_error = _redact(str(error), token)
            if attempt == max_retries:
                break
            time.sleep(2 ** attempt)
            continue

        if response.ok:
            return response.json()

        if response.status_code in RETRYABLE_STATUS and attempt < max_retries:
            # Telegram tells you how long to wait when it rate limits you.
            wait = 2 ** attempt
            try:
                wait = max(wait, int(response.json()["parameters"]["retry_after"]))
            except (ValueError, KeyError, TypeError):
                pass
            time.sleep(wait)
            continue

        try:
            description = response.json().get("description", response.text)
        except ValueError:
            description = response.text
        raise DeliveryError(
            f"Telegram rejected the upload ({response.status_code}): "
            f"{_redact(str(description), token)}"
        )

    raise DeliveryError(
        f"Could not reach Telegram after {max_retries} attempts. Last error: {last_error}"
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="deliver.py",
        description="Send a finished file to a Telegram chat.",
    )
    parser.add_argument("path", help="file to send")
    parser.add_argument("--caption", help="message text shown with the file")
    parser.add_argument(
        "--dry-run", action="store_true",
        help="run the checks and report what would be sent, without sending it",
    )
    args = parser.parse_args(argv)

    try:
        result = deliver(args.path, args.caption, dry_run=args.dry_run)
    except DeliveryError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1

    if result.get("dry_run"):
        print(
            f"would send {result['file']} ({result['size_mb']}MB) "
            f"via {result['method']}"
        )
    else:
        message_id = result.get("result", {}).get("message_id", "?")
        print(f"sent {Path(args.path).name} as message {message_id}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
