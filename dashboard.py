from __future__ import annotations

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from redirect_core import AppRoute, RedirectService, SERVICE

DASHBOARD_HTML = """<!DOCTYPE html>
<html lang="ru">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Starver — перенаправление версий</title>
  <style>
    :root {
      --bg: #0f1419;
      --panel: #1a2332;
      --border: #2d3a4f;
      --text: #e7edf5;
      --muted: #8fa3bf;
      --accent: #4f8cff;
      --ok: #3ecf8e;
      --warn: #ffb020;
      --bad: #ff6b6b;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      font-family: "Segoe UI", system-ui, sans-serif;
      background: linear-gradient(180deg, #0b1017, #121926);
      color: var(--text);
      min-height: 100vh;
    }
    .wrap { max-width: 1100px; margin: 0 auto; padding: 24px; }
    h1 { margin: 0 0 8px; font-size: 28px; }
    .sub { color: var(--muted); margin-bottom: 24px; }
    .grid { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }
    .card {
      background: var(--panel);
      border: 1px solid var(--border);
      border-radius: 14px;
      padding: 18px;
      box-shadow: 0 10px 30px rgba(0,0,0,.25);
    }
    .card h2 { margin: 0 0 14px; font-size: 16px; }
    label { display: block; font-size: 13px; color: var(--muted); margin: 10px 0 6px; }
    input, select {
      width: 100%;
      padding: 10px 12px;
      border-radius: 10px;
      border: 1px solid var(--border);
      background: #101722;
      color: var(--text);
    }
    .row { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }
    .btns { display: flex; gap: 10px; margin-top: 16px; flex-wrap: wrap; }
    button {
      border: 0;
      border-radius: 10px;
      padding: 10px 16px;
      font-weight: 600;
      cursor: pointer;
    }
    .start { background: var(--ok); color: #06210f; }
    .stop { background: var(--bad); color: #fff; }
    .check { background: var(--accent); color: #fff; }
    .status {
      display: inline-flex;
      align-items: center;
      gap: 8px;
      padding: 6px 12px;
      border-radius: 999px;
      font-size: 13px;
      font-weight: 600;
    }
    .status.on { background: rgba(62,207,142,.15); color: var(--ok); }
    .status.off { background: rgba(255,107,107,.12); color: var(--bad); }
    .dot { width: 8px; height: 8px; border-radius: 50%; background: currentColor; }
    .stats { display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px; margin-top: 12px; }
    .stat {
      background: #101722;
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 12px;
    }
    .stat .n { font-size: 22px; font-weight: 700; }
    .stat .l { font-size: 12px; color: var(--muted); }
    table { width: 100%; border-collapse: collapse; font-size: 13px; }
    th, td { padding: 8px 6px; border-bottom: 1px solid var(--border); text-align: left; }
    th { color: var(--muted); font-weight: 600; }
    .pill {
      display: inline-block;
      padding: 2px 8px;
      border-radius: 999px;
      font-size: 11px;
      font-weight: 700;
    }
    .pill.proxy { background: rgba(79,140,255,.15); color: var(--accent); }
    .pill.redirect { background: rgba(255,176,32,.15); color: var(--warn); }
    .pill.error { background: rgba(255,107,107,.15); color: var(--bad); }
    .result {
      margin-top: 12px;
      padding: 12px;
      border-radius: 10px;
      background: #101722;
      border: 1px solid var(--border);
      font-family: Consolas, monospace;
      font-size: 12px;
      white-space: pre-wrap;
    }
    @media (max-width: 900px) {
      .grid, .row, .stats { grid-template-columns: 1fr; }
    }
  </style>
</head>
<body>
  <div class="wrap">
    <h1>Starver Dashboard</h1>
    <p class="sub">Запросы на старую версию приложения переводятся на новую. Управление на localhost.</p>

    <div class="grid">
      <div class="card">
        <h2>Настройки перенаправления</h2>
        <label>Старое приложение (куда сейчас шлют запросы)</label>
        <input id="old" value="http://127.0.0.1:8080">

        <label>Новое приложение (куда переводить)</label>
        <input id="new" value="http://127.0.0.1:9000">

        <div class="row">
          <div>
            <label>Слушать IP</label>
            <input id="host" value="127.0.0.1">
          </div>
          <div>
            <label>Слушать порт</label>
            <input id="port" type="number" value="8080">
          </div>
        </div>

        <label>Режим</label>
        <select id="mode">
          <option value="proxy">Прокси — клиент не меняет адрес</option>
          <option value="redirect">Redirect — браузер перейдёт на новый URL</option>
        </select>

        <div class="btns">
          <button class="start" onclick="startServer()">Запустить</button>
          <button class="stop" onclick="stopServer()">Остановить</button>
        </div>
      </div>

      <div class="card">
        <h2>Статус</h2>
        <div id="statusBadge" class="status off"><span class="dot"></span><span>Остановлен</span></div>
        <div class="stats">
          <div class="stat"><div class="n" id="reqCount">0</div><div class="l">Запросов</div></div>
          <div class="stat"><div class="n" id="listenAddr">—</div><div class="l">Слушает</div></div>
          <div class="stat"><div class="n" id="startedAt">—</div><div class="l">Запущен</div></div>
        </div>

        <label style="margin-top:16px">Проверить путь запроса</label>
        <input id="testPath" value="/api/users?id=1">
        <div class="btns">
          <button class="check" onclick="checkPath()">Проверить</button>
        </div>
        <div id="checkResult" class="result">Результат проверки появится здесь.</div>
      </div>
    </div>

    <div class="card" style="margin-top:16px">
      <h2>Журнал запросов</h2>
      <table>
        <thead>
          <tr><th>Время</th><th>Метод</th><th>Путь</th><th>Клиент</th><th>Действие</th><th>Куда</th><th>Код</th></tr>
        </thead>
        <tbody id="logBody"></tbody>
      </table>
    </div>
  </div>

  <script>
    async function api(path, options) {
      const res = await fetch(path, options);
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || "Ошибка запроса");
      return data;
    }

    function renderStatus(data) {
      const badge = document.getElementById("statusBadge");
      badge.className = "status " + (data.running ? "on" : "off");
      badge.innerHTML = `<span class="dot"></span><span>${data.running ? "Работает" : "Остановлен"}</span>`;
      document.getElementById("reqCount").textContent = data.total_requests ?? 0;
      document.getElementById("listenAddr").textContent = data.running
        ? `${data.listen_host}:${data.listen_port}` : "—";
      document.getElementById("startedAt").textContent = data.started_at || "—";

      if (data.route) {
        document.getElementById("old").value = data.route.old;
        document.getElementById("new").value = data.route.new;
        document.getElementById("mode").value = data.route.mode;
      }
    }

    function renderLogs(items) {
      const body = document.getElementById("logBody");
      if (!items.length) {
        body.innerHTML = "<tr><td colspan='7' style='color:#8fa3bf'>Пока нет запросов</td></tr>";
        return;
      }
      body.innerHTML = items.slice().reverse().map(item => `
        <tr>
          <td>${item.time}</td>
          <td>${item.method}</td>
          <td>${item.path}</td>
          <td>${item.client}</td>
          <td><span class="pill ${item.action}">${item.action}</span></td>
          <td>${item.target}</td>
          <td>${item.status}</td>
        </tr>
      `).join("");
    }

    async function refresh() {
      try {
        const [status, logs] = await Promise.all([
          api("/api/status"),
          api("/api/logs"),
        ]);
        renderStatus(status);
        renderLogs(logs.items || []);
      } catch (e) {
        console.error(e);
      }
    }

    async function startServer() {
      try {
        await api("/api/start", {
          method: "POST",
          headers: {"Content-Type": "application/json"},
          body: JSON.stringify({
            old: document.getElementById("old").value,
            new: document.getElementById("new").value,
            host: document.getElementById("host").value,
            port: Number(document.getElementById("port").value),
            mode: document.getElementById("mode").value,
          }),
        });
        await refresh();
      } catch (e) {
        alert(e.message);
      }
    }

    async function stopServer() {
      try {
        await api("/api/stop", { method: "POST" });
        await refresh();
      } catch (e) {
        alert(e.message);
      }
    }

    async function checkPath() {
      try {
        const data = await api("/api/check", {
          method: "POST",
          headers: {"Content-Type": "application/json"},
          body: JSON.stringify({
            old: document.getElementById("old").value,
            new: document.getElementById("new").value,
            mode: document.getElementById("mode").value,
            path: document.getElementById("testPath").value,
          }),
        });
        document.getElementById("checkResult").textContent =
          `Запрос: ${data.input}\n` +
          `Старое: ${data.old_app}\n` +
          `Новое:  ${data.new_app}\n` +
          `Режим:  ${data.mode}\n` +
          `Итог:   ${data.output}` + (data.status ? `\nHTTP:   ${data.status}` : "");
      } catch (e) {
        document.getElementById("checkResult").textContent = e.message;
      }
    }

    refresh();
    setInterval(refresh, 2000);
  </script>
</body>
</html>
"""


