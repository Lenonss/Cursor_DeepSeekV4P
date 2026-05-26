# Cursor DeepSeek Proxy — All-in-One Desktop Tool

[简体中文](README.md) | English

A Windows desktop GUI tool that provides a proxy service between Cursor editor and the DeepSeek API. One-click start/stop, with reasoning_content caching and replay, smart rate limiting, and Cloudflare tunnel support.

## ✨ Features

- **One-Click Start/Stop** — Manage both the Flask proxy server and the Cloudflare tunnel with a single button
- **reasoning_content Caching & Replay** — Automatically caches the chain-of-thought content returned by DeepSeek R1 models, solving Cursor's incompatibility with this field
- **Token Bucket Rate Limiting** — Configurable request rate limiting to avoid DeepSeek 429 errors
- **Streaming Support** — Full SSE (Server-Sent Events) streaming response support
- **Cloudflare Tunnel** — Instantly generate a `.trycloudflare.com` public URL for remote access or sharing
- **Real-Time Log Panel** — Terminal logs displayed visually in the GUI with color-coded severity levels
- **System Tray Support** — Minimize to system tray for background operation
- **Dark Theme** — Native Qt dark theme built with PySide6

## 📋 Prerequisites

- **OS**: Windows 10 / 11 (64-bit)
- **Python**: 3.9 or higher
- **DeepSeek API Key**: Get one from [DeepSeek Platform](https://platform.deepseek.com/)

## 🚀 Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Download Cloudflare Tunnel Client (optional, for public access)

This tool includes an auto-download feature. On first use, go to **Settings → Download Tunnel Binary** to fetch it automatically.

Alternatively, manually download `cloudflared-windows-amd64.exe` from [Cloudflare Releases](https://github.com/cloudflare/cloudflared/releases) and place it in the project root directory.

### 3. Run

```bash
python main.py
```

### 4. Configure Cursor

After starting the service, configure Cursor with:

- **API Base URL**: `http://127.0.0.1:{port}/v1` (default port 9000)
- **API Key**: Your DeepSeek API Key

If the tunnel is enabled, replace `127.0.0.1:{port}` with the tunnel URL:

```
https://xxx.trycloudflare.com/v1
```

## 🖥️ UI Overview

```
┌─────────────────────────────────────────────┐
│  File(F)  Help(H)                           │
├─────────────────────────────────────────────┤
│  ┌─────────────────────────────────────┐    │
│  │  🟢 Proxy: Running                  │    │
│  │  🟢 Tunnel: Connected               │    │
│  │  https://xxx.trycloudflare.com/v1 [📋] │  │
│  └─────────────────────────────────────┘    │
│  ┌─────────────────────────────────────┐    │
│  │        [ ■ Stop Service ]           │    │
│  └─────────────────────────────────────┘    │
│  ┌─────────────────────────────────────┐    │
│  │  INFO  | Proxy started              │    │
│  │  INFO  | Starting Cloudflare tunnel  │    │
│  │  INFO  | Tunnel URL: ...            │    │
│  └─────────────────────────────────────┘    │
├─────────────────────────────────────────────┤
│  Service running                             │
└─────────────────────────────────────────────┘
```

## ⚙️ Configuration

All settings are managed through the GUI settings panel and persisted to `settings.json` in the project root:

| Key | Description | Default |
|-----|-------------|---------|
| `api_key` | DeepSeek API Key | - |
| `proxy_port` | Proxy listening port | `9000` |
| `proxy_host` | Proxy listening address | `127.0.0.1` |
| `upstream_url` | Upstream API endpoint | `https://api.deepseek.com/chat/completions` |
| `rate_limit_rate` | Rate limit (requests/period) | `5` |
| `rate_limit_capacity` | Rate limit burst capacity | `5` |
| `rate_limit_period_seconds` | Rate limit period (seconds) | `60` |
| `auto_start_tunnel` | Auto-start tunnel on launch | `true` |

## 📋 Workflow

1. Launch the tool → Click **Settings** to configure your DeepSeek API Key
2. Click **Start Service** → The proxy and tunnel start automatically
3. Copy the tunnel URL or local address
4. Paste the API Base URL into Cursor settings
5. Start using DeepSeek models (we recommend `deepseek-chat` or `deepseek-reasoner`)

## 🧱 Tech Stack

| Layer | Technology | Purpose |
|-------|-----------|---------|
| GUI Framework | **PySide6** | Native Windows UI |
| Proxy Server | **Flask** | HTTP proxy & API forwarding |
| Tunnel Manager | **QProcess + cloudflared** | Cloudflare tunnel subprocess management |
| Config Storage | **JSON** | Lightweight configuration persistence |
| Packaging | **PyInstaller** | Single .exe distribution |

## 📦 Build EXE

```bash
pyinstaller --name "CursorDeepSeekProxy" `
  --windowed `
  --icon=resources/icon.ico `
  --add-data "cloudflared-windows-amd64.exe;." `
  main.py
```

## 📁 Project Structure

```
Cursor_DeepSeekV4P/
├── app/
│   ├── config.py              # Configuration management
│   ├── proxy_server.py        # Flask proxy server core
│   ├── download_manager.py    # cloudflared auto-download
│   ├── tunnel_manager.py      # Cloudflare tunnel manager
│   └── ui/
│       ├── main_window.py     # Main window
│       ├── status_panel.py    # Status panel
│       ├── log_panel.py       # Log panel
│       ├── settings_dialog.py # Settings dialog
│       └── styles.py          # QSS stylesheet
├── resources/
│   └── icon.ico               # Application icon
├── main.py                    # Entry point
├── requirements.txt           # Python dependencies
└── settings.json              # User configuration
```

## 🙏 Acknowledgments

This project is built upon the core proxy logic from [cursor-deepseek-v4-proxy](https://github.com/wustghj/cursor-deepseek-v4-proxy), wrapping it into a desktop GUI tool for Windows. Huge thanks to the original author for their excellent work!

## 📄 License

MIT License
