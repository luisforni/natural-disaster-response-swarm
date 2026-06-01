from __future__ import annotations

import os

from fastapi import APIRouter

from ...config import PROVIDERS
from ..schemas import ProviderInfo, ProvidersResponse

router = APIRouter(prefix="/api", tags=["providers"])


@router.get("/providers", response_model=ProvidersResponse)
async def get_providers() -> ProvidersResponse:
    items: list[ProviderInfo] = []
    for p in PROVIDERS:
        available = True
        if p.requires_key and p.env_var:
            available = bool(os.getenv(p.env_var))
        items.append(
            ProviderInfo(
                id=p.id,
                name=p.name,
                models=p.models,
                requires_key=p.requires_key,
                env_var=p.env_var,
                available=available,
            )
        )
    return ProvidersResponse(providers=items)


@router.get("/scenarios")
async def get_scenarios() -> dict:
    return {
        "scenarios": [
            {
                "id": "bogota",
                "name": "Bogotá — Sismo M6.8",
                "description": "Terremoto de magnitud 6.8 en la sabana de Bogotá. 5 zonas afectadas, ~127 atrapados.",
                "zones": 5,
                "estimated_trapped": 127,
            },
            {
                "id": "medellin",
                "name": "Medellín — Sismo M6.2",
                "description": "Terremoto de magnitud 6.2 en el Valle de Aburrá. 3 zonas, ~52 atrapados.",
                "zones": 3,
                "estimated_trapped": 52,
            },
        ]
    }
