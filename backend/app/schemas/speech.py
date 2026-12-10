from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from app.services.i18n import Language


class SpeechToTextResponse(BaseModel):
    transcript: str
    language: Language
    provider: str


class TextToSpeechRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    text: str = Field(min_length=1, max_length=2500)
    language: Language = Language.EN


class TextToSpeechResponse(BaseModel):
    audio_base64: str
    mime_type: str
    provider: str
