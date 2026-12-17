# Groot Downloader GUI (Windows & Linux)

> **[🇺🇦 Українська версія (Ukrainian)](README.uk.md)** · **[Русская версия (Russian)](README.ru.md)**

Minimalist desktop application with a system tray icon for searching and downloading videos (`360p` to `4K`) and audio (`MP3 320k`, `256k AAC/M4A`, `Opus`) from YouTube, YouTube Music, SoundCloud, TikTok, Instagram, and more.

> Separate project from the Telegram bot [`tg-media-downloader`](https://github.com/Wano13158/tg-media-downloader).

## Features
- **Windows & Linux** desktop installers (Start Menu / app launcher shortcut, system tray integration).
- **Unified Search:** Video mode searches YouTube / Shorts; Audio mode searches YouTube, YT Music, and SoundCloud simultaneously.
- **YouTube Premium Support:** Pulls cookies directly from your browser (`Firefox`, `Chrome`, `Chromium`, `Edge`, `Brave`, `Opera`) for 256k AAC audio and restricted videos.
- **Customization:** Live language switch (`English`, `Українська`, `Русский`), 4 accent themes, custom rounded UI controls, sequential download queue, and collapsible logs.

## Install

### Windows
Download **`GrootDownloader-Setup-v*.exe`** from **[Releases](https://github.com/Wano13158/groot-downloader-gui/releases)** and run the installer.

### Linux (one command)
```bash
curl -fsSL https://raw.githubusercontent.com/Wano13158/groot-downloader-gui/main/packaging/linux/install.sh | bash
```
Or download `groot-downloader-linux-v*.tar.gz` from **[Releases](https://github.com/Wano13158/groot-downloader-gui/releases)**, extract it, and run `./install.sh`.

To uninstall on Linux:
```bash
curl -fsSL https://raw.githubusercontent.com/Wano13158/groot-downloader-gui/main/packaging/linux/uninstall.sh | bash
```
*(Requires `ffmpeg` in PATH; `node` or `deno` is recommended for YouTube JS challenges.)*

## Run from source
```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python3 app.py
```
