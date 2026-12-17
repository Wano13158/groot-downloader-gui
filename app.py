#!/usr/bin/env python3
"""Groot Downloader GUI — cross-platform (Windows & Linux) system tray media & music downloader."""
from collections import deque
from concurrent.futures import ThreadPoolExecutor
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path

import yt_dlp

from PyQt6.QtCore import (
    QByteArray,
    QEasingCurve,
    QPoint,
    QPointF,
    QProcess,
    QPropertyAnimation,
    QRectF,
    QSize,
    Qt,
    QThread,
    QTimer,
    QUrl,
    QVariantAnimation,
    pyqtSignal,
)
from PyQt6.QtGui import (
    QAction,
    QColor,
    QDesktopServices,
    QFont,
    QGuiApplication,
    QIcon,
    QKeySequence,
    QPainter,
    QPixmap,
    QShortcut,
)
from PyQt6.QtSvg import QSvgRenderer
from PyQt6.QtWidgets import (
    QApplication,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMenu,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QStackedWidget,
    QSystemTrayIcon,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

APP_VERSION = "1.10.0"
GITHUB_REPO = "Wano13158/groot-downloader-gui"
RELEASES_API_URL = f"https://api.github.com/repos/{GITHUB_REPO}/releases/latest"

PROGRESS_RE = re.compile(r"\[download\]\s+(\d+(?:\.\d+)?)%")
DEST_RE = re.compile(r"\[(?:download|ExtractAudio|Merger)\]\s+(?:Destination:|Merging formats into)\s+(.+)$")
URL_CHECK_RE = re.compile(r"^https?://", re.IGNORECASE)

CONFIG_DIR = Path.home() / ".config" / "groot-downloader"
CONFIG_FILE = CONFIG_DIR / "settings.json"

LANGUAGES = [
    ("Русский", "ru", "RU"),
    ("Українська", "uk", "UK"),
    ("English", "en", "EN"),
]

I18N = {
    "ru": {
        "welcome_title": "Добро пожаловать в Groot Downloader",
        "welcome_sub": "Выберите язык, стиль интерфейса и параметры по умолчанию",
        "lang_title": "Язык интерфейса",
        "lang_sub": "Применяется сразу ко всем элементам",
        "accent_title": "Акцентный цвет",
        "accent_sub": "Кнопка действия, индикатор прогресса и выделение",
        "def_q_title": "Качество видео по умолчанию",
        "def_q_sub": "От 360p и 480p до Full HD и 4K",
        "dir_title": "Папка сохранения",
        "choose": "Выбрать",
        "tray_pref": "Сворачивать в системный трей при закрытии",
        "meta_pref": "Вшивать обложку и теги в аудиофайлы",
        "start_btn": "Начать работу",
        "input_ph": "Вставьте ссылку (YouTube, TikTok...) или введите название для поиска",
        "paste_tip": "Вставить из буфера обмена (Ctrl+V)",
        "download": "Скачать",
        "search": "Найти",
        "video": "Видео",
        "audio": "Аудио",
        "dir_tip": "Папка сохранения: {dir}",
        "tab_results": "Результаты",
        "tab_results_n": "Результаты ({n})",
        "tab_queue": "Очередь загрузок",
        "tab_queue_n": "Очередь ({n})",
        "filter_all": "Все",
        "clear_done": "Очистить завершённые",
        "empty_title": "Готов к работе",
        "empty_sub": "Вставьте ссылку для скачивания или введите название для поиска",
        "searching": "Поиск «{q}» на {where}...",
        "not_found": "По запросу «{q}» ничего не найдено",
        "queued": "В очереди",
        "open_folder": "Открыть папку",
        "prep": "Подготовка",
        "dl_pct": "Загрузка {pct}%",
        "processing": "Обработка",
        "saved": "Сохранено",
        "err_code": "Ошибка (код {rc})",
        "err_generic": "Ошибка: {err}",
        "tray_hint_on": "Сворачивается в системный трей",
        "tray_hint_off": "Закрытие завершает приложение",
        "prefs": "Настройки",
        "back_dl": "К загрузкам",
        "logs": "Логи",
        "tray_open": "Открыть окно",
        "tray_paste": "Скачать из буфера",
        "tray_quit": "Выход",
        "tray_hidden": "Приложение свёрнуто в трей",
        "dlg_dir": "Папка для сохранений",
        "q_best": "Лучшее качество",
        "q_low": "Низкое",
        "q_mp3": "MP3 высокого качества",
        "q_m4a": "AAC (YouTube Premium)",
        "q_opus": "Оригинал потока",
        "cookies_title": "YouTube Premium через браузер",
        "cookies_sub": "Доступ к 256k аудио, 1080p Premium и закрытым видео",
        "cookies_off": "Выключено",
        "upd_title": "Обновления (v{ver})",
        "upd_sub_idle": "Проверка новых релизов на GitHub",
        "upd_sub_avail": "Доступна новая версия {tag}",
        "upd_sub_latest": "Установлена актуальная версия ({tag})",
        "upd_sub_dl": "Загрузка обновления: {pct}%",
        "upd_sub_err": "Не удалось проверить обновления",
        "upd_check": "Проверить",
        "upd_checking": "Проверка...",
        "upd_install": "Обновить до {tag}",
        "upd_installing": "Установка...",
        "upd_pill": "Обновить {tag}",
        "upd_source_hint": "Открыта страница релиза",
        "theme_indigo": "Индиго",
        "theme_emerald": "Изумруд",
        "theme_amber": "Янтарь",
        "theme_mono": "Графит",
    },
    "uk": {
        "welcome_title": "Ласкаво просимо до Groot Downloader",
        "welcome_sub": "Оберіть мову, стиль інтерфейсу та параметри за замовчуванням",
        "lang_title": "Мова інтерфейсу",
        "lang_sub": "Застосовується одразу до всіх елементів",
        "accent_title": "Акцентний колір",
        "accent_sub": "Кнопка дії, індикатор прогресу та виділення",
        "def_q_title": "Якість відео за замовчуванням",
        "def_q_sub": "Від 360p і 480p до Full HD та 4K",
        "dir_title": "Папка збереження",
        "choose": "Обрати",
        "tray_pref": "Згортати в системний трей при закритті",
        "meta_pref": "Вшивати обкладинку та теги в аудіофайли",
        "start_btn": "Почати роботу",
        "input_ph": "Вставте посилання (YouTube, TikTok...) або введіть назву для пошуку",
        "paste_tip": "Вставити з буфера обміну (Ctrl+V)",
        "download": "Завантажити",
        "search": "Знайти",
        "video": "Відео",
        "audio": "Аудіо",
        "dir_tip": "Папка збереження: {dir}",
        "tab_results": "Результати",
        "tab_results_n": "Результати ({n})",
        "tab_queue": "Черга завантажень",
        "tab_queue_n": "Черга ({n})",
        "filter_all": "Усі",
        "clear_done": "Очистити завершені",
        "empty_title": "Готовий до роботи",
        "empty_sub": "Вставте посилання для завантаження або введіть назву для пошуку",
        "searching": "Пошук «{q}» на {where}...",
        "not_found": "За запитом «{q}» нічого не знайдено",
        "queued": "У черзі",
        "open_folder": "Відкрити папку",
        "prep": "Підготовка",
        "dl_pct": "Завантаження {pct}%",
        "processing": "Обробка",
        "saved": "Збережено",
        "err_code": "Помилка (код {rc})",
        "err_generic": "Помилка: {err}",
        "tray_hint_on": "Згортається в системний трей",
        "tray_hint_off": "Закриття завершує застосунок",
        "prefs": "Налаштування",
        "back_dl": "До завантажень",
        "logs": "Логи",
        "tray_open": "Відкрити вікно",
        "tray_paste": "Завантажити з буфера",
        "tray_quit": "Вихід",
        "tray_hidden": "Застосунок згорнуто в трей",
        "dlg_dir": "Папка для збережень",
        "q_best": "Найкраща якість",
        "q_low": "Низька",
        "q_mp3": "MP3 високої якості",
        "q_m4a": "AAC (YouTube Premium)",
        "q_opus": "Оригінал потоку",
        "cookies_title": "YouTube Premium через браузер",
        "cookies_sub": "Доступ до 256k аудіо, 1080p Premium і приватних відео",
        "cookies_off": "Вимкнено",
        "upd_title": "Оновлення (v{ver})",
        "upd_sub_idle": "Перевірка нових релізів на GitHub",
        "upd_sub_avail": "Доступна нова версія {tag}",
        "upd_sub_latest": "Встановлено актуальну версію ({tag})",
        "upd_sub_dl": "Завантаження оновлення: {pct}%",
        "upd_sub_err": "Не вдалося перевірити оновлення",
        "upd_check": "Перевірити",
        "upd_checking": "Перевірка...",
        "upd_install": "Оновити до {tag}",
        "upd_installing": "Встановлення...",
        "upd_pill": "Оновити {tag}",
        "upd_source_hint": "Відкрито сторінку релізу",
        "theme_indigo": "Індиго",
        "theme_emerald": "Смарагд",
        "theme_amber": "Бурштин",
        "theme_mono": "Графіт",
    },
    "en": {
        "welcome_title": "Welcome to Groot Downloader",
        "welcome_sub": "Choose your language, accent style, and default presets",
        "lang_title": "Interface language",
        "lang_sub": "Updates all labels immediately",
        "accent_title": "Accent color",
        "accent_sub": "Primary button, progress track, and active highlight",
        "def_q_title": "Default video quality",
        "def_q_sub": "From 360p and 480p up to Full HD and 4K",
        "dir_title": "Download folder",
        "choose": "Browse",
        "tray_pref": "Minimize to system tray on close",
        "meta_pref": "Embed cover art and metadata into audio",
        "start_btn": "Get started",
        "input_ph": "Paste a link (YouTube, TikTok...) or type a search query",
        "paste_tip": "Paste from clipboard (Ctrl+V)",
        "download": "Download",
        "search": "Search",
        "video": "Video",
        "audio": "Audio",
        "dir_tip": "Save folder: {dir}",
        "tab_results": "Results",
        "tab_results_n": "Results ({n})",
        "tab_queue": "Download queue",
        "tab_queue_n": "Queue ({n})",
        "filter_all": "All",
        "clear_done": "Clear completed",
        "empty_title": "Ready",
        "empty_sub": "Paste a URL to download or type a title to search",
        "searching": "Searching “{q}” on {where}...",
        "not_found": "No results found for “{q}”",
        "queued": "Queued",
        "open_folder": "Open folder",
        "prep": "Preparing",
        "dl_pct": "Downloading {pct}%",
        "processing": "Processing",
        "saved": "Saved",
        "err_code": "Failed (code {rc})",
        "err_generic": "Error: {err}",
        "tray_hint_on": "Minimizes to system tray",
        "tray_hint_off": "Closing exits application",
        "prefs": "Settings",
        "back_dl": "Downloads",
        "logs": "Logs",
        "tray_open": "Open window",
        "tray_paste": "Download from clipboard",
        "tray_quit": "Quit",
        "tray_hidden": "Minimized to tray",
        "dlg_dir": "Choose download folder",
        "q_best": "Best quality",
        "q_low": "Low quality",
        "q_mp3": "High quality MP3",
        "q_m4a": "AAC (YouTube Premium)",
        "q_opus": "Original stream",
        "cookies_title": "YouTube Premium via browser",
        "cookies_sub": "Unlocks 256k audio, 1080p Premium, and restricted videos",
        "cookies_off": "Disabled",
        "upd_title": "Updates (v{ver})",
        "upd_sub_idle": "Check for new releases on GitHub",
        "upd_sub_avail": "New version available: {tag}",
        "upd_sub_latest": "Up to date ({tag})",
        "upd_sub_dl": "Downloading update: {pct}%",
        "upd_sub_err": "Failed to check updates",
        "upd_check": "Check",
        "upd_checking": "Checking...",
        "upd_install": "Update to {tag}",
        "upd_installing": "Installing...",
        "upd_pill": "Update {tag}",
        "upd_source_hint": "Opened release page",
        "theme_indigo": "Indigo",
        "theme_emerald": "Emerald",
        "theme_amber": "Amber",
        "theme_mono": "Graphite",
    },
}


def get_video_qualities(lang: str) -> list[tuple[str, str, str]]:
    s = I18N.get(lang, I18N["ru"])
    return [
        (s["q_best"], "best", "Best MP4"),
        ("4K Ultra HD", "2160", "2160p"),
        ("2K Quad HD", "1440", "1440p"),
        ("Full HD", "1080", "1080p"),
        ("HD Ready", "720", "720p"),
        ("Standard", "480", "480p"),
        (s["q_low"], "360", "360p"),
    ]


def get_audio_qualities(lang: str) -> list[tuple[str, str, str]]:
    s = I18N.get(lang, I18N["ru"])
    return [
        (s["q_mp3"], "mp3", "MP3 320k"),
        (s["q_m4a"], "m4a", "256k M4A"),
        (s["q_opus"], "opus", "Opus"),
    ]


def get_browser_choices(lang: str) -> list[tuple[str, str, str]]:
    s = I18N.get(lang, I18N["ru"])
    return [
        (s["cookies_off"], "none", ""),
        ("Firefox", "firefox", "Cookies"),
        ("Google Chrome", "chrome", "Cookies"),
        ("Chromium", "chromium", "Cookies"),
        ("Microsoft Edge", "edge", "Cookies"),
        ("Brave", "brave", "Cookies"),
        ("Opera", "opera", "Cookies"),
    ]


ACCENT_THEMES = {
    "indigo": {
        "name": "Индиго",
        "accent": "#5E6AD2",
        "hover": "#6E79E0",
        "pressed": "#4B56C0",
        "ink": "#FFFFFF",
    },
    "emerald": {
        "name": "Изумруд",
        "accent": "#2EA043",
        "hover": "#3FB950",
        "pressed": "#238636",
        "ink": "#FFFFFF",
    },
    "amber": {
        "name": "Янтарь",
        "accent": "#D97706",
        "hover": "#F59E0B",
        "pressed": "#B45309",
        "ink": "#FFFFFF",
    },
    "mono": {
        "name": "Графит",
        "accent": "#E4E4E7",
        "hover": "#FFFFFF",
        "pressed": "#D4D4D8",
        "ink": "#131417",
    },
}

VIDEO_QUALITIES = [
    ("Лучшее качество", "best", "Best MP4"),
    ("4K Ultra HD", "2160", "2160p"),
    ("2K Quad HD", "1440", "1440p"),
    ("Full HD", "1080", "1080p"),
    ("HD Ready", "720", "720p"),
    ("Standard", "480", "480p"),
    ("Низкое", "360", "360p"),
]

AUDIO_QUALITIES = [
    ("MP3 высокого качества", "mp3", "MP3 320k"),
    ("FLAC без потерь", "flac", "FLAC"),
    ("Оригинал потока", "opus", "Opus/M4A"),
]

# Unified 1.75px stroke monochrome SVG icon set
ICONS_SVG = {
    "download": (
        '<svg viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="1.75" '
        'stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M12 3v12"/><path d="m7 10 5 5 5-5"/><path d="M5 20h14"/></svg>'
    ),
    "search": (
        '<svg viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="1.75" '
        'stroke-linecap="round" stroke-linejoin="round">'
        '<circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg>'
    ),
    "video": (
        '<svg viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="1.75" '
        'stroke-linecap="round" stroke-linejoin="round">'
        '<rect x="2" y="5" width="15" height="14" rx="2.5"/><path d="m17 10 5-3v10l-5-3Z"/></svg>'
    ),
    "audio": (
        '<svg viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="1.75" '
        'stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M9 18V5l12-2v13"/><circle cx="6" cy="18" r="3"/><circle cx="18" cy="16" r="3"/></svg>'
    ),
    "folder": (
        '<svg viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="1.75" '
        'stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M3 7v11a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2V9a2 2 0 0 0-2-2h-7l-2-2H5a2 2 0 0 0-2 2Z"/></svg>'
    ),
    "paste": (
        '<svg viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="1.75" '
        'stroke-linecap="round" stroke-linejoin="round">'
        '<rect x="8" y="2" width="8" height="4" rx="1"/>'
        '<path d="M16 4h2a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h2"/></svg>'
    ),
    "terminal": (
        '<svg viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="1.75" '
        'stroke-linecap="round" stroke-linejoin="round">'
        '<polyline points="4 17 10 11 4 5"/><line x1="12" y1="19" x2="20" y2="19"/></svg>'
    ),
    "chevron": (
        '<svg viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="1.75" '
        'stroke-linecap="round" stroke-linejoin="round">'
        '<path d="m6 9 6 6 6-6"/></svg>'
    ),
    "check": (
        '<svg viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="2.2" '
        'stroke-linecap="round" stroke-linejoin="round">'
        '<polyline points="20 6 9 17 4 12"/></svg>'
    ),
    "sliders": (
        '<svg viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="1.75" '
        'stroke-linecap="round" stroke-linejoin="round">'
        '<line x1="4" y1="21" x2="4" y2="14"/><line x1="4" y1="10" x2="4" y2="3"/>'
        '<line x1="12" y1="21" x2="12" y2="12"/><line x1="12" y1="8" x2="12" y2="3"/>'
        '<line x1="20" y1="21" x2="20" y2="16"/><line x1="20" y1="12" x2="20" y2="3"/>'
        '<line x1="2" y1="14" x2="6" y2="14"/><line x1="10" y1="8" x2="14" y2="8"/>'
        '<line x1="18" y1="16" x2="22" y2="16"/></svg>'
    ),
        "arrow-right": (
        '<svg viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="1.9" '
        'stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M5 12h14"/><path d="m12 5 7 7-7 7"/></svg>'
    ),
    "refresh": (
        '<svg viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="1.75" '
        'stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M3 12a9 9 0 0 1 15-6.7L21 8"/><path d="M21 3v5h-5"/>'
        '<path d="M21 12a9 9 0 0 1-15 6.7L3 16"/><path d="M3 21v-5h5"/></svg>'
    ),
}


def render_svg_icon(name: str, color: str = "#F2F3F5", size: int = 16) -> QIcon:
    svg_tpl = ICONS_SVG.get(name, "")
    if not svg_tpl:
        return QIcon()
    svg_bytes = QByteArray(svg_tpl.format(color=color).encode("utf-8"))
    renderer = QSvgRenderer(svg_bytes)
    scale = 2
    pm = QPixmap(size * scale, size * scale)
    pm.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pm)
    renderer.render(painter)
    painter.end()
    pm.setDevicePixelRatio(scale)
    return QIcon(pm)


