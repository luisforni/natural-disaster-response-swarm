from __future__ import annotations

import os
import pathlib
from dataclasses import dataclass, field
from typing import Any


def _running_in_docker() -> bool:
    return pathlib.Path("/.dockerenv").exists()


@dataclass
class ProviderMeta:
    id: str
    name: str
    models: list[str]
    requires_key: bool
    env_var: str | None = None


PROVIDERS: list[ProviderMeta] = [
    ProviderMeta(
        id="ollama",
        name="Ollama (Local)",
        models=["llama3.1", "llama3.2", "mistral-nemo", "qwen2.5", "phi3.5", "gemma2"],
        requires_key=False,
    ),
    ProviderMeta(
        id="anthropic",
        name="Anthropic",
        models=["claude-sonnet-4-6", "claude-opus-4-8", "claude-haiku-4-5-20251001"],
        requires_key=True,
        env_var="ANTHROPIC_API_KEY",
    ),
    ProviderMeta(
        id="openai",
        name="OpenAI",
        models=["gpt-4o", "gpt-4o-mini", "gpt-4-turbo", "o3-mini"],
        requires_key=True,
        env_var="OPENAI_API_KEY",
    ),
    ProviderMeta(
        id="groq",
        name="Groq",
        models=[
            "llama-3.1-70b-versatile",
            "llama-3.1-8b-instant",
            "llama-3.3-70b-versatile",
            "mixtral-8x7b-32768",
        ],
        requires_key=True,
        env_var="GROQ_API_KEY",
    ),
    ProviderMeta(
        id="mistral",
        name="Mistral AI",
        models=["mistral-large-latest", "mistral-small-latest", "open-mixtral-8x22b"],
        requires_key=True,
        env_var="MISTRAL_API_KEY",
    ),
    ProviderMeta(
        id="gemini",
        name="Google Gemini",
        models=["gemini/gemini-2.0-flash", "gemini/gemini-1.5-pro", "gemini/gemini-1.5-flash"],
        requires_key=True,
        env_var="GEMINI_API_KEY",
    ),
    ProviderMeta(
        id="cohere",
        name="Cohere",
        models=["command-r-plus", "command-r", "command-nightly"],
        requires_key=True,
        env_var="COHERE_API_KEY",
    ),
    ProviderMeta(
        id="together",
        name="Together AI",
        models=[
            "together_ai/meta-llama/Llama-3-70b-chat-hf",
            "together_ai/mistralai/Mixtral-8x22B-Instruct-v0.1",
        ],
        requires_key=True,
        env_var="TOGETHERAI_API_KEY",
    ),
]

_NO_PREFIX_PROVIDERS = {"anthropic", "openai", "azure", "vertex_ai"}
_LITELLM_PREFIX: dict[str, str] = {
    "groq": "groq",
    "mistral": "mistral",
    "cohere": "cohere",
    "together": "together_ai",
    "replicate": "replicate",
    "ollama": "ollama",
}


@dataclass
class LLMConfig:
    provider: str = field(default_factory=lambda: os.getenv("LLM_PROVIDER", "ollama"))
    model: str = field(default_factory=lambda: os.getenv("LLM_MODEL", "llama3.1"))

    @classmethod
    def from_env(cls) -> "LLMConfig":
        return cls(
            provider=os.getenv("LLM_PROVIDER", "ollama"),
            model=os.getenv("LLM_MODEL", "llama3.1"),
        )

    @property
    def litellm_model(self) -> str:
        if self.provider in _NO_PREFIX_PROVIDERS:
            return self.model
        if "/" in self.model:
            return self.model
        prefix = _LITELLM_PREFIX.get(self.provider, self.provider)
        return f"{prefix}/{self.model}"

    def extra_kwargs(self) -> dict[str, Any]:
        kwargs: dict[str, Any] = {}
        if self.provider == "ollama":
            base = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
            # Inside Docker, localhost points to the container, not the host.
            # Rewrite automatically so users don't need to change their .env.
            if _running_in_docker() and "localhost" in base:
                base = base.replace("localhost", "host.docker.internal")
            kwargs["api_base"] = base
        return kwargs
