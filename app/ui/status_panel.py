from PySide6.QtWidgets import (
    QWidget, QHBoxLayout, QVBoxLayout, QLabel, QPushButton, QLineEdit,
    QGroupBox, QSizePolicy, QApplication
)
from PySide6.QtCore import Qt, Signal

from app.ui.styles import get_status_dot_style


class StatusPanel(QWidget):
    copy_clicked = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)

        self._proxy_running = False
        self._tunnel_running = False
        self._tunnel_url = ""

        self._setup_ui()

    def _setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(12, 8, 12, 8)
        main_layout.setSpacing(8)

        group = QGroupBox("服务状态")
        group_layout = QVBoxLayout(group)
        group_layout.setSpacing(8)

        proxy_row = QHBoxLayout()
        self._proxy_dot = QLabel()
        self._proxy_dot.setObjectName("statusDotProxy")
        self._update_dot(self._proxy_dot, "stopped")
        proxy_row.addWidget(self._proxy_dot)
        self._proxy_label = QLabel("代理服务: 未启动")
        proxy_row.addWidget(self._proxy_label)
        proxy_row.addStretch()
        group_layout.addLayout(proxy_row)

        tunnel_row = QHBoxLayout()
        self._tunnel_dot = QLabel()
        self._tunnel_dot.setObjectName("statusDotTunnel")
        self._update_dot(self._tunnel_dot, "stopped")
        tunnel_row.addWidget(self._tunnel_dot)
        self._tunnel_label = QLabel("隧道服务: 未启动")
        tunnel_row.addWidget(self._tunnel_label)
        tunnel_row.addStretch()
        group_layout.addLayout(tunnel_row)

        url_row = QHBoxLayout()
        self._url_input = QLineEdit()
        self._url_input.setReadOnly(True)
        self._url_input.setPlaceholderText("等待隧道地址...")
        self._url_input.setObjectName("tunnelUrlLabel")
        url_row.addWidget(self._url_input)

        self._copy_btn = QPushButton("复制地址")
        self._copy_btn.setObjectName("copyBtn")
        self._copy_btn.clicked.connect(self._copy_url)
        self._copy_btn.setEnabled(False)
        url_row.addWidget(self._copy_btn)

        group_layout.addLayout(url_row)
        main_layout.addWidget(group)

    def _update_dot(self, dot: QLabel, state: str):
        color_map = {
            "running": "#a6e3a1",
            "stopped": "#f38ba8",
            "starting": "#fab387",
        }
        color = color_map.get(state, "#6c7086")
        dot.setStyleSheet(get_status_dot_style(color))

    def update_proxy_status(self, running: bool):
        self._proxy_running = running
        if running:
            self._proxy_label.setText("代理服务: 运行中")
            self._update_dot(self._proxy_dot, "running")
        else:
            self._proxy_label.setText("代理服务: 未启动")
            self._update_dot(self._proxy_dot, "stopped")

    def update_tunnel_status(self, running: bool, url: str = ""):
        self._tunnel_running = running
        if running and url:
            self._tunnel_label.setText("隧道服务: 已连接")
            self._update_dot(self._tunnel_dot, "running")
            full_url = f"{url}/v1"
            self._url_input.setText(full_url)
            self._copy_btn.setEnabled(True)
        elif running:
            self._tunnel_label.setText("隧道服务: 连接中...")
            self._update_dot(self._tunnel_dot, "starting")
            self._url_input.setText("")
            self._copy_btn.setEnabled(False)
        else:
            self._tunnel_label.setText("隧道服务: 未启动")
            self._update_dot(self._tunnel_dot, "stopped")
            self._url_input.setText("")
            self._copy_btn.setEnabled(False)

    def update_tunnel_url(self, url: str):
        self._tunnel_url = url
        if url:
            full_url = f"{url}/v1"
            self._url_input.setText(full_url)
            self._copy_btn.setEnabled(True)
            self._tunnel_label.setText("隧道服务: 已连接")
            self._update_dot(self._tunnel_dot, "running")

    def _copy_url(self):
        text = self._url_input.text()
        if text:
            QApplication.clipboard().setText(text)
            self._copy_btn.setText("已复制!")
            self.copy_clicked.emit()
            from PySide6.QtCore import QTimer
            QTimer.singleShot(2000, lambda: self._copy_btn.setText("复制地址"))
