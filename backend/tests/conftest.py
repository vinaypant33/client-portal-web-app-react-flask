import datetime as dt

import pytest

from portal.app import create_app
from portal.auth import hash_password
from portal.db import transaction

PASSWORD = "portal-test-pw"
HASH = hash_password(PASSWORD)
USERS = [  # email, role, organization
    ("ana@acme.test", "client", 1), ("ben@acme.test", "client", 1), ("gia@globex.test", "client", 2),
    ("sam@portal.test", "agent", None), ("tia@portal.test", "agent", None), ("root@portal.test", "admin", None),
]


class Clock:
    def __init__(self):
        self.t = dt.datetime(2026, 3, 2, 9, 0, 0)

    def __call__(self):
        return self.t

    def advance(self, **kw):
        self.t += dt.timedelta(**kw)


class Session:
    """A browser: a test client with its own cookie jar and CSRF token."""

    def __init__(self, app, email):
        self.client = app.test_client()
        r = self.client.post("/api/auth/login", json={"email": email, "password": PASSWORD})
        assert r.status_code == 200, r.json
        self.me = r.json
        self.csrf = {"X-CSRF-Token": r.json["csrf_token"]}

    def get(self, path, **kw):
        return self.client.get("/api" + path, **kw)

    def post(self, path, json=None, csrf=True, **kw):
        return self.client.post("/api" + path, json=json, headers=self.csrf if csrf else {}, **kw)

    def patch(self, path, json=None, **kw):
        return self.client.patch("/api" + path, json=json, headers=self.csrf, **kw)


@pytest.fixture()
def clock():
    return Clock()


@pytest.fixture()
def app(tmp_path, clock):
    app = create_app({"DATABASE": str(tmp_path / "portal.db"), "TESTING": True, "SECRET_KEY": "t", "CLOCK": clock})
    with app.app_context():
        with transaction() as c:
            c.execute("INSERT INTO organizations (name, plan) VALUES ('Acme', 'premium'), ('Globex', 'standard')")
            for email, role, org in USERS:
                c.execute("INSERT INTO users (email, name, role, organization_id, password_hash) VALUES (?, ?, ?, ?, ?)",
                          (email, email.split("@")[0].title(), role, org, HASH))
    return app


@pytest.fixture()
def login(app):
    return lambda email: Session(app, email)


TICKET = {"subject": "Invoice shows double charge", "description": "The December invoice charges us twice for support.",
          "category": "billing", "priority": "high"}


@pytest.fixture()
def ticket(login):
    ana = login("ana@acme.test")
    r = ana.post("/tickets", json=TICKET)
    assert r.status_code == 201
    return r.json
