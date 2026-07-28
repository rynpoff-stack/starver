from __future__ import annotations

import json
import threading
import time
import urllib.error
import urllib.request
from collections import deque
from dataclasses import asdict, dataclass, field
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Callable
from urllib.parse import urljoin, urlparse, urlunparse

HOP_BY_HOP = {
    "connection",
    "keep-alive",
    "proxy-authenticate",
    "proxy-authorization",
    "te",
    "trailers",
    "transfer-encoding",
    "upgrade",
}


@dataclass
class AppRoute:
    old: str
    new: str
    mode: str = "proxy"
    permanent: bool = True

    def normalized_old(self) -> str:
        return self.old.rstrip("/")

    def normalized_new(self) -> str:
        return self.new.rstrip("/")

    def target_url(self, request_path: str) -> str:
        parsed_new = urlparse(self.normalized_new())
        base = f"{parsed_new.scheme}://{parsed_new.netloc}"
        new_path = parsed_new.path.rstrip("/")

        incoming = urlparse(request_path)
        path = incoming.path or "/"
        query = incoming.query

        if new_path and new_path != "/":
            full_path = new_path + ("/" if path == "/" else path)
        else:
            full_path = path

        result = urljoin(base + "/", full_path.lstrip("/"))
        if query:
            result = f"{result}?{query}"
        return result

    def explain(self, url: str) -> dict:
        target = self.target_url(url)
        status = None
        if self.mode == "redirect":
            status = 301 if self.permanent else 302
        return {
            "input": url,
            "old_app": self.normalized_old(),
            "new_app": self.normalized_new(),
            "output": target,
            "mode": self.mode,
            "status": status,
        }

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> AppRoute:
        return cls(
            old=data["old"],
            new=data["new"],
            mode=data.get("mode", "proxy"),
            permanent=bool(data.get("permanent", True)),
        )


@dataclass
class RequestEvent:
    time: str
    method: str
    path: str
    client: str
    action: str
    target: str
    status: int | str


@dataclass
class RedirectState:
    running: bool = False
    route: AppRoute | None = None
    listen_host: str = "127.0.0.1"
    listen_port: int = 8080
    started_at: str | None = None
    total_requests: int = 0
    logs: deque = field(default_factory=lambda: deque(maxlen=200))


