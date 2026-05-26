import json
import hashlib
import time
import threading
import logging
import sys
import requests
from flask import Flask, request, Response, stream_with_context

from PySide6.QtCore import QObject, Signal

logger = logging.getLogger("proxy_server")


class LogSignalEmitter(QObject):
    log_message = Signal(str, str)


class QtLogHandler(logging.Handler):
    def __init__(self, signal_emitter: LogSignalEmitter):
        super().__init__()
        self._emitter = signal_emitter
        self.setFormatter(logging.Formatter(
            "%(asctime)s [%(levelname)s] %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S"
        ))

    def emit(self, record):
        try:
            msg = self.format(record)
            self._emitter.log_message.emit(record.levelname, msg)
        except Exception:
            self.handleError(record)


class TokenBucket:
    def __init__(self, rate, capacity):
        self.rate = rate
        self.capacity = capacity
        self.tokens = capacity
        self.last_time = time.monotonic()
        self.lock = threading.Lock()

    def consume(self):
        with self.lock:
            now = time.monotonic()
            elapsed = now - self.last_time
            self.tokens = min(self.capacity, self.tokens + elapsed * self.rate)
            self.last_time = now
            if self.tokens >= 1:
                self.tokens -= 1
                return True
            return False


def msg_key(msg: dict) -> str:
    m = {k: v for k, v in msg.items() if k != "reasoning_content"}
    payload = json.dumps(m, sort_keys=True, ensure_ascii=False)
    return hashlib.md5(payload.encode()).hexdigest()


