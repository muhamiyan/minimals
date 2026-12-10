from __future__ import annotations

from contextlib import contextmanager

from conftest import register
from flask_login import login_user

from framework.auth.helpers import require_owner_or_role, require_role

ABSENT_ID = "0" * 36


@contextmanager
def _logged_in(app, user_id):
    from app.auth.models import User
    from framework.extensions import db

    with app.test_request_context():
        login_user(db.session.get(User, user_id))
        yield


def _register_user(client, email="owner@example.com", username="owner"):
    register(client, email=email, username=username)
    return client.get("/api/v1/auth/me").get_json()["id"]


def _assert_denied(result, status, message):
    assert result is not None
    body, code = result
    assert code == status
    assert body.get_json() == {"message": message}


def test_owner_less_resource_is_not_owned_by_anyone(app, client):
    user_id = _register_user(client)

    with _logged_in(app, user_id):
        _assert_denied(require_owner_or_role(None, "admin"), 403, "forbidden")


def test_owner_may_reach_own_resource(app, client):
    user_id = _register_user(client)

    with _logged_in(app, user_id):
        assert require_owner_or_role(user_id, "admin") is None


def test_non_owner_is_denied(app, client):
    user_id = _register_user(client)

    with _logged_in(app, user_id):
        _assert_denied(
            require_owner_or_role(ABSENT_ID, "admin"), 403, "forbidden"
        )


def test_role_grants_access_to_someone_elses_resource(app, admin):
    user_id = admin.get("/api/v1/auth/me").get_json()["id"]

    with _logged_in(app, user_id):
        assert require_owner_or_role(ABSENT_ID, "admin") is None


def test_require_role_denies_authenticated_non_admin(app, client):
    user_id = _register_user(client, email="plain@example.com", username="plain")

    with _logged_in(app, user_id):
        _assert_denied(require_role("admin"), 403, "forbidden")


def test_require_role_requires_authentication(app):
    with app.test_request_context():
        _assert_denied(require_role("admin"), 401, "unauthorized")
