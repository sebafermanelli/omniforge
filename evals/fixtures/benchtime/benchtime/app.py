"""The application object: routing, login check and error handling.

`App.handle()` is the single entry point. `server.py` calls it for every HTTP
request and the tests call it directly.
"""
import logging
import re

from . import auth, bookings, config, db, machines, members, reports
from .errors import ApiError

log = logging.getLogger("benchtime")

# (method, path pattern, handler, login required)
ROUTES = [
    ("POST", r"/signup", auth.signup, False),
    ("POST", r"/login", auth.login, False),
    ("POST", r"/logout", auth.logout, True),
    ("POST", r"/password-reset", auth.request_reset, False),
    ("POST", r"/password-reset/confirm", auth.confirm_reset, False),
    ("GET", r"/me", members.get_me, True),
    ("PATCH", r"/me", members.update_profile, True),
    ("GET", r"/members", members.list_members, True),
    ("POST", r"/members", members.create_member, True),
    ("POST", r"/members/(\d+)/role", members.set_role, True),
    ("GET", r"/machines", machines.list_machines, True),
    ("POST", r"/machines", machines.create_machine, True),
    ("GET", r"/machines/(\d+)", machines.get_machine, True),
    ("DELETE", r"/machines/(\d+)", machines.delete_machine, True),
    ("POST", r"/machines/(\d+)/inductions", machines.add_induction, True),
    ("GET", r"/manuals", machines.read_manual, True),
    ("GET", r"/bookings", bookings.list_bookings, True),
    ("POST", r"/bookings", bookings.create_booking, True),
    ("GET", r"/bookings/(\d+)", bookings.get_booking, True),
    ("DELETE", r"/bookings/(\d+)", bookings.cancel_booking, True),
    ("GET", r"/reports/usage", reports.usage, True),
    ("GET", r"/reports/export", reports.export_csv, True),
]


class Context:
    """What a handler gets: the database, the caller and the request data."""

    def __init__(self, database, token, body, query):
        self.db = database
        self.token = token
        self.body = body
        self.query = query
        self.member = None

    @property
    def space_id(self):
        return self.member["space_id"]

    def require_role(self, *roles):
        if self.member["role"] not in roles:
            raise ApiError(403, "your role does not allow this")


class App:
    def __init__(self, db_path=None):
        self.db = db.connect(db_path or config.DB_PATH)
        db.init_schema(self.db)

    def handle(self, method, path, token=None, body=None, query=None):
        """Run one request. Returns (status, payload); the payload is JSON-ready."""
        for route_method, pattern, handler, needs_login in ROUTES:
            match = re.fullmatch(pattern, path)
            if route_method != method or not match:
                continue
            return self._run(handler, needs_login, token, body, query, match.groups())
        return 404, {"error": "not found"}

    def _run(self, handler, needs_login, token, body, query, groups):
        if body is None:
            body = {}
        if not isinstance(body, dict):
            return 400, {"error": "the request body must be a JSON object"}
        ctx = Context(self.db, token, body, dict(query or {}))
        try:
            if needs_login:
                ctx.member = auth.member_for_token(self.db, token)
                if ctx.member is None:
                    raise ApiError(401, "login required")
            status, payload = handler(ctx, *[int(group) for group in groups])
            self.db.commit()
            return status, payload
        except ApiError as error:
            self.db.rollback()
            return error.status, {"error": error.message}
        except Exception:
            self.db.rollback()
            log.exception("unhandled error in %s", handler.__name__)
            return 500, {"error": "internal error"}
