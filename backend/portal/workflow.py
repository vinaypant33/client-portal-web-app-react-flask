"""Ticket status workflow and SLA clocks.

Statuses and who may move a ticket between them come from
``shared/ticket_rules.json``:

    new -> open -> pending_client -> open ... -> resolved -> closed
                                            \\-> resolved -> open (client reopens within 14 days)

SLA targets depend on the organization's plan and the ticket priority:
a first response is due ``response`` hours after creation and a resolution
``resolution`` hours after creation. While a ticket waits on the client
(``pending_client``) the resolution clock is stopped: the time spent there is
added to the due date when the ticket comes back.
"""
import datetime as dt

from .app import APIError
from .db import iso, parse
from .rules import RULES, allowed_transitions


def due_dates(created: dt.datetime, plan: str, priority: str, paused_seconds: int = 0) -> tuple:
    """Response and resolution due dates. ``paused_seconds`` (time already
    spent waiting on the client) extends the resolution date only."""
    hours = RULES["sla_hours"][plan][priority]
    return (created + dt.timedelta(hours=hours["response"]),
            created + dt.timedelta(hours=hours["resolution"], seconds=paused_seconds))


def record(conn, ticket_id: int, actor_id, kind: str, old, new, at: dt.datetime) -> None:
    conn.execute("INSERT INTO ticket_events (ticket_id, actor_id, kind, old_value, new_value, created_at)"
                 " VALUES (?, ?, ?, ?, ?, ?)", (ticket_id, actor_id, kind, old, new, iso(at)))


def transition(conn, ticket: dict, to: str, user: dict, at: dt.datetime) -> dict:
    current = ticket["status"]
    if to not in RULES["statuses"]:
        raise APIError(422, f"Unknown status '{to}'.")
    if to not in allowed_transitions(current, user["role"]):
        raise APIError(409, f"A {user['role']} cannot move a ticket from {current} to {to}.",
                       allowed=allowed_transitions(current, user["role"]))
    if current == "resolved" and to == "open" and user["role"] == "client":
        window = dt.timedelta(days=RULES["reopen_window_days"])
        if at - parse(ticket["resolved_at"]) > window:
            raise APIError(409, f"Tickets can be reopened up to {RULES['reopen_window_days']} days after resolution. "
                                "Please open a new ticket.")
    changes = {"status": to, "updated_at": iso(at)}
    if current == "pending_client" and ticket["paused_since"]:
        paused = at - parse(ticket["paused_since"])
        changes["resolution_due_at"] = iso(parse(ticket["resolution_due_at"]) + paused)
        changes["paused_since"] = None
        changes["paused_seconds"] = ticket["paused_seconds"] + int(paused.total_seconds())
    if to == "pending_client":
        changes["paused_since"] = iso(at)
    if to == "resolved":
        changes["resolved_at"] = iso(at)
    if to == "open" and current == "resolved":
        changes["resolved_at"] = None
    if to == "closed":
        changes["closed_at"] = iso(at)
    sets = ", ".join(f"{k} = ?" for k in changes)
    conn.execute(f"UPDATE tickets SET {sets} WHERE id = ?", (*changes.values(), ticket["id"]))
    record(conn, ticket["id"], user["id"], "status", current, to, at)
    return changes


def sla_state(ticket: dict, at: dt.datetime) -> dict:
    """Human-readable SLA status for each clock: met, breached, paused or due in N hours."""
    def clock(due_s, done_s, paused_since=None):
        due = parse(due_s)
        if done_s:
            return {"state": "met" if parse(done_s) <= due else "breached", "due_at": due_s}
        if paused_since:
            return {"state": "paused", "due_at": due_s}
        hours = (due - at).total_seconds() / 3600
        return {"state": "breached" if hours < 0 else "due", "due_at": due_s, "hours_left": round(hours, 1)}

    done_resolution = ticket["resolved_at"] or ticket["closed_at"]
    return {"response": clock(ticket["response_due_at"], ticket["first_response_at"]),
            "resolution": clock(ticket["resolution_due_at"], done_resolution, ticket["paused_since"])}
