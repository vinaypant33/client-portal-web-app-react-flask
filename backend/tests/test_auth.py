def test_login_me_logout(app, login):
    s = login("ana@acme.test")
    assert s.me["user"]["role"] == "client" and s.me["organization"]["name"] == "Acme"
    assert s.get("/auth/me").json["csrf_token"] == s.csrf["X-CSRF-Token"]
    assert s.post("/auth/logout").status_code == 200
    assert s.get("/auth/me").status_code == 401


def test_password_hash_is_not_exposed(login):
    assert "password_hash" not in login("sam@portal.test").me["user"]


def test_csrf_token_required_for_writes(login):
    from conftest import TICKET
    s = login("ana@acme.test")
    assert s.post("/tickets", json=TICKET, csrf=False).status_code == 403
    assert s.client.post("/api/tickets", json=TICKET, headers={"X-CSRF-Token": "guess"}).status_code == 403
    assert s.post("/tickets", json=TICKET).status_code == 201


def test_lockout_after_repeated_failures(app, clock):
    c = app.test_client()
    for _ in range(5):
        assert c.post("/api/auth/login", json={"email": "ana@acme.test", "password": "wrong"}).status_code == 401
    assert c.post("/api/auth/login", json={"email": "ana@acme.test", "password": "portal-test-pw"}).status_code == 429
    clock.advance(minutes=16)
    assert c.post("/api/auth/login", json={"email": "ana@acme.test", "password": "portal-test-pw"}).status_code == 200


def test_login_validation(app):
    r = app.test_client().post("/api/auth/login", json={"email": "not-an-email"})
    assert r.status_code == 422 and set(r.json["fields"]) == {"email", "password"}
