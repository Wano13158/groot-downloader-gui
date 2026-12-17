# 🌳 Groot Downloader GUI (Windows & Linux)

> **[🇬🇧 English](README.md)** · **[🇺🇦 Українська](README.uk.md)**

Десктопное приложение с иконкой в системном трее (статус-баре) для скачивания видео, аудио и поиска музыки (YouTube / SoundCloud) через графический интерфейс.

> Отдельный проект от Telegram-бота [`tg-media-downloader`](https://github.com/Wano13158/tg-media-downloader).

## ✨ Возможности
- Работает на **Windows** и **Linux** (сворачивается в системный трей / статус-бар при закрытии окна).
- Скачивание видео (`Best MP4`, `720p MP4`) и аудио (`MP3` с обложкой и метаданными).
- Поиск и скачивание музыки по названию с **YouTube** и **SoundCloud**.
- Выбор папки сохранения и живой лог загрузки.

## 🚀 Запуск из исходников
```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python3 app.py
```
*(Для работы нужен `ffmpeg` в PATH.)*

## 📦 Сборка `.exe` (Windows) и бинарника (Linux)
- **Windows:** запусти `build_windows.bat` → `dist\GrootDownloader.exe`
- **Linux:** запусти `bash build_linux.sh` → `dist/groot-downloader`
- Либо скачай готовые сборки в разделе **Releases** / **Actions** на GitHub.
