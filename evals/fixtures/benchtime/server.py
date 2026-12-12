"""HTTP front end: python3 server.py  (see README.md)."""
import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qsl, urlsplit

from benchtime import config
from benchtime.app import App

MAX_BODY = 64 * 1024


class Handler(BaseHTTPRequestHandler):
    app = None

    def _serve(self):
        url = urlsplit(self.path)
        length = int(self.headers.get("Content-Length") or 0)
        if length > MAX_BODY:
            return self._send(413, {"error": "request body too large"})
        body = None
        if length:
            try:
                body = json.loads(self.rfile.read(length))
            except ValueError:
                return self._send(400, {"error": "the request body must be JSON"})
        header = self.headers.get("Authorization", "")
        token = header[7:] if header.startswith("Bearer ") else None
        query = dict(parse_qsl(url.query))
        self._send(*self.app.handle(self.command, url.path.rstrip("/") or "/", token, body, query))

    def _send(self, status, payload):
        data = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    do_GET = do_POST = do_PATCH = do_DELETE = _serve

    def log_message(self, fmt, *args):
        pass


def main():
    Handler.app = App()
    server = HTTPServer((config.HOST, config.PORT), Handler)
    print(f"Benchtime on http://{config.HOST}:{config.PORT}")
    server.serve_forever()


if __name__ == "__main__":
    main()
