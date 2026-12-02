"""Image upload endpoint for the dermatology module.

The request body is the raw image (Content-Type image/jpeg or image/png), not a
multipart form. This keeps the upload in memory only (multipart parsing spools
large files to temporary disk files) and lets the size limit stop the read early.
"""
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.concurrency import run_in_threadpool

from app.core.config import Settings, settings_from_request
from app.schemas.dermatology import DermatologyAnalysis
from app.services.dermatology_model import ALLOWED_MEDIA_TYPES, ImageRejected, analyze_image, validate_image

router = APIRouter(prefix="/dermatology", tags=["dermatology"])

_BINARY = {"schema": {"type": "string", "format": "binary"}}


async def _read_limited_body(request: Request, limit: int) -> bytes:
    too_large = HTTPException(status_code=413, detail=f"The image must be at most {limit // (1024 * 1024)} MB.")
    declared = request.headers.get("content-length", "")
    if declared.isdigit() and int(declared) > limit:
        raise too_large
    body = bytearray()
    async for chunk in request.stream():
        body.extend(chunk)
        if len(body) > limit:  # also covers chunked uploads without Content-Length
            raise too_large
    return bytes(body)


@router.post(
    "/analyze",
    response_model=DermatologyAnalysis,
    summary="Validate an uploaded image and run the (placeholder) research model",
    responses={
        413: {"description": "The image exceeds the upload size limit."},
        415: {"description": "Not a JPEG/PNG, or the content does not match the declared type."},
        422: {"description": "Empty, damaged, animated, or out-of-range image dimensions."},
    },
    openapi_extra={
        "requestBody": {"required": True, "content": {media_type: _BINARY for media_type in sorted(ALLOWED_MEDIA_TYPES)}}
    },
)
async def analyze(request: Request, settings: Settings = Depends(settings_from_request)) -> DermatologyAnalysis:
    media_type = request.headers.get("content-type", "").split(";", 1)[0].strip().lower()
    if media_type not in ALLOWED_MEDIA_TYPES:
        raise HTTPException(status_code=415, detail="Only JPEG and PNG images are accepted.")
    data = await _read_limited_body(request, settings.dermatology_max_upload_bytes)
    try:
        info = await run_in_threadpool(validate_image, data, media_type)
    except ImageRejected as rejected:
        raise HTTPException(status_code=rejected.status_code, detail=rejected.detail) from None
    finally:
        del data  # the upload is not kept beyond this request
    return DermatologyAnalysis(**analyze_image(info))
