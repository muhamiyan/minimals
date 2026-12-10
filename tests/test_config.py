from __future__ import annotations

import os

import pytest
from flask import Flask


def test_app_uses_the_scoped_cookie_names(app):
    port = os.environ.get("PORT", "8000")
    assert app.config["SESSION_COOKIE_NAME"] == f"session_{port}"
    assert app.config["REMEMBER_COOKIE_NAME"] == f"remember_{port}"


def test_session_cookie_is_lax_without_cross_site_cors(app):
    assert app.config["CORS_ORIGINS"] == []
    assert app.config["SESSION_COOKIE_SAMESITE"] == "Lax"
    assert app.config["REMEMBER_COOKIE_SAMESITE"] == "Lax"


def test_csrf_endpoint_sets_the_scoped_cookie(app):
    response = app.test_client().get("/api/v1/csrf")
    cookie = response.headers["Set-Cookie"]
    assert cookie.startswith(app.config["SESSION_COOKIE_NAME"] + "=")


def test_cors_wildcard_is_rejected_with_credentials():
    from app.create_app import _init_cors

    application = Flask(__name__)
    application.config["CORS_ORIGINS"] = ["*"]
    application.config["CORS_SUPPORTS_CREDENTIALS"] = True
    with pytest.raises(ValueError):
        _init_cors(application)
