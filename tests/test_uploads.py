from __future__ import annotations

import base64
import io

PNG_1X1 = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=="
)


def _upload(admin, data: bytes, filename: str = "logo.png"):
    return admin.post(
        "/api/v1/uploads",
        data={"file": (io.BytesIO(data), filename)},
        content_type="multipart/form-data",
    )


def test_upload_valid_png_returns_url(admin, tmp_path):
    admin.application.config["UPLOAD_FOLDER"] = str(tmp_path)

    response = _upload(admin, PNG_1X1)

    assert response.status_code == 201
    assert response.get_json()["url"].startswith("/uploads/")


def test_upload_rejects_non_image_bytes(admin):
    response = _upload(admin, b"this is not an image", filename="logo.png")

    assert response.status_code == 400
    assert response.get_json() == {"message": "invalid_image"}


def test_upload_rejects_disallowed_extension(admin):
    response = _upload(admin, PNG_1X1, filename="logo.svg")

    assert response.status_code == 400
    assert response.get_json() == {"message": "file_type_not_allowed"}
