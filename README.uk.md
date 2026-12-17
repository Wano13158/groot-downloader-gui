# Groot Downloader GUI (Windows & Linux)

> **[🇬🇧 English](README.md)** · **[Русская версия](README.ru.md)**

Мінімалістичний десктопний застосунок з іконкою в системному треї для пошуку та завантаження відео (`360p`–`4K`) і аудіо (`MP3 320k`, `256k AAC/M4A`, `Opus`) з YouTube, YouTube Music, SoundCloud, TikTok, Instagram тощо.

> Окремий проєкт від Telegram-бота [`tg-media-downloader`](https://github.com/Wano13158/tg-media-downloader).

## Можливості
- **Інсталятори для Windows і Linux** (ярлик у меню програм / Пуск, робота в системному треї).
- **Розумний пошук:** у режимі «Відео» шукає відео (YouTube / Shorts), у режимі «Аудіо» — одразу по YouTube, YT Music та SoundCloud.
- **Підтримка YouTube Premium:** підхоплює cookies із браузера (`Firefox`, `Chrome`, `Edge`, `Brave` тощо) для 256k AAC та приватних відео.
- **Кастомізація:** жива зміна мови (`Українська`, `English`, `Русский`), 4 акцентні теми, закруглений UI, черга завантажень і згортані логи.

## Встановлення

### Windows
Завантаж **`GrootDownloader-Setup-v*.exe`** зі сторінки **[Releases](https://github.com/Wano13158/groot-downloader-gui/releases)** і запусти звичайний майстер встановлення.

### Linux (однією командою)
```bash
curl -fsSL https://raw.githubusercontent.com/Wano13158/groot-downloader-gui/main/packaging/linux/install.sh | bash
```
Або завантаж `groot-downloader-linux-v*.tar.gz` із **[Releases](https://github.com/Wano13158/groot-downloader-gui/releases)**, розпакуй та запусти `./install.sh`.

Видалення на Linux:
```bash
curl -fsSL https://raw.githubusercontent.com/Wano13158/groot-downloader-gui/main/packaging/linux/uninstall.sh | bash
```
*(Для об'єднання відео/аудіо потрібен `ffmpeg` у PATH.)*
