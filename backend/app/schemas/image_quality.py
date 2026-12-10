from typing import Literal

from pydantic import BaseModel, Field


class ImageQualityResponse(BaseModel):
    ok: bool
    blur_score: float = Field(ge=0.0, description="Variance of the Laplacian; lower is blurrier")
    brightness: float = Field(ge=0.0, le=255.0, description="Mean gray level")
    issues: list[Literal["blurry", "too_dark", "too_bright"]]
