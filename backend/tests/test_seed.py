from portal.app import create_app
from portal.seed import seed


def test_seed_runs_tickets_through_the_api(tmp_path):
    app = create_app({"DATABASE": str(tmp_path / "demo.db"), "TESTING": True})
    result = seed(app, days=10)
    assert result["tickets"] > 5
    c = app.test_client()
    assert c.post("/api/auth/login", json={"email": "admin@portal.test", "password": "portal-demo-pass"}).status_code == 200
    report = c.get("/api/reports/summary").json
    assert report["total"] == result["tickets"] and "closed" in report["by_status"]
    assert seed(app) == {"skipped": "database already has users"}


def test_spa_fallback_without_build(app):
    c = app.test_client()
    assert "Frontend not built" in c.get("/tickets/3").json["error"]
    assert c.get("/api/unknown").status_code == 404
