"""Server-side speech (Sarvam) for the full profile.

When Sarvam voice is not enabled the endpoints answer 503 with code
"use_browser_speech", and the frontend keeps using the browser's speech APIs.
"""
from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status

from app.core.config import Settings, get_settings
from app.core.security import CurrentUser, get_current_user
from app.schemas.speech import SpeechToTextResponse, TextToSpeechRequest, TextToSpeechResponse
from app.services.i18n import Language
from app.services.speech import SarvamSpeech, SpeechUnavailable, sarvam_speech_enabled

router = APIRouter(prefix="/api/speech", tags=["speech"])

_USE_BROWSER = "use_browser_speech"


def _require_enabled(settings: Settings) -> SarvamSpeech:
    if not sarvam_speech_enabled(settings):
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, _USE_BROWSER)
    return SarvamSpeech(settings)


@router.post("/stt", response_model=SpeechToTextResponse)
async def speech_to_text(
    file: Annotated[UploadFile, File()],
    _user: Annotated[CurrentUser, Depends(get_current_user)],
    settings: Annotated[Settings, Depends(get_settings)],
    language: Annotated[Language, Form()] = Language.EN,
) -> SpeechToTextResponse:
    speech = _require_enabled(settings)
    audio = await file.read()
    await file.close()
    try:
        transcript = await speech.speech_to_text(audio, file.filename or "", file.content_type or "", language)
    except SpeechUnavailable as exc:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, _USE_BROWSER) from exc
    return SpeechToTextResponse(transcript=transcript, language=language, provider=speech.name)


@router.post("/tts", response_model=TextToSpeechResponse)
async def text_to_speech(
    body: TextToSpeechRequest,
    _user: Annotated[CurrentUser, Depends(get_current_user)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> TextToSpeechResponse:
    speech = _require_enabled(settings)
    try:
        result = await speech.text_to_speech(body.text, body.language)
    except SpeechUnavailable as exc:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, _USE_BROWSER) from exc
    return TextToSpeechResponse(audio_base64=result.audio_base64, mime_type=result.mime_type, provider=result.provider)
