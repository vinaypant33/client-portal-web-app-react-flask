from conftest import TICKET


def test_create_validates_with_shared_rules(login):
    ana = login("ana@acme.test")
    r = ana.post("/tickets", json={"subject": "Help", "description": "too short", "priority": "asap", "x": 1})
    assert r.status_code == 422
    assert r.json["fields"] == {"x": "unknown field", "subject": "must be at least 5 characters",
                                "description": "must be at least 20 characters", "category": "is required",
                                "priority": "must be one of: low, normal, high, urgent"}


def test_premium_sla_due_dates(ticket):
    assert ticket["status"] == "new"
    assert ticket["response_due_at"] == "2026-03-02T13:00:00Z"     # premium/high: 4 h
    assert ticket["resolution_due_at"] == "2026-03-03T09:00:00Z"   # 24 h
    assert ticket["allowed_transitions"] == ["closed"]


def test_clients_only_see_their_organization(login, ticket):
    ben, gia, sam = login("ben@acme.test"), login("gia@globex.test"), login("sam@portal.test")
    assert ben.get(f"/tickets/{ticket['id']}").status_code == 200      # same org
    assert gia.get(f"/tickets/{ticket['id']}").status_code == 404      # other org: not even 403
    assert gia.get("/tickets").json["total"] == 0
    assert gia.post(f"/tickets/{ticket['id']}/comments", json={"body": "hi"}).status_code == 404
    assert sam.get("/tickets").json["total"] == 1


def test_agents_cannot_create_and_clients_cannot_assign(login, ticket):
    assert login("sam@portal.test").post("/tickets", json=TICKET).status_code == 403
    assert login("ana@acme.test").patch(f"/tickets/{ticket['id']}", json={"assignee_id": 4}).status_code == 403


def test_internal_notes_hidden_from_clients(login, ticket):
    sam, ana = login("sam@portal.test"), login("ana@acme.test")
    sam.post(f"/tickets/{ticket['id']}/comments", json={"body": "Customer was billed twice, refund", "internal": True})
    sam.post(f"/tickets/{ticket['id']}/comments", json={"body": "We are refunding the duplicate."})
    client_view = ana.get(f"/tickets/{ticket['id']}").json["comments"]
    assert [c["body"] for c in client_view] == ["We are refunding the duplicate."]
    assert len(sam.get(f"/tickets/{ticket['id']}").json["comments"]) == 2
    assert ana.post(f"/tickets/{ticket['id']}/comments", json={"body": "note", "internal": True}).status_code == 403


def test_first_reply_opens_ticket_and_meets_response_sla(login, ticket, clock):
    sam = login("sam@portal.test")
    clock.advance(hours=1)
    sam.post(f"/tickets/{ticket['id']}/comments", json={"body": "internal first", "internal": True})
    assert sam.get(f"/tickets/{ticket['id']}").json["first_response_at"] is None  # notes do not count
    detail = sam.post(f"/tickets/{ticket['id']}/comments", json={"body": "On it."}).json
    assert detail["status"] == "open" and detail["sla"]["response"]["state"] == "met"


def test_breached_response_sla(login, ticket, clock):
    clock.advance(hours=5)
    assert login("sam@portal.test").get(f"/tickets/{ticket['id']}").json["sla"]["response"]["state"] == "breached"


def test_assignment_and_priority_change(login, ticket):
    sam = login("sam@portal.test")
    r = sam.patch(f"/tickets/{ticket['id']}", json={"assignee_id": 5, "priority": "urgent"})
    assert r.status_code == 200 and r.json["assignee_id"] == 5
    assert r.json["response_due_at"] == "2026-03-02T10:00:00Z"   # premium/urgent: 1 h
    assert [e["kind"] for e in r.json["events"]] == ["created", "assigned", "priority"]
    assert sam.patch(f"/tickets/{ticket['id']}", json={"assignee_id": 1}).status_code == 422  # a client
    assert sam.patch(f"/tickets/{ticket['id']}", json={"colour": "red"}).status_code == 422


def test_list_filters_sort_and_pagination(login, clock):
    ana = login("ana@acme.test")
    for i, prio in enumerate(["low", "urgent", "normal", "high", "urgent"]):
        clock.advance(minutes=5)
        ana.post("/tickets", json={**TICKET, "subject": f"Problem number {i}", "priority": prio})
    sam = login("sam@portal.test")
    page = sam.get("/tickets?sort=priority&per_page=2").json
    assert page["total"] == 5 and page["pages"] == 3
    assert [t["priority"] for t in page["items"]] == ["urgent", "urgent"]
    assert sam.get("/tickets?priority=low,normal").json["total"] == 2
    assert sam.get("/tickets?q=number 3").json["items"][0]["subject"] == "Problem number 3"
    assert sam.get("/tickets?sort=password").status_code == 422
