def test_health_reports_ok(client):
    body = client.get("/health").get_json()
    assert body["status"] == "ok"
    assert {"metrics", "databasePool"} <= body.keys()


def test_ready_reports_healthy(client):
    response = client.get("/ready")
    assert response.status_code == 200
    assert response.get_json()["status"] == "ok"


class _UnavailableSession:
    def execute(self, *args, **kwargs):
        raise RuntimeError("database is unreachable")

    def remove(self):
        pass


def test_ready_reports_503_when_database_is_unavailable(app, monkeypatch):
    from framework.extensions import db

    monkeypatch.setattr(db, "session", _UnavailableSession())

    response = app.test_client().get("/ready")

    assert response.status_code == 503
    assert response.get_json() == {"message": "not_ready"}
