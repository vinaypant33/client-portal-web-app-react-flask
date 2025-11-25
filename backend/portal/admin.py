"""Internal admin workflows: users, organizations, canned responses."""
from flask import Blueprint, request

from .app import APIError
from .auth import current_user, hash_password, login_required
from .db import get_db, iso, now, row, rows, transaction
from .rules import ValidationError, check_field, validate

bp = Blueprint("admin", __name__)
USER_COLUMNS = "u.id, u.email, u.name, u.role, u.organization_id, u.active, u.created_at"


@bp.get("/admin/users")
@login_required("admin")
def list_users():
    return {"items": rows(get_db().execute(
        f"""SELECT {USER_COLUMNS}, o.name AS organization FROM users u
            LEFT JOIN organizations o ON o.id = u.organization_id ORDER BY u.role, u.email"""))}


@bp.post("/admin/users")
@login_required("admin")
def create_user():
    data = validate("user", request.get_json(silent=True))
    org = data.get("organization_id")
    if data["role"] == "client" and org is None:
        raise ValidationError({"organization_id": "clients must belong to an organization"})
    if data["role"] != "client" and org is not None:
        raise ValidationError({"organization_id": "only clients belong to an organization"})
    if org is not None and not get_db().execute("SELECT 1 FROM organizations WHERE id = ?", (org,)).fetchone():
        raise ValidationError({"organization_id": "unknown organization"})
    email = data["email"].lower()
    if get_db().execute("SELECT 1 FROM users WHERE email = ?", (email,)).fetchone():
        raise ValidationError({"email": "already registered"})
    with transaction() as c:
        uid = c.execute("INSERT INTO users (email, name, role, organization_id, password_hash) VALUES (?, ?, ?, ?, ?)",
                        (email, data["name"], data["role"], org, hash_password(data["password"]))).lastrowid
    return row(get_db().execute(f"SELECT {USER_COLUMNS} FROM users u WHERE id = ?", (uid,)).fetchone()), 201


@bp.patch("/admin/users/<int:user_id>")
@login_required("admin")
def update_user(user_id: int):
    body = request.get_json(silent=True)
    if not isinstance(body, dict) or not body or set(body) - {"name", "active"}:
        raise APIError(422, "Only name and active can be changed.")
    if user_id == current_user()["id"] and body.get("active") is False:
        raise APIError(409, "You cannot deactivate your own account.")
    changes = {}
    if "name" in body:
        value, err = check_field({"type": "string", "required": True, "minLength": 2, "maxLength": 100}, body["name"])
        if err:
            raise ValidationError({"name": err})
        changes["name"] = value
    if "active" in body:
        if not isinstance(body["active"], bool):
            raise ValidationError({"active": "must be true or false"})
        changes["active"] = int(body["active"])
    with transaction() as c:
        sets = ", ".join(f"{k} = ?" for k in changes)
        if c.execute(f"UPDATE users SET {sets} WHERE id = ?", (*changes.values(), user_id)).rowcount == 0:
            raise APIError(404, "User not found.")
        if changes.get("active") == 0:  # hand their open tickets back to the queue
            c.execute("UPDATE tickets SET assignee_id = NULL WHERE assignee_id = ? AND status != 'closed'", (user_id,))
    return row(get_db().execute(f"SELECT {USER_COLUMNS} FROM users u WHERE id = ?", (user_id,)).fetchone())


@bp.get("/admin/organizations")
@login_required("agent", "admin")
def list_organizations():
    return {"items": rows(get_db().execute(
        """SELECT o.*, COUNT(t.id) AS tickets, SUM(t.status NOT IN ('resolved', 'closed')) AS open_tickets,
                  (SELECT COUNT(*) FROM users u WHERE u.organization_id = o.id) AS users
           FROM organizations o LEFT JOIN tickets t ON t.organization_id = o.id GROUP BY o.id ORDER BY o.name"""))}


@bp.post("/admin/organizations")
@login_required("admin")
def create_organization():
    body = request.get_json(silent=True) or {}
    name, err = check_field({"type": "string", "required": True, "minLength": 2, "maxLength": 100}, body.get("name"))
    plan, perr = check_field({"type": "string", "required": True, "enum": ["standard", "premium"]},
                             body.get("plan", "standard"))
    if err or perr:
        raise ValidationError({k: v for k, v in (("name", err), ("plan", perr)) if v})
    if get_db().execute("SELECT 1 FROM organizations WHERE name = ?", (name,)).fetchone():
        raise ValidationError({"name": "already exists"})
    with transaction() as c:
        oid = c.execute("INSERT INTO organizations (name, plan) VALUES (?, ?)", (name, plan)).lastrowid
    return row(get_db().execute("SELECT * FROM organizations WHERE id = ?", (oid,)).fetchone()), 201


@bp.get("/canned-responses")
@login_required("agent", "admin")
def list_canned():
    return {"items": rows(get_db().execute("SELECT id, title, body FROM canned_responses ORDER BY title"))}


@bp.post("/canned-responses")
@login_required("admin")
def create_canned():
    body = request.get_json(silent=True) or {}
    errors = {}
    title, e1 = check_field({"type": "string", "required": True, "minLength": 3, "maxLength": 80}, body.get("title"))
    text, e2 = check_field({"type": "string", "required": True, "minLength": 10, "maxLength": 5000}, body.get("body"))
    for k, e in (("title", e1), ("body", e2)):
        if e:
            errors[k] = e
    if errors:
        raise ValidationError(errors)
    with transaction() as c:
        cid = c.execute("INSERT INTO canned_responses (title, body, created_by, created_at) VALUES (?, ?, ?, ?)",
                        (title, text, current_user()["id"], iso(now()))).lastrowid
    return {"id": cid, "title": title, "body": text}, 201
