"""Dashboard numbers. Agents and admins see everything; a client sees the
same report limited to their organization."""
import datetime as dt
import statistics

from flask import Blueprint, request

from .auth import current_user, login_required
from .db import get_db, iso, now, parse, rows
from .workflow import sla_state

bp = Blueprint("reports", __name__)


def _hours(a: str, b: str) -> float:
    return (parse(b) - parse(a)).total_seconds() / 3600


def build_summary(tickets: list, at: dt.datetime, weeks: int = 8) -> dict:
    by_status, by_priority = {}, {}
    response_hours, resolution_hours = [], []
    sla = {"response": {"met": 0, "breached": 0}, "resolution": {"met": 0, "breached": 0}}
    for t in tickets:
        by_status[t["status"]] = by_status.get(t["status"], 0) + 1
        if t["status"] not in ("resolved", "closed"):
            by_priority[t["priority"]] = by_priority.get(t["priority"], 0) + 1
        if t["first_response_at"]:
            response_hours.append(_hours(t["created_at"], t["first_response_at"]))
        if t["resolved_at"]:
            resolution_hours.append(_hours(t["created_at"], t["resolved_at"]))
        state = sla_state(t, at)
        for clock in ("response", "resolution"):
            if state[clock]["state"] in sla[clock]:
                sla[clock][state[clock]["state"]] += 1
    start_of_week = (at - dt.timedelta(days=at.weekday())).replace(hour=0, minute=0, second=0, microsecond=0)
    weekly = []
    for k in range(weeks - 1, -1, -1):
        lo = start_of_week - dt.timedelta(weeks=k)
        hi = lo + dt.timedelta(weeks=1)
        weekly.append({"week": lo.date().isoformat(),
                       "created": sum(1 for t in tickets if lo <= parse(t["created_at"]) < hi),
                       "resolved": sum(1 for t in tickets if t["resolved_at"] and lo <= parse(t["resolved_at"]) < hi)})

    def rate(c):
        total = c["met"] + c["breached"]
        return round(c["met"] / total, 3) if total else None

    return {
        "total": len(tickets), "by_status": by_status, "open_by_priority": by_priority,
        "median_first_response_hours": round(statistics.median(response_hours), 1) if response_hours else None,
        "median_resolution_hours": round(statistics.median(resolution_hours), 1) if resolution_hours else None,
        "sla": {k: {**v, "met_rate": rate(v)} for k, v in sla.items()},
        "weekly": weekly,
    }


@bp.get("/reports/summary")
@login_required()
def summary():
    user = current_user()
    conn = get_db()
    where, params = "", []
    if user["role"] == "client":
        where, params = "WHERE organization_id = ?", [user["organization_id"]]
    elif request.args.get("organization_id", "").isdigit():
        where, params = "WHERE organization_id = ?", [int(request.args["organization_id"])]
    tickets = rows(conn.execute(f"SELECT * FROM tickets {where}", params))
    result = build_summary(tickets, now())
    if user["role"] != "client":
        result["agents"] = rows(conn.execute(
            """SELECT u.id, u.name, SUM(t.status NOT IN ('resolved', 'closed')) AS open_assigned,
                      SUM(t.status IN ('resolved', 'closed')) AS done
               FROM users u LEFT JOIN tickets t ON t.assignee_id = u.id
               WHERE u.role IN ('agent', 'admin') AND u.active = 1 GROUP BY u.id ORDER BY open_assigned DESC"""))
        result["unassigned_open"] = conn.execute(
            "SELECT COUNT(*) FROM tickets WHERE assignee_id IS NULL AND status NOT IN ('resolved', 'closed')").fetchone()[0]
    result["generated_at"] = iso(now())
    return result
