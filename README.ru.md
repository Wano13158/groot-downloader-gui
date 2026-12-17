# Groot Downloader GUI (Windows & Linux)

> **[🇬🇧 English](README.md)** · **[🇺🇦 Українська](README.uk.md)**

Минималистичное десктопное приложение с иконкой в системном трее для поиска и скачивания видео (`360p`–`4K`) и аудио (`MP3 320k`, `256k AAC/M4A`, `Opus`) с YouTube, YouTube Music, SoundCloud, TikTok, Instagram и др.

> Отдельный проект от Telegram-бота [`tg-media-downloader`](https://github.com/Wano13158/tg-media-downloader).

## Возможности
- **Установщики для Windows и Linux** (ярлык в меню приложений / Пуск, иконка и сворачивание в трей).
- **Раздельный поиск:** режим «Видео» ищет видео (YouTube / Shorts), режим «Аудио» — параллельно по YouTube, YT Music и SoundCloud.
- **Поддержка YouTube Premium:** подтягивает cookies из браузера (`Firefox`, `Chrome`, `Edge`, `Brave` и др.) для 256k AAC и закрытых видео.
- **Кастомизация:** живая смена языка (`Русский`, `Українська`, `English`), 4 акцентные темы, кастомный закруглённый UI, очередь загрузок и сворачиваемые логи.

## Установка

### Windows
Скачай **`GrootDownloader-Setup-v*.exe`** из раздела **[Releases](https://github.com/Wano13158/groot-downloader-gui/releases)** и запусти обычный установщик.

### Linux (одной командой)
```bash
curl -fsSL https://raw.githubusercontent.com/Wano13158/groot-downloader-gui/main/packaging/linux/install.sh | bash
```
Либо скачай архив `groot-downloader-linux-v*.tar.gz` из **[Releases](https://github.com/Wano13158/groot-downloader-gui/releases)**, распакуй и запусти `./install.sh`.

Удаление на Linux:
```bash
curl -fsSL https://raw.githubusercontent.com/Wano13158/groot-downloader-gui/main/packaging/linux/uninstall.sh | bash
```
*(Для работы нужен `ffmpeg` в PATH.)*
