"""In-app notifications (the bell in the portal header).

Written in the same transaction as the change that causes them. Nobody is
notified about their own action.
"""
from flask import Blueprint, request

from .app import APIError
from .auth import current_user, login_required
from .db import get_db, iso, now, rows, transaction

bp = Blueprint("notifications", __name__)


def notify(conn, user_id, actor_id, ticket: dict, kind: str, message: str, at) -> None:
    if user_id is None or user_id == actor_id:
        return
    conn.execute("INSERT INTO notifications (user_id, ticket_id, kind, message, created_at) VALUES (?, ?, ?, ?, ?)",
                 (user_id, ticket["id"], kind, f"#{ticket['id']} {ticket['subject']}: {message}", iso(at)))


@bp.get("/notifications")
@login_required()
def list_notifications():
    user = current_user()
    unread_only = request.args.get("unread") in ("1", "true")
    clause = "AND read_at IS NULL" if unread_only else ""
    items = rows(get_db().execute(
        f"SELECT * FROM notifications WHERE user_id = ? {clause} ORDER BY id DESC LIMIT 50", (user["id"],)))
    unread = get_db().execute("SELECT COUNT(*) FROM notifications WHERE user_id = ? AND read_at IS NULL",
                              (user["id"],)).fetchone()[0]
    return {"items": items, "unread": unread}


@bp.post("/notifications/read")
@login_required()
def mark_read():
    user = current_user()
    body = request.get_json(silent=True) or {}
    ids = body.get("ids")
    with transaction() as conn:
        if body.get("all"):
            conn.execute("UPDATE notifications SET read_at = ? WHERE user_id = ? AND read_at IS NULL",
                         (iso(now()), user["id"]))
        elif isinstance(ids, list) and ids and all(isinstance(i, int) for i in ids):
            conn.execute(f"UPDATE notifications SET read_at = ? WHERE user_id = ? AND id IN ({','.join('?' * len(ids))})",
                         (iso(now()), user["id"], *ids))
        else:
            raise APIError(422, "Send {\"ids\": [...]} or {\"all\": true}.")
    return list_notifications()
