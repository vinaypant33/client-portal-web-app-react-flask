def test_admin_creates_users_with_org_rules(login):
    root = login("root@portal.test")
    bad = root.post("/admin/users", json={"email": "x@y.test", "name": "Xavier", "role": "client", "password": "long-password"})
    assert bad.status_code == 422 and "organization_id" in bad.json["fields"]
    bad = root.post("/admin/users", json={"email": "ana@acme.test", "name": "Ana", "role": "client",
                                          "organization_id": 1, "password": "long-password"})
    assert bad.json["fields"] == {"email": "already registered"}
    ok = root.post("/admin/users", json={"email": "New@Acme.test", "name": "Nia", "role": "client",
                                         "organization_id": 1, "password": "long-password"})
    assert ok.status_code == 201 and ok.json["email"] == "new@acme.test"
    assert login("sam@portal.test").get("/admin/users").status_code == 403


def test_deactivating_agent_unassigns_and_blocks_login(app, login, ticket):
    root, sam = login("root@portal.test"), login("sam@portal.test")
    sam.patch(f"/tickets/{ticket['id']}", json={"assignee_id": 4})
    assert root.patch("/admin/users/4", json={"active": False}).json["active"] == 0
    assert root.get(f"/tickets/{ticket['id']}").json["assignee_id"] is None
    assert sam.get("/tickets").status_code == 401   # existing session stops working
    r = app.test_client().post("/api/auth/login", json={"email": "sam@portal.test", "password": "portal-test-pw"})
    assert r.status_code == 401
    assert root.patch("/admin/users/6", json={"active": False}).status_code == 409  # not yourself


def test_organizations_and_canned_responses(login, ticket):
    root, sam = login("root@portal.test"), login("sam@portal.test")
    orgs = {o["name"]: o for o in sam.get("/admin/organizations").json["items"]}
    assert orgs["Acme"]["tickets"] == 1 and orgs["Acme"]["open_tickets"] == 1 and orgs["Acme"]["users"] == 2
    assert root.post("/admin/organizations", json={"name": "Initech", "plan": "gold"}).status_code == 422
    assert root.post("/admin/organizations", json={"name": "Initech", "plan": "premium"}).status_code == 201
    assert root.post("/canned-responses", json={"title": "Refund issued", "body": "We have issued a refund."}).status_code == 201
    assert [c["title"] for c in sam.get("/canned-responses").json["items"]] == ["Refund issued"]
    assert login("ana@acme.test").get("/canned-responses").status_code == 403
