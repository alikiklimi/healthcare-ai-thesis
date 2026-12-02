from fastapi import APIRouter

from app.api.v1.endpoints import system, diabetes, dermatology


api_router = APIRouter()

api_router.include_router(system.router)
api_router.include_router(diabetes.router)
api_router.include_router(dermatology.router)
