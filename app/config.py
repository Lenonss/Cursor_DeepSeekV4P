import json
import os
import copy

DEFAULT_CONFIG = {
    "api_key": "",
    "proxy_port": 9000,
    "proxy_host": "127.0.0.1",
    "upstream_url": "https://api.deepseek.com/chat/completions",
    "rate_limit_rate": 5,
    "rate_limit_capacity": 5,
    "rate_limit_period_seconds": 60,
    "cloudflared_path": "cloudflared-windows-amd64.exe",
    "auto_start_tunnel": True,
    "python_path": "",
}


class Config:
    def __init__(self, config_dir=None):
        if config_dir is None:
            config_dir = os.path.dirname(os.path.abspath(__file__))
            config_dir = os.path.dirname(config_dir)
        self._config_dir = config_dir
        self._file_path = os.path.join(config_dir, "settings.json")
        self._data = copy.deepcopy(DEFAULT_CONFIG)
        self.load()

    @property
    def file_path(self):
        return self._file_path

    @property
    def config_dir(self):
        return self._config_dir

    def load(self):
        if os.path.exists(self._file_path):
            try:
                with open(self._file_path, "r", encoding="utf-8") as f:
                    loaded = json.load(f)
                for key in DEFAULT_CONFIG:
                    if key in loaded:
                        self._data[key] = loaded[key]
            except (json.JSONDecodeError, IOError):
                pass

    def save(self):
        os.makedirs(os.path.dirname(self._file_path), exist_ok=True)
        with open(self._file_path, "w", encoding="utf-8") as f:
            json.dump(self._data, f, indent=2, ensure_ascii=False)

    def get(self, key, default=None):
        return self._data.get(key, default)

    def set(self, key, value):
        if key in DEFAULT_CONFIG:
            self._data[key] = value

    def update(self, data: dict):
        for key, value in data.items():
            self.set(key, value)

    def to_dict(self):
        return copy.deepcopy(self._data)

    def reset(self):
        self._data = copy.deepcopy(DEFAULT_CONFIG)
