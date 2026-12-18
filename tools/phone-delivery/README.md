# Phone delivery

**The problem.** Finished videos are made on a computer but posted from a phone. Moving files across by AirDrop or email, then retyping each caption, was slow and easy to get wrong.

**What it does.** A private Telegram bot sends finished videos straight to your phone.

- `send.py` sends files or whole folders. After each video it sends the post caption as a separate message, so one tap copies it into TikTok or Instagram. It remembers what it has sent, so nothing arrives twice unless the file has been re-rendered.
- `bot_daemon.py` answers commands you type in Telegram, such as `/brand`, by sending the newest videos from the folder that command points to. Commands and folders are set in a short list at the top of the file (or in `commands.json`). It only answers your own chat.

**Claude features it uses.** Claude Code: at the end of a video skill, a session runs `send.py` when you ask it to "send it to my phone". Skills write the caption file beside each video so it arrives ready to paste.

**How to set it up.**

1. Create a bot with @BotFather in Telegram and copy its token.
2. Copy `.env.example` to `.env` and fill in the token and your chat ID (the file explains how to find it).
3. `pip install requests`, then `python3 send.py path/to/video.mp4`.
4. Optional: edit `COMMANDS` in `bot_daemon.py` and keep it running in the background.

The token is read from the environment or `.env`, never printed, and `.env` is never committed.
