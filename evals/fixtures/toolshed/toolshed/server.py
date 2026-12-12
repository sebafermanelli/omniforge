"""The desk server: a JSON API and one static page, for the tablet at the desk."""
import json
import os
import re
from datetime import date
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from . import catalog, config, db, loans, members

STATIC = os.path.join(os.path.dirname(__file__), "static")


def _shelf(conn):
    shelf = []
    for tool in catalog.list_tools(conn):
        state = catalog.availability(conn, tool["id"])
        shelf.append({
            "id": tool["id"],
            "name": tool["name"],
            "category": tool["category"],
            "available": state["available"],
            "due_back": state["due_back"],
            "holds": catalog.hold_count(conn, tool["id"]),
        })
    return shelf


def dispatch(conn, method, path, payload=None, today=None):
    """Route one API call. Returns (status, body); body is JSON-ready or None."""
    today = today or date.today()
    payload = payload or {}
    path = path.partition("?")[0]
    try:
        if method == "GET" and path == "/api/tools":
            return 200, _shelf(conn)
        if method == "GET" and path == "/api/loans":
            return 200, loans.active_loans(conn)
        if method == "POST" and path == "/api/loans":
            loan = loans.checkout_tool(
                conn, int(payload["tool_id"]), int(payload["member_id"]), today
            )
            return 201, loan
        found = re.fullmatch(r"/api/members/(\d+)", path)
        if found and method == "GET":
            member = members.get_member(conn, int(found.group(1)))
            if member is None:
                return 404, {"error": "no such member"}
            member["balance_cents"] = members.balance_cents(conn, member["id"])
            return 200, member
        found = re.fullmatch(r"/api/loans/(\d+)/(renew|return|damage)", path)
        if found and method == "POST":
            loan_id, action = int(found.group(1)), found.group(2)
            if action == "renew":
                return 200, loans.renew_loan(conn, loan_id, today)
            if action == "return":
                return 200, loans.return_tool(conn, loan_id, today)
            loans.report_damage(conn, loan_id, payload.get("note"), today)
            return 201, {"ok": True}
        found = re.fullmatch(r"/api/tools/(\d+)/holds", path)
        if found and method == "POST":
            waiting = catalog.place_hold(conn, int(found.group(1)), int(payload["member_id"]), today)
            return 201, {"holds": waiting}
        if found and method == "DELETE":
            catalog.clear_holds(conn, int(found.group(1)))
            return 204, None
    except loans.LoanError as exc:
        return 409, {"error": str(exc)}
    except (KeyError, TypeError, ValueError):
        return 400, {"error": "bad request"}
    return 404, {"error": "not found"}


class DeskHandler(BaseHTTPRequestHandler):
    def _send(self, status, body, content_type="application/json"):
        data = b"" if body is None else body
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _api(self, method):
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length) if length else b""
        try:
            payload = json.loads(raw) if raw else {}
        except ValueError:
            return self._send(400, b'{"error": "bad request"}')
        conn = db.connect()
        try:
            status, body = dispatch(conn, method, self.path, payload)
        finally:
            conn.close()
        self._send(status, None if body is None else json.dumps(body).encode())

    def do_GET(self):
        if self.path.startswith("/api/"):
            return self._api("GET")
        with open(os.path.join(STATIC, "desk.html"), "rb") as page:
            self._send(200, page.read(), "text/html; charset=utf-8")

    def do_POST(self):
        self._api("POST")

    def do_DELETE(self):
        self._api("DELETE")

    def log_message(self, fmt, *args):
        pass


def main():
    conn = db.connect()
    db.init_schema(conn)
    conn.close()
    server = ThreadingHTTPServer(("127.0.0.1", config.port()), DeskHandler)
    print("Toolshed desk on http://127.0.0.1:%d" % config.port())
    server.serve_forever()


if __name__ == "__main__":
    main()
