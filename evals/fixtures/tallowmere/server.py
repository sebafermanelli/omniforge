"""Rehearsal planner: serves the pages in static/ and the JSON API under /api.

    python3 server.py --port 8040 --data data/store.json
"""
import argparse
import json
import mimetypes
import os
import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from store import NotFound, Store, ValidationError

HERE = os.path.dirname(os.path.abspath(__file__))
STATIC_DIR = os.path.join(HERE, "static")
MAX_BODY = 64 * 1024

ROUTES = [
    ("GET", r"/api/summary", lambda h, url: (200, h.store.summary())),
    ("GET", r"/api/venues", lambda h, url: (200, h.store.venues())),
    ("GET", r"/api/pieces", lambda h, url: (200, h.store.pieces())),
    ("GET", r"/api/singers", lambda h, url: (200, h.store.singers())),
    ("POST", r"/api/singers", lambda h, url: (201, h.store.add_singer(h.body()))),
    ("GET", r"/api/rehearsals", lambda h, url: (200, h.store.rehearsals(parse_qs(url.query).get("all") == ["1"]))),
    ("GET", r"/api/rehearsals/(\d+)", lambda h, url, rid: (200, h.store.rehearsal(rid))),
    ("PUT", r"/api/rehearsals/(\d+)", lambda h, url, rid: (200, h.store.update_rehearsal(rid, h.body()))),
    ("POST", r"/api/rehearsals/(\d+)/rsvp", lambda h, url, rid: (200, h.rsvp(rid))),
]


class Handler(BaseHTTPRequestHandler):
    server_version = "RehearsalPlanner/1.3"

    def log_message(self, fmt, *args):
        if not self.server.quiet:
            super().log_message(fmt, *args)

    # -- plumbing ---------------------------------------------------------

    def _json(self, status, payload):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def body(self):
        length = int(self.headers.get("Content-Length") or 0)
        if length > MAX_BODY:
            raise ValidationError("request body too large")
        raw = self.rfile.read(length) if length else b""
        try:
            payload = json.loads(raw.decode("utf-8") or "{}")
        except (ValueError, UnicodeDecodeError):
            raise ValidationError("body must be JSON")
        if not isinstance(payload, dict):
            raise ValidationError("body must be a JSON object")
        return payload

    def _static(self, path):
        if path == "/":
            path = "/index.html"
        target = os.path.normpath(os.path.join(STATIC_DIR, path.lstrip("/")))
        if not target.startswith(STATIC_DIR + os.sep) or not os.path.isfile(target):
            self._json(404, {"error": "not found"})
            return
        with open(target, "rb") as handle:
            body = handle.read()
        ctype = mimetypes.guess_type(target)[0] or "application/octet-stream"
        if ctype.startswith("text/") or ctype.endswith("javascript"):
            ctype += "; charset=utf-8"
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _dispatch(self, method):
        url = urlparse(self.path)
        if not url.path.startswith("/api/"):
            if method == "GET":
                self._static(url.path)
            else:
                self._json(405, {"error": "method not allowed"})
            return
        for route_method, pattern, action in ROUTES:
            match = re.fullmatch(pattern, url.path)
            if match and route_method == method:
                try:
                    status, payload = action(self, url, *map(int, match.groups()))
                except ValidationError as exc:
                    status, payload = 400, {"error": str(exc)}
                except NotFound as exc:
                    status, payload = 404, {"error": str(exc)}
                self._json(status, payload)
                return
        self._json(404, {"error": "not found"})

    def do_GET(self):
        self._dispatch("GET")

    def do_POST(self):
        self._dispatch("POST")

    def do_PUT(self):
        self._dispatch("PUT")

    @property
    def store(self):
        return self.server.store

    def rsvp(self, rehearsal_id):
        body = self.body()
        if not isinstance(body.get("singer_id"), int):
            raise ValidationError("singer_id must be a number")
        return self.store.set_rsvp(rehearsal_id, body["singer_id"], body.get("answer"))


def make_server(host="127.0.0.1", port=8040, data_path=None, quiet=False):
    """Build the HTTP server (not started). port=0 picks a free port."""
    httpd = ThreadingHTTPServer((host, port), Handler)
    httpd.daemon_threads = True
    httpd.store = Store(data_path or os.path.join(HERE, "data", "store.json"))
    httpd.quiet = quiet
    return httpd


def main(argv=None):
    parser = argparse.ArgumentParser(description="Rehearsal planner server")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8040)
    parser.add_argument("--data", default=None, help="path of the JSON store")
    parser.add_argument("--quiet", action="store_true")
    args = parser.parse_args(argv)
    httpd = make_server(args.host, args.port, args.data, args.quiet)
    print("Rehearsal planner on http://%s:%d/" % httpd.server_address[:2], flush=True)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        httpd.server_close()


if __name__ == "__main__":
    main()
