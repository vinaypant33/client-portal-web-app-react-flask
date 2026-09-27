"""Demo data: three client organizations, agents and ~60 days of ticket
history, created *through the API* with a simulated clock, so every ticket
went through the real workflow, SLA and notification code.

Demo accounts (local development only), password ``portal-demo-pass``:
    admin@portal.test, sam@portal.test, tia@portal.test, raj@portal.test (agents)
    ana@acme.test, ben@acme.test (Acme, premium), gia@globex.test (Globex),
    ivy@initech.test (Initech)
"""
import datetime as dt
import random

from .auth import hash_password
from .db import get_db, transaction

PASSWORD = "portal-demo-pass"
ORGS = [("Acme", "premium"), ("Globex", "standard"), ("Initech", "standard")]
STAFF = [("admin@portal.test", "Ada Admin", "admin"), ("sam@portal.test", "Sam Agent", "agent"),
         ("tia@portal.test", "Tia Agent", "agent"), ("raj@portal.test", "Raj Agent", "agent")]
CLIENTS = [("ana@acme.test", "Ana Ortiz", 1), ("ben@acme.test", "Ben Ito", 1), ("gia@globex.test", "Gia Rossi", 2),
           ("ivy@initech.test", "Ivy Chen", 3)]
SUBJECTS = {
    "billing": ["Invoice shows a double charge", "Need a copy of last month's invoice", "VAT number missing on invoice"],
    "technical": ["Export to CSV times out", "Dashboard does not load in Safari", "API returns 500 on large uploads"],
    "account": ["Please add a new user for our team", "Cannot reset my password", "Change our billing contact"],
    "feature_request": ["Dark mode for the dashboard", "Bulk edit for orders", "Webhook for status changes"],
    "other": ["Question about the service agreement", "Request for a training session"],
}


class SimClock:
    def __init__(self, start):
        self.t = start

    def __call__(self):
        return self.t


def seed(app, days: int = 60, seed: int = 3) -> dict:
    rng = random.Random(seed)
    with app.app_context():
        conn = get_db()
        if conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]:
            return {"skipped": "database already has users"}
        pw = hash_password(PASSWORD)
        with transaction(conn):
            for name, plan in ORGS:
                conn.execute("INSERT INTO organizations (name, plan) VALUES (?, ?)", (name, plan))
            for email, name, role in STAFF:
                conn.execute("INSERT INTO users (email, name, role, password_hash) VALUES (?, ?, ?, ?)",
                             (email, name, role, pw))
            for email, name, org in CLIENTS:
                conn.execute("INSERT INTO users (email, name, role, organization_id, password_hash) VALUES (?, ?, ?, ?, ?)",
                             (email, name, "client", org, pw))
            conn.execute("INSERT INTO canned_responses (title, body, created_by, created_at) VALUES "
                         "('Looking into it', 'Thanks for reporting this. We are looking into it and will update you shortly.', 1, '2026-01-01T00:00:00Z'), "
                         "('Need more details', 'Could you send a screenshot and the time it happened?', 1, '2026-01-01T00:00:00Z')")

    real_clock = app.config.get("CLOCK")
    end = dt.datetime.now(dt.timezone.utc).replace(tzinfo=None, microsecond=0)
    clock = SimClock(end - dt.timedelta(days=days))
    app.config["CLOCK"] = clock
    sessions = {}

    def session(email):
        if email not in sessions:
            c = app.test_client()
            token = c.post("/api/auth/login", json={"email": email, "password": PASSWORD}).json["csrf_token"]
            sessions[email] = (c, {"X-CSRF-Token": token})
        return sessions[email]

    def post(email, path, body):
        c, h = session(email)
        return c.post("/api" + path, json=body, headers=h)

    agents = [s[0] for s in STAFF[1:]]
    open_tickets, created = [], 0
    try:
        while clock.t < end:
            clock.t += dt.timedelta(minutes=rng.randint(20, 300))
            if 8 <= clock.t.hour < 19 and rng.random() < 0.45:   # a client opens a ticket
                email = rng.choice(CLIENTS)[0]
                category = rng.choice(list(SUBJECTS))
                priority = rng.choices(["low", "normal", "high", "urgent"], [0.25, 0.45, 0.22, 0.08])[0]
                r = post(email, "/tickets", {"subject": rng.choice(SUBJECTS[category]), "category": category,
                                              "priority": priority, "description": "Details: " + "the issue started this "
                                              "morning and affects several people on our team. " * rng.randint(1, 3)})
                open_tickets.append((r.json["id"], email, rng.choice(agents)))
                created += 1
            for tid, client, agent in list(open_tickets):     # agents and clients work the queue
                if rng.random() > 0.25:
                    continue
                c, h = session(agent)
                t = c.get(f"/api/tickets/{tid}").json
                if t["assignee_id"] is None:
                    c.patch(f"/api/tickets/{tid}", json={"assignee_id": get_user_id(app, agent)}, headers=h)
                if t["status"] == "new":
                    post(agent, f"/tickets/{tid}/comments", {"body": "Thanks, we are looking into this."})
                elif t["status"] == "open":
                    step = rng.random()
                    if step < 0.3:
                        post(agent, f"/tickets/{tid}/status", {"status": "pending_client"})
                    elif step < 0.75:
                        post(agent, f"/tickets/{tid}/comments", {"body": "Fixed on our side, please check."})
                        post(agent, f"/tickets/{tid}/status", {"status": "resolved"})
                elif t["status"] == "pending_client":
                    post(client, f"/tickets/{tid}/comments", {"body": "Here is the information you asked for."})
                elif t["status"] == "resolved":
                    if rng.random() < 0.1:
                        post(client, f"/tickets/{tid}/status", {"status": "open"})
                    else:
                        post(client, f"/tickets/{tid}/status", {"status": "closed"})
                        open_tickets.remove((tid, client, agent))
    finally:
        app.config["CLOCK"] = real_clock
    return {"tickets": created, "still_open": len(open_tickets)}


def get_user_id(app, email):
    with app.app_context():
        return get_db().execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone()[0]
