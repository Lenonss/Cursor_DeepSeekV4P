import os
import re
from PySide6.QtCore import QObject, Signal, QProcess


TUNNEL_URL_PATTERN = re.compile(r"https://[a-zA-Z0-9\-]+\.trycloudflare\.com")


class TunnelManager(QObject):
    tunnel_url_ready = Signal(str)
    tunnel_stopped = Signal()
    log_message = Signal(str, str)
    tunnel_starting = Signal()
    tunnel_error = Signal(str)

    def __init__(self, config):
        super().__init__()
        self._config = config
        self._process = None
        self._running = False
        self._tunnel_url = ""

    def start(self):
        if self._running:
            return

        cloudflared_path = self._config.get(
            "cloudflared_path", "cloudflared-windows-amd64.exe"
        )

        if not os.path.isabs(cloudflared_path):
            cloudflared_path = os.path.join(
                self._config.config_dir, cloudflared_path
            )

        if not os.path.exists(cloudflared_path):
            self.log_message.emit(
                "ERROR",
                f"Cloudflare tunnel binary not found: {cloudflared_path}"
            )
            self.tunnel_error.emit(
                f"隧道程序未找到:\n{cloudflared_path}\n\n请从 Cloudflare Releases 下载 cloudflared-windows-amd64.exe"
            )
            return

        port = self._config.get("proxy_port", 9000)
        tunnel_url = f"http://127.0.0.1:{port}"

        self._process = QProcess()
        self._process.setProgram(cloudflared_path)
        self._process.setArguments(["tunnel", "--url", tunnel_url])

        self._process.readyReadStandardOutput.connect(self._on_stdout)
        self._process.readyReadStandardError.connect(self._on_stderr)
        self._process.finished.connect(self._on_finished)

        self._process.start()
        self._running = True
        self._tunnel_url = ""

        self.tunnel_starting.emit()
        self.log_message.emit("INFO", f"Starting Cloudflare tunnel to {tunnel_url}...")

    def stop(self):
        if self._process and self._process.state() != QProcess.NotRunning:
            self._process.terminate()
            if not self._process.waitForFinished(3000):
                self._process.kill()
            self._process = None

        self._running = False
        self._tunnel_url = ""
        self.tunnel_stopped.emit()
        self.log_message.emit("INFO", "Tunnel stopped")

    def is_running(self):
        return self._running

    def tunnel_url(self):
        return self._tunnel_url

    def _try_extract_url(self, data_str, source):
        for line in data_str.splitlines():
            line = line.strip()
            if not line:
                continue

            level = "DEBUG" if source == "stdout" else "WARNING"
            self.log_message.emit(level, f"[tunnel] {line}")

            match = TUNNEL_URL_PATTERN.search(line)
            if match:
                url = match.group(0)
                if url != self._tunnel_url:
                    self._tunnel_url = url
                    self.tunnel_url_ready.emit(url)
                    self.log_message.emit("INFO", f"Tunnel URL: {url}")
                    return True
        return False

    def _on_stdout(self):
        if not self._process:
            return
        raw = self._process.readAllStandardOutput()
        data = bytes(raw).decode("utf-8", errors="replace")
        self._try_extract_url(data, "stdout")

    def _on_stderr(self):
        if not self._process:
            return
        raw = self._process.readAllStandardError()
        data = bytes(raw).decode("utf-8", errors="replace")
        self._try_extract_url(data, "stderr")

    def _on_finished(self, exit_code, exit_status):
        self._running = False
        if exit_code != 0:
            self.log_message.emit("WARNING", f"Tunnel process exited with code {exit_code}")
        self.tunnel_stopped.emit()
