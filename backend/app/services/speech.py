"""Speech adapter: Sarvam speech-to-text and text-to-speech (full profile).

In the demo profile (or without a Sarvam key, or with FEATURE_SARVAM_VOICE off) the
frontend uses the browser's SpeechRecognition / speechSynthesis instead.

API details from docs.sarvam.ai (checked 2026-12-10):
  STT: POST /speech-to-text, multipart field "file", optional "model" (saaras:v4),
       "language_code" (hi-IN, gu-IN, en-IN); response field "transcript".
       The synchronous endpoint is for audio under 30 seconds.
  TTS: POST /text-to-speech, JSON {"text", "language_code", "model", "speaker", "pace"},
       max 2500 characters; response {"audios": [base64 wav, ...]}.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass

import httpx

from app.core.config import AppProfile, Settings
from app.services.i18n import Language

logger = logging.getLogger(__name__)

SARVAM_LANGUAGE_CODES = {Language.EN: "en-IN", Language.HI: "hi-IN", Language.GU: "gu-IN"}
MAX_TTS_CHARS = 2500
MAX_STT_BYTES = 5 * 1024 * 1024


class SpeechUnavailable(RuntimeError):
    """Speech provider failed or is not configured; the browser fallback should be used."""


@dataclass(frozen=True)
class SynthesizedSpeech:
    audio_base64: str
    mime_type: str
    provider: str


def sarvam_speech_enabled(settings: Settings) -> bool:
    return (
        settings.app_profile is AppProfile.FULL
        and bool(settings.sarvam_api_key)
        and settings.feature_enabled("sarvam_voice")
    )


class SarvamSpeech:
    name = "sarvam"

    def __init__(self, settings: Settings, transport: httpx.AsyncBaseTransport | None = None) -> None:
        self._settings = settings
        self._transport = transport

    def _headers(self) -> dict[str, str]:
        return {"api-subscription-key": self._settings.sarvam_api_key}

    async def speech_to_text(self, audio: bytes, filename: str, content_type: str, language: Language) -> str:
        if not audio or len(audio) > MAX_STT_BYTES:
            raise SpeechUnavailable("audio_size")
        data = {"model": self._settings.sarvam_stt_model, "language_code": SARVAM_LANGUAGE_CODES[language]}
        files = {"file": (filename or "speech.webm", audio, content_type or "audio/webm")}
        try:
            async with httpx.AsyncClient(timeout=30.0, transport=self._transport) as client:
                response = await client.post(self._settings.sarvam_stt_url, headers=self._headers(), data=data, files=files)
                response.raise_for_status()
                return str(response.json()["transcript"]).strip()
        except (httpx.HTTPError, KeyError, ValueError) as exc:
            logger.warning("sarvam_stt_failed", extra={"reason": type(exc).__name__})
            raise SpeechUnavailable("sarvam_stt_failed") from exc

    async def text_to_speech(self, text: str, language: Language) -> SynthesizedSpeech:
        text = text.strip()[:MAX_TTS_CHARS]
        if not text:
            raise SpeechUnavailable("empty_text")
        payload = {
            "text": text,
            "language_code": SARVAM_LANGUAGE_CODES[language],
            "model": self._settings.sarvam_tts_model,
            "speaker": self._settings.sarvam_tts_speaker,
            "pace": 0.95,
        }
        try:
            async with httpx.AsyncClient(timeout=30.0, transport=self._transport) as client:
                response = await client.post(self._settings.sarvam_tts_url, headers=self._headers(), json=payload)
                response.raise_for_status()
                audios = response.json()["audios"]
                audio = str(audios[0])
        except (httpx.HTTPError, KeyError, ValueError, IndexError, TypeError) as exc:
            logger.warning("sarvam_tts_failed", extra={"reason": type(exc).__name__})
            raise SpeechUnavailable("sarvam_tts_failed") from exc
        return SynthesizedSpeech(audio_base64=audio, mime_type="audio/wav", provider=self.name)
