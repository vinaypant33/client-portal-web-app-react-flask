"""Browser authentication: session cookie + CSRF token, roles, lockout.

* Login sets a signed, HttpOnly, SameSite=Lax session cookie holding the user
  id and a random CSRF token. The SPA reads the token from ``/api/auth/me``
  and sends it as ``X-CSRF-Token`` on every POST/PATCH/DELETE; requests
  without it are refused, so another site cannot make the browser act for a
  logged-in user.
* Five failed logins for one e-mail within 15 minutes lock that e-mail for the
  rest of the window (429), which slows password guessing.
* Roles: ``client`` (belongs to one organization and sees only its tickets),
  ``agent`` (works all tickets), ``admin`` (agents + user/org management).
"""
import datetime as dt
import hmac
import secrets
from functools import wraps

from flask import Blueprint, g, request, session
from werkzeug.security import check_password_hash, generate_password_hash

from .app import APIError
from .db import get_db, iso, now, row, transaction
from .rules import validate

bp = Blueprint("auth", __name__)
MAX_FAILURES, WINDOW = 5, dt.timedelta(minutes=15)
UNSAFE = {"POST", "PUT", "PATCH", "DELETE"}


def hash_password(pw: str) -> str:
    return generate_password_hash(pw, method="pbkdf2:sha256:200000")


def _user(user_id):
    return row(get_db().execute(
        "SELECT id, email, name, role, organization_id, active FROM users WHERE id = ?", (user_id,)).fetchone())


def current_user():
    if "user" not in g:
        uid = session.get("uid")
        user = _user(uid) if uid else None
        g.user = user if user and user["active"] else None
    return g.user


def login_required(*roles):
    def decorator(view):
        @wraps(view)
        def wrapper(*args, **kwargs):
            user = current_user()
            if user is None:
                raise APIError(401, "Please sign in.")
            if request.method in UNSAFE:
                sent = request.headers.get("X-CSRF-Token", "")
                if not hmac.compare_digest(sent, session.get("csrf", "")):
                    raise APIError(403, "Missing or invalid CSRF token.")
            if roles and user["role"] not in roles:
                raise APIError(403, "You do not have access to this.")
            return view(*args, **kwargs)
        return wrapper
    return decorator


@bp.post("/auth/login")
def login():
    data = validate("login", request.get_json(silent=True))
    email = data["email"].lower()
    conn = get_db()
    since = iso(now() - WINDOW)
    failures = conn.execute("SELECT COUNT(*) FROM login_failures WHERE email = ? AND failed_at > ?",
                            (email, since)).fetchone()[0]
    if failures >= MAX_FAILURES:
        raise APIError(429, "Too many failed sign-ins. Try again in 15 minutes.")
    user = row(conn.execute("SELECT * FROM users WHERE email = ? AND active = 1", (email,)).fetchone())
    if user is None or not check_password_hash(user["password_hash"], data["password"]):
        with transaction() as c:
            c.execute("INSERT INTO login_failures VALUES (?, ?)", (email, iso(now())))
        raise APIError(401, "E-mail or password is incorrect.")
    with transaction() as c:
        c.execute("DELETE FROM login_failures WHERE email = ?", (email,))
    session.clear()
    session["uid"] = user["id"]
    session["csrf"] = secrets.token_urlsafe(32)
    return me_payload(_user(user["id"]))


def me_payload(user: dict) -> dict:
    org = None
    if user["organization_id"]:
        org = row(get_db().execute("SELECT id, name, plan FROM organizations WHERE id = ?",
                                   (user["organization_id"],)).fetchone())
    return {"user": user, "organization": org, "csrf_token": session.get("csrf")}


@bp.get("/auth/me")
@login_required()
def me():
    return me_payload(current_user())


@bp.post("/auth/logout")
@login_required()
def logout():
    session.clear()
    return {"ok": True}
