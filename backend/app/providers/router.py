"""Provider selection and fallback routing."""

from __future__ import annotations

from app.core.config import settings
from app.providers.base import ProviderBase
from app.providers.local_stub import LocalStubProvider
from app.providers.openai_compat import OpenAICompatProvider


def build_provider(mode: str = "auto") -> ProviderBase:
    """Build provider instance from mode with safe fallback."""

    if mode == "stub":
        return LocalStubProvider()
    if mode == "openai":
        return OpenAICompatProvider(
            base_url=settings.openai_base_url,
            api_key=settings.openai_api_key,
            model=settings.openai_model,
        )

    # auto mode: prefer API if key exists, otherwise stub.
    if settings.openai_api_key:
        return OpenAICompatProvider(
            base_url=settings.openai_base_url,
            api_key=settings.openai_api_key,
            model=settings.openai_model,
        )
    return LocalStubProvider()
