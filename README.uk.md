# 🌳 Groot Downloader GUI (Windows & Linux)

> **[🇬🇧 English](README.md)** · **[Русская версия](README.ru.md)**

Десктопний застосунок з іконкою в системному треї (статус-барі) для завантаження відео, аудіо та пошуку музики (YouTube / SoundCloud) через графічний інтерфейс.

> Окремий проєкт від Telegram-бота [`tg-media-downloader`](https://github.com/Wano13158/tg-media-downloader).

## ✨ Можливості
- Працює на **Windows** та **Linux** (згортається в системний трей / статус-бар при закритті вікна).
- Завантаження відео (`Best MP4`, `720p MP4`) та аудіо (`MP3` з обкладинкою і метаданими).
- Пошук та завантаження музики за назвою з **YouTube** і **SoundCloud**.
- Вибір папки збереження та живий лог завантаження.

## 🚀 Запуск із вихідного коду
```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python3 app.py
```
*(Для роботи потрібен `ffmpeg` у PATH.)*

## 📦 Збірка `.exe` (Windows) та бінарника (Linux)
- **Windows:** запусти `build_windows.bat` → `dist\GrootDownloader.exe`
- **Linux:** запусти `bash build_linux.sh` → `dist/groot-downloader`
- Або завантаж готові збірки у розділі **Releases** / **Actions** на GitHub.
