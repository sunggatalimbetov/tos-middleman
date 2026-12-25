from __future__ import annotations

import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ITEMS = [
    {"id": 1, "name": "Item 1", "price": 120},
    {"id": 2, "name": "Item 2", "price": 95},
    {"id": 3, "name": "Item 3", "price": 150},
    {"id": 4, "name": "Item 4", "price": 60},
    {"id": 5, "name": "Item 5", "price": 210},
]


class MockService:
    def __init__(self, terms_html: str) -> None:
        self.terms_html = terms_html
        self.requests: list[dict] = []
        self._server = ThreadingHTTPServer(("127.0.0.1", 0), self._handler())
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)

    @property
    def port(self) -> int:
        return self._server.server_address[1]

    @property
    def base_url(self) -> str:
        return f"http://127.0.0.1:{self.port}"

    def start(self) -> "MockService":
        self._thread.start()
        return self

    def stop(self) -> None:
        self._server.shutdown()
        self._server.server_close()

    def _handler(self):
        service = self

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self) -> None:  # noqa: N802
                path = self.path.split("?", 1)[0]
                service.requests.append({"path": path, "user_agent": self.headers.get("user-agent", "")})
                if path == "/terms":
                    body = service.terms_html.encode("utf-8")
                    self._send(200, "text/html; charset=utf-8", body)
                elif path == "/api/items":
                    import json

                    body = json.dumps({"items": ITEMS}).encode("utf-8")
                    self._send(200, "application/json", body)
                else:
                    self._send(404, "text/plain; charset=utf-8", b"not found")

            def _send(self, status: int, content_type: str, body: bytes) -> None:
                self.send_response(status)
                self.send_header("Content-Type", content_type)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, format: str, *args) -> None:
                return None

        return Handler