class RedirectService:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._state = RedirectState()
        self._server: ThreadingHTTPServer | None = None
        self._thread: threading.Thread | None = None

    def get_state(self) -> RedirectState:
        with self._lock:
            return self._state

    def status(self) -> dict:
        with self._lock:
            state = self._state
            return {
                "running": state.running,
                "listen_host": state.listen_host,
                "listen_port": state.listen_port,
                "started_at": state.started_at,
                "total_requests": state.total_requests,
                "route": state.route.to_dict() if state.route else None,
            }

    def logs(self, limit: int = 50) -> list[dict]:
        with self._lock:
            items = list(self._state.logs)[-limit:]
        return [asdict(item) for item in items]

    def add_log(self, event: RequestEvent) -> None:
        with self._lock:
            self._state.logs.append(event)
            self._state.total_requests += 1

    def start(self, route: AppRoute, host: str, port: int) -> None:
        with self._lock:
            if self._state.running:
                raise RuntimeError("Сервер уже запущен")

        handler = self._build_handler(route)
        server = ThreadingHTTPServer((host, port), handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)

        with self._lock:
            self._server = server
            self._thread = thread
            self._state.running = True
            self._state.route = route
            self._state.listen_host = host
            self._state.listen_port = port
            self._state.started_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        thread.start()

    def stop(self) -> None:
        with self._lock:
            if not self._state.running or self._server is None:
                return
            server = self._server
            self._server = None
            self._thread = None
            self._state.running = False
            self._state.started_at = None

        server.shutdown()
        server.server_close()

    def _build_handler(self, route: AppRoute):
        service = self

        class AppRedirectHandler(BaseHTTPRequestHandler):
            app_route = route

            def log_message(self, fmt: str, *args) -> None:
                return

            def _record(self, method: str, action: str, target: str, status: int | str) -> None:
                service.add_log(
                    RequestEvent(
                        time=datetime.now().strftime("%H:%M:%S"),
                        method=method,
                        path=self.path,
                        client=self.client_address[0],
                        action=action,
                        target=target,
                        status=status,
                    )
                )

            def _send_redirect(self, method: str) -> None:
                target = self.app_route.target_url(self.path)
                status = 301 if self.app_route.permanent else 302
                self.send_response(status)
                self.send_header("Location", target)
                self.end_headers()
                self._record(method, "redirect", target, status)

            def _proxy_request(self, method: str) -> None:
                target = self.app_route.target_url(self.path)
                parsed = urlparse(target)

                body = None
                if method in {"POST", "PUT", "PATCH"}:
                    length = int(self.headers.get("Content-Length", 0))
                    body = self.rfile.read(length) if length else None

                headers = {
                    key: value
                    for key, value in self.headers.items()
                    if key.lower() not in HOP_BY_HOP and key.lower() != "host"
                }
                headers["Host"] = parsed.netloc

                request = urllib.request.Request(target, data=body, headers=headers, method=method)
                try:
                    with urllib.request.urlopen(request, timeout=30) as response:
                        self.send_response(response.status)
                        for key, value in response.headers.items():
                            if key.lower() not in HOP_BY_HOP:
                                self.send_header(key, value)
                        self.end_headers()
                        self.wfile.write(response.read())
                        self._record(method, "proxy", target, response.status)
                except urllib.error.HTTPError as exc:
                    self.send_response(exc.code)
                    for key, value in exc.headers.items():
                        if key.lower() not in HOP_BY_HOP:
                            self.send_header(key, value)
                    self.end_headers()
                    self.wfile.write(exc.read())
                    self._record(method, "proxy", target, exc.code)
                except urllib.error.URLError as exc:
                    self.send_error(502, f"Новое приложение недоступно: {exc.reason}")
                    self._record(method, "error", target, 502)

            def _handle(self, method: str) -> None:
                if self.app_route.mode == "redirect":
                    self._send_redirect(method)
                else:
                    self._proxy_request(method)

            def do_GET(self) -> None:
                self._handle("GET")

            def do_HEAD(self) -> None:
                self._handle("HEAD")

            def do_POST(self) -> None:
                self._handle("POST")

            def do_PUT(self) -> None:
                self._handle("PUT")

            def do_PATCH(self) -> None:
                self._handle("PATCH")

            def do_DELETE(self) -> None:
                self._handle("DELETE")

        return AppRedirectHandler


SERVICE = RedirectService()


def parse_route_pair(value: str) -> tuple[str, str]:
    for sep in ("->", "=>", "|"):
        if sep in value:
            old, new = value.split(sep, 1)
            return old.strip(), new.strip()
    raise ValueError(
        f"Неверный формат: {value!r}. Ожидается 'СТАРЫЙ->НОВЫЙ', "
        "например http://127.0.0.1:8080->http://127.0.0.1:9000"
    )


def parse_listen_from_old(old_url: str, fallback_host: str, fallback_port: int) -> tuple[str, int]:
    parsed = urlparse(old_url)
    host = parsed.hostname or fallback_host
    port = parsed.port or fallback_port
    return host, port


def load_routes_from_config(path: Path) -> tuple[list[AppRoute], dict]:
    data = json.loads(path.read_text(encoding="utf-8"))
    routes: list[AppRoute] = []

    if "old_app" in data and "new_app" in data:
        routes.append(
            AppRoute(
                old=data["old_app"],
                new=data["new_app"],
                mode=data.get("mode", "proxy"),
                permanent=bool(data.get("permanent", True)),
            )
        )

    for item in data.get("routes", []):
        routes.append(
            AppRoute(
                old=item["old"],
                new=item["new"],
                mode=item.get("mode", data.get("mode", "proxy")),
                permanent=bool(item.get("permanent", data.get("permanent", True))),
            )
        )

    return routes, data.get("listen", {})