def _json_response(handler: BaseHTTPRequestHandler, code: int, payload: dict) -> None:
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    handler.send_response(code)
    handler.send_header("Content-Type", "application/json; charset=utf-8")
    handler.send_header("Content-Length", str(len(body)))
    handler.end_headers()
    handler.wfile.write(body)


def _read_json(handler: BaseHTTPRequestHandler) -> dict:
    length = int(handler.headers.get("Content-Length", 0))
    if length == 0:
        return {}
    raw = handler.rfile.read(length)
    return json.loads(raw.decode("utf-8"))


def create_dashboard_handler(service: RedirectService):
    class DashboardHandler(BaseHTTPRequestHandler):
        redirect_service = service

        def log_message(self, fmt: str, *args) -> None:
            return

        def do_GET(self) -> None:
            path = urlparse(self.path).path
            if path == "/":
                body = DASHBOARD_HTML.encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return
            if path == "/api/status":
                _json_response(self, 200, self.redirect_service.status())
                return
            if path == "/api/logs":
                _json_response(self, 200, {"items": self.redirect_service.logs()})
                return
            self.send_error(404)

        def do_POST(self) -> None:
            path = urlparse(self.path).path
            try:
                data = _read_json(self)
                if path == "/api/start":
                    route = AppRoute(
                        old=data["old"],
                        new=data["new"],
                        mode=data.get("mode", "proxy"),
                        permanent=bool(data.get("permanent", True)),
                    )
                    host = data.get("host", "127.0.0.1")
                    port = int(data.get("port", 8080))
                    self.redirect_service.start(route, host, port)
                    _json_response(self, 200, {"ok": True, "status": self.redirect_service.status()})
                    return
                if path == "/api/stop":
                    self.redirect_service.stop()
                    _json_response(self, 200, {"ok": True, "status": self.redirect_service.status()})
                    return
                if path == "/api/check":
                    route = AppRoute(
                        old=data["old"],
                        new=data["new"],
                        mode=data.get("mode", "proxy"),
                        permanent=bool(data.get("permanent", True)),
                    )
                    result = route.explain(data.get("path", "/"))
                    _json_response(self, 200, result)
                    return
                self.send_error(404)
            except RuntimeError as exc:
                _json_response(self, 409, {"error": str(exc)})
            except Exception as exc:
                _json_response(self, 400, {"error": str(exc)})

    return DashboardHandler


def run_dashboard(host: str = "127.0.0.1", port: int = 7860, service: RedirectService | None = None) -> None:
    svc = service or SERVICE
    handler = create_dashboard_handler(svc)
    server = ThreadingHTTPServer((host, port), handler)
    print("=" * 52)
    print("  Starver Dashboard")
    print("=" * 52)
    print(f"  Откройте в браузере: http://{host}:{port}")
    print("  Здесь можно запустить перенаправление старой версии на новую")
    print("=" * 52)
    print("  Ctrl+C — остановка")
    print()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nОстановка dashboard.")
        svc.stop()
    finally:
        server.server_close()
