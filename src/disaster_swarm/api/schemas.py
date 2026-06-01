from __future__ import annotations

from pydantic import BaseModel


class StartSwarmRequest(BaseModel):
    scenario: str = "bogota"
    provider: str = "ollama"
    model: str = "llama3.1"


class ProviderInfo(BaseModel):
    id: str
    name: str
    models: list[str]
    requires_key: bool
    env_var: str | None = None
    available: bool = True


class ProvidersResponse(BaseModel):
    providers: list[ProviderInfo]
    default_provider: str = "ollama"
    default_model: str = "llama3.1"