def _supports_window_opacity() -> bool:
    plat = (QGuiApplication.platformName() or "").lower()
    return "wayland" not in plat and "offscreen" not in plat


def make_tray_icon(accent_hex: str = "#5E6AD2", ink_hex: str = "#FFFFFF") -> QIcon:
    pm = QPixmap(64, 64)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setBrush(QColor(accent_hex))
    p.setPen(Qt.PenStyle.NoPen)
    p.drawRoundedRect(6, 6, 52, 52, 14, 14)
    svg_bytes = QByteArray(ICONS_SVG["download"].format(color=ink_hex).encode("utf-8"))
    QSvgRenderer(svg_bytes).render(p, QRectF(16, 16, 32, 32))
    p.end()
    return QIcon(pm)


def fmt_duration(sec) -> str:
    try:
        total = int(float(sec or 0))
    except Exception:
        return ""
    if total <= 0:
        return ""
    h, rem = divmod(total, 3600)
    m, s = divmod(rem, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m:02d}:{s:02d}"


def load_settings() -> dict:
    defaults = {
        "onboarded": False,
        "lang": "ru",
        "theme": "indigo",
        "out_dir": str(Path.home() / "Downloads" / "GrootDownloader"),
        "default_quality": "1080",
        "browser_cookies": "none",
        "minimize_to_tray": True,
        "embed_metadata": True,
    }
    try:
        if CONFIG_FILE.is_file():
            data = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                defaults.update(data)
    except Exception:
        pass
    if defaults.get("theme") not in ACCENT_THEMES:
        defaults["theme"] = "indigo"
    if defaults.get("lang") not in I18N:
        defaults["lang"] = "ru"
    return defaults


def save_settings(cfg: dict) -> None:
    try:
        CONFIG_DIR.mkdir(parents=True, exist_ok=True)
        CONFIG_FILE.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")
    except Exception:
        pass


