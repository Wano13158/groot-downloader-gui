#!/usr/bin/env python3
"""Groot Downloader GUI — cross-platform (Windows & Linux) system tray media & music downloader."""
import os
import re
import subprocess
import sys
from pathlib import Path

from PyQt6.QtCore import QThread, Qt, QUrl, pyqtSignal
from PyQt6.QtGui import QAction, QColor, QDesktopServices, QIcon, QPainter, QPixmap
from PyQt6.QtWidgets import (
    QApplication,
    QButtonGroup,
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


def make_tray_icon() -> QIcon:
    pm = QPixmap(64, 64)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setBrush(QColor("#3B82F6"))
    p.setPen(Qt.PenStyle.NoPen)
    p.drawRoundedRect(4, 4, 56, 56, 14, 14)
    p.setPen(QColor("#FFFFFF"))
    font = p.font()
    font.setPointSize(28)
    font.setBold(True)
    p.setFont(font)
    p.drawText(pm.rect(), Qt.AlignmentFlag.AlignCenter, "G")
    p.end()
    return QIcon(pm)


class DownloadWorker(QThread):
    log_signal = pyqtSignal(str)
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
        self.progress_signal.emit(0, "Подготовка...")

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
                m = PROGRESS_RE.search(line)
                if m:
                    pct = max(0, min(100, int(float(m.group(1)))))
                    self.progress_signal.emit(pct, f"Загрузка {pct}%")
                elif "[ExtractAudio]" in line or "[Merger]" in line:
                    self.progress_signal.emit(99, "Обработка...")
            rc = proc.wait()
            if rc == 0:
                self.progress_signal.emit(100, "Готово")
                self.done_signal.emit(True, "Готово")
            else:
                self.done_signal.emit(False, f"Ошибка (код {rc})")
        except FileNotFoundError:
            self.done_signal.emit(False, "Не найден yt-dlp")
        except Exception as e:
            self.done_signal.emit(False, f"Ошибка: {e}")


class DownloadTaskCard(QFrame):
    def __init__(self, title: str, mode_label: str, out_dir: str):
        super().__init__()
        self.out_dir = out_dir
        self.setObjectName("taskCard")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 12, 16, 12)
        layout.setSpacing(8)

        top = QHBoxLayout()
        top.setSpacing(8)

        self.title_lbl = QLabel(title)
        self.title_lbl.setStyleSheet("font-size: 13px; font-weight: 600; color: #F3F4F6;")
        self.title_lbl.setWordWrap(False)
        top.addWidget(self.title_lbl, 1)

        self.status_lbl = QLabel(f"{mode_label} · В очереди")
        self.status_lbl.setStyleSheet("font-size: 12px; color: #9CA3AF;")
        top.addWidget(self.status_lbl)

        self.open_btn = QPushButton("Открыть папку")
        self.open_btn.setObjectName("ghostBtn")
        self.open_btn.setVisible(False)
        self.open_btn.clicked.connect(self._open_folder)
        top.addWidget(self.open_btn)

        layout.addLayout(top)

        self.bar = QProgressBar()
        self.bar.setRange(0, 100)
        self.bar.setValue(0)
        layout.addWidget(self.bar)

    def set_progress(self, pct: int, status: str) -> None:
        self.bar.setValue(pct)
        self.status_lbl.setText(status)

    def set_done(self, ok: bool, msg: str) -> None:
        self.bar.setValue(100 if ok else 0)
        self.status_lbl.setText(msg)
        if ok:
            self.status_lbl.setStyleSheet("font-size: 12px; color: #3B82F6; font-weight: 500;")
            self.open_btn.setVisible(True)
        else:
            self.status_lbl.setStyleSheet("font-size: 12px; color: #EF4444; font-weight: 500;")

    def _open_folder(self) -> None:
        QDesktopServices.openUrl(QUrl.fromLocalFile(self.out_dir))


class GrootDownloaderWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Groot Downloader")
        self.resize(760, 540)
        self.setMinimumSize(640, 460)
        self.icon = make_tray_icon()
        self.setWindowIcon(self.icon)
        self.worker: DownloadWorker | None = None
        self.out_dir = str(Path.home() / "Downloads" / "GrootDownloader")

        self._init_ui()
        self._init_tray()

    def _init_ui(self) -> None:
        self.setStyleSheet("""
            QMainWindow, QWidget#rootWidget {
                background-color: #111317;
                color: #F3F4F6;
                font-family: "Inter", "Segoe UI", system-ui, sans-serif;
            }
            QFrame#inputCard, QFrame#taskCard {
                background-color: #191C22;
                border-radius: 12px;
                border: none;
            }
            QWidget#segContainer {
                background-color: #111317;
                border-radius: 8px;
            }
            QPushButton#segBtn {
                background-color: transparent;
                border: none;
                border-radius: 6px;
                padding: 6px 14px;
                color: #9CA3AF;
                font-size: 12px;
                font-weight: 500;
            }
            QPushButton#segBtn:hover { color: #F3F4F6; }
            QPushButton#segBtn:checked {
                background-color: #22262E;
                color: #F3F4F6;
                font-weight: 600;
            }
            QLineEdit {
                background-color: #111317;
                border: 1px solid #2A2F3A;
                border-radius: 8px;
                padding: 10px 14px;
                color: #F3F4F6;
                font-size: 13px;
            }
            QLineEdit:focus { border: 1px solid #3B82F6; }
            QComboBox {
                background-color: #22262E;
                border: 1px solid #2A2F3A;
                border-radius: 8px;
                padding: 6px 28px 6px 12px;
                color: #F3F4F6;
                font-size: 12px;
                font-weight: 500;
            }
            QComboBox:hover { background-color: #2A2F3A; }
            QComboBox::drop-down {
                border: none;
                width: 24px;
            }
            QComboBox QAbstractItemView {
                background-color: #191C22;
                border: 1px solid #2A2F3A;
                border-radius: 8px;
                selection-background-color: #22262E;
                color: #F3F4F6;
                padding: 4px;
                outline: none;
            }
            QScrollBar:vertical {
                background: transparent;
                width: 8px;
                margin: 0px;
            }
            QScrollBar::handle:vertical {
                background: #2A2F3A;
                border-radius: 4px;
                min-height: 24px;
            }
            QScrollBar::handle:vertical:hover { background: #3B4252; }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0px; }
            QToolTip {
                background-color: #22262E;
                color: #F3F4F6;
                border: 1px solid #2A2F3A;
                border-radius: 6px;
                padding: 4px 8px;
                font-size: 12px;
            }
            QMenu {
                background-color: #191C22;
                border: 1px solid #2A2F3A;
                border-radius: 8px;
                padding: 4px;
                color: #F3F4F6;
            }
            QMenu::item {
                padding: 6px 16px;
                border-radius: 4px;
            }
            QMenu::item:selected { background-color: #22262E; }
            QPushButton#primaryBtn {
                background-color: #3B82F6;
                border: none;
                border-radius: 8px;
                padding: 10px 20px;
                color: #FFFFFF;
                font-weight: 600;
                font-size: 13px;
            }
            QPushButton#primaryBtn:hover { background-color: #2563EB; }
            QPushButton#primaryBtn:pressed { background-color: #1D4ED8; }
            QPushButton#primaryBtn:disabled {
                background-color: #22262E;
                color: #6B7280;
            }
            QPushButton#pillBtn {
                background-color: #22262E;
                border: none;
                border-radius: 14px;
                padding: 6px 12px;
                color: #9CA3AF;
                font-size: 12px;
                font-weight: 500;
            }
            QPushButton#pillBtn:hover { background-color: #2A2F3A; color: #F3F4F6; }
            QPushButton#pillBtn:pressed { background-color: #111317; }
            QPushButton#ghostBtn {
                background-color: transparent;
                border: none;
                border-radius: 6px;
                padding: 4px 10px;
                color: #9CA3AF;
                font-size: 12px;
                font-weight: 500;
            }
            QPushButton#ghostBtn:hover { background-color: #22262E; color: #F3F4F6; }
            QPushButton#ghostBtn:pressed { background-color: #191C22; }
            QPushButton#ghostBtn:checked { background-color: #22262E; color: #F3F4F6; }
            QProgressBar {
                background-color: #111317;
                border: none;
                border-radius: 3px;
                height: 6px;
                text-align: center;
                color: transparent;
            }
            QProgressBar::chunk {
                background-color: #3B82F6;
                border-radius: 3px;
            }
            QScrollArea { border: none; background: transparent; }
            QTextEdit {
                background-color: #191C22;
                border: none;
                border-radius: 8px;
                padding: 12px;
                color: #9CA3AF;
                font-family: "JetBrains Mono", "Consolas", monospace;
                font-size: 12px;
            }
        """)

        central = QWidget()
        central.setObjectName("rootWidget")
        root = QVBoxLayout(central)
        root.setContentsMargins(24, 24, 24, 16)
        root.setSpacing(16)

        # --- Top Input Card ---
        card = QFrame()
        card.setObjectName("inputCard")
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(16, 16, 16, 16)
        card_layout.setSpacing(12)

        row1 = QHBoxLayout()
        row1.setSpacing(8)
        self.url_input = QLineEdit()
        self.url_input.setPlaceholderText("Вставьте ссылку (YouTube, TikTok, Instagram) или название трека...")
        self.url_input.returnPressed.connect(self.start_download)
        row1.addWidget(self.url_input, 1)

        self.dl_btn = QPushButton("Скачать")
        self.dl_btn.setObjectName("primaryBtn")
        self.dl_btn.clicked.connect(self.start_download)
        row1.addWidget(self.dl_btn)
        card_layout.addLayout(row1)

        row2 = QHBoxLayout()
        row2.setSpacing(8)

        seg_box = QWidget()
        seg_box.setObjectName("segContainer")
        seg_layout = QHBoxLayout(seg_box)
        seg_layout.setContentsMargins(4, 4, 4, 4)
        seg_layout.setSpacing(4)

        self.btn_video = QPushButton("Видео")
        self.btn_video.setObjectName("segBtn")
        self.btn_video.setCheckable(True)
        self.btn_video.setChecked(True)

        self.btn_audio = QPushButton("Аудио")
        self.btn_audio.setObjectName("segBtn")
        self.btn_audio.setCheckable(True)

        self.type_group = QButtonGroup(self)
        self.type_group.addButton(self.btn_video)
        self.type_group.addButton(self.btn_audio)
        self.btn_video.clicked.connect(self._refresh_modes)
        self.btn_audio.clicked.connect(self._refresh_modes)

        seg_layout.addWidget(self.btn_video)
        seg_layout.addWidget(self.btn_audio)
        row2.addWidget(seg_box)

        self.mode_combo = QComboBox()
        self.mode_combo.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToContents)
        self.mode_combo.setSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Fixed)
        row2.addWidget(self.mode_combo)

        row2.addStretch(1)

        self.dir_btn = QPushButton(Path(self.out_dir).name)
        self.dir_btn.setObjectName("pillBtn")
        self.dir_btn.setToolTip(self.out_dir)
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
        empty_l.setSpacing(8)
        empty_title = QLabel("Готов к загрузке")
        empty_title.setStyleSheet("font-size: 16px; font-weight: 600; color: #F3F4F6;")
        empty_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        empty_sub = QLabel("Вставьте ссылку или нажмите Ctrl+V, чтобы добавить задачу")
        empty_sub.setStyleSheet("font-size: 13px; color: #9CA3AF;")
        empty_sub.setAlignment(Qt.AlignmentFlag.AlignCenter)
        empty_l.addWidget(empty_title)
        empty_l.addWidget(empty_sub)
        self.center_stack.addWidget(empty_w)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        self.queue_container = QWidget()
        self.queue_container.setStyleSheet("background: transparent;")
        self.queue_layout = QVBoxLayout(self.queue_container)
        self.queue_layout.setContentsMargins(0, 0, 0, 0)
        self.queue_layout.setSpacing(8)
        self.queue_layout.addStretch(1)
        scroll.setWidget(self.queue_container)
        self.center_stack.addWidget(scroll)

        root.addWidget(self.center_stack, 1)

        # --- Collapsible Log Drawer ---
        self.log_box = QTextEdit()
        self.log_box.setReadOnly(True)
        self.log_box.setFixedHeight(132)
        self.log_box.setVisible(False)
        root.addWidget(self.log_box)

        # --- Thin Footer ---
        footer = QHBoxLayout()
        footer.setSpacing(8)
        tray_hint = QLabel("Groot Downloader · Трей активен")
        tray_hint.setStyleSheet("font-size: 12px; color: #6B7280;")
        footer.addWidget(tray_hint)
        footer.addStretch(1)

        self.logs_btn = QPushButton("Логи")
        self.logs_btn.setObjectName("ghostBtn")
        self.logs_btn.setCheckable(True)
        self.logs_btn.toggled.connect(self.log_box.setVisible)
        footer.addWidget(self.logs_btn)
        root.addLayout(footer)

        self.setCentralWidget(central)

    def _refresh_modes(self) -> None:
        self.mode_combo.clear()
        if self.btn_video.isChecked():
            self.mode_combo.addItem("Best (MP4)", "best")
            self.mode_combo.addItem("720p (MP4)", "720")
        else:
            self.mode_combo.addItem("MP3", "mp3")
            self.mode_combo.addItem("YouTube (MP3)", "yt_music")
            self.mode_combo.addItem("SoundCloud (MP3)", "sc_music")

    def _init_tray(self) -> None:
        self.tray = QSystemTrayIcon(self.icon, self)
        self.tray.setToolTip("Groot Downloader")
        menu = QMenu()

        act_show = QAction("Открыть Groot Downloader", self)
        act_show.triggered.connect(self.show_window)
        menu.addAction(act_show)

        act_quit = QAction("Выход", self)
        act_quit.triggered.connect(QApplication.quit)
        menu.addAction(act_quit)

        self.tray.setContextMenu(menu)
        self.tray.activated.connect(self._on_tray_activated)
        self.tray.show()

    def _on_tray_activated(self, reason: QSystemTrayIcon.ActivationReason) -> None:
        if reason in (
            QSystemTrayIcon.ActivationReason.Trigger,
            QSystemTrayIcon.ActivationReason.DoubleClick,
        ):
            self.show_window()

    def show_window(self) -> None:
        self.showNormal()
        self.activateWindow()

    def closeEvent(self, event) -> None:
        event.ignore()
        self.hide()
        self.tray.showMessage(
            "Groot Downloader",
            "Свёрнуто в трей. Нажмите на иконку, чтобы открыть.",
            QSystemTrayIcon.MessageIcon.Information,
            2000,
        )

    def choose_dir(self) -> None:
        chosen = QFileDialog.getExistingDirectory(self, "Папка для сохранений", self.out_dir)
        if chosen:
            self.out_dir = chosen
            self.dir_btn.setText(Path(self.out_dir).name or self.out_dir)
            self.dir_btn.setToolTip(self.out_dir)

    def start_download(self) -> None:
        target = self.url_input.text().strip()
        if not target:
            return
        self.dl_btn.setEnabled(False)
        self.center_stack.setCurrentIndex(1)

        mode = self.mode_combo.currentData()
        mode_label = self.mode_combo.currentText()
        card = DownloadTaskCard(target, mode_label, self.out_dir)
        self.queue_layout.insertWidget(0, card)
        self.url_input.clear()

        self.worker = DownloadWorker(target, mode, self.out_dir)
        self.worker.log_signal.connect(self.log_box.append)
        self.worker.progress_signal.connect(card.set_progress)
        self.worker.done_signal.connect(lambda ok, msg: self._on_done(card, ok, msg))
        self.worker.start()

    def _on_done(self, card: DownloadTaskCard, ok: bool, msg: str) -> None:
        self.dl_btn.setEnabled(True)
        card.set_done(ok, msg)
        if not self.isVisible():
            self.tray.showMessage("Groot Downloader", msg, QSystemTrayIcon.MessageIcon.Information, 3000)


def main() -> None:
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    win = GrootDownloaderWindow()
    win.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
