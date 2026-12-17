#!/usr/bin/env bash
set -euo pipefail

APP_ID="groot-downloader"
APP_NAME="Groot Downloader"
BIN_DIR="$HOME/.local/bin"
APP_DIR="$HOME/.local/share/applications"
ICON_DIR="$HOME/.local/share/icons/hicolor/scalable/apps"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

mkdir -p "$BIN_DIR" "$APP_DIR" "$ICON_DIR"

# Find local binary next to install.sh, in ./dist, or download latest release from GitHub
SRC_BIN=""
for cand in \
  "$SCRIPT_DIR/groot-downloader" \
  "$SCRIPT_DIR"/groot-downloader-v* \
  "$SCRIPT_DIR/../../dist/groot-downloader" \
  "$SCRIPT_DIR"/../../dist/groot-downloader-v*; do
  if [[ -f "$cand" && "$cand" != *.spec ]]; then
    SRC_BIN="$cand"
  fi
done

if [[ -z "$SRC_BIN" ]]; then
  echo "Downloading latest Groot Downloader release from GitHub..."
  TMP_BIN="$(mktemp)"
  LATEST_URL="$(curl -fsSL https://api.github.com/repos/Wano13158/groot-downloader-gui/releases/latest \
    | grep -oE 'https://github\.com/Wano13158/groot-downloader-gui/releases/download/[^"]+groot-downloader[^"]*' \
    | grep -v '\.tar\.gz$' \
    | head -n 1 || true)"
  if [[ -z "$LATEST_URL" ]]; then
    echo "Error: Could not locate release binary URL." >&2
    exit 1
  fi
  curl -fL --progress-bar "$LATEST_URL" -o "$TMP_BIN"
  SRC_BIN="$TMP_BIN"
fi

install -m 755 "$SRC_BIN" "$BIN_DIR/$APP_ID"
[[ -n "${TMP_BIN:-}" ]] && rm -f "$TMP_BIN"

if [[ -f "$SCRIPT_DIR/groot-downloader.svg" ]]; then
  install -m 644 "$SCRIPT_DIR/groot-downloader.svg" "$ICON_DIR/$APP_ID.svg"
elif [[ -f "$SCRIPT_DIR/../groot-downloader.svg" ]]; then
  install -m 644 "$SCRIPT_DIR/../groot-downloader.svg" "$ICON_DIR/$APP_ID.svg"
fi

cat > "$APP_DIR/$APP_ID.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=$APP_NAME
Comment=Minimalist media & audio downloader for YouTube and SoundCloud
Exec=$BIN_DIR/$APP_ID
Icon=$APP_ID
Terminal=false
Categories=AudioVideo;Network;Utility;
StartupNotify=false
EOF

if command -v update-desktop-database >/dev/null 2>&1; then
  update-desktop-database "$APP_DIR" >/dev/null 2>&1 || true
fi

if ! command -v ffmpeg >/dev/null 2>&1; then
  echo "Note: ffmpeg is not found in PATH. Install it (e.g. sudo pacman -S ffmpeg / sudo apt install ffmpeg) for MP3/M4A merging."
fi

echo "Installed $APP_NAME:"
echo "  Binary:  $BIN_DIR/$APP_ID"
echo "  Desktop: $APP_DIR/$APP_ID.desktop"
echo "  Icon:    $ICON_DIR/$APP_ID.svg"
echo "You can now launch '$APP_NAME' from your application menu or run: groot-downloader"
