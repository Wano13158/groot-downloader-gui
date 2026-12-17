#!/usr/bin/env python3
"""Groot Downloader GUI — cross-platform (Windows & Linux) system tray media & music downloader."""
import os
import subprocess
import sys
from pathlib import Path

from PyQt6.QtCore import QThread, Qt, pyqtSignal
from PyQt6.QtGui import QAction, QColor, QIcon, QPainter, QPixmap
from PyQt6.QtWidgets import (
    QApplication,
    QComboBox,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMenu,
    QProgressBar,
    QPushButton,
    QSystemTrayIcon,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)


def make_tray_icon() -> QIcon:
    pm = QPixmap(64, 64)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setBrush(QColor("#2b5278"))
    p.setPen(Qt.PenStyle.NoPen)
    p.drawRoundedRect(4, 4, 56, 56, 14, 14)
    p.setPen(QColor("#ffffff"))
    font = p.font()
    font.setPointSize(28)
    font.setBold(True)
    p.setFont(font)
    p.drawText(pm.rect(), Qt.AlignmentFlag.AlignCenter, "G")
    p.end()
    return QIcon(pm)


class DownloadWorker(QThread):
    log_signal = pyqtSignal(str)
    done_signal = pyqtSignal(bool, str)

    def __init__(self, target: str, mode: str, out_dir: str):
        super().__init__()
        self.target = target.strip()
        self.mode = mode
        self.out_dir = out_dir

    def run(self) -> None:
        os.makedirs(self.out_dir, exist_ok=True)
        out_tmpl = os.path.join(self.out_dir, "%(title).100s.%(ext)s")

        cmd = ["yt-dlp", "--no-playlist", "-o", out_tmpl]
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
        self.log_signal.emit(f"▶ {' '.join(cmd)}")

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
                if line:
                    self.log_signal.emit(line)
            rc = proc.wait()
            if rc == 0:
                self.done_signal.emit(True, "Готово. Файл сохранён в " + self.out_dir)
            else:
                self.done_signal.emit(False, f"Ошибка yt-dlp (код {rc})")
        except FileNotFoundError:
            self.done_signal.emit(False, "Не найден yt-dlp. Установите: pip install yt-dlp")
        except Exception as e:
            self.done_signal.emit(False, f"Ошибка: {e}")


class GrootDownloaderWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Groot Downloader")
        self.resize(560, 400)
        self.icon = make_tray_icon()
        self.setWindowIcon(self.icon)
        self.worker: DownloadWorker | None = None
        self.out_dir = str(Path.home() / "Downloads" / "GrootDownloader")

        self._init_ui()
        self._init_tray()

    def _init_ui(self) -> None:
        self.setStyleSheet("""
            QMainWindow, QWidget {
                background-color: #111317;
                color: #F3F4F6;
                font-family: "Inter", "Segoe UI", system-ui, sans-serif;
            }
            QLineEdit, QComboBox {
                background-color: #191C22;
                border: 1px solid #2A2F3A;
                border-radius: 8px;
                padding: 8px 12px;
                color: #F3F4F6;
                font-size: 13px;
            }
            QLineEdit:focus, QComboBox:focus {
                border: 1px solid #3B82F6;
            }
            QComboBox QAbstractItemView {
                background-color: #191C22;
                border: 1px solid #2A2F3A;
                selection-background-color: #22262E;
                color: #F3F4F6;
                padding: 4px;
            }
            QTextEdit {
                background-color: #191C22;
                border: none;
                border-radius: 8px;
                padding: 12px;
                color: #9CA3AF;
                font-family: "JetBrains Mono", "Consolas", monospace;
                font-size: 12px;
            }
            QPushButton#primaryBtn {
                background-color: #3B82F6;
                border: none;
                border-radius: 8px;
                padding: 8px 20px;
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
            QPushButton#secondaryBtn {
                background-color: #22262E;
                border: 1px solid #2A2F3A;
                border-radius: 8px;
                padding: 8px 12px;
                color: #F3F4F6;
                font-weight: 500;
                font-size: 12px;
            }
            QPushButton#secondaryBtn:hover { background-color: #2A2F3A; }
            QPushButton#secondaryBtn:pressed { background-color: #191C22; }
            QPushButton#secondaryBtn:disabled {
                background-color: #191C22;
                color: #6B7280;
            }
            QProgressBar {
                background-color: #191C22;
                border: none;
                border-radius: 4px;
                text-align: center;
                height: 8px;
                color: transparent;
            }
            QProgressBar::chunk {
                background-color: #3B82F6;
                border-radius: 4px;
            }
        """)

        central = QWidget()
        layout = QVBoxLayout(central)
        layout.setSpacing(16)
        layout.setContentsMargins(24, 24, 24, 24)

        header = QVBoxLayout()
        header.setSpacing(4)
        title = QLabel("Groot Downloader")
        title.setStyleSheet("font-size: 18px; font-weight: 700; color: #F3F4F6;")
        subtitle = QLabel("Загрузка видео, аудио и музыки (Windows & Linux)")
        subtitle.setStyleSheet("font-size: 12px; color: #9CA3AF;")
        header.addWidget(title)
        header.addWidget(subtitle)
        layout.addLayout(header)

        controls = QVBoxLayout()
        controls.setSpacing(8)

        self.url_input = QLineEdit()
        self.url_input.setPlaceholderText("Вставьте ссылку (YouTube, TikTok, Instagram...) или название трека")
        controls.addWidget(self.url_input)

        row = QHBoxLayout()
        row.setSpacing(8)
        self.mode_combo = QComboBox()
        self.mode_combo.addItem("Видео — Best (MP4)", "best")
        self.mode_combo.addItem("Видео — 720p (MP4)", "720")
        self.mode_combo.addItem("Аудио — MP3", "mp3")
        self.mode_combo.addItem("Поиск музыки — YouTube (MP3)", "yt_music")
        self.mode_combo.addItem("Поиск музыки — SoundCloud (MP3)", "sc_music")
        row.addWidget(self.mode_combo, 1)

        self.dl_btn = QPushButton("Скачать")
        self.dl_btn.setObjectName("primaryBtn")
        self.dl_btn.clicked.connect(self.start_download)
        row.addWidget(self.dl_btn)
        controls.addLayout(row)

        dir_row = QHBoxLayout()
        dir_row.setSpacing(8)
        self.dir_label = QLabel(f"Папка: {self.out_dir}")
        self.dir_label.setStyleSheet("color: #9CA3AF; font-size: 12px;")
        dir_row.addWidget(self.dir_label, 1)

        dir_btn = QPushButton("Изменить папку")
        dir_btn.setObjectName("secondaryBtn")
        dir_btn.clicked.connect(self.choose_dir)
        dir_row.addWidget(dir_btn)
        controls.addLayout(dir_row)

        layout.addLayout(controls)

        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setValue(0)
        layout.addWidget(self.progress)

        self.log_box = QTextEdit()
        self.log_box.setReadOnly(True)
        self.log_box.setPlaceholderText("Журнал загрузки...")
        layout.addWidget(self.log_box, 1)

        self.setCentralWidget(central)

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
            "Свёрнуто в трей. Нажми на иконку, чтобы открыть.",
            QSystemTrayIcon.MessageIcon.Information,
            2000,
        )

    def choose_dir(self) -> None:
        chosen = QFileDialog.getExistingDirectory(self, "Папка для сохранений", self.out_dir)
        if chosen:
            self.out_dir = chosen
            self.dir_label.setText(f"Папка: {self.out_dir}")

    def start_download(self) -> None:
        target = self.url_input.text().strip()
        if not target:
            self.log_box.append("Введите ссылку или название трека.")
            return
        self.dl_btn.setEnabled(False)
        self.progress.setRange(0, 0)
        self.log_box.clear()
        mode = self.mode_combo.currentData()
        self.worker = DownloadWorker(target, mode, self.out_dir)
        self.worker.log_signal.connect(self.log_box.append)
        self.worker.done_signal.connect(self.on_done)
        self.worker.start()

    def on_done(self, ok: bool, msg: str) -> None:
        self.dl_btn.setEnabled(True)
        self.progress.setRange(0, 100)
        self.progress.setValue(100 if ok else 0)
        self.log_box.append(msg)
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
