import sys
import os

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QFormLayout,
    QLineEdit, QSpinBox, QCheckBox, QPushButton,
    QMessageBox, QFileDialog, QGroupBox, QLabel
)
from PySide6.QtCore import Qt

from app.download_manager import CLOUDFLARED_FILENAME
from app.ui.download_dialog import DownloadDialog


class SettingsDialog(QDialog):
    def __init__(self, config, is_service_running=False, parent=None):
        super().__init__(parent)
        self._config = config
        self._is_service_running = is_service_running
        self._modified = False

        self.setWindowTitle("设置")
        self.setMinimumWidth(520)
        self.setModal(True)

        self._setup_ui()
        self._load_config()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        api_group = QGroupBox("API 配置")
        api_form = QFormLayout(api_group)
        api_form.setSpacing(8)

        self._api_key_input = QLineEdit()
        self._api_key_input.setEchoMode(QLineEdit.Password)
        self._api_key_input.setPlaceholderText("输入你的 DeepSeek API Key")

        api_key_layout = QHBoxLayout()
        api_key_layout.addWidget(self._api_key_input)
        self._toggle_key_btn = QPushButton("显示")
        self._toggle_key_btn.setObjectName("browseBtn")
        self._toggle_key_btn.setFixedWidth(50)
        self._toggle_key_btn.clicked.connect(self._toggle_api_key_visibility)
        api_key_layout.addWidget(self._toggle_key_btn)

        api_form.addRow("API Key:", api_key_layout)

        self._upstream_input = QLineEdit()
        self._upstream_input.setPlaceholderText("https://api.deepseek.com/chat/completions")
        api_form.addRow("上游 API 地址:", self._upstream_input)

        layout.addWidget(api_group)

        server_group = QGroupBox("代理服务器")
        server_form = QFormLayout(server_group)
        server_form.setSpacing(8)

        self._host_input = QLineEdit()
        server_form.addRow("监听地址:", self._host_input)

        self._port_input = QSpinBox()
        self._port_input.setRange(1024, 65535)
        self._port_input.setValue(9000)
        server_form.addRow("监听端口:", self._port_input)

        layout.addWidget(server_group)

        rate_group = QGroupBox("限流设置")
        rate_form = QFormLayout(rate_group)
        rate_form.setSpacing(8)

        rate_hint = QLabel("令牌桶速率 = 速率 / 60 秒")
        rate_hint.setStyleSheet("color: #6c7086; font-size: 11px;")

        self._rate_input = QSpinBox()
        self._rate_input.setRange(1, 100)
        self._rate_input.setValue(5)
        self._rate_input.setSuffix(" 次/分钟")
        rate_form.addRow("限流速率:", self._rate_input)

        self._capacity_input = QSpinBox()
        self._capacity_input.setRange(1, 100)
        self._capacity_input.setValue(5)
        rate_form.addRow("令牌桶容量:", self._capacity_input)

        rate_form.addRow("", rate_hint)

        layout.addWidget(rate_group)

        tunnel_group = QGroupBox("隧道设置")
        tunnel_form = QFormLayout(tunnel_group)
        tunnel_form.setSpacing(8)

        save_dir = self._config.config_dir
        download_path = os.path.join(save_dir, CLOUDFLARED_FILENAME)
        self._tunnel_dir_label = QLabel(f"下载/保存目录: {download_path}")
        self._tunnel_dir_label.setStyleSheet("color: #6c7086; font-size: 11px;")
        self._tunnel_dir_label.setWordWrap(True)
        tunnel_form.addRow("", self._tunnel_dir_label)

        self._cloudflared_input = QLineEdit()
        self._cloudflared_input.setPlaceholderText(CLOUDFLARED_FILENAME)

        cf_layout = QHBoxLayout()
        cf_layout.addWidget(self._cloudflared_input)
        self._download_cf_btn = QPushButton("下载")
        self._download_cf_btn.setObjectName("browseBtn")
        self._download_cf_btn.setToolTip(
            "自动从国内镜像源下载 cloudflared-windows-amd64.exe 到项目目录"
        )
        self._download_cf_btn.clicked.connect(self._download_cloudflared)
        cf_layout.addWidget(self._download_cf_btn)
        self._browse_cf_btn = QPushButton("浏览")
        self._browse_cf_btn.setObjectName("browseBtn")
        self._browse_cf_btn.clicked.connect(self._browse_cloudflared)
        cf_layout.addWidget(self._browse_cf_btn)
        tunnel_form.addRow("隧道程序:", cf_layout)

        self._auto_tunnel_check = QCheckBox("启动代理时自动启动隧道")
        tunnel_form.addRow("", self._auto_tunnel_check)

        layout.addWidget(tunnel_group)

        if self._is_service_running:
            warning = QLabel("服务正在运行中，修改设置需要重启服务才能生效")
            warning.setStyleSheet("color: #fab387; font-size: 12px; padding: 4px;")
            layout.addWidget(warning)

        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        cancel_btn = QPushButton("取消")
        cancel_btn.clicked.connect(self.reject)
        btn_layout.addWidget(cancel_btn)

        save_btn = QPushButton("保存")
        save_btn.setDefault(True)
        save_btn.clicked.connect(self._save)
        btn_layout.addWidget(save_btn)

        layout.addLayout(btn_layout)

    def _load_config(self):
        self._api_key_input.setText(self._config.get("api_key", ""))
        self._upstream_input.setText(self._config.get("upstream_url", ""))
        self._host_input.setText(self._config.get("proxy_host", "127.0.0.1"))
        self._port_input.setValue(self._config.get("proxy_port", 9000))
        self._rate_input.setValue(self._config.get("rate_limit_rate", 5))
        self._capacity_input.setValue(self._config.get("rate_limit_capacity", 5))
        self._cloudflared_input.setText(self._config.get("cloudflared_path", ""))
        self._auto_tunnel_check.setChecked(self._config.get("auto_start_tunnel", True))

    def _toggle_api_key_visibility(self):
        if self._api_key_input.echoMode() == QLineEdit.Password:
            self._api_key_input.setEchoMode(QLineEdit.Normal)
            self._toggle_key_btn.setText("隐藏")
        else:
            self._api_key_input.setEchoMode(QLineEdit.Password)
            self._toggle_key_btn.setText("显示")

    def _browse_cloudflared(self):
        path, _ = QFileDialog.getOpenFileName(
            self,
            "选择 Cloudflare 隧道程序",
            os.path.expanduser("~"),
            "可执行文件 (*.exe);;所有文件 (*)"
        )
        if path:
            self._cloudflared_input.setText(path)

    def _download_cloudflared(self):
        save_dir = self._config.config_dir

        existing_path = os.path.join(save_dir, CLOUDFLARED_FILENAME)
        if os.path.exists(existing_path):
            reply = QMessageBox.question(
                self,
                "文件已存在",
                f"项目目录已存在 cloudflared-windows-amd64.exe，是否重新下载覆盖？",
                QMessageBox.Yes | QMessageBox.No
            )
            if reply == QMessageBox.No:
                self._cloudflared_input.setText(existing_path)
                return

        dialog = DownloadDialog(save_dir, self)
        if dialog.exec() and dialog.is_successful():
            save_path = dialog.save_path()
            self._cloudflared_input.setText(os.path.basename(save_path))
            QMessageBox.information(
                self,
                "下载完成",
                f"cloudflared 已下载到:\n{save_path}\n\n路径已自动填入，点击保存即可生效。"
            )

    def _save(self):
        api_key = self._api_key_input.text().strip()
        upstream = self._upstream_input.text().strip()
        host = self._host_input.text().strip()
        cloudflared = self._cloudflared_input.text().strip()

        if not api_key:
            QMessageBox.warning(self, "验证失败", "API Key 不能为空")
            return

        if not host:
            QMessageBox.warning(self, "验证失败", "监听地址不能为空")
            return

        self._config.set("api_key", api_key)
        self._config.set("upstream_url", upstream)
        self._config.set("proxy_host", host)
        self._config.set("proxy_port", self._port_input.value())
        self._config.set("rate_limit_rate", self._rate_input.value())
        self._config.set("rate_limit_capacity", self._capacity_input.value())
        self._config.set("cloudflared_path", cloudflared)
        self._config.set("auto_start_tunnel", self._auto_tunnel_check.isChecked())
        self._config.save()

        self._modified = True
        self.accept()

    def is_modified(self):
        return self._modified
