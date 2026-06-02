from __future__ import annotations

import os

import httpx
from fastapi import APIRouter

from ...config import PROVIDERS, _running_in_docker
from ..schemas import ProviderInfo, ProvidersResponse

router = APIRouter(prefix="/api", tags=["providers"])


def _ollama_base_url() -> str:
    base = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
    if _running_in_docker() and "localhost" in base:
        base = base.replace("localhost", "host.docker.internal")
    return base.rstrip("/")


async def _fetch_ollama_models() -> list[str] | None:
    try:
        async with httpx.AsyncClient(timeout=3.0) as client:
            resp = await client.get(f"{_ollama_base_url()}/api/tags")
            resp.raise_for_status()
            data = resp.json()
            names = [m["name"].split(":")[0] for m in data.get("models", [])]
            # deduplicate preserving order
            seen: set[str] = set()
            unique = [n for n in names if not (n in seen or seen.add(n))]  # type: ignore[func-returns-value]
            return unique or None
    except Exception:
        return None


@router.get("/providers", response_model=ProvidersResponse)
async def get_providers() -> ProvidersResponse:
    ollama_installed = await _fetch_ollama_models()

    items: list[ProviderInfo] = []
    for p in PROVIDERS:
        available = True
        models = p.models

        if p.id == "ollama":
            if ollama_installed is not None:
                models = ollama_installed
                available = bool(ollama_installed)
            else:
                available = False
        elif p.requires_key and p.env_var:
            available = bool(os.getenv(p.env_var))

        items.append(
            ProviderInfo(
                id=p.id,
                name=p.name,
                models=models,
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
