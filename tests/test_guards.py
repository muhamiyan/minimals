"""Tests for tenancy guards — require_org_access, require_feature, current_org.

Guards are exercised directly (``login_user`` in a test request context)
instead of through a throwaway probe blueprint: the session-scoped app
fixture has already handled requests by the time a test runs, so
``register_blueprint`` on it is no longer allowed.
"""
from __future__ import annotations

from contextlib import contextmanager

import pytest
from conftest import csrf_client, default_plan_id, register
from flask_login import login_user

from app.tenancy.guards import (
    current_org,
    require_feature,
    require_org_access,
)
from framework.exceptions import NotFound


@contextmanager
def _logged_in(app, user_id):
    from app.auth.models import User
    from framework.extensions import db

    with app.test_request_context():
        login_user(db.session.get(User, user_id))
        yield


def _assert_denied(result, status, message):
    assert result is not None
    body, code = result
    assert code == status
    assert body.get_json() == {"message": message}


def _user_id(client):
    return client.get("/api/v1/auth/me").get_json()["id"]


def _create_org(client, name="Probe Co", slug="probe-co"):
    response = client.post(
        "/api/v1/tenancy/organizations", json={"name": name, "slug": slug}
    )
    assert response.status_code == 201, response.get_json()
    return response.get_json()["id"]


def _login(app, username, role=None):
    from app.auth.models import User
    from framework.extensions import db

    client = csrf_client(app)
    response = register(
        client,
        email=f"{username}@example.com",
        username=username,
        fullName=username.title(),
    )
    assert response.status_code == 201, response.get_json()
    if role:
        user_id = response.get_json()["id"]
        with app.app_context():
            db.session.get(User, user_id).app_role = role
            db.session.commit()
    return client


def _org_with_member(app, *, subscribe=None):
    """Superadmin-owned org with ``member`` added; returns (sa, sa_id, org_id, member, member_id)."""
    sa = _login(app, "root", role="superadmin")
    org_id = _create_org(sa)
    member = _login(app, "member")
    member_id = _user_id(member)
    sa.post(
        f"/api/v1/tenancy/organizations/{org_id}/members",
        json={"userId": member_id},
    )
    if subscribe:
        sa.put(
            f"/api/v1/tenancy/organizations/{org_id}/subscription",
            json=subscribe(sa),
        )
    return sa, _user_id(sa), org_id, member, member_id


class TestRequireOrgAccess:
    def test_unauthenticated_401(self, app):
        with app.test_request_context():
            _assert_denied(require_org_access("any"), 401, "unauthorized")

    def test_non_member_403_and_superadmin_200(self, app):
        sa, sa_id, org_id, _member, _member_id = _org_with_member(app)
        stranger = _login(app, "stranger")

        with _logged_in(app, _user_id(stranger)):
            _assert_denied(require_org_access(org_id), 403, "forbidden")

        with _logged_in(app, sa_id):
            assert require_org_access(org_id) is None

    def test_member_200_and_current_org_set(self, app):
        _sa, _sa_id, org_id, _member, member_id = _org_with_member(app)

        with _logged_in(app, member_id):
            assert require_org_access(org_id) is None
            assert current_org().id == org_id

    def test_unknown_org_404_for_member(self, app):
        member = _login(app, "member")

        with _logged_in(app, _user_id(member)):
            with pytest.raises(NotFound) as excinfo:
                require_org_access("no-such")
        assert excinfo.value.status_code == 404
        assert excinfo.value.message == "organization_not_found"


class TestRequireFeature:
    def test_tier_grant_allows(self, app):
        _sa, _sa_id, org_id, _member, member_id = _org_with_member(
            app,
            subscribe=lambda sa: {
                "planId": default_plan_id(sa, "professional"),
                "expiresOn": "2099-01-01",
            },
        )

        with _logged_in(app, member_id):
            assert require_feature(org_id, "priority_support") is None

    def test_tier_denies(self, app):
        _sa, _sa_id, org_id, _member, member_id = _org_with_member(app)

        with _logged_in(app, member_id):
            _assert_denied(
                require_feature(org_id, "priority_support"),
                403,
                "feature_not_enabled",
            )

    def test_expired_subscription_denies_even_superadmin(self, app):
        sa, sa_id, org_id, _member, _member_id = _org_with_member(
            app,
            subscribe=lambda sa: {
                "planId": default_plan_id(sa, "professional"),
                "status": "active",
                "expiresOn": "2020-01-01",
            },
        )

        with _logged_in(app, sa_id):
            _assert_denied(
                require_feature(org_id, "priority_support"),
                403,
                "feature_not_enabled",
            )

    def test_inactive_org_denies(self, app):
        sa, sa_id, org_id, _member, _member_id = _org_with_member(
            app,
            subscribe=lambda sa: {
                "planId": default_plan_id(sa, "professional"),
                "expiresOn": "2099-01-01",
            },
        )
        sa.patch(
            f"/api/v1/tenancy/organizations/{org_id}", json={"isActive": False}
        )

        with _logged_in(app, sa_id):
            _assert_denied(
                require_feature(org_id, "priority_support"),
                403,
                "feature_not_enabled",
            )

    def test_membership_still_required_before_feature(self, app):
        _sa, _sa_id, org_id, _member, _member_id = _org_with_member(
            app,
            subscribe=lambda sa: {
                "planId": default_plan_id(sa, "professional"),
                "expiresOn": "2099-01-01",
            },
        )
        stranger = _login(app, "stranger")

        with _logged_in(app, _user_id(stranger)):
            _assert_denied(
                require_feature(org_id, "priority_support"), 403, "forbidden"
            )

    def test_probe_needs_login(self, app):
        with app.test_request_context():
            _assert_denied(
                require_feature("any", "flag"), 401, "unauthorized"
            )
