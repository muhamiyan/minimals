from __future__ import annotations

from app.infra.seo import (
    index_context,
    save_brand,
)
from framework.extensions import db
from framework.infra.frontend import _render_index_html

MINIMAL_INDEX = """<!DOCTYPE html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <title>Tantangan Bebras</title>
  </head>
  <body>
    <div id="app"></div>
    <script>
      {% for key in boot %}
      window["{{ key }}"] = {{ boot[key] | tojson }};
      {% endfor %}
    </script>
  </body>
</html>
"""


def _write_index(tmp_path):
    (tmp_path / "index.html").write_text(MINIMAL_INDEX, encoding="utf-8")
    return str(tmp_path)


def test_render_survives_provider_failure(app, tmp_path):
    root = _write_index(tmp_path)

    def boom():
        raise RuntimeError("storage down")

    with app.test_request_context("/"):
        html = _render_index_html(root, boom)

    assert "csrfToken" in html
    assert "<title>Tantangan Bebras</title>" in html


def test_render_escapes_seo_values(app, tmp_path):
    root = _write_index(tmp_path)

    def provider():
        return {"seo": {"title": "<script>alert(1)</script>"}}

    with app.test_request_context("/"):
        html = _render_index_html(root, provider)

    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in html
    assert "<script>alert(1)</script>" not in html


def test_index_lang_follows_language_cookie(app):
    with app.test_request_context("/", headers={"Cookie": "minimals-lang=id"}):
        assert index_context()["seo"]["lang"] == "id"

    with app.test_request_context("/", headers={"Cookie": "minimals-lang=xx"}):
        assert index_context()["seo"]["lang"] == "en"

    with app.app_context():
        assert index_context()["seo"]["lang"] == "en"


def test_robots_txt_allows_crawling(client):
    response = client.get("/robots.txt")

    assert response.status_code == 200
    assert response.content_type.startswith("text/plain")
    body = response.get_data(as_text=True)
    assert body.startswith("User-Agent: *")
    assert "Allow: /" in body
    assert "Disallow: /api/" in body
    assert "Sitemap:" not in body


def test_robots_txt_disallows_everything_when_noindex(client, app):
    app.config["SEO_INDEXABLE"] = False

    body = client.get("/robots.txt").get_data(as_text=True)

    assert body == "User-Agent: *\nDisallow: /\n"
    assert "Sitemap:" not in body


def test_host_header_does_not_leak_into_seo(app, client):
    with app.app_context():
        save_brand(db.session, {"name": "Acme", "siteUrl": ""})
        db.session.commit()

        with app.test_request_context("/", headers={"Host": "evil.example"}):
            assert index_context()["seo"]["canonical"] == ""

    robots = client.get("/robots.txt", headers={"Host": "evil.example"})
    assert "Sitemap:" not in robots.get_data(as_text=True)

    sitemap = client.get("/sitemap.xml", headers={"Host": "evil.example"})
    assert "<loc>" not in sitemap.get_data(as_text=True)
