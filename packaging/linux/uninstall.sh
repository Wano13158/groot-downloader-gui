#!/usr/bin/env bash
set -euo pipefail

rm -f \
  "$HOME/.local/bin/groot-downloader" \
  "$HOME/.local/share/applications/groot-downloader.desktop" \
  "$HOME/.local/share/icons/hicolor/scalable/apps/groot-downloader.svg" \
  "$HOME/.config/autostart/groot-downloader.desktop"

if command -v update-desktop-database >/dev/null 2>&1; then
  update-desktop-database "$HOME/.local/share/applications" >/dev/null 2>&1 || true
fi

echo "Groot Downloader has been uninstalled."
