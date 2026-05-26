import os
import sys
import socket

from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QMenuBar, QMenu, QLabel, QStatusBar,
    QMessageBox, QSystemTrayIcon, QApplication
)
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QAction, QIcon

from app.config import Config
from app.proxy_server import ProxyServer, LogSignalEmitter
from app.tunnel_manager import TunnelManager
from app.ui.styles import DARK_THEME
from app.ui.status_panel import StatusPanel
from app.ui.log_panel import LogPanel
from app.ui.settings_dialog import SettingsDialog


def _check_port_in_use(host, port):
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(1)
            result = s.connect_ex((host, port))
            return result == 0
    except Exception:
        return False


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()

        self.setWindowTitle("Cursor DeepSeek Proxy - 一体化工具")
        self.resize(700, 550)
        self.setMinimumSize(500, 400)

        icon_path = os.path.join(
            os.path.dirname(os.path.dirname(os.path.dirname(__file__))),
            "resources", "icon.ico"
        )
        if os.path.exists(icon_path):
            self.setWindowIcon(QIcon(icon_path))

        self.setStyleSheet(DARK_THEME)

        self._config = Config()
        self._log_emitter = LogSignalEmitter()
        self._proxy_server = None
        self._tunnel_manager = None
        self._starting = False

        self._setup_ui()
        self._setup_menu()
        self._setup_tray()
        self._connect_signals()

        self._status_bar.showMessage("就绪")

    def _setup_ui(self):
        central = QWidget()
        self.setCentralWidget(central)

        main_layout = QVBoxLayout(central)
        main_layout.setContentsMargins(12, 8, 12, 12)
        main_layout.setSpacing(8)

        self._status_panel = StatusPanel()
        main_layout.addWidget(self._status_panel)

        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        self._start_stop_btn = QPushButton("启动服务")
        self._start_stop_btn.setObjectName("startStopBtn")
        self._start_stop_btn.setFixedSize(220, 48)
        self._start_stop_btn.clicked.connect(self._on_start_stop)
        btn_layout.addWidget(self._start_stop_btn)
        btn_layout.addStretch()
        main_layout.addLayout(btn_layout)

        self._log_panel = LogPanel()
        main_layout.addWidget(self._log_panel)

        self._status_bar = QStatusBar()
        self.setStatusBar(self._status_bar)

    def _setup_menu(self):
        menu_bar = self.menuBar()

        file_menu = menu_bar.addMenu("文件(&F)")
        settings_action = QAction("设置(&S)", self)
        settings_action.triggered.connect(self._open_settings)
        file_menu.addAction(settings_action)
        file_menu.addSeparator()
        exit_action = QAction("退出(&X)", self)
        exit_action.triggered.connect(self._on_exit)
        file_menu.addAction(exit_action)

        help_menu = menu_bar.addMenu("帮助(&H)")
        about_action = QAction("关于(&A)", self)
        about_action.triggered.connect(self._show_about)
        help_menu.addAction(about_action)

    def _setup_tray(self):
        if not QSystemTrayIcon.isSystemTrayAvailable():
            return

        self._tray_icon = QSystemTrayIcon(self)

        icon_path = os.path.join(
            os.path.dirname(os.path.dirname(os.path.dirname(__file__))),
            "resources", "icon.ico"
        )
        if os.path.exists(icon_path):
            self._tray_icon.setIcon(QIcon(icon_path))
        else:
            self._tray_icon.setIcon(self.windowIcon())

        self._tray_icon.setToolTip("Cursor DeepSeek Proxy")

        tray_menu = QMenu()
        show_action = tray_menu.addAction("显示主窗口")
        show_action.triggered.connect(self._show_window)
        tray_menu.addSeparator()
        quit_action = tray_menu.addAction("退出")
        quit_action.triggered.connect(self._on_exit)

        self._tray_icon.setContextMenu(tray_menu)
        self._tray_icon.activated.connect(self._on_tray_activated)
        self._tray_icon.show()

    def _connect_signals(self):
        self._log_emitter.log_message.connect(self._log_panel.append_log)

    def _on_start_stop(self):
        if self._starting:
            return

        if self._proxy_server and self._proxy_server.is_running():
            self._stop_services()
        else:
            self._start_services()

    def _start_services(self):
        api_key = self._config.get("api_key", "")
        if not api_key:
            reply = QMessageBox.question(
                self,
                "未配置 API Key",
                "尚未设置 DeepSeek API Key，是否现在去设置？",
                QMessageBox.Yes | QMessageBox.No
            )
            if reply == QMessageBox.Yes:
                self._open_settings()
            return

        host = self._config.get("proxy_host", "127.0.0.1")
        port = self._config.get("proxy_port", 9000)

        if _check_port_in_use(host, port):
            QMessageBox.warning(
                self,
                "端口被占用",
                f"端口 {port} 已被占用，请更改监听端口后重试。"
            )
            return

        self._starting = True
        self._start_stop_btn.setEnabled(False)
        self._start_stop_btn.setText("启动中...")
        self._status_bar.showMessage("正在启动服务...")

        self._proxy_server = ProxyServer(self._config, self._log_emitter)
        self._proxy_server.start()

        self._status_panel.update_proxy_status(True)
        self._log_panel.append_log("INFO", "代理服务已启动")

        if self._config.get("auto_start_tunnel", True):
            self._start_tunnel()
        else:
            self._on_services_started()

    def _start_tunnel(self):
        self._tunnel_manager = TunnelManager(self._config)

        self._tunnel_manager.log_message.connect(self._log_panel.append_log)
        self._tunnel_manager.tunnel_url_ready.connect(self._on_tunnel_url_ready)
        self._tunnel_manager.tunnel_stopped.connect(self._on_tunnel_stopped)
        self._tunnel_manager.tunnel_starting.connect(
            lambda: self._status_panel.update_tunnel_status(True)
        )
        self._tunnel_manager.tunnel_error.connect(self._on_tunnel_error)

        self._tunnel_manager.start()
        self._on_services_started()

    def _stop_services(self):
        self._start_stop_btn.setEnabled(False)
        self._start_stop_btn.setText("停止中...")
        self._status_bar.showMessage("正在停止服务...")

        if self._tunnel_manager and self._tunnel_manager.is_running():
            self._tunnel_manager.stop()

        if self._proxy_server and self._proxy_server.is_running():
            self._proxy_server.stop()

        self._status_panel.update_proxy_status(False)
        self._status_panel.update_tunnel_status(False)
        self._log_panel.append_log("INFO", "所有服务已停止")

        self._reset_ui_state()

    def _on_services_started(self):
        self._starting = False
        self._start_stop_btn.setEnabled(True)
        self._start_stop_btn.setText("停止服务")
        self._status_bar.showMessage("服务运行中")

    def _reset_ui_state(self):
        self._start_stop_btn.setEnabled(True)
        self._start_stop_btn.setText("启动服务")
        self._status_bar.showMessage("就绪")
        self._starting = False
        self._proxy_server = None
        self._tunnel_manager = None

    def _on_tunnel_url_ready(self, url):
        self._status_panel.update_tunnel_url(url)
        self._status_bar.showMessage(f"隧道已连接: {url}")

    def _on_tunnel_stopped(self):
        self._status_panel.update_tunnel_status(False)

    def _on_tunnel_error(self, message):
        QMessageBox.warning(self, "隧道错误", message)

    def _open_settings(self):
        is_running = self._proxy_server is not None and self._proxy_server.is_running()
        dialog = SettingsDialog(self._config, is_running, self)

        if dialog.exec():
            if is_running:
                QMessageBox.information(
                    self,
                    "设置已保存",
                    "设置已保存。部分修改需要重启服务才能生效。"
                )

    def _show_about(self):
        QMessageBox.about(
            self,
            "关于 Cursor DeepSeek Proxy",
            "<h3>Cursor DeepSeek Proxy</h3>"
            "<p>一体化桌面工具 v1.0</p>"
            "<p>基于原项目 <a href='https://github.com/BG-ah/cursor-deepseek-proxy-Windows'>"
            "cursor-deepseek-proxy-Windows</a> 封装</p>"
            "<p>功能：<br>"
            "- 自动缓存并回传 reasoning_content<br>"
            "- 智能令牌桶限流<br>"
            "- 一键 Cloudflare 隧道穿透<br>"
            "- 支持流式输出</p>"
        )

    def _show_window(self):
        self.showNormal()
        self.activateWindow()
        self.raise_()

    def _on_tray_activated(self, reason):
        if reason == QSystemTrayIcon.DoubleClick:
            self._show_window()

    def _on_exit(self):
        if self._proxy_server and self._proxy_server.is_running():
            reply = QMessageBox.question(
                self,
                "确认退出",
                "服务正在运行中，确定要退出吗？",
                QMessageBox.Yes | QMessageBox.No
            )
            if reply == QMessageBox.No:
                return
            self._stop_services()

        if hasattr(self, '_tray_icon'):
            self._tray_icon.hide()
        QApplication.quit()

    def closeEvent(self, event):
        if self._proxy_server and self._proxy_server.is_running():
            reply = QMessageBox.question(
                self,
                "确认关闭",
                "服务正在运行中。\n\n选择「最小化」将窗口隐藏到系统托盘，服务继续运行。\n选择「退出」将停止所有服务并退出程序。",
                QMessageBox.Yes | QMessageBox.No | QMessageBox.Cancel
            )
            if reply == QMessageBox.Cancel:
                event.ignore()
                return
            elif reply == QMessageBox.No:
                self._stop_services()
                event.accept()
                return
            else:
                if hasattr(self, '_tray_icon') and self._tray_icon.isVisible():
                    self.hide()
                    self._tray_icon.showMessage(
                        "Cursor DeepSeek Proxy",
                        "程序已最小化到系统托盘，服务继续运行中。",
                        QSystemTrayIcon.Information,
                        3000
                    )
                    event.ignore()
                    return

        if hasattr(self, '_tray_icon') and self._tray_icon.isVisible():
            self.hide()
            event.ignore()
        else:
            event.accept()
