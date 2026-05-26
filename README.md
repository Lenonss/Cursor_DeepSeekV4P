# Cursor DeepSeek Proxy — 一体化桌面工具

[English](README_EN.md) | 简体中文

一个带可视化界面的 Windows 桌面工具，实现 Cursor 编辑器与 DeepSeek API 之间的代理服务。一键启动 / 停止，支持 reasoning_content 缓存回传、智能限流、Cloudflare 隧道穿透。

## ✨ 功能特性

- **一键启动 / 停止** — 单击按钮即可管理 Flask 代理服务和 Cloudflare 隧道
- **reasoning_content 缓存与回传** — 自动缓存 DeepSeek R1 模型返回的思维链内容，解决 Cursor 不支持该字段的问题
- **智能令牌桶限流** — 可配置的请求速率限制，避免触发 DeepSeek 429 错误
- **流式输出支持** — 完整支持 SSE（Server-Sent Events）流式响应
- **Cloudflare 隧道穿透** — 一键生成 `.trycloudflare.com` 公网地址，方便远程调试或分享
- **实时日志面板** — 终端日志可视化输出到 GUI，支持颜色分级显示
- **系统托盘支持** — 最小化到系统托盘，后台静默运行
- **深色主题** — 基于 PySide6 / Qt 的原生暗色主题界面

## 📋 前置要求

- **操作系统**：Windows 10 / 11（64 位）
- **Python**：3.9 及以上
- **DeepSeek API Key**：从 [DeepSeek 开放平台](https://platform.deepseek.com/) 获取

## 🚀 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 下载 Cloudflare 隧道客户端（可选，如需公网穿透）

本工具内置了自动下载功能，首次使用时可通过「设置」→「下载隧道程序」自动获取。

或手动从 [Cloudflare Releases](https://github.com/cloudflare/cloudflared/releases) 下载 `cloudflared-windows-amd64.exe`，放置到项目根目录。

### 3. 运行

```bash
python main.py
```

### 4. 配置 Cursor

启动服务后，在 Cursor 中配置：

- **API Base URL**：`http://127.0.0.1:{端口}/v1`（默认端口 9000）
- **API Key**：填入你设置的 DeepSeek API Key

若启用了隧道，使用隧道地址替换 `127.0.0.1:{端口}`：

```
https://xxx.trycloudflare.com/v1
```

## 🖥️ 界面说明

```
┌─────────────────────────────────────────────┐
│  文件(F)  帮助(H)                            │
├─────────────────────────────────────────────┤
│  ┌─────────────────────────────────────┐    │
│  │  🟢 代理服务: 运行中                 │    │
│  │  🟢 隧道服务: 已连接                 │    │
│  │  https://xxx.trycloudflare.com/v1 [📋] │  │
│  └─────────────────────────────────────┘    │
│  ┌─────────────────────────────────────┐    │
│  │        [ ▶ 停止服务 ]               │    │
│  └─────────────────────────────────────┘    │
│  ┌─────────────────────────────────────┐    │
│  │  INFO  | 代理服务已启动              │    │
│  │  INFO  | Starting Cloudflare tunnel  │    │
│  │  INFO  | Tunnel URL: ...            │    │
│  └─────────────────────────────────────┘    │
├─────────────────────────────────────────────┤
│  服务运行中                                  │
└─────────────────────────────────────────────┘
```

## ⚙️ 配置说明

所有配置项通过 GUI 设置面板管理，保存在项目根目录 `settings.json`：

| 配置项 | 说明 | 默认值 |
|--------|------|--------|
| `api_key` | DeepSeek API 密钥 | - |
| `proxy_port` | 代理监听端口 | `9000` |
| `proxy_host` | 代理监听地址 | `127.0.0.1` |
| `upstream_url` | 上游 API 地址 | `https://api.deepseek.com/chat/completions` |
| `rate_limit_rate` | 限流速率（次/周期） | `5` |
| `rate_limit_capacity` | 限流容量 | `5` |
| `rate_limit_period_seconds` | 限流周期（秒） | `60` |
| `auto_start_tunnel` | 是否自动启动隧道 | `true` |

## 📋 使用流程

1. 启动工具 → 点击「设置」配置 DeepSeek API Key
2. 点击「启动服务」→ 代理服务和隧道自动启动
3. 复制隧道地址或本地地址
4. 在 Cursor 设置中粘贴 API Base URL
5. 开始使用 DeepSeek 模型（建议选择 `deepseek-chat` 或 `deepseek-reasoner`）

## 🧱 技术栈

| 层面 | 技术 | 用途 |
|------|------|------|
| GUI 框架 | **PySide6** | 原生 Windows 界面 |
| 代理服务 | **Flask** | HTTP 代理与 API 转发 |
| 隧道管理 | **QProcess + cloudflared** | Cloudflare 隧道子进程管理 |
| 配置存储 | **JSON** | 轻量级配置持久化 |
| 打包 | **PyInstaller** | 单文件 exe 分发 |

## 📦 打包为 EXE

```bash
pyinstaller --name "CursorDeepSeekProxy" `
  --windowed `
  --icon=resources/icon.ico `
  --add-data "cloudflared-windows-amd64.exe;." `
  main.py
```

## 📁 项目结构

```
Cursor_DeepSeekV4P/
├── app/
│   ├── config.py              # 配置管理
│   ├── proxy_server.py        # Flask 代理服务核心
│   ├── download_manager.py    # cloudflared 自动下载
│   ├── tunnel_manager.py      # Cloudflare 隧道管理器
│   └── ui/
│       ├── main_window.py     # 主窗口
│       ├── status_panel.py    # 状态面板
│       ├── log_panel.py       # 日志面板
│       ├── settings_dialog.py # 设置对话框
│       └── styles.py          # QSS 样式表
├── resources/
│   └── icon.ico               # 应用图标
├── main.py                    # 程序入口
├── requirements.txt           # Python 依赖
└── settings.json              # 用户配置文件
```

## 🙏 致谢

本项目基于 [cursor-deepseek-v4-proxy](https://github.com/wustghj/cursor-deepseek-v4-proxy) 的核心代理逻辑，将其封装为带可视化界面的 Windows 桌面工具。感谢原作者的优秀工作！

## 📄 许可证

MIT License
