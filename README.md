# 🌳 Groot Downloader GUI (Windows & Linux)

> **[🇺🇦 Українська версія (Ukrainian)](README.uk.md)** · **[Русская версия (Russian)](README.ru.md)**

Desktop application with a system tray (status bar) icon for downloading videos, audio, and searching music (YouTube / SoundCloud) via a graphical interface.

> Separate project from the Telegram bot [`tg-media-downloader`](https://github.com/Wano13158/tg-media-downloader).

## ✨ Features
- Runs on **Windows** and **Linux** (minimizes to the system tray / status bar when closing the window).
- Downloads video (`Best MP4`, `720p MP4`) and audio (`MP3` with embedded cover art and metadata).
- Searches and downloads music by title from **YouTube** and **SoundCloud**.
- Custom download folder selection and live download log.

## 🚀 Run from source
```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python3 app.py
```
*(Requires `ffmpeg` in PATH.)*

## 📦 Build `.exe` (Windows) & Linux binary
- **Windows:** run `build_windows.bat` → `dist\GrootDownloader.exe`
- **Linux:** run `bash build_linux.sh` → `dist/groot-downloader`
- Or download prebuilt binaries from **Releases** / **Actions** on GitHub.
