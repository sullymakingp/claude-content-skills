---
name: video-kit-setup
description: First-time setup for the video kit, on a Mac or a Windows PC. Checks and installs the free tools (ffmpeg, Python, Node, Chrome; Homebrew on Mac, winget on Windows), creates the kit's folders and settings file, helps add the ElevenLabs and Higgsfield accounts, and runs a test render. Use when someone has just installed the kit, says "set up my video kit", "get started", "why isn't this working", "check my setup", or when another kit skill finds ~/.claude/video-kit/settings.md missing.
---

# Video kit setup

Gets a brand-new computer ready for every skill in the kit, in about 15 minutes, on a **Mac** or a **Windows PC**. Run it once after installing. Run it again any time something stops working: it only fixes what is missing.

Talk the user through each step in plain words. Most users are creators, not developers. Show one command at a time, say what it does, and wait for it to finish.

## Step 0: Which computer?

Run `uname -s 2>/dev/null || echo windows`.
- `Darwin` → **Mac**. Follow the Mac column below.
- `MINGW…`, `MSYS…`, `CYGWIN…` or `windows` → **Windows**. Follow the Windows column. You are probably in Git Bash, so normal bash commands (`mkdir -p`, `cp`, `ls`, `~`) work.
- If your shell is PowerShell instead (no Git for Windows), ask the user to install Git for Windows first (Step 2) and start a new session, because the kit's commands are written for bash. If they'd rather not, translate each command to PowerShell as you go.
- `Linux` → mostly works with the Windows-style fallbacks, but isn't supported. Say so.

On Windows, the Python command is usually `python` (or `py`), not `python3`. Wherever any kit skill says `python3`, use whichever of `python3`, `python` or `py` prints a 3.10+ version. Write it in settings.md (Step 3) so every skill knows.

## Step 1: Check what is already there

```bash
command -v ffmpeg && ffmpeg -version | head -1
command -v ffprobe
command -v python3 || command -v python || command -v py
python3 --version 2>/dev/null || python --version 2>/dev/null || py --version
command -v node && node --version
command -v git && git --version
ls ~/.claude/video-kit 2>/dev/null
```

Mac only: `sw_vers -productVersion` and `command -v brew`.

## Step 2: Install the free tools

Install only what Step 1 found missing. Ask before each install.

| Tool | Why | Mac | Windows (PowerShell or Git Bash) |
|---|---|---|---|
| Package manager | Installs everything else | Homebrew: `/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"`. The user runs this themselves in Terminal because it asks for their Mac password, then runs the "Next steps" lines it prints | winget is built into Windows 10 and 11. Check with `winget --version`. If missing, install "App Installer" from the Microsoft Store |
| Git for Windows | Gives Claude a bash shell, so the kit's commands work | Not needed | `winget install --id Git.Git -e` |
| ffmpeg | Cuts, joins and renders all video | `brew install ffmpeg` | `winget install --id Gyan.FFmpeg -e` |
| Python 3 | Runs the kit's scripts | `brew install python` | `winget install --id Python.Python.3.12 -e` |
| Node.js 22+ | The animation styles (HyperFrames) and the Higgsfield command-line tool | `brew install node` | `winget install --id OpenJS.NodeJS.LTS -e` |
| A browser for rendering | Renders captions and overlays as images | Google Chrome from google.com/chrome | Microsoft Edge is already installed and works. Chrome also works: `winget install --id Google.Chrome -e` |
| Pillow and numpy | Draw captions and graphics | `python3 -m pip install --user pillow numpy` | `python -m pip install --user pillow numpy` |
| Whisper (local, free) | Free transcripts so `dynamic-thinking` can "listen" without spending credits | Apple Silicon: `python3 -m pip install --user mlx-whisper` | `python -m pip install --user faster-whisper` |

**Windows after installing:** programs installed with winget only appear in new windows. Tell the user to **close and reopen the Claude app** (or start a new session), then re-run Step 1. If `ffmpeg` is still "not found", it's installed but not on the PATH yet: a restart of the PC fixes it.

The first animation render downloads HyperFrames and a headless Chrome once (a few hundred MB), on both systems.

## Step 3: Create the kit folders and settings

Ask two questions:
1. "Where should finished videos and projects go?" (default `~/Movies/VideoKit` on Mac, `~/Videos/VideoKit` on Windows)
2. "Where do you keep your raw footage?" (default `<projects folder>/footage`)

Create the folders, and write `~/.claude/video-kit/settings.md` exactly in this shape:

```
- Projects folder: <answer 1>
- Footage folder: <answer 2>
- Brand template: ~/.claude/video-kit/brand.md
- ElevenLabs voice ID: 
- Default voice settings: eleven_multilingual_v2, stability 0.45, similarity 0.9, style 0.35
- Higgsfield: not set up
- Platform: TikTok
- Computer: Mac | Windows
- Python command: python3 | python | py
```

```bash
mkdir -p ~/.claude/video-kit "<projects folder>" "<footage folder>"
touch ~/.claude/video-kit/.env
chmod 600 ~/.claude/video-kit/.env 2>/dev/null   # Mac; harmless on Windows
```

## Step 4: ElevenLabs (voiceovers, voice cloning, transcripts)

