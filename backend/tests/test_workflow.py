def status(session, tid, to):
    return session.post(f"/tickets/{tid}/status", json={"status": to})


def test_role_rules_for_transitions(login, ticket):
    ana, sam = login("ana@acme.test"), login("sam@portal.test")
    tid = ticket["id"]
    r = status(ana, tid, "resolved")
    assert r.status_code == 409 and r.json["allowed"] == ["closed"]
    assert status(sam, tid, "open").status_code == 200
    assert status(sam, tid, "bogus").status_code == 422
    assert status(sam, tid, "resolved").json["allowed_transitions"] == ["open", "closed"]
    assert status(ana, tid, "closed").json["status"] == "closed"
    assert status(sam, tid, "open").status_code == 409  # closed is final
    assert ana.post(f"/tickets/{tid}/comments", json={"body": "one more thing"}).status_code == 409


def test_resolution_clock_pauses_while_waiting_on_client(login, ticket, clock):
    ana, sam = login("ana@acme.test"), login("sam@portal.test")
    tid = ticket["id"]
    status(sam, tid, "open")
    clock.advance(hours=2)
    paused = status(sam, tid, "pending_client").json
    assert paused["sla"]["resolution"]["state"] == "paused"
    clock.advance(hours=30)  # longer than the whole 24 h resolution target
    back = ana.post(f"/tickets/{tid}/comments", json={"body": "Here is the invoice number."}).json
    assert back["status"] == "open"
    assert back["resolution_due_at"] == "2026-03-04T15:00:00Z"   # 24 h target + 30 h paused
    assert back["sla"]["resolution"]["state"] == "due"


def test_client_reopen_window(login, ticket, clock):
    ana, sam = login("ana@acme.test"), login("sam@portal.test")
    tid = ticket["id"]
    status(sam, tid, "resolved")
    clock.advance(days=3)
    assert status(ana, tid, "open").json["resolved_at"] is None
    status(sam, tid, "resolved")
    clock.advance(days=15)
    r = status(ana, tid, "open")
    assert r.status_code == 409 and "14 days" in r.json["error"]


def test_notifications(login, ticket):
    ana, sam = login("ana@acme.test"), login("sam@portal.test")
    tid = ticket["id"]
    sam.patch(f"/tickets/{tid}", json={"assignee_id": 4})          # self-assign: no notification
    sam.post(f"/tickets/{tid}/comments", json={"body": "Refund issued."})
    ana.post(f"/tickets/{tid}/comments", json={"body": "Thank you!"})
    status(sam, tid, "resolved")
    feed = ana.get("/notifications").json
    assert feed["unread"] == 2 and [n["kind"] for n in feed["items"]] == ["status", "reply"]
    assert sam.get("/notifications").json["items"][0]["kind"] == "client_reply"
    assert ana.post("/notifications/read", json={"ids": [feed["items"][0]["id"]]}).json["unread"] == 1
    assert ana.post("/notifications/read", json={"all": True}).json["unread"] == 0
    assert ana.post("/notifications/read", json={"ids": "all"}).status_code == 422


def test_priority_change_keeps_time_spent_waiting_on_client(login, ticket, clock):
    ana, sam = login("ana@acme.test"), login("sam@portal.test")
    tid = ticket["id"]
    status(sam, tid, "open")
    assert status(sam, tid, "pending_client").status_code == 200
    clock.advance(hours=10)
    ana.post(f"/tickets/{tid}/comments", json={"body": "Answered."})       # due moves 10 h later
    r = sam.patch(f"/tickets/{tid}", json={"priority": "normal"})          # premium/normal: 72 h
    assert r.json["resolution_due_at"] == "2026-03-05T19:00:00Z"            # 72 h + the 10 h paused
