"""Faux ESP32 : mêmes routes que le firmware, pour le mode démo et les tests."""

import json
import threading
from collections.abc import Iterable
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


class FakeEsp32:
    def __init__(self, keys: Iterable[str], port: int = 0):
        self.states = {key: False for key in keys}
        self.requests: list[str] = []
        self.failing = False  # passe à True pour simuler une panne
        fake = self

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                status, content_type, body = fake.handle(self.path)
                self.send_response(status)
                self.send_header("Content-Type", content_type)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *args):
                pass

        # Port 0 : le système choisit un port libre
        self._server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
        self.url = f"http://127.0.0.1:{self._server.server_port}"

    def handle(self, path: str) -> tuple[int, str, bytes]:
        self.requests.append(path)
        if self.failing:
            return 503, "text/plain", b"Panne simulee"
        if path == "/status":
            return 200, "application/json", json.dumps(self.states).encode()
        key, _, action = path.lstrip("/").rpartition("_")
        if key in self.states and action in ("on", "off"):
            self.states[key] = action == "on"
            return 200, "text/plain", f"{key} {action}".upper().encode()
        return 404, "text/plain", b"Route inconnue"

    def start(self) -> None:
        threading.Thread(target=self._server.serve_forever, daemon=True).start()

    def stop(self) -> None:
        self._server.shutdown()
        self._server.server_close()
