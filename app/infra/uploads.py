"""Image upload — stores files under ``/uploads`` and returns their URL."""
from __future__ import annotations

import os
from pathlib import Path
from urllib.request import Request, urlopen
from uuid import UUID

from flask import current_app, request
from flask_login import login_required

from framework.api import BlueprintFactory, created, no_content
from framework.auth.helpers import require_role
from framework.exceptions import ValidationFailed
from framework.infra.uuid7 import uuid7

bp = BlueprintFactory("uploads", __name__, url_prefix="/api/v1/uploads")

ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp", "gif"}
MAX_IMAGE_BYTES = 5 * 1024 * 1024
UPLOAD_URL_PREFIX = "/uploads/"


def _valid_name(name: str) -> bool:
    if "." not in name:
        return False
    stem, ext = name.rsplit(".", 1)
    if ext.lower() not in ALLOWED_EXTENSIONS:
        return False
    try:
        UUID(stem)
    except ValueError:
        return False
    return True


def upload_name_from_url(url: str) -> str | None:
    """Stored file name for a servable upload URL, else ``None``.

    Only our own ``/uploads/<uuid>.<ext>`` shape is accepted, which also
    makes the name safe to join onto ``UPLOAD_FOLDER``.
    """
    if not url.startswith(UPLOAD_URL_PREFIX):
        return None
    name = url.removeprefix(UPLOAD_URL_PREFIX)
    return name if _valid_name(name) else None


def _is_supported_image(data: bytes) -> bool:
    """True when the bytes carry a PNG/JPEG/GIF/WebP signature."""
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return True
    if data[:3] == b"\xff\xd8\xff":
        return True
    if data[:6] in (b"GIF87a", b"GIF89a"):
        return True
    return data[:4] == b"RIFF" and data[8:12] == b"WEBP"


@bp.post("")
@login_required
def upload_image():
    if denied := require_role("admin"):
        return denied

    upload = (request.files or {}).get("file")
    if upload is None or not upload.filename:
        raise ValidationFailed("file_required")

    filename = upload.filename
    ext = (
        filename.rsplit(".", 1)[1].lower()
        if "." in filename
        else ""
    )
    if ext not in ALLOWED_EXTENSIONS:
        raise ValidationFailed("file_type_not_allowed")

    data = upload.read()
    if len(data) > MAX_IMAGE_BYTES:
        raise ValidationFailed("file_too_large")
    if not _is_supported_image(data):
        raise ValidationFailed("invalid_image")

    folder = Path(current_app.config["UPLOAD_FOLDER"])
    os.makedirs(folder, exist_ok=True)
    name = f"{uuid7()}.{ext}"
    (folder / name).write_bytes(data)

    return created({"url": f"{UPLOAD_URL_PREFIX}{name}"})


@bp.delete("/<string:name>")
@login_required
def delete_image(name: str):
    if denied := require_role("admin"):
        return denied

    if not _valid_name(name):
        raise ValidationFailed("file_invalid_name")

    folder = Path(current_app.config["UPLOAD_FOLDER"])
    target = folder / name
    if target.is_file():
        target.unlink()
    return no_content()


def store_remote_image(url: str) -> str | None:
    """Download an image into the upload folder; return its servable URL."""
    ext = url.rsplit(".", 1)[-1].lower() if "." in url else ""
    if ext not in ALLOWED_EXTENSIONS:
        return None
    try:
        request = Request(url, headers={"User-Agent": "minimals-seed/1.0"})
        with urlopen(request, timeout=30) as response:
            data = response.read()
    except OSError:
        return None
    if not data or len(data) > MAX_IMAGE_BYTES:
        return None
    folder = Path(current_app.config["UPLOAD_FOLDER"])
    folder.mkdir(parents=True, exist_ok=True)
    name = f"{uuid7()}.{ext}"
    (folder / name).write_bytes(data)
    return f"{UPLOAD_URL_PREFIX}{name}"


__all__ = ["bp", "store_remote_image", "upload_name_from_url"]