Needed for: voice-note-to-video, batch-filming-cutter, clay-animation-promos, and any AI voiceover. Skip it if the user only uses the TikTok Shop and ad skills.

1. The user signs up at elevenlabs.io. The free tier works for testing.
2. They open Profile, then API Keys, and create a key.
3. The user pastes the key into the file themselves. Never ask them to paste it in chat. Open the file for them:
   - Mac: `open -e ~/.claude/video-kit/.env`
   - Windows: `notepad "$HOME/.claude/video-kit/.env"`

   and tell them to add one line: `ELEVENLABS_API_KEY=their-key-here`, then save.
4. Optional: to let Claude use ElevenLabs directly as a tool, the user connects the ElevenLabs MCP server themselves in a terminal (so the key never passes through the chat):
   ```bash
   claude mcp add elevenlabs -e ELEVENLABS_API_KEY=their-key-here -- uvx elevenlabs-mcp
   ```
   This needs `uv`: `brew install uv` on Mac, `winget install --id astral-sh.uv -e` on Windows.
5. **Cloning their voice:** in ElevenLabs, open Voices, then Add voice. Instant clone needs about 1 minute of clean audio. Professional clone needs 30+ minutes and a paid plan, and sounds far closer. Copy the Voice ID into `settings.md`.
6. Check the key is there without printing it: `grep -c '^ELEVENLABS_API_KEY=.\+' ~/.claude/video-kit/.env` (`1` means yes).

Voice settings that work well for a cloned voice: model `eleven_multilingual_v2`, stability 0.45, similarity 0.9, style 0.35.

## Step 5: Higgsfield (AI images, AI video, clay animation)

Needed for: ai-mirror-selfie-videos, faceless-treadmill-videos, product-ad-images, product-ad-videos and clay-animation-promos. It runs on paid credits.

Either way works; the skills use whichever is there.
- **Connector (easiest):** in the Claude app, open Settings, then Connectors, and add Higgsfield if it is listed. Sign in when asked.
- **Command-line tool** (same on Mac and Windows, needs Node):
  ```bash
  npm install -g @higgsfield/cli
  higgsfield auth login
  higgsfield model list --video
  ```

Update the `Higgsfield:` line in settings.md to `connected (MCP)` or `connected (CLI)`.

## Step 6: Brand template

Run the `brand-template` skill now. Every skill that writes captions, scripts or on-screen text reads it.

## Step 6b: Sound effects

Check `~/.claude/video-kit/sfx/catalog.json` exists. If not, the kit wasn't installed with the install prompt: ask the person to drag the kit folder in, then copy `sounds/library/*` into `~/.claude/video-kit/sfx/`. Offer to play the preview: `open "<kit>/sounds/PREVIEW_all_sounds.m4a"` on Mac, `explorer.exe "<kit>\sounds\PREVIEW_all_sounds.m4a"` on Windows.

## Step 7: Test render (free)

```bash
cd "<projects folder>" && ffmpeg -y -f lavfi -i testsrc2=size=1080x1920:rate=30 -f lavfi -i sine=frequency=440 -t 3 -c:v libx264 -pix_fmt yuv420p -c:a aac -shortest kit_test.mp4
```

Then open it: `open kit_test.mp4` on Mac, `explorer.exe kit_test.mp4` on Windows.

## Step 8: Report

Finish with a short checklist of what is ready (✓) and what was skipped. Then suggest a first job that fits what they set up:
- With ElevenLabs: "Record a 2-minute voice note about your week and say: make a video from this voice note."
- With footage only: "Put 5 clips in your footage folder and say: edit these into a 20 second TikTok."
- With Higgsfield: "Say: make a mirror-selfie TikTok Shop video for <product link>."

## Common problems

| Problem | Fix |
|---|---|
| Mac: "command not found: brew" after installing | Run the two `eval` lines Homebrew printed at the end, or open a new Terminal window |
| Windows: "not recognized" / "command not found" right after a winget install | Close and reopen the Claude app (new windows pick up new programs). Still missing: restart the PC |
| Windows: `python3` not found, or it opens the Microsoft Store | Use `python` or `py` instead, and write it in settings.md. Optionally turn off the "python3" App execution alias in Windows Settings |
| Windows: Claude runs PowerShell, not bash | Install Git for Windows (`winget install --id Git.Git -e`) and start a new session |
| Skills don't appear in Claude | They must be in `~/.claude/skills/<name>/SKILL.md` (on Windows that's `C:\Users\<you>\.claude\skills\`). Start a NEW session after installing; skills load when a session starts |
| ElevenLabs "401" or "invalid key" | Key pasted with a space or quotes. The line must be exactly `ELEVENLABS_API_KEY=sk_...` |
| Higgsfield "not authenticated" | `higgsfield auth login` again, or reconnect the connector in Claude settings |
| Video is washed out (iPhone HDR) | The editing skills convert HDR footage. Update ffmpeg: `brew upgrade ffmpeg` on Mac, `winget upgrade Gyan.FFmpeg` on Windows |
| No browser found for overlays | Mac: install Google Chrome into /Applications. Windows: Edge is used automatically; or install Chrome |
