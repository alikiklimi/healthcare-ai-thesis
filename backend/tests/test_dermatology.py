"""Dermatology upload endpoint tests.

All images are tiny SYNTHETIC images generated in memory. No dataset image,
patient photo or trained model is used, and nothing is written to disk.
"""
import io

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from app.core.config import Settings
from app.main import create_app
from app.services import dermatology_model as svc

URL = "/api/v1/dermatology/analyze"
RESPONSE_KEYS = {
    "image", "model", "predicted_class", "class_scores", "labels", "message", "image_retained", "disclaimer",
}


def _image_bytes(fmt: str = "PNG", size: tuple[int, int] = (64, 48), **save_kwargs) -> bytes:
    buffer = io.BytesIO()
    Image.new("RGB", size, (180, 120, 90)).save(buffer, format=fmt, **save_kwargs)
    return buffer.getvalue()


def _post(client: TestClient, content, media_type: str = "image/png"):
    return client.post(URL, content=content, headers={"Content-Type": media_type})


# ── Accepted uploads ─────────────────────────────────────────────────────────

@pytest.mark.parametrize("fmt,media_type", [("PNG", "image/png"), ("JPEG", "image/jpeg")])
def test_valid_image_returns_placeholder_without_prediction(client: TestClient, fmt: str, media_type: str):
    response = _post(client, _image_bytes(fmt), media_type)
    assert response.status_code == 200
    body = response.json()
    assert set(body) == RESPONSE_KEYS
    assert body["image"] == {"media_type": media_type, "width": 64, "height": 48}
    assert body["model"]["is_placeholder"] is True
    assert body["predicted_class"] is None
    assert body["class_scores"] == []  # the placeholder never invents scores
    assert body["labels"] == list(svc.CLASSES)
    assert body["image_retained"] is False
    assert "Not a medical device and not a diagnosis" in body["disclaimer"]


def test_media_type_parameters_are_ignored(client: TestClient):
    assert _post(client, _image_bytes("PNG"), "Image/PNG; charset=binary").status_code == 200


def test_exif_metadata_is_not_returned(client: TestClient):
    exif = Image.Exif()
    exif[0x010F] = "SecretCameraMaker"  # Make
    exif[0x0131] = "SecretSoftware"  # Software
    data = _image_bytes("JPEG", exif=exif.tobytes())
    assert b"SecretCameraMaker" in data  # the upload really carries EXIF
    response = _post(client, data, "image/jpeg")
    assert response.status_code == 200
    assert "Secret" not in response.text


def test_class_list_matches_training_package():
    assert svc.CLASSES == ("akiec", "bcc", "bkl", "df", "mel", "nv", "vasc")


# ── Rejected uploads ─────────────────────────────────────────────────────────

@pytest.mark.parametrize("media_type", ["text/plain", "image/gif", "application/octet-stream", ""])
def test_rejects_unsupported_declared_type(client: TestClient, media_type: str):
    assert _post(client, _image_bytes("PNG"), media_type).status_code == 415


def test_rejects_gif_content_declared_as_png(client: TestClient):
    response = _post(client, _image_bytes("GIF"), "image/png")
    assert response.status_code == 415
    assert "JPEG and PNG" in response.json()["detail"]


def test_rejects_content_that_does_not_match_declared_type(client: TestClient):
    response = _post(client, _image_bytes("PNG"), "image/jpeg")
    assert response.status_code == 415
    assert "does not match" in response.json()["detail"]


@pytest.mark.parametrize(
    "content,detail",
    [
        (b"", "empty"),
        (b"%PDF-1.7 definitely not an image", "could not be read"),
        (b"<script>alert(1)</script>", "could not be read"),
    ],
)
def test_rejects_empty_or_non_image_content(client: TestClient, content: bytes, detail: str):
    response = _post(client, content)
    assert response.status_code == 422
    assert detail in response.json()["detail"]


def test_rejects_truncated_image(client: TestClient):
    data = _image_bytes("JPEG", size=(256, 256), quality=95)
    response = _post(client, data[: len(data) // 2], "image/jpeg")
    assert response.status_code == 422
    assert "damaged or incomplete" in response.json()["detail"]


@pytest.mark.parametrize("size", [(16, 64), (64, svc.MIN_SIDE - 1), (svc.MAX_SIDE + 1, 64)])
def test_rejects_out_of_range_dimensions(client: TestClient, size: tuple[int, int]):
    response = _post(client, _image_bytes("PNG", size=size))
    assert response.status_code == 422
    assert "dimensions" in response.json()["detail"]


def test_accepts_boundary_dimensions(client: TestClient):
    assert _post(client, _image_bytes("PNG", size=(svc.MIN_SIDE, svc.MIN_SIDE))).status_code == 200


def test_rejects_animated_png(client: TestClient):
    frames = [Image.new("RGB", (64, 64), colour) for colour in ((255, 0, 0), (0, 0, 255))]
    buffer = io.BytesIO()
    frames[0].save(buffer, format="PNG", save_all=True, append_images=frames[1:])
    response = _post(client, buffer.getvalue())
    assert response.status_code == 422
    assert "multi-frame" in response.json()["detail"]


def test_rejects_oversized_upload_by_content_length():
    client = TestClient(create_app(Settings(_env_file=None, environment="test", dermatology_max_upload_bytes=1024)))
    response = _post(client, b"\x89PNG" + b"0" * 2048)
    assert response.status_code == 413


def test_rejects_oversized_chunked_upload_without_content_length():
    client = TestClient(create_app(Settings(_env_file=None, environment="test", dermatology_max_upload_bytes=1024)))

    def chunks():
        for _ in range(8):
            yield b"0" * 512

    response = _post(client, chunks())
    assert response.status_code == 413


def test_default_upload_limit_is_5_mb():
    assert Settings(_env_file=None).dermatology_max_upload_bytes == 5 * 1024 * 1024


def test_get_is_not_allowed(client: TestClient):
    assert client.get(URL).status_code == 405
