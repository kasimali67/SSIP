"""LLM fallback chain: LLM_PRIMARY -> LLM_FALLBACK (-> saved demo outputs, handled by callers).

Every result says which provider answered and whether a fallback was used.
"""
from __future__ import annotations

import logging
from collections.abc import AsyncIterator, Sequence
from typing import Any

from app.core.config import LLMProvider as ProviderName
from app.core.config import Settings
from app.services.llm.base import ImageInput, LLMProvider, LLMResult, LLMUnavailable, parse_json_object
from app.services.llm.gemini import GeminiProvider
from app.services.llm.openai_compatible import OpenAICompatibleProvider

logger = logging.getLogger(__name__)


class LLMChain:
    def __init__(self, providers: Sequence[LLMProvider]) -> None:
        self._providers = list(providers)

    @property
    def providers(self) -> list[LLMProvider]:
        return list(self._providers)

    @property
    def active_provider(self) -> str:
        """First configured provider, or "none" (shown by /health)."""
        for provider in self._providers:
            if provider.configured:
                return provider.name
        return "none"

    async def generate(
        self,
        *,
        system: str,
        user: str,
        json_mode: bool = False,
        image: ImageInput | None = None,
    ) -> LLMResult:
        """fallback_used is true whenever the answer did not come from the chain's first
        provider (it failed or has no key)."""
        reasons: list[str] = []
        for position, provider in enumerate(self._providers):
            if not provider.configured:
                reasons.append(f"{provider.name}:not_configured")
                continue
            try:
                text = await provider.generate(system=system, user=user, json_mode=json_mode, image=image)
            except LLMUnavailable as exc:
                logger.warning("llm_chain_provider_failed provider=%s reason=%s", provider.name, exc,
                               extra={"provider": provider.name, "reason": str(exc)})
                reasons.append(str(exc))
                continue
            return LLMResult(text=text, provider=provider.name, fallback_used=position > 0)
        raise LLMUnavailable("all_llm_providers_failed: " + ", ".join(reasons))

    async def stream(self, *, system: str, user: str) -> AsyncIterator[LLMResult]:
        """Yields pieces of the answer as LLMResult(text=piece, provider, fallback_used).

        A provider that fails before sending any text is skipped, like in generate(); once
        text has been sent, a failure is raised (the citizen already sees part of an answer,
        so switching provider mid-answer would mix two answers). Providers without stream()
        send their whole answer as one piece."""
        reasons: list[str] = []
        for position, provider in enumerate(self._providers):
            if not provider.configured:
                reasons.append(f"{provider.name}:not_configured")
                continue
            sent_any = False
            try:
                stream_fn = getattr(provider, "stream", None)
                if stream_fn is None:
                    text = await provider.generate(system=system, user=user)
                    yield LLMResult(text=text, provider=provider.name, fallback_used=position > 0)
                    return
                async for piece in stream_fn(system=system, user=user):
                    sent_any = True
                    yield LLMResult(text=piece, provider=provider.name, fallback_used=position > 0)
                return
            except LLMUnavailable as exc:
                if sent_any:
                    raise
                logger.warning("llm_chain_stream_provider_failed provider=%s reason=%s", provider.name, exc,
                               extra={"provider": provider.name, "reason": str(exc)})
                reasons.append(str(exc))
        raise LLMUnavailable("all_llm_providers_failed: " + ", ".join(reasons))

    async def generate_json(
        self,
        *,
        system: str,
        user: str,
        image: ImageInput | None = None,
    ) -> tuple[dict[str, Any], LLMResult]:
        result = await self.generate(system=system, user=user, json_mode=True, image=image)
        return parse_json_object(result.text, result.provider), result


def build_provider(name: ProviderName, settings: Settings, *, vision: bool = False) -> LLMProvider | None:
    if name is ProviderName.GEMINI:
        model = (settings.gemini_vision_model or settings.gemini_model) if vision else settings.gemini_model
        return GeminiProvider(settings, model=model)
    if name is ProviderName.GROQ:
        return OpenAICompatibleProvider(
            name="groq",
            base_url=settings.groq_base_url,
            api_key=settings.groq_api_key,
            model=settings.groq_model,
            settings=settings,
        )
    if name is ProviderName.OPENAI_COMPATIBLE:
        return OpenAICompatibleProvider(
            name="openai_compatible",
            base_url=settings.llm_base_url,
            api_key=settings.llm_api_key,
            model=settings.llm_model,
            settings=settings,
        )
    return None


def build_llm_chain(settings: Settings) -> LLMChain:
    if settings.demo_offline:
        return LLMChain([])  # every call fails fast -> callers replay saved demo outputs
    providers: list[LLMProvider] = []
    for name in (settings.llm_primary, settings.llm_fallback):
        provider = build_provider(name, settings)
        if provider is not None and all(existing.name != provider.name for existing in providers):
            providers.append(provider)
    return LLMChain(providers)


def build_vision_chain(settings: Settings) -> LLMChain:
    """Vision OCR uses Gemini only: the Groq production models are text-only."""
    if settings.demo_offline:
        return LLMChain([])  # the OCR chain moves on to Tesseract / the demo fixture
    provider = build_provider(ProviderName.GEMINI, settings, vision=True)
    return LLMChain([provider] if provider is not None else [])
