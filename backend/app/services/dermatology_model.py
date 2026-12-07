"""Upload validation and inference for the dermatology module (WP8).

With the pinned ONNX research model present (see dermatology_onnx.py), `analyze_image` returns its
uncalibrated scores for the 7 HAM10000 classes. Without it, a placeholder returns no class and no
scores, so the API never shows an invented result.

Privacy: uploaded bytes exist only in memory for the duration of one request.
Nothing here writes them to disk, logs them, or returns EXIF/metadata.
"""
import io
from dataclasses import dataclass

import numpy as np

from PIL import Image, UnidentifiedImageError

# HAM10000 `dx` codes, in the same order as machine-learning/dermatology (derm_ml.data.CLASSES).
CLASSES: tuple[str, ...] = ("akiec", "bcc", "bkl", "df", "mel", "nv", "vasc")

# Pillow format name -> media type. Anything else is rejected.
ALLOWED_FORMATS: dict[str, str] = {"JPEG": "image/jpeg", "PNG": "image/png"}
ALLOWED_MEDIA_TYPES: frozenset[str] = frozenset(ALLOWED_FORMATS.values())

MIN_SIDE = 32
MAX_SIDE = 4096  # checked from the header, before any pixel data is decoded

DISCLAIMER = (
    "Educational research prototype only. Not a medical device and not a diagnosis. "
    "Do not use for any medical decision; consult a qualified clinician about any skin concern."
)
PLACEHOLDER_MESSAGE = (
    "The image passed validation, but no trained dermatology model is connected yet. "
    "This placeholder returns no class and no scores."
)


MODEL_NAME = "ResNet-18 research model (HAM10000)"
MODEL_MESSAGE = (
    "Scores from a research model, not probabilities of disease. The model knows only 7 lesion classes "
    "and has seen only dermoscopic images. On the ISIC 2018 test set its balanced accuracy was 0.774, "
    "and more than half of its melanoma predictions were wrong."
)


class ImageRejected(Exception):
    """The upload is not an acceptable image. `detail` is safe to show to clients."""

    def __init__(self, status_code: int, detail: str) -> None:
        super().__init__(detail)
        self.status_code = status_code
        self.detail = detail


@dataclass(frozen=True)
class ImageInfo:
    media_type: str
    width: int
    height: int


def validate_image(data: bytes, declared_media_type: str | None = None) -> ImageInfo:
    """Check that `data` is a single-frame JPEG/PNG of sensible size that fully decodes.

    The format is detected from the content, never from a file name or the declared type.
    """
    if not data:
        raise ImageRejected(422, "The uploaded file is empty.")
    try:
        with Image.open(io.BytesIO(data)) as image:
            media_type = ALLOWED_FORMATS.get(image.format or "")
            if media_type is None:
                raise ImageRejected(415, "Only JPEG and PNG images are accepted.")
            if declared_media_type is not None and declared_media_type != media_type:
                raise ImageRejected(415, "The file content does not match its declared image type.")
            width, height = image.size
            if min(width, height) < MIN_SIDE or max(width, height) > MAX_SIDE:
                raise ImageRejected(
                    422, f"Image dimensions must be between {MIN_SIDE} and {MAX_SIDE} pixels per side."
                )
            if getattr(image, "n_frames", 1) != 1:
                raise ImageRejected(422, "Animated or multi-frame images are not accepted.")
            image.load()  # full decode: catches truncated or corrupt pixel data
    except ImageRejected:
        raise
    except Image.DecompressionBombError:
        raise ImageRejected(422, "The image is too large to process.") from None
    except UnidentifiedImageError:
        raise ImageRejected(422, "The file could not be read as an image.") from None
    except (OSError, SyntaxError, ValueError):
        raise ImageRejected(422, "The image is damaged or incomplete.") from None
    return ImageInfo(media_type=media_type, width=width, height=height)


def analyze_image(info: ImageInfo, scores: np.ndarray | None = None, model_version: str = "") -> dict:
    """Describe the validated image; with `scores` (softmax over CLASSES) also the model's output."""
    if scores is not None:
        return {
            "image": {"media_type": info.media_type, "width": info.width, "height": info.height},
            "model": {"name": MODEL_NAME, "version": model_version, "is_placeholder": False},
            "predicted_class": CLASSES[int(np.argmax(scores))],
            "class_scores": [{"label": c, "score": round(float(s), 4)} for c, s in zip(CLASSES, scores)],
            "labels": list(CLASSES),
            "message": MODEL_MESSAGE,
            "image_retained": False,
            "disclaimer": DISCLAIMER,
        }
    return {
        "image": {"media_type": info.media_type, "width": info.width, "height": info.height},
        "model": {"name": "Placeholder (no trained model)", "version": "placeholder-0", "is_placeholder": True},
        "predicted_class": None,
        "class_scores": [],
        "labels": list(CLASSES),
        "message": PLACEHOLDER_MESSAGE,
        "image_retained": False,
        "disclaimer": DISCLAIMER,
    }
