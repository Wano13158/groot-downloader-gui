#!/usr/bin/env python3
"""Groot Downloader GUI — cross-platform (Windows & Linux) system tray media & music downloader."""
from collections import deque
import os
import re
import subprocess
import sys
from pathlib import Path

from PyQt6.QtCore import (
    QByteArray,
    QEasingCurve,
    QPointF,
    QPropertyAnimation,
    QRectF,
    QSize,
    Qt,
    QThread,
    QUrl,
    QVariantAnimation,
    pyqtSignal,
)
from PyQt6.QtGui import (
    QAction,
    QColor,
    QDesktopServices,
    QFont,
    QIcon,
    QKeySequence,
    QPainter,
    QPixmap,
    QShortcut,
)
from PyQt6.QtSvg import QSvgRenderer
from PyQt6.QtWidgets import (
    QApplication,
    QComboBox,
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

PROGRESS_RE = re.compile(r"\[download\]\s+(\d+(?:\.\d+)?)%")
DEST_RE = re.compile(r"\[(?:download|ExtractAudio|Merger)\]\s+(?:Destination:|Merging formats into)\s+(.+)$")

# Unified 1.5px stroke monochrome SVG icon library
ICONS_SVG = {
    "download": (
        '<svg viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="1.75" '
        'stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M12 3v12"/><path d="m7 10 5 5 5-5"/><path d="M5 20h14"/></svg>'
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


def make_tray_icon() -> QIcon:
    pm = QPixmap(64, 64)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setBrush(QColor("#5E6AD2"))
    p.setPen(Qt.PenStyle.NoPen)
    p.drawRoundedRect(6, 6, 52, 52, 14, 14)
    svg_bytes = QByteArray(ICONS_SVG["download"].format(color="#FFFFFF").encode("utf-8"))
    QSvgRenderer(svg_bytes).render(p, QRectF(16, 16, 32, 32))
    p.end()
    return QIcon(pm)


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

        # Outer track
        p.setBrush(QColor("#131417"))
        p.setPen(QColor("#2C303A"))
        p.drawRoundedRect(QRectF(0.5, 0.5, self.width() - 1, self.height() - 1), 8, 8)

        n = len(self.items)
        pad = 3.0
        seg_w = (self.width() - pad * 2) / max(1, n)
        seg_h = self.height() - pad * 2

        # Sliding pill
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
            icon = render_svg_icon(icon_name, color=color, size=14)
            icon_pm = icon.pixmap(QSize(14, 14))
            fm = p.fontMetrics()
            text_w = fm.horizontalAdvance(label)
            total_w = 14 + 6 + text_w
            start_x = seg_rect.x() + (seg_rect.width() - total_w) / 2
            icon_y = seg_rect.y() + (seg_rect.height() - 14) / 2
            p.drawPixmap(QPointF(start_x, icon_y), icon_pm)
            text_rect = QRectF(start_x + 20, seg_rect.y(), text_w + 4, seg_rect.height())
            p.drawText(text_rect, Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, label)
        p.end()


class CleanComboBox(QComboBox):
    """QComboBox with crisp vector chevron icon painted on the right."""

    def paintEvent(self, event) -> None:
        super().paintEvent(event)
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        pm = render_svg_icon("chevron", "#8F95A3", 13).pixmap(QSize(13, 13))
        x = self.width() - 22
        y = (self.height() - 13) / 2
        p.drawPixmap(QPointF(x, y), pm)
        p.end()


class AnimatedProgressBar(QProgressBar):
    """Slim 6px progress bar with smooth OutCubic interpolation and crisp rounded track."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setRange(0, 100)
        self.setValue(0)
        self.setFixedHeight(6)
        self.setTextVisible(False)
        self._anim = QPropertyAnimation(self, b"value", self)
        self._anim.setDuration(180)
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)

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
            p.setBrush(QColor("#5E6AD2"))
            p.drawRoundedRect(QRectF(0, 0, min(w, fill_w), h), r, r)
        p.end()


class DownloadWorker(QThread):
    log_signal = pyqtSignal(str)
    title_signal = pyqtSignal(str)
    progress_signal = pyqtSignal(int, str)
    done_signal = pyqtSignal(bool, str)

    def __init__(self, target: str, mode: str, out_dir: str):
        super().__init__()
        self.target = target.strip()
        self.mode = mode
        self.out_dir = out_dir

    def run(self) -> None:
        os.makedirs(self.out_dir, exist_ok=True)
        out_tmpl = os.path.join(self.out_dir, "%(title).100s.%(ext)s")

        cmd = ["yt-dlp", "--newline", "--no-playlist", "-o", out_tmpl]
        target = self.target

        if self.mode == "mp3":
            cmd += ["-x", "--audio-format", "mp3", "--audio-quality", "0", "--embed-thumbnail", "--add-metadata"]
        elif self.mode == "720":
            cmd += ["-f", "bv*[height<=720][ext=mp4]+ba[ext=m4a]/b[height<=720]/b", "--merge-output-format", "mp4"]
        elif self.mode == "best":
            cmd += ["-f", "bv*[ext=mp4]+ba[ext=m4a]/b[ext=mp4]/b", "--merge-output-format", "mp4"]
        elif self.mode == "yt_music":
            cmd += ["-x", "--audio-format", "mp3", "--audio-quality", "0", "--embed-thumbnail", "--add-metadata"]
            if not target.startswith("http"):
                target = f"ytsearch1:{target}"
        elif self.mode == "sc_music":
            cmd += ["-x", "--audio-format", "mp3", "--audio-quality", "0", "--embed-thumbnail", "--add-metadata"]
            if not target.startswith("http"):
                target = f"scsearch1:{target}"

        cmd.append(target)
        self.log_signal.emit(f"> {' '.join(cmd)}")
        self.progress_signal.emit(4, "Подготовка")

        try:
            startupinfo = None
            if sys.platform == "win32":
                startupinfo = subprocess.STARTUPINFO()
                startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
            proc = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                errors="replace",
                startupinfo=startupinfo,
            )
            assert proc.stdout is not None
            for line in proc.stdout:
                line = line.rstrip()
                if not line:
                    continue
                self.log_signal.emit(line)
                dm = DEST_RE.search(line)
                if dm:
                    raw_path = dm.group(1).strip().strip('"')
                    stem = Path(raw_path).stem
                    clean_stem = re.sub(r"\.f\d+$", "", stem)
                    if clean_stem:
                        self.title_signal.emit(clean_stem)
                pm = PROGRESS_RE.search(line)
                if pm:
                    pct = max(4, min(98, int(float(pm.group(1)))))
                    self.progress_signal.emit(pct, f"Загрузка {pct}%")
                elif "[ExtractAudio]" in line or "[Merger]" in line:
                    self.progress_signal.emit(99, "Обработка")
            rc = proc.wait()
            if rc == 0:
                self.progress_signal.emit(100, "Сохранено")
                self.done_signal.emit(True, "Сохранено")
            else:
                self.done_signal.emit(False, f"Ошибка (код {rc})")
        except FileNotFoundError:
            self.done_signal.emit(False, "Установите yt-dlp и ffmpeg")
        except Exception as e:
            self.done_signal.emit(False, f"Ошибка: {e}")


class DownloadTaskCard(QFrame):
    def __init__(self, target: str, badge: str, out_dir: str):
        super().__init__()
        self.out_dir = out_dir
        self.finished = False
        self.setObjectName("taskCard")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 12, 16, 12)
        layout.setSpacing(8)

        top = QHBoxLayout()
        top.setSpacing(8)

        self.badge_lbl = QLabel(badge)
        self.badge_lbl.setObjectName("formatBadge")
        top.addWidget(self.badge_lbl)

        self.title_lbl = QLabel(target)
        self.title_lbl.setStyleSheet("font-size: 13px; font-weight: 600; color: #F2F3F5;")
        top.addWidget(self.title_lbl, 1)

        self.status_lbl = QLabel("В очереди")
        self.status_lbl.setStyleSheet("font-size: 12px; color: #8F95A3;")
        top.addWidget(self.status_lbl)

        self.open_btn = QPushButton("Открыть папку")
        self.open_btn.setObjectName("ghostBtn")
        self.open_btn.setIcon(render_svg_icon("folder", "#8F95A3", 14))
        self.open_btn.setIconSize(QSize(14, 14))
        self.open_btn.setVisible(False)
        self.open_btn.clicked.connect(self._open_folder)
        top.addWidget(self.open_btn)

        layout.addLayout(top)

        self.bar = AnimatedProgressBar()
        layout.addWidget(self.bar)

        # Smooth height reveal animation (reliable across all compositors & QScrollArea)
        target_h = max(66, self.sizeHint().height())
        self.setMaximumHeight(0)
        self._reveal = QPropertyAnimation(self, b"maximumHeight", self)
        self._reveal.setDuration(190)
        self._reveal.setStartValue(0)
        self._reveal.setEndValue(target_h)
        self._reveal.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._reveal.finished.connect(lambda: self.setMaximumHeight(16777215))
        self._reveal.start()

    def set_title(self, title: str) -> None:
        self.title_lbl.setText(title)

    def set_progress(self, pct: int, status: str) -> None:
        self.bar.set_smooth_value(pct)
        self.status_lbl.setText(status)

    def set_done(self, ok: bool, msg: str) -> None:
        self.finished = True
        self.bar.set_smooth_value(100 if ok else 0)
        self.status_lbl.setText(msg)
        if ok:
            self.status_lbl.setStyleSheet("font-size: 12px; color: #5E6AD2; font-weight: 600;")
            self.open_btn.setVisible(True)
        else:
            self.status_lbl.setStyleSheet("font-size: 12px; color: #E5534B; font-weight: 500;")

    def _open_folder(self) -> None:
        QDesktopServices.openUrl(QUrl.fromLocalFile(self.out_dir))


class GrootDownloaderWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Groot Downloader")
        self.resize(760, 540)
        self.setMinimumSize(640, 460)
        self.setAcceptDrops(True)
        self.icon = make_tray_icon()
        self.setWindowIcon(self.icon)

        self.out_dir = str(Path.home() / "Downloads" / "GrootDownloader")
        self.queue: deque[tuple[str, str, DownloadTaskCard]] = deque()
        self.worker: DownloadWorker | None = None
        self.cards: list[DownloadTaskCard] = []

        self._init_ui()
        self._init_tray()
        self._bind_shortcuts()

    def _init_ui(self) -> None:
        self.setStyleSheet("""
            QMainWindow, QWidget#rootWidget {
                background-color: #131417;
                color: #F2F3F5;
                font-family: "Inter", "Segoe UI", system-ui, sans-serif;
            }
            QFrame#inputCard {
                background-color: #1B1D22;
                border: none;
                border-radius: 12px;
            }
            QFrame#taskCard {
                background-color: #1B1D22;
                border-radius: 10px;
                border: none;
            }
            QLabel#formatBadge {
                background-color: #252830;
                color: #C4C9D4;
                border-radius: 4px;
                padding: 2px 6px;
                font-size: 11px;
                font-weight: 600;
            }
            QLineEdit#urlInput {
                background-color: #131417;
                border: 1px solid #2C303A;
                border-radius: 8px;
                padding: 8px 12px;
                color: #F2F3F5;
                font-size: 13px;
            }
            QLineEdit#urlInput:focus {
                border: 1px solid #5E6AD2;
            }
            QComboBox {
                background-color: #252830;
                border: none;
                border-radius: 8px;
                padding: 6px 28px 6px 12px;
                color: #F2F3F5;
                font-size: 12px;
                font-weight: 500;
                min-height: 20px;
            }
            QComboBox:hover { background-color: #2E323C; }
            QComboBox::drop-down { border: none; width: 24px; }
            QComboBox QAbstractItemView {
                background-color: #1B1D22;
                border: 1px solid #2C303A;
                border-radius: 8px;
                selection-background-color: #252830;
                color: #F2F3F5;
                padding: 4px;
                outline: none;
            }
            QPushButton#primaryBtn {
                background-color: #5E6AD2;
                border: none;
                border-radius: 8px;
                padding: 0px 18px;
                color: #FFFFFF;
                font-weight: 600;
                font-size: 13px;
            }
            QPushButton#primaryBtn:hover { background-color: #6E79E0; }
            QPushButton#primaryBtn:pressed { background-color: #4B56C0; }
            QPushButton#primaryBtn:disabled {
                background-color: #252830;
                color: #5A606E;
            }
            QPushButton#pillBtn {
                background-color: #252830;
                border: none;
                border-radius: 16px;
                padding: 6px 12px;
                color: #C4C9D4;
                font-size: 12px;
                font-weight: 500;
            }
            QPushButton#pillBtn:hover { background-color: #2E323C; color: #F2F3F5; }
            QPushButton#pillBtn:pressed { background-color: #131417; }
            QPushButton#ghostBtn {
                background-color: transparent;
                border: none;
                border-radius: 6px;
                padding: 4px 10px;
                color: #8F95A3;
                font-size: 12px;
                font-weight: 500;
            }
            QPushButton#ghostBtn:hover { background-color: #252830; color: #F2F3F5; }
            QPushButton#ghostBtn:pressed { background-color: #1B1D22; }
            QPushButton#ghostBtn:checked { background-color: #252830; color: #F2F3F5; }
            QPushButton#iconBtn {
                background-color: #252830;
                border: none;
                border-radius: 8px;
                padding: 0px 10px;
            }
            QPushButton#iconBtn:hover { background-color: #2E323C; }
            QPushButton#iconBtn:pressed { background-color: #131417; }
            QProgressBar {
                background-color: #252830;
                border: none;
                border-radius: 2px;
                height: 4px;
            }
            QProgressBar::chunk {
                background-color: #5E6AD2;
                border-radius: 2px;
            }
            QScrollArea, QWidget#queueContainer, QWidget#queueViewport {
                border: none;
                background: transparent;
            }
            QScrollBar:vertical { background: transparent; width: 8px; margin: 0px; }
            QScrollBar::handle:vertical { background: #2C303A; border-radius: 4px; min-height: 24px; }
            QScrollBar::handle:vertical:hover { background: #3E4350; }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0px; }
            QTextEdit#logBox {
                background-color: #1B1D22;
                border: 1px solid #2C303A;
                border-radius: 8px;
                padding: 10px 12px;
                color: #8F95A3;
                font-family: "JetBrains Mono", "Consolas", monospace;
                font-size: 11px;
            }
            QToolTip {
                background-color: #252830;
                color: #F2F3F5;
                border: 1px solid #2C303A;
                border-radius: 6px;
                padding: 4px 8px;
                font-size: 12px;
            }
            QMenu {
                background-color: #1B1D22;
                border: 1px solid #2C303A;
                border-radius: 8px;
                padding: 4px;
                color: #F2F3F5;
            }
            QMenu::item { padding: 6px 16px; border-radius: 4px; }
            QMenu::item:selected { background-color: #252830; }
        """)

        central = QWidget()
        central.setObjectName("rootWidget")
        root = QVBoxLayout(central)
        root.setContentsMargins(24, 24, 24, 16)
        root.setSpacing(16)

        # --- Top Input Deck ---
        card = QFrame()
        card.setObjectName("inputCard")
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(16, 16, 16, 16)
        card_layout.setSpacing(12)

        row1 = QHBoxLayout()
        row1.setSpacing(8)

        self.url_input = QLineEdit()
        self.url_input.setObjectName("urlInput")
        self.url_input.setFixedHeight(40)
        self.url_input.setPlaceholderText("Вставьте ссылку (YouTube, TikTok, Instagram) или название трека")
        self.url_input.returnPressed.connect(self.enqueue_download)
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
        self.dl_btn.clicked.connect(self.enqueue_download)
        row1.addWidget(self.dl_btn)
        card_layout.addLayout(row1)

        row2 = QHBoxLayout()
        row2.setSpacing(8)

        self.seg_toggle = SegmentedToggle([("video", "Видео"), ("audio", "Аудио")])
        self.seg_toggle.changed.connect(lambda _idx: self._refresh_modes())
        row2.addWidget(self.seg_toggle)

        self.mode_combo = CleanComboBox()
        self.mode_combo.setFixedHeight(32)
        self.mode_combo.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToContents)
        self.mode_combo.setSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Fixed)
        row2.addWidget(self.mode_combo)

        row2.addStretch(1)

        self.dir_btn = QPushButton(Path(self.out_dir).name)
        self.dir_btn.setObjectName("pillBtn")
        self.dir_btn.setFixedHeight(32)
        self.dir_btn.setIcon(render_svg_icon("folder", "#8F95A3", 14))
        self.dir_btn.setIconSize(QSize(14, 14))
        self.dir_btn.setToolTip(f"Папка сохранения: {self.out_dir}")
        self.dir_btn.clicked.connect(self.choose_dir)
        row2.addWidget(self.dir_btn)

        card_layout.addLayout(row2)
        root.addWidget(card)
        self._refresh_modes()

        # --- Center: Empty State / Queue ---
        self.center_stack = QStackedWidget()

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

        empty_title = QLabel("Готов к загрузке")
        empty_title.setStyleSheet("font-size: 16px; font-weight: 600; color: #F2F3F5;")
        empty_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        empty_l.addWidget(empty_title)

        empty_sub = QLabel("Вставьте ссылку или перетащите её в окно, чтобы начать")
        empty_sub.setStyleSheet("font-size: 13px; color: #8F95A3;")
        empty_sub.setAlignment(Qt.AlignmentFlag.AlignCenter)
        empty_l.addWidget(empty_sub)
        self.center_stack.addWidget(empty_w)

        queue_page = QWidget()
        qp_layout = QVBoxLayout(queue_page)
        qp_layout.setContentsMargins(0, 0, 0, 0)
        qp_layout.setSpacing(8)

        q_header = QHBoxLayout()
        q_lbl = QLabel("Очередь загрузок")
        q_lbl.setStyleSheet("font-size: 12px; font-weight: 600; color: #8F95A3;")
        q_header.addWidget(q_lbl)
        q_header.addStretch(1)

        self.clear_btn = QPushButton("Очистить завершённые")
        self.clear_btn.setObjectName("ghostBtn")
        self.clear_btn.setVisible(False)
        self.clear_btn.clicked.connect(self._clear_completed)
        q_header.addWidget(self.clear_btn)
        qp_layout.addLayout(q_header)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.viewport().setObjectName("queueViewport")
        self.queue_container = QWidget()
        self.queue_container.setObjectName("queueContainer")
        self.queue_layout = QVBoxLayout(self.queue_container)
        self.queue_layout.setContentsMargins(0, 0, 0, 0)
        self.queue_layout.setSpacing(8)
        self.queue_layout.addStretch(1)
        scroll.setWidget(self.queue_container)
        qp_layout.addWidget(scroll, 1)

        self.center_stack.addWidget(queue_page)
        root.addWidget(self.center_stack, 1)

        # --- Smooth Collapsible Log Drawer ---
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

        # --- Thin Footer ---
        footer = QHBoxLayout()
        footer.setSpacing(8)
        tray_hint = QLabel("Сворачивается в системный трей")
        tray_hint.setStyleSheet("font-size: 12px; color: #5A606E;")
        footer.addWidget(tray_hint)
        footer.addStretch(1)

        self.logs_btn = QPushButton("Логи")
        self.logs_btn.setObjectName("ghostBtn")
        self.logs_btn.setCheckable(True)
        self.logs_btn.setIcon(render_svg_icon("terminal", "#8F95A3", 13))
        self.logs_btn.setIconSize(QSize(13, 13))
        self.logs_btn.toggled.connect(self._toggle_logs)
        footer.addWidget(self.logs_btn)
        root.addLayout(footer)

        self.setCentralWidget(central)

    def _toggle_logs(self, checked: bool) -> None:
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
        self.mode_combo.clear()
        if self.seg_toggle.current_index() == 0:
            self.mode_combo.addItem("Best MP4", "best")
            self.mode_combo.addItem("720p MP4", "720")
        else:
            self.mode_combo.addItem("MP3", "mp3")
            self.mode_combo.addItem("YouTube MP3", "yt_music")
            self.mode_combo.addItem("SoundCloud MP3", "sc_music")
        self.mode_combo.adjustSize()

    def _init_tray(self) -> None:
        self.tray = QSystemTrayIcon(self.icon, self)
        self.tray.setToolTip("Groot Downloader")
        menu = QMenu()

        act_show = QAction("Открыть окно", self)
        act_show.triggered.connect(self.show_window)
        menu.addAction(act_show)

        act_paste = QAction("Скачать из буфера", self)
        act_paste.triggered.connect(self._paste_and_download)
        menu.addAction(act_paste)

        menu.addSeparator()

        act_quit = QAction("Выход", self)
        act_quit.triggered.connect(QApplication.quit)
        menu.addAction(act_quit)

        self.tray.setContextMenu(menu)
        self.tray.activated.connect(self._on_tray_activated)
        self.tray.show()

    def _bind_shortcuts(self) -> None:
        sc = QShortcut(QKeySequence("Ctrl+V"), self)
        sc.activated.connect(self._on_global_paste)

    def _on_global_paste(self) -> None:
        if not self.url_input.hasFocus():
            self._paste_from_clipboard()
        else:
            self.url_input.paste()

    def _paste_from_clipboard(self) -> None:
        txt = (QApplication.clipboard().text() or "").strip()
        if txt:
            self.url_input.setText(txt)
            self.url_input.setFocus()

    def _paste_and_download(self) -> None:
        txt = (QApplication.clipboard().text() or "").strip()
        if txt:
            self.url_input.setText(txt)
            self.enqueue_download()

    def _on_tray_activated(self, reason: QSystemTrayIcon.ActivationReason) -> None:
        if reason in (
            QSystemTrayIcon.ActivationReason.Trigger,
            QSystemTrayIcon.ActivationReason.DoubleClick,
        ):
            self.show_window()

    def show_window(self) -> None:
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
            self.url_input.setText(txt.strip())
            self.enqueue_download()

    def closeEvent(self, event) -> None:
        event.ignore()
        self.hide()
        self.tray.showMessage(
            "Groot Downloader",
            "Приложение свёрнуто в трей",
            QSystemTrayIcon.MessageIcon.Information,
            1800,
        )

    def choose_dir(self) -> None:
        chosen = QFileDialog.getExistingDirectory(self, "Папка для сохранений", self.out_dir)
        if chosen:
            self.out_dir = chosen
            self.dir_btn.setText(Path(self.out_dir).name or self.out_dir)
            self.dir_btn.setToolTip(f"Папка сохранения: {self.out_dir}")

    def enqueue_download(self) -> None:
        target = self.url_input.text().strip()
        if not target:
            return
        mode = self.mode_combo.currentData()
        badge = "MP4" if self.seg_toggle.current_index() == 0 else "MP3"
        card = DownloadTaskCard(target, badge, self.out_dir)
        self.cards.insert(0, card)
        self.queue_layout.insertWidget(0, card)
        self.center_stack.setCurrentIndex(1)
        self.url_input.clear()

        self.queue.append((target, mode, card))
        self._pump_queue()

    def _pump_queue(self) -> None:
        if self.worker is not None and self.worker.isRunning():
            return
        if not self.queue:
            return
        target, mode, card = self.queue.popleft()
        self.worker = DownloadWorker(target, mode, self.out_dir)
        self.worker.log_signal.connect(self.log_box.append)
        self.worker.title_signal.connect(card.set_title)
        self.worker.progress_signal.connect(card.set_progress)
        self.worker.done_signal.connect(lambda ok, msg, c=card: self._on_done(c, ok, msg))
        self.worker.start()

    def _on_done(self, card: DownloadTaskCard, ok: bool, msg: str) -> None:
        card.set_done(ok, msg)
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
        self.clear_btn.setVisible(False)
        if not self.cards:
            self.center_stack.setCurrentIndex(0)


def main() -> None:
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    win = GrootDownloaderWindow()
    win.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
