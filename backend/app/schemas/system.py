from typing import Literal

from pydantic import BaseModel

ModuleStatus = Literal["planned", "in_progress", "available", "deferred"]


class HealthResponse(BaseModel):
    status: Literal["ok"]
    mode: Literal["research_prototype"]


class ResearchModule(BaseModel):
    id: str
    title: str
    description: str
    status: ModuleStatus
    core: bool


class InfoResponse(BaseModel):
    name: str
    version: str
    environment: str
    disclaimer: str
    modules: list[ResearchModule]
