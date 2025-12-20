from conftest import TICKET


def test_summary_counts_sla_and_scoping(login, clock):
    ana, gia, sam = login("ana@acme.test"), login("gia@globex.test"), login("sam@portal.test")
    a = ana.post("/tickets", json=TICKET).json["id"]                       # premium/high: 4 h response
    g = gia.post("/tickets", json={**TICKET, "priority": "urgent"}).json["id"]  # standard/urgent: 2 h
    clock.advance(hours=1)
    sam.post(f"/tickets/{a}/comments", json={"body": "Looking now."})     # met
    clock.advance(hours=2)
    sam.post(f"/tickets/{g}/comments", json={"body": "Looking now."})     # 3 h > 2 h: breached
    sam.post(f"/tickets/{a}/status", json={"status": "resolved"})
    report = sam.get("/reports/summary").json
    assert report["total"] == 2 and report["by_status"] == {"resolved": 1, "open": 1}
    assert report["sla"]["response"] == {"met": 1, "breached": 1, "met_rate": 0.5}
    assert report["median_first_response_hours"] == 2.0
    assert report["median_resolution_hours"] == 3.0
    assert report["unassigned_open"] == 1 and report["weekly"][-1]["created"] == 2
    mine = ana.get("/reports/summary").json
    assert mine["total"] == 1 and "agents" not in mine
