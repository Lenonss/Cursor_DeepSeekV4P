import os
import re
import threading
import requests

from PySide6.QtCore import QObject, Signal


CLOUDFLARED_FILENAME = "cloudflared-windows-amd64.exe"

OFFICIAL_URL = (
    "https://github.com/cloudflare/cloudflared/releases/latest/download/"
    + CLOUDFLARED_FILENAME
)

MIRROR_URLS = [
    ("GitHub 直连", OFFICIAL_URL),
    ("ghproxy 镜像", f"https://ghproxy.com/{OFFICIAL_URL}"),
    ("gh.con.sh 镜像", f"https://gh.con.sh/{OFFICIAL_URL}"),
    ("moeyy 镜像", f"https://github.moeyy.xyz/{OFFICIAL_URL}"),
]

CONTENT_LENGTH_PATTERN = re.compile(r"Content-Length:\s*(\d+)", re.IGNORECASE)


class DownloadManager(QObject):
    download_progress = Signal(int, int)
    download_status = Signal(str)
    download_finished = Signal(str)
    download_error = Signal(str)

    def __init__(self, save_dir):
        super().__init__()
        self._save_dir = save_dir
        self._cancelled = False

    def cancel(self):
        self._cancelled = True

    def download(self):
        self._cancelled = False
        self._run_in_thread(self._do_download)

    def _run_in_thread(self, target):
        t = threading.Thread(target=target, daemon=True)
        t.start()

    def _do_download(self):
        for name, url in MIRROR_URLS:
            if self._cancelled:
                return
            self.download_status.emit(f"尝试: {name}")
            if self._try_download(url, name):
                return
        self.download_error.emit(
            "所有下载源均失败，请检查网络连接或手动下载。\n"
            "手动下载地址:\n"
            "https://github.com/cloudflare/cloudflared/releases"
        )

    def _try_download(self, url, source_name):
        save_path = os.path.join(self._save_dir, CLOUDFLARED_FILENAME)
        try:
            resp = requests.get(url, stream=True, timeout=30, allow_redirects=True)
            resp.raise_for_status()

            content_length = None
            content_disposition = resp.headers.get("Content-Disposition", "")
            length_match = CONTENT_LENGTH_PATTERN.search(content_disposition)
            if length_match:
                content_length = int(length_match.group(1))
            if content_length is None:
                content_length = resp.headers.get("Content-Length")
                if content_length:
                    content_length = int(content_length)

            if content_length and content_length < 1024 * 1024:
                resp.close()
                self.download_status.emit(f"{source_name}: 文件过小，可能不是正确文件")
                return False

            self.download_status.emit(f"{source_name}: 开始下载")
            self.download_progress.emit(0, content_length or 0)

            downloaded = 0
            with open(save_path, "wb") as f:
                for chunk in resp.iter_content(chunk_size=65536):
                    if self._cancelled:
                        resp.close()
                        return False
                    if chunk:
                        f.write(chunk)
                        downloaded += len(chunk)
                        self.download_progress.emit(downloaded, content_length or 0)

            resp.close()

            if os.path.getsize(save_path) < 2 * 1024 * 1024:
                os.remove(save_path)
                self.download_status.emit(f"{source_name}: 下载文件不完整")
                return False

            self.download_finished.emit(save_path)
            return True

        except requests.exceptions.Timeout:
            self.download_status.emit(f"{source_name}: 连接超时")
            return False
        except requests.exceptions.ConnectionError:
            self.download_status.emit(f"{source_name}: 无法连接")
            return False
        except Exception as e:
            self.download_status.emit(f"{source_name}: 下载失败 ({e})")
            return False
