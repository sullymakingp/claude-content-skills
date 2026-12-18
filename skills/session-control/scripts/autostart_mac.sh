#!/bin/bash
# Start Session Control automatically when you log in to your Mac, and keep it running.
#   bash autostart_mac.sh install     turn it on (and start it now)
#   bash autostart_mac.sh remove      turn it off
set -e
LABEL="com.session-control.dashboard"
PLIST="$HOME/Library/LaunchAgents/$LABEL.plist"
APP="$(cd "$(dirname "$0")/../app" && pwd)"
PY="$(command -v python3 || true)"

case "$1" in
  install)
    [ -n "$PY" ] || { echo "python3 not found. Install it first (run: xcode-select --install)."; exit 1; }
    mkdir -p "$HOME/Library/LaunchAgents" "$HOME/.session-control"
    cat > "$PLIST" <<EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>Label</key><string>$LABEL</string>
  <key>ProgramArguments</key><array><string>$PY</string><string>$APP/server.py</string></array>
  <key>RunAtLoad</key><true/>
  <key>KeepAlive</key><true/>
  <key>StandardOutPath</key><string>$HOME/.session-control/server.log</string>
  <key>StandardErrorPath</key><string>$HOME/.session-control/server.log</string>
</dict></plist>
EOF
    launchctl bootout "gui/$(id -u)/$LABEL" 2>/dev/null || true
    launchctl bootstrap "gui/$(id -u)" "$PLIST"
    echo "On. Session Control starts when you log in: http://127.0.0.1:8765"
    ;;
  remove)
    launchctl bootout "gui/$(id -u)/$LABEL" 2>/dev/null || true
    rm -f "$PLIST"
    echo "Off. Session Control no longer starts by itself."
    ;;
  *) echo "Usage: bash autostart_mac.sh install|remove"; exit 1 ;;
esac