class ProxyServer:
    def __init__(self, config, log_emitter: LogSignalEmitter = None):
        self._config = config
        self._log_emitter = log_emitter
        self._app = None
        self._flask_thread = None
        self._running = False
        self._shutdown_flag = threading.Event()
        self._reasoning_cache = {}
        self._cache_lock = threading.Lock()

        self._setup_app()

    def _setup_logging(self):
        root_logger = logging.getLogger("proxy_server")
        root_logger.setLevel(logging.DEBUG)
        root_logger.handlers.clear()

        if self._log_emitter:
            handler = QtLogHandler(self._log_emitter)
            root_logger.addHandler(handler)

    def _setup_app(self):
        self._app = Flask(__name__)
        self._setup_logging()

        rate = self._config.get("rate_limit_rate", 5)
        cap = self._config.get("rate_limit_capacity", 5)
        period = self._config.get("rate_limit_period_seconds", 60)
        tokens_per_second = rate / period
        self._bucket = TokenBucket(rate=tokens_per_second, capacity=cap)

        app = self._app
        bucket = self._bucket
        reasoning_cache = self._reasoning_cache
        cache_lock = self._cache_lock
        config = self._config

        @app.route("/v1/chat/completions", methods=["POST"])
        @app.route("/chat/completions", methods=["POST"])
        def chat_completions():
            while not bucket.consume():
                time.sleep(0.5)

            body = request.get_json(force=True)
            model = body.get("model", "unknown")
            msg_count = len(body.get("messages", []))
            logger.info(f"Received {msg_count} messages, model={model}")

            if "messages" in body:
                with cache_lock:
                    for idx, msg in enumerate(body["messages"]):
                        if msg.get("role") == "assistant" and "reasoning_content" not in msg:
                            key = msg_key(msg)
                            if key in reasoning_cache:
                                msg["reasoning_content"] = reasoning_cache[key]
                                logger.info(f"Patched reasoning for msg[{idx}]")
                            else:
                                msg["reasoning_content"] = ""
                                logger.info(f"No cached reasoning for msg[{idx}], set empty. key={key[:8]}...")

            body["stream"] = True

            upstream_url = config.get("upstream_url", "https://api.deepseek.com/chat/completions")
            headers = {
                "Authorization": request.headers.get("Authorization", ""),
                "Content-Type": "application/json",
                "Accept": "text/event-stream",
            }

            resp = None
            for attempt in range(3):
                try:
                    resp = requests.post(
                        upstream_url,
                        headers=headers,
                        json=body,
                        stream=True,
                        timeout=120
                    )
                except Exception as e:
                    logger.error(f"Request exception: {e}")
                    break
                if resp.status_code == 429:
                    logger.warning("Got 429, retrying in 3s...")
                    time.sleep(3)
                else:
                    break

            if resp is None or resp.status_code != 200:
                detail = ""
                if resp is not None:
                    try:
                        detail = resp.text[:500]
                    except Exception:
                        pass
                logger.error(f"DeepSeek returned {resp.status_code if resp else 'None'}. Detail: {detail}")
                return Response(
                    resp.content if resp else json.dumps({"error": "upstream failure"}),
                    status=resp.status_code if resp else 502,
                    headers=dict(resp.headers) if resp else {"Content-Type": "application/json"}
                )

            def generate():
                collected_content = ""
                collected_reasoning = ""
                tool_calls = {}
                for line in resp.iter_lines(decode_unicode=True):
                    yield line + "\n"
                    if not line.startswith("data:"):
                        continue
                    data_str = line[5:].strip()
                    if data_str == "[DONE]":
                        break
                    try:
                        chunk = json.loads(data_str)
                        delta = chunk["choices"][0].get("delta", {})
                        if "reasoning_content" in delta:
                            collected_reasoning += delta["reasoning_content"]
                        if "content" in delta:
                            collected_content += delta["content"]
                        if "tool_calls" in delta:
                            for tc in delta["tool_calls"]:
                                idx = tc.get("index", 0)
                                if idx not in tool_calls:
                                    tool_calls[idx] = {
                                        "id": "",
                                        "function": {"name": "", "arguments": ""}
                                    }
                                if "id" in tc:
                                    tool_calls[idx]["id"] = tc["id"]
                                if "function" in tc:
                                    func = tc["function"]
                                    if "name" in func:
                                        tool_calls[idx]["function"]["name"] += func["name"]
                                    if "arguments" in func:
                                        tool_calls[idx]["function"]["arguments"] += func["arguments"]
                    except Exception:
                        pass
                resp.close()

                final_msg = {}
                if collected_content:
                    final_msg["content"] = collected_content
                else:
                    final_msg["content"] = None

                if tool_calls:
                    sorted_tc = [tool_calls[k] for k in sorted(tool_calls.keys())]
                    final_msg["tool_calls"] = sorted_tc

                if collected_reasoning:
                    cache_key = msg_key(final_msg)
                    with cache_lock:
                        reasoning_cache[cache_key] = collected_reasoning
                    logger.debug(f"Cached reasoning for key={cache_key[:8]}...")

            return Response(
                stream_with_context(generate()),
                mimetype="text/event-stream",
                headers={
                    "Cache-Control": "no-cache",
                    "Connection": "keep-alive",
                    "X-Accel-Buffering": "no",
                }
            )

        @app.route("/v1/models", methods=["GET"])
        @app.route("/models", methods=["GET"])
        def models():
            headers = {"Authorization": request.headers.get("Authorization", "")}
            r = requests.get("https://api.deepseek.com/models", headers=headers)
            logger.info(f"Models endpoint: {r.status_code}")
            return Response(r.content, status=r.status_code, headers=dict(r.headers))

        @app.route("/health", methods=["GET"])
        def health():
            return {"status": "ok", "service": "cursor-deepseek-proxy"}

    def start(self):
        if self._running:
            return

        self._running = True
        self._shutdown_flag.clear()

        host = self._config.get("proxy_host", "127.0.0.1")
        port = self._config.get("proxy_port", 9000)

        def run_server():
            self._app.run(
                host=host,
                port=port,
                debug=False,
                use_reloader=False,
                threaded=True,
            )

        self._flask_thread = threading.Thread(target=run_server, daemon=True)
        self._flask_thread.start()
        logger.info(f"Proxy server started on {host}:{port}")

    def stop(self):
        if not self._running:
            return

        self._running = False
        self._shutdown_flag.set()

        logger.info("Proxy server stopped")

    def is_running(self):
        return self._running
