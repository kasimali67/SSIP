"""Sarvam translation, speech-to-text and text-to-speech with mocked HTTP only."""
from __future__ import annotations

import asyncio
import json
from typing import Any

import httpx
import pytest
from fastapi.testclient import TestClient

from app.core.config import AppProfile, FeaturePreset, Settings, get_settings
from app.main import app
from app.services.i18n import Language, SarvamTranslator
from app.services.speech import SarvamSpeech, SpeechUnavailable, sarvam_speech_enabled


def make(**kwargs: object) -> Settings:
    return Settings(_env_file=None, sarvam_api_key="test-sarvam", **kwargs)  # type: ignore[call-arg]


def test_translator_sends_documented_fields_and_joins_chunks() -> None:
    bodies: list[dict[str, Any]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.headers["api-subscription-key"] == "test-sarvam"
        body = json.loads(request.content)
        bodies.append(body)
        return httpx.Response(200, json={"translated_text": f"[{len(bodies)}]"})

    long_text = ("Bring the old card. " * 60).strip()  # > 900 chars -> several chunks
    result = asyncio.run(
        SarvamTranslator(make(), transport=httpx.MockTransport(handler)).translate(long_text, Language.EN, Language.GU)
    )
    assert result.status == "success"
    assert len(bodies) >= 2 and all(len(b["input"]) <= 1000 for b in bodies)
    assert bodies[0]["source_language_code"] == "en-IN" and bodies[0]["target_language_code"] == "gu-IN"
    assert bodies[0]["model"] == "mayura:v1"
    assert result.text.startswith("[1]")


def test_translator_failure_returns_original_text_marked_failed() -> None:
    transport = httpx.MockTransport(lambda request: httpx.Response(500))
    result = asyncio.run(SarvamTranslator(make(), transport=transport).translate("Hello", Language.EN, Language.HI))
    assert (result.text, result.status) == ("Hello", "failed")


def test_speech_to_text_posts_multipart_and_reads_transcript() -> None:
    seen: dict[str, Any] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["url"] = str(request.url)
        seen["content_type"] = request.headers["content-type"]
        seen["body"] = request.content
        return httpx.Response(200, json={"transcript": " રેશન કાર્ડ ", "language_code": "gu-IN"})

    speech = SarvamSpeech(make(), transport=httpx.MockTransport(handler))
    text = asyncio.run(speech.speech_to_text(b"RIFFfake", "q.wav", "audio/wav", Language.GU))
    assert text == "રેશન કાર્ડ"
    assert seen["url"] == "https://api.sarvam.ai/speech-to-text"
    assert seen["content_type"].startswith("multipart/form-data")
    assert b'name="language_code"' in seen["body"] and b"gu-IN" in seen["body"]
    assert b'name="model"' in seen["body"] and b"saaras:v4" in seen["body"]


def test_speech_to_text_rejects_empty_audio() -> None:
    with pytest.raises(SpeechUnavailable):
        asyncio.run(SarvamSpeech(make()).speech_to_text(b"", "a.wav", "audio/wav", Language.EN))


def test_text_to_speech_sends_documented_body_and_returns_first_audio() -> None:
    seen: dict[str, Any] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen.update(json.loads(request.content))
        return httpx.Response(200, json={"request_id": "r1", "audios": ["UklGRg=="]})

    result = asyncio.run(
        SarvamSpeech(make(), transport=httpx.MockTransport(handler)).text_to_speech("नमस्ते", Language.HI)
    )
    assert result.audio_base64 == "UklGRg==" and result.mime_type == "audio/wav" and result.provider == "sarvam"
    assert seen["text"] == "नमस्ते" and seen["language_code"] == "hi-IN"
    assert seen["model"] == "bulbul:v3" and seen["speaker"] == "shubh"


def test_text_to_speech_failure_is_speech_unavailable() -> None:
    transport = httpx.MockTransport(lambda request: httpx.Response(200, json={"audios": []}))
    with pytest.raises(SpeechUnavailable):
        asyncio.run(SarvamSpeech(make(), transport=transport).text_to_speech("hi", Language.EN))


def test_sarvam_voice_only_in_full_profile_with_flag_and_key() -> None:
    db = "postgresql+asyncpg://u:p@localhost/db"
    assert not sarvam_speech_enabled(make())  # demo profile
    assert not sarvam_speech_enabled(make(app_profile=AppProfile.FULL, database_url=db))  # round1 preset
    assert sarvam_speech_enabled(make(app_profile=AppProfile.FULL, database_url=db, feature_preset=FeaturePreset.ROUND2))


def test_speech_routes_tell_the_browser_to_take_over_in_demo() -> None:
    app.dependency_overrides[get_settings] = lambda: make()
    try:
        client = TestClient(app)
        tts = client.post("/api/speech/tts", json={"text": "hello", "language": "en"})
        stt = client.post("/api/speech/stt", files={"file": ("a.wav", b"RIFF", "audio/wav")}, data={"language": "gu"})
    finally:
        app.dependency_overrides.clear()
    assert tts.status_code == 503 and tts.json()["message"] == "use_browser_speech"
    assert stt.status_code == 503
