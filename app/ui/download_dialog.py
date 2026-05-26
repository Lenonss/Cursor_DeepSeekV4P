import os

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel,
    QProgressBar, QPushButton, QTextEdit
)
from PySide6.QtCore import Qt

from app.download_manager import DownloadManager, CLOUDFLARED_FILENAME


class DownloadDialog(QDialog):
    def __init__(self, save_dir, parent=None):
        super().__init__(parent)
        self._save_dir = save_dir
        self._save_path = ""
        self._success = False
        self._manager = DownloadManager(save_dir)

        self.setWindowTitle("下载 Cloudflare 隧道客户端")
        self.setMinimumWidth(480)
        self.setModal(True)
        self.setWindowFlags(self.windowFlags() & ~Qt.WindowContextHelpButtonHint)

        self._setup_ui()
        self._connect_signals()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        info = QLabel(
            "<b>cloudflared</b> 是 Cloudflare 隧道客户端，用于将本地代理暴露到公网。<br>"
            "工具已内置国内镜像源，自动尝试最快的下载通道。"
        )
        info.setWordWrap(True)
        layout.addWidget(info)

        self._status_text = QTextEdit()
        self._status_text.setReadOnly(True)
        self._status_text.setMaximumHeight(120)
        self._status_text.setStyleSheet("""
            QTextEdit {
                background-color: #11111b;
                color: #a6e3a1;
                border: 1px solid #313244;
                border-radius: 6px;
                padding: 6px;
                font-family: "Consolas", "Courier New", monospace;
                font-size: 12px;
            }
        """)
        layout.addWidget(self._status_text)

        progress_layout = QHBoxLayout()
        self._progress_bar = QProgressBar()
        self._progress_bar.setMinimum(0)
        self._progress_bar.setMaximum(100)
        self._progress_bar.setValue(0)
        self._progress_bar.setTextVisible(True)
        self._progress_bar.setFormat("等待下载...")
        progress_layout.addWidget(self._progress_bar)
        layout.addLayout(progress_layout)

        info2 = QLabel(
            "保存位置: <code>{}</code>".format(
                os.path.join(self._save_dir, CLOUDFLARED_FILENAME)
            )
        )
        info2.setWordWrap(True)
        layout.addWidget(info2)

        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        self._start_btn = QPushButton("开始下载")
        self._start_btn.setObjectName("startStopBtn")
        self._start_btn.setFixedSize(130, 36)
        self._start_btn.clicked.connect(self._start_download)
        btn_layout.addWidget(self._start_btn)

        self._close_btn = QPushButton("关闭")
        self._close_btn.clicked.connect(self._on_close)
        self._close_btn.setEnabled(False)
        btn_layout.addWidget(self._close_btn)

        layout.addLayout(btn_layout)

    def _connect_signals(self):
        self._manager.download_status.connect(self._on_status)
        self._manager.download_progress.connect(self._on_progress)
        self._manager.download_finished.connect(self._on_finished)
        self._manager.download_error.connect(self._on_error)

    def _start_download(self):
        self._start_btn.setEnabled(False)
        self._progress_bar.setValue(0)
        self._status_text.clear()
        self._manager.download()

    def _on_status(self, message):
        self._status_text.append(message)

    def _on_progress(self, downloaded, total):
        if total > 0:
            percent = int(downloaded / total * 100)
            self._progress_bar.setValue(percent)
            size_mb = downloaded / (1024 * 1024)
            total_mb = total / (1024 * 1024)
            self._progress_bar.setFormat(
                f"{size_mb:.1f} MB / {total_mb:.1f} MB  ({percent}%)"
            )
        else:
            size_mb = downloaded / (1024 * 1024)
            self._progress_bar.setFormat(f"{size_mb:.1f} MB 已下载")

    def _on_finished(self, save_path):
        self._save_path = save_path
        self._success = True
        self._progress_bar.setValue(100)
        self._progress_bar.setFormat("下载完成!")
        self._progress_bar.setStyleSheet("""
            QProgressBar::chunk {
                background-color: #a6e3a1;
                border-radius: 4px;
            }
        """)
        self._status_text.append("\n下载成功! cloudflared 已保存到项目目录。")
        self._close_btn.setEnabled(True)
        self._close_btn.setText("完成")

    def _on_error(self, message):
        self._status_text.append(f"\n{message}")
        self._progress_bar.setFormat("下载失败")
        self._close_btn.setEnabled(True)

    def _on_close(self):
        self._manager.cancel()
        if self._success:
            self.accept()
        else:
            self.reject()

    def save_path(self):
        return self._save_path

    def is_successful(self):
        return self._success
