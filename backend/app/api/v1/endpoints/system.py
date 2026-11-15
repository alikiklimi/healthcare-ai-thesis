from fastapi import APIRouter, Depends

from app.core.config import Settings, settings_from_request
from app.schemas.system import InfoResponse
from app.services.modules import DISCLAIMER, list_modules

router = APIRouter(tags=["system"])


@router.get("/info", response_model=InfoResponse)
def info(settings: Settings = Depends(settings_from_request)) -> InfoResponse:
    return InfoResponse(
        name=settings.app_name,
        version=settings.app_version,
        environment=settings.environment,
        disclaimer=DISCLAIMER,
        modules=list_modules(),
    )
