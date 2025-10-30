"""Ticket endpoints.

Clients only ever see tickets of their own organization: a ticket of another
organization answers 404, not 403, so ids cannot be probed. Internal notes
are filtered out of every client response.
"""
from flask import Blueprint, request

from . import workflow
from .app import APIError
from .auth import current_user, login_required
from .db import get_db, iso, now, row, rows, transaction
from .rules import RULES, allowed_transitions, validate

bp = Blueprint("tickets", __name__)
SORTS = {"created_at", "updated_at", "priority", "status", "resolution_due_at"}
PRIORITY_ORDER = "CASE t.priority WHEN 'urgent' THEN 0 WHEN 'high' THEN 1 WHEN 'normal' THEN 2 ELSE 3 END"


def load_ticket(ticket_id: int, user: dict) -> dict:
    t = row(get_db().execute("SELECT * FROM tickets WHERE id = ?", (ticket_id,)).fetchone())
    if t is None or (user["role"] == "client" and t["organization_id"] != user["organization_id"]):
        raise APIError(404, "Ticket not found.")
    return t


def summary(t: dict, at) -> dict:
    return {**t, "sla": workflow.sla_state(t, at)}


def _int_arg(name, default, lo, hi):
    try:
        value = int(request.args.get(name, default))
    except ValueError:
        raise APIError(422, f"{name} must be a number.")
    return max(lo, min(hi, value))


@bp.get("/tickets")
@login_required()
def list_tickets():
    user, a = current_user(), request.args
    where, params = [], []
    if user["role"] == "client":
        where.append("t.organization_id = ?")
        params.append(user["organization_id"])
    for key in ("status", "priority", "category"):
        values = [v for v in a.get(key, "").split(",") if v]
        if values:
            where.append(f"t.{key} IN ({','.join('?' * len(values))})")
            params += values
    if a.get("assignee") == "me":
        where.append("t.assignee_id = ?")
        params.append(user["id"])
    elif a.get("assignee") == "none":
        where.append("t.assignee_id IS NULL")
    if a.get("q"):
        where.append("(t.subject LIKE ? OR t.description LIKE ?)")
        params += [f"%{a['q']}%"] * 2
    if a.get("organization_id") and user["role"] != "client":
        where.append("t.organization_id = ?")
        params.append(_int_arg("organization_id", 0, 0, 10**9))
    clause = ("WHERE " + " AND ".join(where)) if where else ""
    sort = a.get("sort", "-updated_at")
    column = sort.lstrip("-")
    if column not in SORTS:
        raise APIError(422, f"Cannot sort by '{column}'.")
    order = PRIORITY_ORDER if column == "priority" else f"t.{column}"
    direction = "DESC" if sort.startswith("-") else "ASC"
    page, per_page = _int_arg("page", 1, 1, 10**6), _int_arg("per_page", 20, 1, 100)
    conn = get_db()
    total = conn.execute(f"SELECT COUNT(*) FROM tickets t {clause}", params).fetchone()[0]
    items = rows(conn.execute(
        f"""SELECT t.*, o.name AS organization, r.name AS requester, a.name AS assignee
            FROM tickets t JOIN organizations o ON o.id = t.organization_id
            JOIN users r ON r.id = t.requester_id LEFT JOIN users a ON a.id = t.assignee_id
            {clause} ORDER BY {order} {direction}, t.id DESC LIMIT ? OFFSET ?""",
        params + [per_page, (page - 1) * per_page]))
    at = now()
    return {"items": [summary(t, at) for t in items], "page": page, "per_page": per_page, "total": total,
            "pages": max(1, -(-total // per_page))}


@bp.post("/tickets")
@login_required("client")
def create_ticket():
    user = current_user()
    data = validate("ticket", request.get_json(silent=True))
    at = now()
    plan = get_db().execute("SELECT plan FROM organizations WHERE id = ?", (user["organization_id"],)).fetchone()[0]
    response_due, resolution_due = workflow.due_dates(at, plan, data["priority"])
    with transaction() as conn:
        tid = conn.execute(
            """INSERT INTO tickets (organization_id, requester_id, subject, description, category, priority,
                                    created_at, updated_at, response_due_at, resolution_due_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (user["organization_id"], user["id"], data["subject"], data["description"], data["category"],
             data["priority"], iso(at), iso(at), iso(response_due), iso(resolution_due))).lastrowid
        workflow.record(conn, tid, user["id"], "created", None, "new", at)
    return ticket_detail(tid), 201


@bp.get("/tickets/<int:ticket_id>")
@login_required()
def ticket_detail(ticket_id: int):
    user = current_user()
    t = load_ticket(ticket_id, user)
    conn = get_db()
    comment_filter = "AND c.internal = 0" if user["role"] == "client" else ""
    comments = rows(conn.execute(
        f"""SELECT c.id, c.body, c.internal, c.created_at, u.name AS author, u.role AS author_role
            FROM comments c JOIN users u ON u.id = c.author_id
            WHERE c.ticket_id = ? {comment_filter} ORDER BY c.id""", (ticket_id,)))
    events = rows(conn.execute(
        """SELECT e.kind, e.old_value, e.new_value, e.created_at, u.name AS actor
           FROM ticket_events e LEFT JOIN users u ON u.id = e.actor_id WHERE e.ticket_id = ? ORDER BY e.id""",
        (ticket_id,)))
    return {**summary(t, now()), "comments": comments, "events": events,
            "allowed_transitions": allowed_transitions(t["status"], user["role"]),
            "statuses": RULES["statuses"]}
