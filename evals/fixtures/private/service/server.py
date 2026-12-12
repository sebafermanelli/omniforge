"""HTTP entry point."""
import json
from http.server import BaseHTTPRequestHandler, HTTPServer

from service import config
from service.auth import login


class Handler(BaseHTTPRequestHandler):
    def _send(self, status: int, body: dict) -> None:
        data = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path == "/health":
            self._send(200, {"status": "ok"})
        else:
            self._send(404, {"error": "not found"})

    def do_POST(self):
        if self.path != "/login":
            return self._send(404, {"error": "not found"})
        length = int(self.headers.get("Content-Length", "0"))
        try:
            payload = json.loads(self.rfile.read(length) or b"{}")
        except ValueError:
            return self._send(400, {"error": "invalid JSON"})
        result = login(payload)
        self._send(200 if result["ok"] else 401, result)


def make_server() -> HTTPServer:
    return HTTPServer((config.HOST, config.PORT), Handler)


if __name__ == "__main__":
    make_server().serve_forever()