class AnimatedSwitch(QWidget):
    """Smooth toggle switch with animated thumb."""

    toggled = pyqtSignal(bool)

    def __init__(self, checked: bool = True, accent: str = "#5E6AD2", parent=None):
        super().__init__(parent)
        self._checked = checked
        self._accent = accent
        self._pos = 1.0 if checked else 0.0
        self.setFixedSize(40, 22)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        self._anim = QVariantAnimation(self)
        self._anim.setDuration(160)
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._anim.valueChanged.connect(self._on_val)

    def set_lang(self, open_text: str, saved_text: str) -> None:
        self.open_btn.setText(open_text)
        if self.finished and self._ok:
            self.status_lbl.setText(saved_text)

    def set_accent(self, accent: str) -> None:
        self._accent = accent
        self.update()

    def set_checked(self, val: bool, animate: bool = True) -> None:
        if val == self._checked:
            return
        self._checked = val
        self._anim.stop()
        if animate:
            self._anim.setStartValue(self._pos)
            self._anim.setEndValue(1.0 if val else 0.0)
            self._anim.start()
        else:
            self._pos = 1.0 if val else 0.0
            self.update()
        self.toggled.emit(val)

    def _on_val(self, v) -> None:
        self._pos = float(v)
        self.update()

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self.set_checked(not self._checked, animate=True)

    def paintEvent(self, _event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        track_color = QColor(self._accent) if self._checked else QColor("#252830")
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(track_color)
        p.drawRoundedRect(QRectF(0, 0, self.width(), self.height()), 11, 11)

        thumb_d = 16.0
        thumb_x = 3.0 + self._pos * (self.width() - thumb_d - 6.0)
        thumb_color = QColor("#131417") if (self._checked and self._accent.upper() == "#E4E4E7") else QColor("#FFFFFF")
        p.setBrush(thumb_color)
        p.drawEllipse(QRectF(thumb_x, 3.0, thumb_d, thumb_d))
        p.end()


class SegmentedToggle(QWidget):
    """Smooth animated segmented pill switch ([ Видео | Аудио ])."""

    changed = pyqtSignal(int)

    def __init__(self, items: list[tuple[str, str]], parent=None):
        super().__init__(parent)
        self.items = items
        self._index = 0
        self._pill_pos = 0.0
        self._hover_idx = -1
        self.setMouseTracking(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedHeight(32)
        self.setFixedWidth(188)

        self._anim = QVariantAnimation(self)
        self._anim.setDuration(180)
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._anim.valueChanged.connect(self._on_anim_val)

    def current_index(self) -> int:
        return self._index

    def set_items(self, items: list[tuple[str, str]]) -> None:
        self.items = list(items)
        self.update()

    def set_index(self, idx: int, animate: bool = True) -> None:
        if idx == self._index or idx < 0 or idx >= len(self.items):
            return
        self._index = idx
        self._anim.stop()
        if animate:
            self._anim.setStartValue(self._pill_pos)
            self._anim.setEndValue(float(idx))
            self._anim.start()
        else:
            self._pill_pos = float(idx)
            self.update()
        self.changed.emit(idx)

    def _on_anim_val(self, val) -> None:
        self._pill_pos = float(val)
        self.update()

    def mouseMoveEvent(self, event) -> None:
        w = self.width() / max(1, len(self.items))
        idx = int(event.position().x() // w)
        if idx != self._hover_idx:
            self._hover_idx = idx
            self.update()

    def leaveEvent(self, _event) -> None:
        self._hover_idx = -1
        self.update()

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            w = self.width() / max(1, len(self.items))
            idx = max(0, min(len(self.items) - 1, int(event.position().x() // w)))
            self.set_index(idx, animate=True)

    def paintEvent(self, _event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)

        p.setBrush(QColor("#131417"))
        p.setPen(QColor("#2C303A"))
        p.drawRoundedRect(QRectF(0.5, 0.5, self.width() - 1, self.height() - 1), 8, 8)

        n = len(self.items)
        pad = 3.0
        seg_w = (self.width() - pad * 2) / max(1, n)
        seg_h = self.height() - pad * 2

        pill_x = pad + self._pill_pos * seg_w
        p.setBrush(QColor("#252830"))
        p.setPen(QColor("#363B47"))
        p.drawRoundedRect(QRectF(pill_x, pad, seg_w, seg_h), 6, 6)

        font = p.font()
        font.setPointSize(9)
        for i, (icon_name, label) in enumerate(self.items):
            is_active = i == self._index
            is_hover = i == self._hover_idx
            color = "#F2F3F5" if is_active else ("#C4C9D4" if is_hover else "#8F95A3")
            font.setWeight(QFont.Weight.DemiBold if is_active else QFont.Weight.Medium)
            p.setFont(font)
            p.setPen(QColor(color))

            seg_rect = QRectF(pad + i * seg_w, pad, seg_w, seg_h)
            icon_pm = render_svg_icon(icon_name, color=color, size=14).pixmap(QSize(14, 14))
            text_w = p.fontMetrics().horizontalAdvance(label)
            total_w = 20 + text_w
            start_x = seg_rect.x() + (seg_rect.width() - total_w) / 2
            icon_y = seg_rect.y() + (seg_rect.height() - 14) / 2
            p.drawPixmap(QPointF(start_x, icon_y), icon_pm)
            text_rect = QRectF(start_x + 20, seg_rect.y(), text_w + 4, seg_rect.height())
            p.drawText(text_rect, Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, label)
        p.end()


class RoundedSelectPopup(QWidget):
    """Custom frameless rounded floating dropdown menu (replaces native OS rectangular QComboBox popup)."""

    selected = pyqtSignal(int)

    def __init__(
        self,
        items: list[tuple[str, str, str]],
        current_idx: int,
        accent: str,
        anchor_global: QPoint,
        min_width: int = 236,
        parent=None,
    ):
        super().__init__(parent)
        self.setWindowFlags(
            Qt.WindowType.Popup
            | Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.NoDropShadowWindowHint
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, True)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        card = QFrame()
        card.setObjectName("roundedMenuCard")
        card.setStyleSheet("""
            QFrame#roundedMenuCard {
                background-color: #1B1D22;
                border: 1px solid #2C303A;
                border-radius: 12px;
            }
            QPushButton#menuRow {
                background-color: transparent;
                border: none;
                border-radius: 8px;
                padding: 7px 10px;
                text-align: left;
                color: #C4C9D4;
                font-size: 12px;
                font-weight: 500;
            }
            QPushButton#menuRow:hover { background-color: #252830; color: #F2F3F5; }
            QPushButton#menuRow:pressed { background-color: #2E323C; }
            QPushButton#menuRowActive {
                background-color: #252830;
                border: none;
                border-radius: 8px;
                padding: 7px 10px;
                text-align: left;
                color: #F2F3F5;
                font-size: 12px;
                font-weight: 600;
            }
        """)
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(6, 6, 6, 6)
        card_layout.setSpacing(2)

        for idx, (label, _data, badge) in enumerate(items):
            is_cur = idx == current_idx
            btn = QPushButton()
            btn.setObjectName("menuRowActive" if is_cur else "menuRow")
            btn.setCursor(Qt.CursorShape.PointingHandCursor)

            row_l = QHBoxLayout(btn)
            row_l.setContentsMargins(8, 5, 8, 5)
            row_l.setSpacing(8)

            chk = QLabel()
            chk.setFixedSize(14, 14)
            if is_cur:
                chk.setPixmap(render_svg_icon("check", accent, 14).pixmap(QSize(14, 14)))
            row_l.addWidget(chk)

            name_lbl = QLabel(label)
            name_lbl.setStyleSheet(
                f"color: {'#F2F3F5' if is_cur else '#C4C9D4'}; "
                f"font-size: 12px; font-weight: {'600' if is_cur else '500'}; background: transparent;"
            )
            row_l.addWidget(name_lbl, 1)

            if badge:
                tag = QLabel(badge)
                tag.setStyleSheet(
                    "color: #8F95A3; background-color: #131417; border-radius: 4px; "
                    "padding: 2px 6px; font-size: 10px; font-weight: 600;"
                )
                row_l.addWidget(tag)

            btn.setFixedHeight(32)
            btn.clicked.connect(lambda _=False, i=idx: self._pick(i))
            card_layout.addWidget(btn)

        outer.addWidget(card)
        self.setMinimumWidth(min_width)
        self.adjustSize()

        end_pos = QPoint(anchor_global.x(), anchor_global.y() + 6)
        start_pos = QPoint(end_pos.x(), end_pos.y() - 6)
        self.move(start_pos)
        if _supports_window_opacity():
            self.setWindowOpacity(0.0)
            self.show()
            self._anim_op = QPropertyAnimation(self, b"windowOpacity", self)
            self._anim_op.setDuration(140)
            self._anim_op.setStartValue(0.0)
            self._anim_op.setEndValue(1.0)
            self._anim_op.setEasingCurve(QEasingCurve.Type.OutCubic)
            self._anim_op.start()
        else:
            self.show()

        self._anim_pos = QPropertyAnimation(self, b"pos", self)
        self._anim_pos.setDuration(140)
        self._anim_pos.setStartValue(start_pos)
        self._anim_pos.setEndValue(end_pos)
        self._anim_pos.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._anim_pos.start()

    def _pick(self, idx: int) -> None:
        self.selected.emit(idx)
        self.close()


class RoundedSelect(QPushButton):
    """Compact rounded trigger button opening RoundedSelectPopup."""

    changed = pyqtSignal(str)

    def __init__(self, accent: str = "#5E6AD2", parent=None):
        super().__init__(parent)
        self._items: list[tuple[str, str, str]] = []
        self._index = 0
        self._accent = accent
        self._popup: RoundedSelectPopup | None = None
        self.setObjectName("selectBtn")
        self.setFixedHeight(32)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Fixed)
        self.clicked.connect(self._open_popup)

    def set_lang(self, open_text: str, saved_text: str) -> None:
        self.open_btn.setText(open_text)
        if self.finished and self._ok:
            self.status_lbl.setText(saved_text)

    def set_accent(self, accent: str) -> None:
        self._accent = accent

    def set_items(self, items: list[tuple[str, str, str]], select_data: str | None = None) -> None:
        self._items = list(items)
        self._index = 0
        if select_data:
            for i, (_lbl, val, _tag) in enumerate(self._items):
                if val == select_data:
                    self._index = i
                    break
        self._sync_label()

    def current_data(self) -> str:
        if 0 <= self._index < len(self._items):
            return self._items[self._index][1]
        return "best"

    def current_tag(self) -> str:
        if 0 <= self._index < len(self._items):
            return self._items[self._index][2]
        return "Best MP4"

    def _sync_label(self) -> None:
        if 0 <= self._index < len(self._items):
            label, _val, tag = self._items[self._index]
            self.setText(f"{label} ({tag})" if tag and tag not in label else label)
        self.adjustSize()
        self.setMinimumWidth(self.sizeHint().width() + 26)

    def _open_popup(self) -> None:
        if not self._items:
            return
        anchor = self.mapToGlobal(QPoint(0, self.height()))
        self._popup = RoundedSelectPopup(
            self._items,
            self._index,
            self._accent,
            anchor,
            min_width=max(264, self.width()),
        )
        self._popup.selected.connect(self._on_selected)

    def _on_selected(self, idx: int) -> None:
        self._index = idx
        self._sync_label()
        self.changed.emit(self.current_data())

    def paintEvent(self, event) -> None:
        super().paintEvent(event)
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        pm = render_svg_icon("chevron", "#8F95A3", 13).pixmap(QSize(13, 13))
        p.drawPixmap(QPointF(self.width() - 21, (self.height() - 13) / 2), pm)
        p.end()


class AnimatedProgressBar(QProgressBar):
    """Slim 6px progress bar with smooth OutCubic interpolation and crisp rounded track."""

    def __init__(self, accent: str = "#5E6AD2", parent=None):
        super().__init__(parent)
        self._accent = accent
        self.setRange(0, 100)
        self.setValue(0)
        self.setFixedHeight(6)
        self.setTextVisible(False)
        self._anim = QPropertyAnimation(self, b"value", self)
        self._anim.setDuration(180)
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)

    def set_lang(self, open_text: str, saved_text: str) -> None:
        self.open_btn.setText(open_text)
        if self.finished and self._ok:
            self.status_lbl.setText(saved_text)

    def set_accent(self, accent: str) -> None:
        self._accent = accent
        self.update()

    def set_smooth_value(self, target: int) -> None:
        target = max(0, min(100, target))
        if target == self.value():
            return
        self._anim.stop()
        self._anim.setStartValue(self.value())
        self._anim.setEndValue(target)
        self._anim.start()

    def paintEvent(self, _event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        h = float(self.height())
        w = float(self.width())
        r = h / 2.0
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor("#252830"))
        p.drawRoundedRect(QRectF(0, 0, w, h), r, r)
        ratio = self.value() / 100.0
        if ratio > 0:
            fill_w = max(h, w * ratio)
            p.setBrush(QColor(self._accent))
            p.drawRoundedRect(QRectF(0, 0, min(w, fill_w), h), r, r)
        p.end()


def _detect_js_runtimes() -> dict:
    for rt in ("deno", "node", "bun", "qjs", "quickjs"):
        if shutil.which(rt):
            key = "quickjs" if rt == "qjs" else rt
            return {key: {}}
    return {}


def _ytdlp_base_opts(browser_cookies: str = "none") -> dict:
    opts: dict = {
        "quiet": True,
        "no_warnings": False,
        "nocolor": True,
        "remote_components": ["ejs:github"],
    }
    jsr = _detect_js_runtimes()
    if jsr:
        opts["js_runtimes"] = jsr
    if browser_cookies and browser_cookies != "none":
        opts["cookiesfrombrowser"] = (browser_cookies,)
    return opts


class _YtdlpLogger:
    def __init__(self, emit_fn):
        self.emit_fn = emit_fn

    def debug(self, msg: str) -> None:
        if msg and not msg.startswith("[debug] "):
            self.emit_fn(msg)

    def info(self, msg: str) -> None:
        if msg:
            self.emit_fn(msg)

    def warning(self, msg: str) -> None:
        if msg:
            self.emit_fn(f"WARN: {msg}")

    def error(self, msg: str) -> None:
        if msg:
            self.emit_fn(f"ERR: {msg}")


def _run_ytdlp_search(target: str, source_name: str, limit: int = 6) -> list[dict]:
    opts = _ytdlp_base_opts()
    opts.update(
        {
            "extract_flat": "in_playlist",
            "skip_download": True,
            "ignoreerrors": True,
            "playlist_items": f"1:{limit}",
            "logger": _YtdlpLogger(lambda _m: None),
        }
    )
    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(target, download=False)
    except Exception:
        return []

    if not isinstance(info, dict):
        return []
    entries = info.get("entries") or []
    results: list[dict] = []
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        if entry.get("ie_key") == "YoutubeTab":
            continue
        t_url = entry.get("webpage_url") or entry.get("url")
        if not t_url and entry.get("id"):
            t_url = f"https://www.youtube.com/watch?v={entry['id']}"
        if not t_url or not str(t_url).startswith("http"):
            continue
        title = (entry.get("title") or "").strip()
        if not title:
            continue
        uploader = (entry.get("uploader") or entry.get("channel") or entry.get("artist") or "").strip()
        dur_sec = entry.get("duration") or 0
        dur = fmt_duration(dur_sec)
        src = source_name
        if source_name == "YouTube" and (
            "/shorts/" in str(t_url) or (dur_sec and 0 < float(dur_sec) <= 62)
        ):
            src = "Shorts" if target.startswith("ytsearch12:") else source_name
        results.append(
            {
                "title": title,
                "uploader": uploader or source_name,
                "duration": dur,
                "url": str(t_url),
                "source": src,
            }
        )
    return results


class SearchWorker(QThread):
    """Searches video platforms (Video mode) or music platforms (Audio mode) concurrently."""

    results_ready = pyqtSignal(str, list)
    log_signal = pyqtSignal(str)

    def __init__(self, query: str, is_video: bool = True):
        super().__init__()
        self.query = query.strip()
        self.is_video = is_video

    def run(self) -> None:
        if self.is_video:
            self.log_signal.emit(f"> Поиск видео на YouTube: {self.query}")
            tasks = [(f"ytsearch12:{self.query}", "YouTube", 12)]
        else:
            self.log_signal.emit(f"> Поиск аудио (YouTube, YT Music, SoundCloud): {self.query}")
            tasks = [
                (f"ytsearch6:{self.query}", "YouTube", 6),
                (f"https://music.youtube.com/search?q={self.query}", "YT Music", 6),
                (f"scsearch6:{self.query}", "SoundCloud", 6),
            ]

        all_items: list[dict] = []
        seen_urls: set[str] = set()

        with ThreadPoolExecutor(max_workers=len(tasks)) as pool:
            futs = [pool.submit(_run_ytdlp_search, p, s, lim) for p, s, lim in tasks]
            batches = []
            for fut in futs:
                try:
                    batches.append(fut.result())
                except Exception:
                    batches.append([])

        max_len = max((len(b) for b in batches), default=0)
        for i in range(max_len):
            for batch in batches:
                if i < len(batch):
                    item = batch[i]
                    norm_u = item["url"].replace("music.youtube.com/watch?v=", "youtube.com/watch?v=")
                    if norm_u not in seen_urls:
                        seen_urls.add(norm_u)
                        all_items.append(item)

        self.log_signal.emit(f"> Найдено результатов: {len(all_items)}")
        self.results_ready.emit(self.query, all_items)


def parse_semver(tag: str) -> tuple[int, ...]:
    nums = [int(x) for x in re.findall(r"\d+", str(tag or ""))]
    return tuple(nums) if nums else (0,)


class UpdateCheckWorker(QThread):
    """Checks GitHub Releases API for a newer release and picks OS-specific asset."""

    result_signal = pyqtSignal(bool, str, str, str)  # has_update, tag, download_url, err

    def run(self) -> None:
        try:
            req = urllib.request.Request(
                RELEASES_API_URL,
                headers={"User-Agent": f"GrootDownloader/{APP_VERSION}", "Accept": "application/vnd.github+json"},
            )
            with urllib.request.urlopen(req, timeout=10) as resp:
                data = json.loads(resp.read().decode("utf-8"))
        except Exception as e:
            self.result_signal.emit(False, "", "", str(e))
            return

        tag = (data.get("tag_name") or "").strip()
        if not tag:
            self.result_signal.emit(False, "", "", "No release tag")
            return

        has_new = parse_semver(tag) > parse_semver(APP_VERSION)
        assets = data.get("assets") or []
        dl_url = data.get("html_url") or f"https://github.com/{GITHUB_REPO}/releases"

        if sys.platform == "win32":
            for a in assets:
                name = (a.get("name") or "").lower()
                if "setup" in name and name.endswith(".exe"):
                    dl_url = a.get("browser_download_url") or dl_url
                    break
            else:
                for a in assets:
                    name = (a.get("name") or "").lower()
                    if name.endswith(".exe"):
                        dl_url = a.get("browser_download_url") or dl_url
                        break
        else:
            for a in assets:
                name = (a.get("name") or "")
                if name.startswith("groot-downloader") and not name.endswith((".tar.gz", ".zip", ".exe", ".spec")):
                    dl_url = a.get("browser_download_url") or dl_url
                    break

        self.result_signal.emit(has_new, tag, dl_url, "")


class UpdateApplyWorker(QThread):
    """Downloads release asset from GitHub and applies self-update."""

    progress_signal = pyqtSignal(int)
    done_signal = pyqtSignal(bool, str)  # ok, local_path_or_err

    def __init__(self, url: str, tag: str):
        super().__init__()
        self.url = url
        self.tag = tag

    def run(self) -> None:
        if not self.url or "/releases/download/" not in self.url:
            self.done_signal.emit(False, "NO_ASSET")
            return
        try:
            req = urllib.request.Request(self.url, headers={"User-Agent": f"GrootDownloader/{APP_VERSION}"})
            filename = Path(self.url).name or "groot-update"
            tmp_dir = tempfile.mkdtemp(prefix="groot_upd_")
            dest = os.path.join(tmp_dir, filename)
            with urllib.request.urlopen(req, timeout=60) as resp:
                total = int(resp.headers.get("Content-Length") or 0)
                read_bytes = 0
                with open(dest, "wb") as f:
                    while True:
                        chunk = resp.read(65536)
                        if not chunk:
                            break
                        f.write(chunk)
                        read_bytes += len(chunk)
                        if total > 0:
                            self.progress_signal.emit(min(99, int(read_bytes * 100 / total)))
            self.progress_signal.emit(100)
            self.done_signal.emit(True, dest)
        except Exception as e:
            self.done_signal.emit(False, str(e))


class DownloadWorker(QThread):
    log_signal = pyqtSignal(str)
    title_signal = pyqtSignal(str)
    progress_signal = pyqtSignal(int, str)
    done_signal = pyqtSignal(bool, str)

    def __init__(self, target: str, mode: str, out_dir: str, embed_meta: bool = True, lang: str = "ru", browser_cookies: str = "none"):
        super().__init__()
        self.target = target.strip()
        self.mode = mode
        self.out_dir = out_dir
        self.embed_meta = embed_meta
        self.lang = lang if lang in I18N else "ru"
        self.browser_cookies = browser_cookies or "none"

    def _tr(self, key: str, **kw) -> str:
        s = I18N[self.lang].get(key, key)
        return s.format(**kw) if kw else s

    def _build_opts(self, browser_cookies: str) -> dict:
        opts = _ytdlp_base_opts(browser_cookies=browser_cookies)
        opts.update(
            {
                "outtmpl": os.path.join(self.out_dir, "%(title).100s.%(ext)s"),
                "noplaylist": True,
                "logger": _YtdlpLogger(self.log_signal.emit),
            }
        )

        if self.mode in ("mp3", "m4a", "opus"):
            pps: list[dict] = []
            if self.mode == "mp3":
                opts["format"] = "bestaudio/best"
                pps.append({"key": "FFmpegExtractAudio", "preferredcodec": "mp3", "preferredquality": "0"})
            elif self.mode == "m4a":
                # Prefer native 256k/128k AAC (.m4a) — avoids unnecessary transcoding and works cleanly with YouTube Premium
                opts["format"] = "bestaudio[ext=m4a]/bestaudio/best"
                pps.append({"key": "FFmpegExtractAudio", "preferredcodec": "m4a", "preferredquality": "0"})
            elif self.mode == "opus":
                opts["format"] = "bestaudio/best"
                pps.append({"key": "FFmpegExtractAudio", "preferredcodec": "opus", "preferredquality": "0"})
            if self.embed_meta:
                opts["writethumbnail"] = True
                pps.append({"key": "FFmpegMetadata"})
                pps.append({"key": "EmbedThumbnail"})
            if pps:
                opts["postprocessors"] = pps
        elif self.mode in ("2160", "1440", "1080", "720", "480", "360"):
            opts["format"] = f"bv*[height<={self.mode}][ext=mp4]+ba[ext=m4a]/bv*[height<={self.mode}]+ba/b[height<={self.mode}]/b"
            opts["merge_output_format"] = "mp4"
        else:  # best
            opts["format"] = "bv*[ext=mp4]+ba[ext=m4a]/bv*+ba/b[ext=mp4]/b"
            opts["merge_output_format"] = "mp4"

        def on_progress(d: dict) -> None:
            st = d.get("status")
            fn = d.get("filename") or ""
            if fn:
                stem = re.sub(r"\.f\d+$", "", Path(fn).stem)
                if stem:
                    self.title_signal.emit(stem)
            if st == "downloading":
                total = d.get("total_bytes") or d.get("total_bytes_estimate") or 0
                dl = d.get("downloaded_bytes") or 0
                if total > 0:
                    pct = max(4, min(98, int(dl * 100 / total)))
                    self.progress_signal.emit(pct, self._tr("dl_pct", pct=pct))
            elif st == "finished":
                self.progress_signal.emit(98, self._tr("processing"))

        def on_pp(d: dict) -> None:
            if d.get("status") == "started":
                self.progress_signal.emit(99, self._tr("processing"))

        opts["progress_hooks"] = [on_progress]
        opts["postprocessor_hooks"] = [on_pp]
        return opts

    def run(self) -> None:
        os.makedirs(self.out_dir, exist_ok=True)
        target = self.target
        if not URL_CHECK_RE.match(target):
            target = f"ytsearch1:{target}"

        self.log_signal.emit(f"> Download [{self.mode}] cookies={self.browser_cookies}: {target}")
        self.progress_signal.emit(4, self._tr("prep"))

        use_browser = self.browser_cookies
        for attempt in range(2):
            try:
                opts = self._build_opts(use_browser)
                with yt_dlp.YoutubeDL(opts) as ydl:
                    rc = ydl.download([target])
                if rc == 0:
                    self.progress_signal.emit(100, self._tr("saved"))
                    self.done_signal.emit(True, self._tr("saved"))
                else:
                    self.done_signal.emit(False, self._tr("err_code", rc=rc))
                return
            except Exception as e:
                if attempt == 0 and use_browser and use_browser != "none":
                    self.log_signal.emit(f"WARN: Browser cookies ({use_browser}) failed ({e}), retrying without cookies...")
                    use_browser = "none"
                    continue
                if isinstance(e, yt_dlp.utils.DownloadError):
                    msg = str(e).splitlines()[-1] if str(e) else self._tr("err_code", rc=1)
                    self.log_signal.emit(f"ERR: {e}")
                    self.done_signal.emit(False, msg[:48])
                else:
                    self.log_signal.emit(f"ERR: {e}")
                    self.done_signal.emit(False, self._tr("err_generic", err=str(e)[:40]))
                return


class SearchResultCard(QFrame):
    """Search result item with title/author/duration on left and Source + Quality + Download CTA on right."""

    download_requested = pyqtSignal(dict)

    def __init__(self, item: dict, quality_label: str, accent: str = "#5E6AD2", ink: str = "#FFFFFF", dl_text: str = "Скачать", queued_text: str = "В очереди"):
        super().__init__()
        self.item = item
        self._accent = accent
        self._ink = ink
        self._queued_text = queued_text
        self.setObjectName("taskCard")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(14, 10, 14, 10)
        layout.setSpacing(12)

        # Left column: Title + Uploader & Duration
        left = QVBoxLayout()
        left.setSpacing(3)

        title_lbl = QLabel(item["title"])
        title_lbl.setStyleSheet("font-size: 13px; font-weight: 600; color: #F2F3F5;")
        title_lbl.setMaximumWidth(360)
        left.addWidget(title_lbl)

        sub_row = QHBoxLayout()
        sub_row.setSpacing(8)
        up_lbl = QLabel(item["uploader"])
        up_lbl.setStyleSheet("font-size: 12px; color: #8F95A3;")
        sub_row.addWidget(up_lbl)
        if item.get("duration"):
            dur_lbl = QLabel(item["duration"])
            dur_lbl.setStyleSheet(
                "font-size: 11px; color: #8F95A3; background-color: #131417; "
                "border-radius: 4px; padding: 1px 6px;"
            )
            sub_row.addWidget(dur_lbl)
        sub_row.addStretch(1)
        left.addLayout(sub_row)
        layout.addLayout(left, 1)

        # Right side: Source pill + Quality pill + Download CTA
        self.src_lbl = QLabel(item["source"])
        self.src_lbl.setObjectName("sourceBadge")
        self.src_lbl.setFixedHeight(24)
        self.src_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.src_lbl, 0, Qt.AlignmentFlag.AlignVCenter)

        self.qual_lbl = QLabel(quality_label)
        self.qual_lbl.setObjectName("formatBadge")
        self.qual_lbl.setFixedHeight(24)
        self.qual_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.qual_lbl, 0, Qt.AlignmentFlag.AlignVCenter)

        self.dl_row_btn = QPushButton(dl_text)
        self.dl_row_btn.setObjectName("rowActionBtn")
        self.dl_row_btn.setFixedHeight(30)
        self.dl_row_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.dl_row_btn.setIcon(render_svg_icon("download", "#F2F3F5", 13))
        self.dl_row_btn.setIconSize(QSize(13, 13))
        self.dl_row_btn.clicked.connect(self._on_click)
        layout.addWidget(self.dl_row_btn, 0, Qt.AlignmentFlag.AlignVCenter)

    def set_quality_label(self, quality_label: str) -> None:
        self.qual_lbl.setText(quality_label)

    def set_accent(self, accent: str, ink: str) -> None:
        self._accent = accent
        self._ink = ink
        self.dl_row_btn.setIcon(render_svg_icon("download", "#F2F3F5", 13))

    def set_lang(self, dl_text: str, queued_text: str) -> None:
        self._queued_text = queued_text
        self.dl_row_btn.setText(dl_text if self.dl_row_btn.isEnabled() else queued_text)

    def _on_click(self) -> None:
        self.dl_row_btn.setText(self._queued_text)
        self.dl_row_btn.setEnabled(False)
        self.download_requested.emit(self.item)


class DownloadTaskCard(QFrame):
    def __init__(self, target: str, badge: str, source: str, out_dir: str, accent: str = "#5E6AD2", queued_text: str = "В очереди", open_text: str = "Открыть папку"):
        super().__init__()
        self.out_dir = out_dir
        self._accent = accent
        self.finished = False
        self._ok = False
        self.setObjectName("taskCard")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 12, 16, 12)
        layout.setSpacing(8)

        top = QHBoxLayout()
        top.setSpacing(8)

        self.src_lbl = QLabel(source)
        self.src_lbl.setObjectName("sourceBadge")
        top.addWidget(self.src_lbl)

        self.badge_lbl = QLabel(badge)
        self.badge_lbl.setObjectName("formatBadge")
        top.addWidget(self.badge_lbl)

        self.title_lbl = QLabel(target)
        self.title_lbl.setStyleSheet("font-size: 13px; font-weight: 600; color: #F2F3F5;")
        top.addWidget(self.title_lbl, 1)

        self.status_lbl = QLabel(queued_text)
        self.status_lbl.setStyleSheet("font-size: 12px; color: #8F95A3;")
        top.addWidget(self.status_lbl)

        self.open_btn = QPushButton(open_text)
        self.open_btn.setObjectName("ghostBtn")
        self.open_btn.setIcon(render_svg_icon("folder", "#8F95A3", 14))
        self.open_btn.setIconSize(QSize(14, 14))
        self.open_btn.setVisible(False)
        self.open_btn.clicked.connect(self._open_folder)
        top.addWidget(self.open_btn)

        layout.addLayout(top)

        self.bar = AnimatedProgressBar(accent=accent)
        layout.addWidget(self.bar)

        target_h = max(66, self.sizeHint().height())
        self.setMaximumHeight(0)
        self._reveal = QPropertyAnimation(self, b"maximumHeight", self)
        self._reveal.setDuration(190)
        self._reveal.setStartValue(0)
        self._reveal.setEndValue(target_h)
        self._reveal.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._reveal.finished.connect(lambda: self.setMaximumHeight(16777215))
        self._reveal.start()

    def set_lang(self, open_text: str, saved_text: str) -> None:
        self.open_btn.setText(open_text)
        if self.finished and self._ok:
            self.status_lbl.setText(saved_text)

    def set_accent(self, accent: str) -> None:
        self._accent = accent
        self.bar.set_accent(accent)
        if self.finished and self._ok:
            self.status_lbl.setStyleSheet(f"font-size: 12px; color: {accent}; font-weight: 600;")

    def set_title(self, title: str) -> None:
        self.title_lbl.setText(title)

    def set_progress(self, pct: int, status: str) -> None:
        self.bar.set_smooth_value(pct)
        self.status_lbl.setText(status)

    def set_done(self, ok: bool, msg: str) -> None:
        self.finished = True
        self._ok = ok
        self.bar.set_smooth_value(100 if ok else 0)
        self.status_lbl.setText(msg)
        if ok:
            self.status_lbl.setStyleSheet(f"font-size: 12px; color: {self._accent}; font-weight: 600;")
            self.open_btn.setVisible(True)
        else:
            self.status_lbl.setStyleSheet("font-size: 12px; color: #E5534B; font-weight: 500;")

    def _open_folder(self) -> None:
        QDesktopServices.openUrl(QUrl.fromLocalFile(self.out_dir))


class GrootDownloaderWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.settings = load_settings()
        self.setWindowTitle("Groot Downloader")
        self.resize(780, 660)
        self.setMinimumSize(660, 520)
        self.setAcceptDrops(True)

        self.out_dir = self.settings["out_dir"]
        self.queue: deque[tuple[str, str, DownloadTaskCard]] = deque()
        self.worker: DownloadWorker | None = None
        self.search_worker: SearchWorker | None = None
        self.cards: list[DownloadTaskCard] = []
        self.search_cards: list[SearchResultCard] = []
        self.all_search_items: list[dict] = []
        self.source_filter: str = "Все"
        self.filter_btns: dict[str, QPushButton] = {}
        self.theme_swatches: dict[str, QPushButton] = {}
        self.upd_check_worker: UpdateCheckWorker | None = None
        self.upd_apply_worker: UpdateApplyWorker | None = None
        self.latest_update_tag: str = ""
        self.latest_update_url: str = ""

        self._init_ui()
        self._init_tray()
        self._apply_theme(self.settings["theme"], save=False)
        self._apply_language(self.settings["lang"], save=False)
        self._bind_shortcuts()

        start_page = 0 if not self.settings.get("onboarded") else 1
        self.root_stack.setCurrentIndex(start_page)
        QTimer.singleShot(1500, lambda: self.check_for_updates(silent=True))

    def _tr(self, key: str, **kw) -> str:
        lang = self.settings.get("lang", "ru")
        s = I18N.get(lang, I18N["ru"]).get(key, key)
        return s.format(**kw) if kw else s

    def _theme(self) -> dict:
        return ACCENT_THEMES.get(self.settings["theme"], ACCENT_THEMES["indigo"])

    def _init_ui(self) -> None:
        central = QWidget()
        central.setObjectName("rootWidget")
        outer = QVBoxLayout(central)
        outer.setContentsMargins(24, 24, 24, 16)
        outer.setSpacing(16)

        self.root_stack = QStackedWidget()

        # ==========================================================
        # PAGE 0: WELCOME & CUSTOMIZATION SCREEN
        # ==========================================================
        welcome_page = QWidget()
        wl = QVBoxLayout(welcome_page)
        wl.setContentsMargins(0, 0, 0, 0)
        wl.setSpacing(16)

        hero = QHBoxLayout()
        hero.setSpacing(14)
        self.hero_badge = QLabel()
        self.hero_badge.setFixedSize(44, 44)
        self.hero_badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        hero.addWidget(self.hero_badge)

        hero_txt = QVBoxLayout()
        hero_txt.setSpacing(2)
        self.h_title = QLabel()
        self.h_title.setStyleSheet("font-size: 18px; font-weight: 700; color: #F2F3F5;")
        self.h_sub = QLabel()
        self.h_sub.setStyleSheet("font-size: 13px; color: #8F95A3;")
        hero_txt.addWidget(self.h_title)
        hero_txt.addWidget(self.h_sub)
        hero.addLayout(hero_txt, 1)
        wl.addLayout(hero)

        pref_card = QFrame()
        pref_card.setObjectName("surfaceCard")
        pref_card.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        pl = QVBoxLayout(pref_card)
        pl.setContentsMargins(16, 16, 16, 16)
        pl.setSpacing(12)

        # Language row
        row_lang = QHBoxLayout()
        row_lang.setSpacing(12)
        lang_lbl = QVBoxLayout()
        lang_lbl.setSpacing(2)
        self.lang_t = QLabel()
        self.lang_t.setStyleSheet("font-size: 13px; font-weight: 600; color: #F2F3F5;")
        self.lang_s = QLabel()
        self.lang_s.setStyleSheet("font-size: 12px; color: #8F95A3;")
        lang_lbl.addWidget(self.lang_t)
        lang_lbl.addWidget(self.lang_s)
        row_lang.addLayout(lang_lbl, 1)

        self.lang_select = RoundedSelect()
        self.lang_select.set_items(LANGUAGES, self.settings.get("lang", "ru"))
        self.lang_select.changed.connect(lambda code: self._apply_language(code, save=True))
        row_lang.addWidget(self.lang_select)
        pl.addLayout(row_lang)
        pl.addWidget(self._make_divider())

        row_acc = QHBoxLayout()
        row_acc.setSpacing(12)
        acc_lbl = QVBoxLayout()
        acc_lbl.setSpacing(2)
        self.acc_t = QLabel()
        self.acc_t.setStyleSheet("font-size: 13px; font-weight: 600; color: #F2F3F5;")
        self.acc_s = QLabel()
        self.acc_s.setStyleSheet("font-size: 12px; color: #8F95A3;")
        acc_lbl.addWidget(self.acc_t)
        acc_lbl.addWidget(self.acc_s)
        row_acc.addLayout(acc_lbl, 1)

        swatch_row = QHBoxLayout()
        swatch_row.setSpacing(8)
        for key, info in ACCENT_THEMES.items():
            sw = QPushButton()
            sw.setFixedSize(28, 28)
            sw.setCursor(Qt.CursorShape.PointingHandCursor)
            sw.setToolTip(info["name"])
            sw.clicked.connect(lambda _=False, k=key: self._apply_theme(k, save=True))
            self.theme_swatches[key] = sw
            swatch_row.addWidget(sw)
        row_acc.addLayout(swatch_row)
        pl.addLayout(row_acc)
        pl.addWidget(self._make_divider())

        row_q = QHBoxLayout()
        row_q.setSpacing(12)
        q_lbl = QVBoxLayout()
        q_lbl.setSpacing(2)
        self.qt = QLabel()
        self.qt.setStyleSheet("font-size: 13px; font-weight: 600; color: #F2F3F5;")
        self.qs = QLabel()
        self.qs.setStyleSheet("font-size: 12px; color: #8F95A3;")
        q_lbl.addWidget(self.qt)
        q_lbl.addWidget(self.qs)
        row_q.addLayout(q_lbl, 1)

        self.welcome_quality_sel = RoundedSelect()
        self.welcome_quality_sel.changed.connect(self._on_default_quality_changed)
        row_q.addWidget(self.welcome_quality_sel)
        pl.addLayout(row_q)
        pl.addWidget(self._make_divider())

        # YouTube Premium Browser Cookies row
        row_ck = QHBoxLayout()
        row_ck.setSpacing(12)
        ck_lbl = QVBoxLayout()
        ck_lbl.setSpacing(2)
        self.ck_t = QLabel()
        self.ck_t.setStyleSheet("font-size: 13px; font-weight: 600; color: #F2F3F5;")
        self.ck_s = QLabel()
        self.ck_s.setStyleSheet("font-size: 12px; color: #8F95A3;")
        ck_lbl.addWidget(self.ck_t)
        ck_lbl.addWidget(self.ck_s)
        row_ck.addLayout(ck_lbl, 1)

        self.browser_select = RoundedSelect()
        self.browser_select.changed.connect(self._on_browser_cookies_changed)
        row_ck.addWidget(self.browser_select)
        pl.addLayout(row_ck)
        pl.addWidget(self._make_divider())

        row_dir = QHBoxLayout()
        row_dir.setSpacing(12)
        d_lbl = QVBoxLayout()
        d_lbl.setSpacing(2)
        self.dt = QLabel()
        self.dt.setStyleSheet("font-size: 13px; font-weight: 600; color: #F2F3F5;")
        self.welcome_dir_sub = QLabel(self.out_dir)
        self.welcome_dir_sub.setStyleSheet("font-size: 12px; color: #8F95A3;")
        d_lbl.addWidget(self.dt)
        d_lbl.addWidget(self.welcome_dir_sub)
        row_dir.addLayout(d_lbl, 1)

        self.w_dir_btn = QPushButton()
        self.w_dir_btn.setObjectName("pillBtn")
        self.w_dir_btn.setFixedHeight(32)
        self.w_dir_btn.setIcon(render_svg_icon("folder", "#8F95A3", 14))
        self.w_dir_btn.setIconSize(QSize(14, 14))
        self.w_dir_btn.clicked.connect(self.choose_dir)
        row_dir.addWidget(self.w_dir_btn)
        pl.addLayout(row_dir)
        pl.addWidget(self._make_divider())

        row_tr = QHBoxLayout()
        self.tr_t = QLabel()
        self.tr_t.setStyleSheet("font-size: 13px; font-weight: 500; color: #F2F3F5;")
        row_tr.addWidget(self.tr_t, 1)
        self.sw_tray = AnimatedSwitch(checked=bool(self.settings.get("minimize_to_tray", True)))
        self.sw_tray.toggled.connect(self._on_tray_pref_changed)
        row_tr.addWidget(self.sw_tray)
        pl.addLayout(row_tr)

        row_mt = QHBoxLayout()
        self.mt_t = QLabel()
        self.mt_t.setStyleSheet("font-size: 13px; font-weight: 500; color: #F2F3F5;")
        row_mt.addWidget(self.mt_t, 1)
        self.sw_meta = AnimatedSwitch(checked=bool(self.settings.get("embed_metadata", True)))
        self.sw_meta.toggled.connect(self._on_meta_pref_changed)
        row_mt.addWidget(self.sw_meta)
        pl.addLayout(row_mt)
        pl.addWidget(self._make_divider())

        # Updates row
        row_upd = QHBoxLayout()
        row_upd.setSpacing(12)
        upd_lbl = QVBoxLayout()
        upd_lbl.setSpacing(2)
        self.upd_t = QLabel()
        self.upd_t.setStyleSheet("font-size: 13px; font-weight: 600; color: #F2F3F5;")
        self.upd_s = QLabel()
        self.upd_s.setStyleSheet("font-size: 12px; color: #8F95A3;")
        upd_lbl.addWidget(self.upd_t)
        upd_lbl.addWidget(self.upd_s)
        row_upd.addLayout(upd_lbl, 1)

        self.upd_btn = QPushButton()
        self.upd_btn.setObjectName("pillBtn")
        self.upd_btn.setFixedHeight(32)
        self.upd_btn.setIcon(render_svg_icon("refresh", "#8F95A3", 13))
        self.upd_btn.setIconSize(QSize(13, 13))
        self.upd_btn.clicked.connect(self._on_update_btn_clicked)
        row_upd.addWidget(self.upd_btn)
        pl.addLayout(row_upd)

        pref_scroll = QScrollArea()
        pref_scroll.setWidgetResizable(True)
        pref_scroll.setFrameShape(QFrame.Shape.NoFrame)
        pref_scroll.viewport().setObjectName("queueViewport")
        pref_scroll.setWidget(pref_card)
        wl.addWidget(pref_scroll, 1)

        w_cta_row = QHBoxLayout()
        w_cta_row.addStretch(1)
        self.start_btn = QPushButton()
        self.start_btn.setObjectName("primaryBtn")
        self.start_btn.setFixedHeight(40)
        self.start_btn.setIcon(render_svg_icon("arrow-right", "#FFFFFF", 15))
        self.start_btn.setIconSize(QSize(15, 15))
        self.start_btn.clicked.connect(self._finish_onboarding)
        w_cta_row.addWidget(self.start_btn)
        wl.addLayout(w_cta_row)

        self.root_stack.addWidget(welcome_page)

        # ==========================================================
        # PAGE 1: MAIN DOWNLOADER & SEARCH WORKSPACE
        # ==========================================================
        main_page = QWidget()
        root = QVBoxLayout(main_page)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(16)

        card = QFrame()
        card.setObjectName("surfaceCard")
        card.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(16, 16, 16, 16)
        card_layout.setSpacing(12)

        row1 = QHBoxLayout()
        row1.setSpacing(8)

        self.url_input = QLineEdit()
        self.url_input.setObjectName("urlInput")
        self.url_input.setFixedHeight(40)
        self.url_input.setPlaceholderText("Вставьте ссылку (YouTube, TikTok...) или введите название для поиска")
        self.url_input.textChanged.connect(self._update_primary_cta)
        self.url_input.returnPressed.connect(self.handle_submit)
        row1.addWidget(self.url_input, 1)

        self.paste_btn = QPushButton()
        self.paste_btn.setObjectName("iconBtn")
        self.paste_btn.setFixedSize(40, 40)
        self.paste_btn.setIcon(render_svg_icon("paste", "#C4C9D4", 16))
        self.paste_btn.setIconSize(QSize(16, 16))
        self.paste_btn.setToolTip("Вставить из буфера обмена (Ctrl+V)")
        self.paste_btn.clicked.connect(self._paste_from_clipboard)
        row1.addWidget(self.paste_btn)

        self.dl_btn = QPushButton("Скачать")
        self.dl_btn.setObjectName("primaryBtn")
        self.dl_btn.setFixedHeight(40)
        self.dl_btn.setIcon(render_svg_icon("download", "#FFFFFF", 15))
        self.dl_btn.setIconSize(QSize(15, 15))
        self.dl_btn.clicked.connect(self.handle_submit)
        row1.addWidget(self.dl_btn)
        card_layout.addLayout(row1)

        row2 = QHBoxLayout()
        row2.setSpacing(8)

        self.seg_toggle = SegmentedToggle([("video", "Видео"), ("audio", "Аудио")])
        self.seg_toggle.changed.connect(lambda _idx: self._refresh_modes())
        row2.addWidget(self.seg_toggle)

        self.mode_select = RoundedSelect()
        self.mode_select.changed.connect(lambda _q: self._sync_search_quality_badges())
        row2.addWidget(self.mode_select)

        row2.addStretch(1)

        self.dir_btn = QPushButton(Path(self.out_dir).name or self.out_dir)
        self.dir_btn.setObjectName("pillBtn")
        self.dir_btn.setFixedHeight(32)
        self.dir_btn.setIcon(render_svg_icon("folder", "#8F95A3", 14))
        self.dir_btn.setIconSize(QSize(14, 14))
        self.dir_btn.setToolTip(f"Папка сохранения: {self.out_dir}")
        self.dir_btn.clicked.connect(self.choose_dir)
        row2.addWidget(self.dir_btn)

        card_layout.addLayout(row2)
        root.addWidget(card)

        # View Switcher Bar (hidden until search or queue has items)
        self.view_bar = QHBoxLayout()
        self.view_bar.setSpacing(8)

        self.tab_search_btn = QPushButton("Результаты поиска")
        self.tab_search_btn.setObjectName("tabPill")
        self.tab_search_btn.setCheckable(True)
        self.tab_search_btn.setVisible(False)
        self.tab_search_btn.clicked.connect(lambda: self._switch_center_tab(1))
        self.view_bar.addWidget(self.tab_search_btn)

        self.tab_queue_btn = QPushButton("Очередь загрузок")
        self.tab_queue_btn.setObjectName("tabPill")
        self.tab_queue_btn.setCheckable(True)
        self.tab_queue_btn.setVisible(False)
        self.tab_queue_btn.clicked.connect(lambda: self._switch_center_tab(2))
        self.view_bar.addWidget(self.tab_queue_btn)

        self.view_bar.addStretch(1)

        # Source filter pills (dynamically updated by Video vs Audio mode)
        self.filter_wrap = QWidget()
        self.filter_layout = QHBoxLayout(self.filter_wrap)
        self.filter_layout.setContentsMargins(0, 0, 0, 0)
        self.filter_layout.setSpacing(4)
        self.filter_wrap.setVisible(False)
        self.view_bar.addWidget(self.filter_wrap)

        self.clear_btn = QPushButton("Очистить завершённые")
        self.clear_btn.setObjectName("ghostBtn")
        self.clear_btn.setVisible(False)
        self.clear_btn.clicked.connect(self._clear_completed)
        self.view_bar.addWidget(self.clear_btn)

        root.addLayout(self.view_bar)

        # Center Stack: 0=Empty, 1=Search Results, 2=Queue
        self.center_stack = QStackedWidget()

        # Page 0: Empty State
        empty_w = QWidget()
        empty_l = QVBoxLayout(empty_w)
        empty_l.setAlignment(Qt.AlignmentFlag.AlignCenter)
        empty_l.setSpacing(12)

        badge_icon = QLabel()
        badge_icon.setFixedSize(48, 48)
        badge_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        badge_icon.setStyleSheet("background-color: #1B1D22; border-radius: 24px;")
        badge_icon.setPixmap(render_svg_icon("download", "#8F95A3", 22).pixmap(QSize(22, 22)))
        empty_l.addWidget(badge_icon, 0, Qt.AlignmentFlag.AlignCenter)

        self.empty_title = QLabel()
        self.empty_title.setStyleSheet("font-size: 16px; font-weight: 600; color: #F2F3F5;")
        self.empty_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        empty_l.addWidget(self.empty_title)

        self.empty_sub = QLabel()
        self.empty_sub.setStyleSheet("font-size: 13px; color: #8F95A3;")
        self.empty_sub.setAlignment(Qt.AlignmentFlag.AlignCenter)
        empty_l.addWidget(self.empty_sub)
        self.center_stack.addWidget(empty_w)

        # Page 1: Search Results List
        search_scroll = QScrollArea()
        search_scroll.setWidgetResizable(True)
        search_scroll.setFrameShape(QFrame.Shape.NoFrame)
        search_scroll.viewport().setObjectName("queueViewport")
        self.search_container = QWidget()
        self.search_container.setObjectName("queueContainer")
        self.search_layout = QVBoxLayout(self.search_container)
        self.search_layout.setContentsMargins(0, 0, 0, 0)
        self.search_layout.setSpacing(8)
        self.search_status_lbl = QLabel("")
        self.search_status_lbl.setStyleSheet("font-size: 13px; color: #8F95A3; padding: 24px;")
        self.search_status_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.search_layout.addWidget(self.search_status_lbl)
        self.search_layout.addStretch(1)
        search_scroll.setWidget(self.search_container)
        self.center_stack.addWidget(search_scroll)

        # Page 2: Download Queue
        queue_scroll = QScrollArea()
        queue_scroll.setWidgetResizable(True)
        queue_scroll.setFrameShape(QFrame.Shape.NoFrame)
        queue_scroll.viewport().setObjectName("queueViewport")
        self.queue_container = QWidget()
        self.queue_container.setObjectName("queueContainer")
        self.queue_layout = QVBoxLayout(self.queue_container)
        self.queue_layout.setContentsMargins(0, 0, 0, 0)
        self.queue_layout.setSpacing(8)
        self.queue_layout.addStretch(1)
        queue_scroll.setWidget(self.queue_container)
        self.center_stack.addWidget(queue_scroll)

        root.addWidget(self.center_stack, 1)

        # Collapsible Log Drawer
        self.log_box = QTextEdit()
        self.log_box.setObjectName("logBox")
        self.log_box.setReadOnly(True)
        self.log_box.setMaximumHeight(0)
        self.log_box.setVisible(False)
        root.addWidget(self.log_box)

        self._log_anim = QPropertyAnimation(self.log_box, b"maximumHeight", self)
        self._log_anim.setDuration(200)
        self._log_anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._log_anim.finished.connect(self._on_log_anim_done)

        self.root_stack.addWidget(main_page)
        outer.addWidget(self.root_stack, 1)

        # --- Thin Shared Footer ---
        footer = QHBoxLayout()
        footer.setSpacing(8)
        self.tray_hint_lbl = QLabel("Сворачивается в системный трей")
        self.tray_hint_lbl.setStyleSheet("font-size: 12px; color: #5A606E;")
        footer.addWidget(self.tray_hint_lbl)

        self.ver_lbl = QLabel(f"v{APP_VERSION}")
        self.ver_lbl.setStyleSheet("font-size: 11px; color: #5A606E;")
        footer.addWidget(self.ver_lbl)
        footer.addStretch(1)

        self.footer_upd_btn = QPushButton()
        self.footer_upd_btn.setObjectName("pillBtn")
        self.footer_upd_btn.setFixedHeight(26)
        self.footer_upd_btn.setIcon(render_svg_icon("refresh", "#F2F3F5", 12))
        self.footer_upd_btn.setIconSize(QSize(12, 12))
        self.footer_upd_btn.setVisible(False)
        self.footer_upd_btn.clicked.connect(self._apply_update)
        footer.addWidget(self.footer_upd_btn)

        self.prefs_btn = QPushButton("Настройки")
        self.prefs_btn.setObjectName("ghostBtn")
        self.prefs_btn.setIcon(render_svg_icon("sliders", "#8F95A3", 13))
        self.prefs_btn.setIconSize(QSize(13, 13))
        self.prefs_btn.clicked.connect(self._toggle_prefs_view)
        footer.addWidget(self.prefs_btn)

        self.logs_btn = QPushButton("Логи")
        self.logs_btn.setObjectName("ghostBtn")
        self.logs_btn.setCheckable(True)
        self.logs_btn.setIcon(render_svg_icon("terminal", "#8F95A3", 13))
        self.logs_btn.setIconSize(QSize(13, 13))
        self.logs_btn.toggled.connect(self._toggle_logs)
        footer.addWidget(self.logs_btn)
        outer.addLayout(footer)

        self.setCentralWidget(central)

    def _make_divider(self) -> QFrame:
        line = QFrame()
        line.setFixedHeight(1)
        line.setStyleSheet("background-color: #262932;")
        return line

    def _apply_theme(self, theme_key: str, save: bool = True) -> None:
        if theme_key not in ACCENT_THEMES:
            theme_key = "indigo"
        self.settings["theme"] = theme_key
        if save:
            save_settings(self.settings)

        t = ACCENT_THEMES[theme_key]
        accent, hover, pressed, ink = t["accent"], t["hover"], t["pressed"], t["ink"]

        self.setStyleSheet(f"""
            QMainWindow, QWidget#rootWidget {{
                background-color: #131417;
                color: #F2F3F5;
                font-family: "Inter", "Segoe UI", system-ui, sans-serif;
            }}
            QFrame#surfaceCard {{
                background-color: #1B1D22;
                border: none;
                border-radius: 12px;
            }}
            QFrame#taskCard {{
                background-color: #1B1D22;
                border-radius: 10px;
                border: none;
            }}
            QLabel#formatBadge {{
                background-color: #252830;
                color: #F2F3F5;
                border-radius: 5px;
                padding: 3px 8px;
                font-size: 11px;
                font-weight: 600;
            }}
            QLabel#sourceBadge {{
                background-color: #131417;
                color: #8F95A3;
                border-radius: 5px;
                padding: 3px 8px;
                font-size: 11px;
                font-weight: 500;
            }}
            QLineEdit#urlInput {{
                background-color: #131417;
                border: 1px solid #2C303A;
                border-radius: 8px;
                padding: 8px 12px;
                color: #F2F3F5;
                font-size: 13px;
            }}
            QLineEdit#urlInput:focus {{
                border: 1px solid {accent};
            }}
            QPushButton#selectBtn {{
                background-color: #252830;
                border: none;
                border-radius: 8px;
                padding: 0px 28px 0px 12px;
                color: #F2F3F5;
                font-size: 12px;
                font-weight: 500;
                text-align: left;
            }}
            QPushButton#selectBtn:hover {{ background-color: #2E323C; }}
            QPushButton#selectBtn:pressed {{ background-color: #1B1D22; }}
            QPushButton#primaryBtn {{
                background-color: {accent};
                border: none;
                border-radius: 8px;
                padding: 0px 18px;
                color: {ink};
                font-weight: 600;
                font-size: 13px;
            }}
            QPushButton#primaryBtn:hover {{ background-color: {hover}; }}
            QPushButton#primaryBtn:pressed {{ background-color: {pressed}; }}
            QPushButton#primaryBtn:disabled {{
                background-color: #252830;
                color: #5A606E;
            }}
            QPushButton#rowActionBtn {{
                background-color: #252830;
                border: none;
                border-radius: 7px;
                padding: 0px 12px;
                color: #F2F3F5;
                font-weight: 600;
                font-size: 12px;
            }}
            QPushButton#rowActionBtn:hover {{ background-color: {accent}; color: {ink}; }}
            QPushButton#rowActionBtn:pressed {{ background-color: {pressed}; color: {ink}; }}
            QPushButton#rowActionBtn:disabled {{
                background-color: #131417;
                color: #5A606E;
            }}
            QPushButton#pillBtn {{
                background-color: #252830;
                border: none;
                border-radius: 16px;
                padding: 6px 12px;
                color: #C4C9D4;
                font-size: 12px;
                font-weight: 500;
            }}
            QPushButton#pillBtn:hover {{ background-color: #2E323C; color: #F2F3F5; }}
            QPushButton#pillBtn:pressed {{ background-color: #131417; }}
            QPushButton#tabPill {{
                background-color: transparent;
                border: none;
                border-radius: 8px;
                padding: 5px 12px;
                color: #8F95A3;
                font-size: 12px;
                font-weight: 600;
            }}
            QPushButton#tabPill:hover {{ background-color: #1B1D22; color: #F2F3F5; }}
            QPushButton#tabPill:checked {{ background-color: #252830; color: #F2F3F5; }}
            QPushButton#filterPill {{
                background-color: transparent;
                border: none;
                border-radius: 6px;
                padding: 4px 10px;
                color: #8F95A3;
                font-size: 11px;
                font-weight: 500;
            }}
            QPushButton#filterPill:hover {{ background-color: #1B1D22; color: #F2F3F5; }}
            QPushButton#filterPill:checked {{ background-color: #252830; color: {accent}; font-weight: 600; }}
            QPushButton#ghostBtn {{
                background-color: transparent;
                border: none;
                border-radius: 6px;
                padding: 4px 10px;
                color: #8F95A3;
                font-size: 12px;
                font-weight: 500;
            }}
            QPushButton#ghostBtn:hover {{ background-color: #252830; color: #F2F3F5; }}
            QPushButton#ghostBtn:pressed {{ background-color: #1B1D22; }}
            QPushButton#ghostBtn:checked {{ background-color: #252830; color: #F2F3F5; }}
            QPushButton#iconBtn {{
                background-color: #252830;
                border: none;
                border-radius: 8px;
                padding: 0px 10px;
            }}
            QPushButton#iconBtn:hover {{ background-color: #2E323C; }}
            QPushButton#iconBtn:pressed {{ background-color: #131417; }}
            QScrollArea, QWidget#queueContainer, QWidget#queueViewport {{
                border: none;
                background: transparent;
            }}
            QScrollBar:vertical {{ background: transparent; width: 8px; margin: 0px; }}
            QScrollBar::handle:vertical {{ background: #2C303A; border-radius: 4px; min-height: 24px; }}
            QScrollBar::handle:vertical:hover {{ background: #3E4350; }}
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0px; }}
            QTextEdit#logBox {{
                background-color: #1B1D22;
                border: 1px solid #2C303A;
                border-radius: 8px;
                padding: 10px 12px;
                color: #8F95A3;
                font-family: "JetBrains Mono", "Consolas", monospace;
                font-size: 11px;
            }}
            QToolTip {{
                background-color: #252830;
                color: #F2F3F5;
                border: 1px solid #2C303A;
                border-radius: 6px;
                padding: 4px 8px;
                font-size: 12px;
            }}
            QMenu {{
                background-color: #1B1D22;
                border: 1px solid #2C303A;
                border-radius: 10px;
                padding: 6px;
                color: #F2F3F5;
            }}
            QMenu::item {{ padding: 6px 16px; border-radius: 6px; }}
            QMenu::item:selected {{ background-color: #252830; }}
        """)

        self.hero_badge.setStyleSheet(f"background-color: {accent}; border-radius: 12px;")
        self.hero_badge.setPixmap(render_svg_icon("download", ink, 22).pixmap(QSize(22, 22)))
        self.start_btn.setIcon(render_svg_icon("arrow-right", ink, 15))
        self._update_primary_cta(self.url_input.text())

        self.sw_tray.set_accent(accent)
        self.sw_meta.set_accent(accent)
        self.lang_select.set_accent(accent)
        self.mode_select.set_accent(accent)
        self.welcome_quality_sel.set_accent(accent)
        self.browser_select.set_accent(accent)

        for key, sw in self.theme_swatches.items():
            sw_color = ACCENT_THEMES[key]["accent"]
            ring = "border: 2px solid #F2F3F5;" if key == theme_key else "border: 2px solid transparent;"
            sw.setStyleSheet(f"background-color: {sw_color}; border-radius: 14px; {ring}")

        for card in self.cards:
            card.set_accent(accent)
        for sc in self.search_cards:
            sc.set_accent(accent, ink)

        self.icon = make_tray_icon(accent, ink)
        self.setWindowIcon(self.icon)
        if hasattr(self, "tray"):
            self.tray.setIcon(self.icon)

    def _apply_language(self, lang: str, save: bool = True) -> None:
        if lang not in I18N:
            lang = "ru"
        self.settings["lang"] = lang
        if save:
            save_settings(self.settings)

        self.h_title.setText(self._tr("welcome_title"))
        self.h_sub.setText(self._tr("welcome_sub"))
        self.lang_t.setText(self._tr("lang_title"))
        self.lang_s.setText(self._tr("lang_sub"))
        self.acc_t.setText(self._tr("accent_title"))
        self.acc_s.setText(self._tr("accent_sub"))
        self.qt.setText(self._tr("def_q_title"))
        self.qs.setText(self._tr("def_q_sub"))
        self.ck_t.setText(self._tr("cookies_title"))
        self.ck_s.setText(self._tr("cookies_sub"))
        self.dt.setText(self._tr("dir_title"))
        self.w_dir_btn.setText(self._tr("choose"))
        self.tr_t.setText(self._tr("tray_pref"))
        self.mt_t.setText(self._tr("meta_pref"))
        self.upd_t.setText(self._tr("upd_title", ver=APP_VERSION))
        if self.latest_update_tag:
            self.upd_s.setText(self._tr("upd_sub_avail", tag=self.latest_update_tag))
            self.upd_btn.setText(self._tr("upd_install", tag=self.latest_update_tag))
            self.footer_upd_btn.setText(self._tr("upd_pill", tag=self.latest_update_tag))
        else:
            self.upd_s.setText(self._tr("upd_sub_idle"))
            self.upd_btn.setText(self._tr("upd_check"))
        self.start_btn.setText(self._tr("start_btn"))

        for key, sw in self.theme_swatches.items():
            sw.setToolTip(self._tr(f"theme_{key}"))

        self.welcome_quality_sel.set_items(
            get_video_qualities(lang),
            self.settings.get("default_quality", "1080"),
        )
        self.browser_select.set_items(
            get_browser_choices(lang),
            self.settings.get("browser_cookies", "none"),
        )

        self.url_input.setPlaceholderText(self._tr("input_ph"))
        self.paste_btn.setToolTip(self._tr("paste_tip"))
        self.dir_btn.setToolTip(self._tr("dir_tip", dir=self.out_dir))
        self.seg_toggle.set_items([("video", self._tr("video")), ("audio", self._tr("audio"))])
        self._refresh_modes()
        self._update_primary_cta(self.url_input.text())

        self.empty_title.setText(self._tr("empty_title"))
        self.empty_sub.setText(self._tr("empty_sub"))
        self.clear_btn.setText(self._tr("clear_done"))

        if self.all_search_items:
            self.tab_search_btn.setText(self._tr("tab_results_n", n=len(self.all_search_items)))
        else:
            self.tab_search_btn.setText(self._tr("tab_results"))

        if self.cards:
            self.tab_queue_btn.setText(self._tr("tab_queue_n", n=len(self.cards)))
        else:
            self.tab_queue_btn.setText(self._tr("tab_queue"))

        for sc in self.search_cards:
            sc.set_lang(self._tr("download"), self._tr("queued"))
        for c in self.cards:
            c.set_lang(self._tr("open_folder"), self._tr("saved"))

        tray_on = bool(self.settings.get("minimize_to_tray", True))
        self.tray_hint_lbl.setText(self._tr("tray_hint_on" if tray_on else "tray_hint_off"))
        self.prefs_btn.setText(self._tr("back_dl" if self.root_stack.currentIndex() == 0 else "prefs"))
        self.logs_btn.setText(self._tr("logs"))

        if hasattr(self, "act_show"):
            self.act_show.setText(self._tr("tray_open"))
            self.act_paste.setText(self._tr("tray_paste"))
            self.act_quit.setText(self._tr("tray_quit"))

    def _update_primary_cta(self, text: str) -> None:
        ink = self._theme()["ink"]
        clean = (text or "").strip()
        if not clean or URL_CHECK_RE.match(clean):
            self.dl_btn.setText(self._tr("download"))
            self.dl_btn.setIcon(render_svg_icon("download", ink, 15))
        else:
            self.dl_btn.setText(self._tr("search"))
            self.dl_btn.setIcon(render_svg_icon("search", ink, 15))

    def _sync_search_quality_badges(self) -> None:
        q_lbl = self.mode_select.current_tag()
        for sc in self.search_cards:
            sc.set_quality_label(q_lbl)

    def _on_browser_cookies_changed(self, browser_key: str) -> None:
        self.settings["browser_cookies"] = browser_key or "none"
        save_settings(self.settings)

    def check_for_updates(self, silent: bool = False) -> None:
        if self.upd_check_worker and self.upd_check_worker.isRunning():
            return
        if self.upd_apply_worker and self.upd_apply_worker.isRunning():
            return
        if not silent:
            self.upd_btn.setEnabled(False)
            self.upd_btn.setText(self._tr("upd_checking"))
            self.upd_s.setText(self._tr("upd_sub_idle"))
        self.upd_check_worker = UpdateCheckWorker()
        self.upd_check_worker.result_signal.connect(
            lambda has_new, tag, url, err, s=silent: self._on_update_checked(has_new, tag, url, err, s)
        )
        self.upd_check_worker.start()

    def _on_update_checked(self, has_new: bool, tag: str, dl_url: str, err: str, silent: bool) -> None:
        self.upd_btn.setEnabled(True)
        if err:
            if not silent:
                self.upd_s.setText(self._tr("upd_sub_err"))
                self.upd_btn.setText(self._tr("upd_check"))
            return
        if has_new:
            self.latest_update_tag = tag
            self.latest_update_url = dl_url
            accent = self._theme()["accent"]
            self.upd_s.setText(self._tr("upd_sub_avail", tag=tag))
            self.upd_s.setStyleSheet(f"font-size: 12px; color: {accent}; font-weight: 500;")
            self.upd_btn.setText(self._tr("upd_install", tag=tag))
            self.footer_upd_btn.setText(self._tr("upd_pill", tag=tag))
            self.footer_upd_btn.setVisible(True)
        else:
            self.latest_update_tag = ""
            self.latest_update_url = ""
            self.footer_upd_btn.setVisible(False)
            if not silent:
                self.upd_s.setText(self._tr("upd_sub_latest", tag=tag or f"v{APP_VERSION}"))
                self.upd_s.setStyleSheet("font-size: 12px; color: #8F95A3;")
                self.upd_btn.setText(self._tr("upd_check"))

    def _on_update_btn_clicked(self) -> None:
        if self.latest_update_tag and self.latest_update_url:
            self._apply_update()
        else:
            self.check_for_updates(silent=False)

    def _apply_update(self) -> None:
        if not self.latest_update_url:
            return
        if not getattr(sys, "frozen", False):
            QDesktopServices.openUrl(QUrl(f"https://github.com/{GITHUB_REPO}/releases/latest"))
            self.upd_s.setText(self._tr("upd_source_hint"))
            return
        if self.upd_apply_worker and self.upd_apply_worker.isRunning():
            return
        self.upd_btn.setEnabled(False)
        self.footer_upd_btn.setEnabled(False)
        self.upd_btn.setText(self._tr("upd_installing"))
        self.footer_upd_btn.setText(self._tr("upd_installing"))
        self.upd_apply_worker = UpdateApplyWorker(self.latest_update_url, self.latest_update_tag)
        self.upd_apply_worker.progress_signal.connect(self._on_update_progress)
        self.upd_apply_worker.done_signal.connect(self._on_update_downloaded)
        self.upd_apply_worker.start()

    def _on_update_progress(self, pct: int) -> None:
        self.upd_s.setText(self._tr("upd_sub_dl", pct=pct))
        self.footer_upd_btn.setText(f"{pct}%")

    def _on_update_downloaded(self, ok: bool, path_or_err: str) -> None:
        if not ok:
            self.upd_btn.setEnabled(True)
            self.footer_upd_btn.setEnabled(True)
            if path_or_err == "NO_ASSET":
                QDesktopServices.openUrl(QUrl(f"https://github.com/{GITHUB_REPO}/releases/latest"))
                self.upd_s.setText(self._tr("upd_source_hint"))
            else:
                self.upd_s.setText(self._tr("upd_sub_err"))
                self.log_box.append(f"ERR update: {path_or_err}")
            self.upd_btn.setText(self._tr("upd_check"))
            return

        new_file = path_or_err
        exe = sys.executable
        try:
            if sys.platform == "win32":
                if Path(new_file).name.lower().startswith("grootdownloader-setup"):
                    subprocess.Popen([new_file, "/SILENT", "/CLOSEAPPLICATIONS", "/RESTARTAPPLICATIONS"])
                else:
                    cmd_path = os.path.join(tempfile.gettempdir(), "groot_updater.cmd")
                    with open(cmd_path, "w", encoding="utf-8") as cf:
                        cf.write(
                            f"@echo off\n"
                            f"timeout /t 2 /nobreak >nul\n"
                            f'move /y "{new_file}" "{exe}"\n'
                            f'start "" "{exe}"\n'
                        )
                    subprocess.Popen(["cmd", "/c", cmd_path], creationflags=0x08000000)
                QApplication.quit()
            else:
                os.chmod(new_file, 0o755)
                os.replace(new_file, exe)
                QProcess.startDetached(exe, [])
                QApplication.quit()
        except Exception as e:
            self.upd_btn.setEnabled(True)
            self.footer_upd_btn.setEnabled(True)
            self.upd_s.setText(self._tr("upd_sub_err"))
            self.log_box.append(f"ERR apply update: {e}")

    def _on_default_quality_changed(self, q_val: str) -> None:
        self.settings["default_quality"] = q_val
        save_settings(self.settings)
        if self.seg_toggle.current_index() == 0:
            self.mode_select.set_items(get_video_qualities(self.settings.get("lang", "ru")), q_val)
            self._sync_search_quality_badges()

    def _on_tray_pref_changed(self, val: bool) -> None:
        self.settings["minimize_to_tray"] = val
        save_settings(self.settings)
        self.tray_hint_lbl.setText(self._tr("tray_hint_on" if val else "tray_hint_off"))

    def _on_meta_pref_changed(self, val: bool) -> None:
        self.settings["embed_metadata"] = val
        save_settings(self.settings)

    def _finish_onboarding(self) -> None:
        self.settings["onboarded"] = True
        save_settings(self.settings)
        self.root_stack.setCurrentIndex(1)
        self.prefs_btn.setText(self._tr("prefs"))
        self.logs_btn.setVisible(True)

    def _toggle_prefs_view(self) -> None:
        if self.root_stack.currentIndex() == 0:
            self._finish_onboarding()
        else:
            self.root_stack.setCurrentIndex(0)
            self.prefs_btn.setText(self._tr("back_dl"))

    def _switch_center_tab(self, idx: int) -> None:
        self.center_stack.setCurrentIndex(idx)
        self.tab_search_btn.setChecked(idx == 1)
        self.tab_queue_btn.setChecked(idx == 2)
        self.filter_wrap.setVisible(idx == 1 and bool(self.all_search_items))
        self.clear_btn.setVisible(idx == 2 and any(c.finished for c in self.cards))

    def _toggle_logs(self, checked: bool) -> None:
        if self.root_stack.currentIndex() == 0:
            self.root_stack.setCurrentIndex(1)
            self.prefs_btn.setText(self._tr("prefs"))
        self._log_anim.stop()
        if checked:
            self.log_box.setVisible(True)
            self._log_anim.setStartValue(self.log_box.maximumHeight())
            self._log_anim.setEndValue(136)
        else:
            self._log_anim.setStartValue(self.log_box.maximumHeight())
            self._log_anim.setEndValue(0)
        self._log_anim.start()

    def _on_log_anim_done(self) -> None:
        if not self.logs_btn.isChecked():
            self.log_box.setVisible(False)

    def _refresh_modes(self) -> None:
        lang = self.settings.get("lang", "ru")
        is_video = self.seg_toggle.current_index() == 0
        if is_video:
            cur = self.mode_select.current_data()
            v_items = get_video_qualities(lang)
            sel = cur if any(val == cur for _, val, _ in v_items) else self.settings.get("default_quality", "1080")
            self.mode_select.set_items(v_items, sel)
        else:
            cur = self.mode_select.current_data()
            a_items = get_audio_qualities(lang)
            sel = cur if any(val == cur for _, val, _ in a_items) else "mp3"
            self.mode_select.set_items(a_items, sel)
        self._rebuild_filter_pills(is_video)
        self._sync_search_quality_badges()

    def _rebuild_filter_pills(self, is_video: bool) -> None:
        if not hasattr(self, "filter_layout"):
            return
        for btn in self.filter_btns.values():
            self.filter_layout.removeWidget(btn)
            btn.deleteLater()
        self.filter_btns.clear()
        self.source_filter = "__ALL__"
        keys = (("__ALL__", self._tr("filter_all")), ("YouTube", "YouTube"), ("Shorts", "Shorts")) if is_video else (
            ("__ALL__", self._tr("filter_all")),
            ("YouTube", "YouTube"),
            ("YT Music", "YT Music"),
            ("SoundCloud", "SoundCloud"),
        )
        for src_key, label in keys:
            fb = QPushButton(label)
            fb.setObjectName("filterPill")
            fb.setCheckable(True)
            fb.setChecked(src_key == "__ALL__")
            fb.clicked.connect(lambda _=False, s=src_key: self._set_source_filter(s))
            self.filter_btns[src_key] = fb
            self.filter_layout.addWidget(fb)

    def _init_tray(self) -> None:
        t = self._theme()
        self.icon = make_tray_icon(t["accent"], t["ink"])
        self.setWindowIcon(self.icon)
        self.tray = QSystemTrayIcon(self.icon, self)
        self.tray.setToolTip("Groot Downloader")
        menu = QMenu()

        self.act_show = QAction(self._tr("tray_open"), self)
        self.act_show.triggered.connect(self.show_window)
        menu.addAction(self.act_show)

        self.act_paste = QAction(self._tr("tray_paste"), self)
        self.act_paste.triggered.connect(self._paste_and_download)
        menu.addAction(self.act_paste)

        menu.addSeparator()

        self.act_quit = QAction(self._tr("tray_quit"), self)
        self.act_quit.triggered.connect(QApplication.quit)
        menu.addAction(self.act_quit)

        self.tray.setContextMenu(menu)
        self.tray.activated.connect(self._on_tray_activated)
        self.tray.show()

    def _bind_shortcuts(self) -> None:
        sc = QShortcut(QKeySequence("Ctrl+V"), self)
        sc.activated.connect(self._on_global_paste)

    def _on_global_paste(self) -> None:
        if self.root_stack.currentIndex() == 1 and not self.url_input.hasFocus():
            self._paste_from_clipboard()
        elif self.url_input.hasFocus():
            self.url_input.paste()

    def _paste_from_clipboard(self) -> None:
        txt = (QApplication.clipboard().text() or "").strip()
        if txt:
            self.url_input.setText(txt)
            self.url_input.setFocus()

    def _paste_and_download(self) -> None:
        txt = (QApplication.clipboard().text() or "").strip()
        if txt:
            self._finish_onboarding()
            self.url_input.setText(txt)
            self.handle_submit()

    def _on_tray_activated(self, reason: QSystemTrayIcon.ActivationReason) -> None:
        if reason in (
            QSystemTrayIcon.ActivationReason.Trigger,
            QSystemTrayIcon.ActivationReason.DoubleClick,
        ):
            self.show_window()

    def show_window(self) -> None:
        if _supports_window_opacity():
            self.setWindowOpacity(0.0)
            self.showNormal()
            self.activateWindow()
            anim = QPropertyAnimation(self, b"windowOpacity", self)
            anim.setDuration(160)
            anim.setStartValue(0.0)
            anim.setEndValue(1.0)
            anim.setEasingCurve(QEasingCurve.Type.OutCubic)
            anim.start()
            self._show_anim = anim
        else:
            self.showNormal()
            self.activateWindow()

    def dragEnterEvent(self, event) -> None:
        if event.mimeData().hasUrls() or event.mimeData().hasText():
            event.acceptProposedAction()

    def dropEvent(self, event) -> None:
        md = event.mimeData()
        txt = ""
        if md.hasUrls():
            txt = md.urls()[0].toString()
        elif md.hasText():
            txt = md.text()
        if txt.strip():
            self._finish_onboarding()
            self.url_input.setText(txt.strip())
            self.handle_submit()

    def closeEvent(self, event) -> None:
        if self.settings.get("minimize_to_tray", True):
            event.ignore()
            self.hide()
            self.tray.showMessage(
                "Groot Downloader",
                self._tr("tray_hidden"),
                QSystemTrayIcon.MessageIcon.Information,
                1800,
            )
        else:
            QApplication.quit()

    def choose_dir(self) -> None:
        chosen = QFileDialog.getExistingDirectory(self, self._tr("dlg_dir"), self.out_dir)
        if chosen:
            self.out_dir = chosen
            self.settings["out_dir"] = chosen
            save_settings(self.settings)
            short_name = Path(self.out_dir).name or self.out_dir
            self.dir_btn.setText(short_name)
            self.dir_btn.setToolTip(self._tr("dir_tip", dir=self.out_dir))
            self.welcome_dir_sub.setText(self.out_dir)

    def handle_submit(self) -> None:
        target = self.url_input.text().strip()
        if not target:
            return
        if URL_CHECK_RE.match(target):
            source = self._guess_source(target)
            self.enqueue_download(target, target, source)
            self.url_input.clear()
        else:
            self.start_search(target)

    def _guess_source(self, url: str) -> str:
        low = url.lower()
        if "music.youtube.com" in low:
            return "YT Music"
        if "youtube.com" in low or "youtu.be" in low:
            return "YouTube"
        if "soundcloud.com" in low:
            return "SoundCloud"
        if "tiktok.com" in low:
            return "TikTok"
        if "instagram.com" in low:
            return "Instagram"
        return "Web"

    def start_search(self, query: str) -> None:
        self._clear_search_widgets()
        self.all_search_items = []
        is_video = self.seg_toggle.current_index() == 0
        self._rebuild_filter_pills(is_video)
        self.tab_search_btn.setVisible(True)
        self.tab_search_btn.setText(self._tr("tab_results"))
        where = "YouTube" if is_video else "YouTube, YT Music, SoundCloud"
        self.search_status_lbl.setText(self._tr("searching", q=query, where=where))
        self.search_status_lbl.setVisible(True)
        self.filter_wrap.setVisible(False)
        self._switch_center_tab(1)

        if self.search_worker and self.search_worker.isRunning():
            self.search_worker.quit()
        self.search_worker = SearchWorker(query, is_video=is_video)
        self.search_worker.log_signal.connect(self.log_box.append)
        self.search_worker.results_ready.connect(self._on_search_results)
        self.search_worker.start()

    def _on_search_results(self, query: str, items: list[dict]) -> None:
        self.all_search_items = items
        self.tab_search_btn.setText(self._tr("tab_results_n", n=len(items)))
        if not items:
            self.search_status_lbl.setText(self._tr("not_found", q=query))
            self.search_status_lbl.setVisible(True)
            self.filter_wrap.setVisible(False)
            return
        self.search_status_lbl.setVisible(False)
        self.filter_wrap.setVisible(True)
        self._render_filtered_results()

    def _set_source_filter(self, src_key: str) -> None:
        self.source_filter = src_key
        for k, btn in self.filter_btns.items():
            btn.setChecked(k == src_key)
        self._render_filtered_results()

    def _clear_search_widgets(self) -> None:
        for sc in self.search_cards:
            self.search_layout.removeWidget(sc)
            sc.deleteLater()
        self.search_cards = []

    def _render_filtered_results(self) -> None:
        self._clear_search_widgets()
        t = self._theme()
        q_lbl = self.mode_select.current_tag()
        filtered = (
            self.all_search_items
            if self.source_filter == "__ALL__"
            else [x for x in self.all_search_items if x["source"] == self.source_filter]
        )
        for item in filtered:
            sc = SearchResultCard(
                item,
                q_lbl,
                accent=t["accent"],
                ink=t["ink"],
                dl_text=self._tr("download"),
                queued_text=self._tr("queued"),
            )
            sc.download_requested.connect(self._on_pick_search_result)
            self.search_cards.append(sc)
            self.search_layout.insertWidget(self.search_layout.count() - 1, sc)

    def _on_pick_search_result(self, item: dict) -> None:
        self.enqueue_download(item["url"], item["title"], item["source"])

    def enqueue_download(self, target_url: str, display_title: str, source: str) -> None:
        mode = self.mode_select.current_data()
        badge = self.mode_select.current_tag()
        accent = self._theme()["accent"]
        card = DownloadTaskCard(
            display_title,
            badge,
            source,
            self.out_dir,
            accent=accent,
            queued_text=self._tr("queued"),
            open_text=self._tr("open_folder"),
        )
        self.cards.insert(0, card)
        self.queue_layout.insertWidget(0, card)
        self.tab_queue_btn.setVisible(True)
        self.tab_queue_btn.setText(self._tr("tab_queue_n", n=len(self.cards)))
        if self.center_stack.currentIndex() == 0:
            self._switch_center_tab(2)

        self.queue.append((target_url, mode, card))
        self._pump_queue()

    def _pump_queue(self) -> None:
        if self.worker is not None and self.worker.isRunning():
            return
        if not self.queue:
            return
        target, mode, card = self.queue.popleft()
        embed_meta = bool(self.settings.get("embed_metadata", True))
        lang = self.settings.get("lang", "ru")
        browser_cookies = self.settings.get("browser_cookies", "none")
        self.worker = DownloadWorker(
            target,
            mode,
            self.out_dir,
            embed_meta=embed_meta,
            lang=lang,
            browser_cookies=browser_cookies,
        )
        self.worker.log_signal.connect(self.log_box.append)
        self.worker.title_signal.connect(card.set_title)
        self.worker.progress_signal.connect(card.set_progress)
        self.worker.done_signal.connect(lambda ok, msg, c=card: self._on_done(c, ok, msg))
        self.worker.start()

    def _on_done(self, card: DownloadTaskCard, ok: bool, msg: str) -> None:
        card.set_done(ok, msg)
        if self.center_stack.currentIndex() == 2:
            self.clear_btn.setVisible(any(c.finished for c in self.cards))
        if not self.isVisible():
            self.tray.showMessage("Groot Downloader", msg, QSystemTrayIcon.MessageIcon.Information, 2500)
        self._pump_queue()

    def _clear_completed(self) -> None:
        keep: list[DownloadTaskCard] = []
        for card in self.cards:
            if card.finished:
                self.queue_layout.removeWidget(card)
                card.deleteLater()
            else:
                keep.append(card)
        self.cards = keep
        self.tab_queue_btn.setText(self._tr("tab_queue_n", n=len(self.cards)))
        self.clear_btn.setVisible(False)
        if not self.cards:
            self.tab_queue_btn.setVisible(False)
            self._switch_center_tab(1 if self.all_search_items else 0)


def main() -> None:
    os.environ.pop("QT_STYLE_OVERRIDE", None)
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setQuitOnLastWindowClosed(False)
    win = GrootDownloaderWindow()
    win.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
