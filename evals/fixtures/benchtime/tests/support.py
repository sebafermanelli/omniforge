"""Shared helpers for the tests: a fresh in-memory app and shortcuts to fill it."""
from benchtime import config
from benchtime.app import App

config.PBKDF2_ROUNDS = 1000  # hashing at full strength makes the suite crawl

PASSWORD = "correct horse battery"


def make_app():
    return App(":memory:")


def login(app, email, password=PASSWORD):
    status, data = app.handle("POST", "/login", body={"email": email, "password": password})
    assert status == 200, data
    return data["token"]


def signup(app, space="Riverside Makers", name="Ada Park", email="ada@riverside.example"):
    """Create a space; returns the token of its admin."""
    body = {"space_name": space, "name": name, "email": email, "password": PASSWORD}
    status, data = app.handle("POST", "/signup", body=body)
    assert status == 201, data
    return login(app, email)


def add_member(app, admin_token, name, email, role="member"):
    """Returns (member id, token)."""
    body = {"name": name, "email": email, "password": PASSWORD, "role": role}
    status, data = app.handle("POST", "/members", admin_token, body)
    assert status == 201, data
    return data["id"], login(app, email)


def add_machine(app, token, name="Laser cutter", category="laser", hourly_rate=12.5,
                requires_induction=False):
    body = {"name": name, "category": category, "hourly_rate": hourly_rate,
            "requires_induction": requires_induction}
    status, data = app.handle("POST", "/machines", token, body)
    assert status == 201, data
    return data["id"]


def book(app, token, machine_id, starts_at, ends_at, note=""):
    body = {"machine_id": machine_id, "starts_at": starts_at, "ends_at": ends_at, "note": note}
    return app.handle("POST", "/bookings", token, body)
