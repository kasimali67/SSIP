import asyncio
import logging
from contextlib import asynccontextmanager
from typing import Annotated, Any

from fastapi import Depends, FastAPI, HTTPException, Request, status
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import AppProfile, Settings, get_settings
from app.db import init_demo_database
from app.routes.app_config import router as app_config_router
from app.routes.feedback import router as feedback_router
from app.routes.image_quality import router as image_quality_router
from app.routes.ocr import router as ocr_router
from app.routes.rag import router as rag_router
from app.routes.speech import router as speech_router
from app.routes.verification import router as verification_router
from app.services.system_status import system_status

logger = logging.getLogger(__name__)

try:
    from app.routes.submission import router as submission_router
except ImportError as exc:  # pragma: no cover - defensive; playwright is lazy
    logger.warning("Submission router not registered: %s", exc)
    submission_router = None

settings = get_settings()


def _warm_local_index() -> None:
    """Load (or rebuild) the demo index in the background so the first question is fast."""
    from app.services.retrieval import RetrievalUnavailable, get_local_index

    try:
        get_local_index().ensure_ready()
    except RetrievalUnavailable as exc:
        logger.warning("local_index_not_ready", extra={"reason": str(exc)})


@asynccontextmanager
async def lifespan(app: FastAPI):
    current = get_settings()
    if current.uses_sqlite:
        await init_demo_database()
    warmup: asyncio.Future[Any] | None = None
    if current.app_profile is AppProfile.DEMO:
        warmup = asyncio.get_running_loop().run_in_executor(None, _warm_local_index)
    yield
    if warmup is not None and not warmup.done():
        warmup.cancel()
    from app.services.submission import shutdown_playwright_executor

    shutdown_playwright_executor()


app = FastAPI(title="SSIP GovTech Platform API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(app_config_router)
app.include_router(feedback_router)
app.include_router(image_quality_router)
app.include_router(ocr_router)
app.include_router(rag_router)
app.include_router(speech_router)
app.include_router(verification_router)
if submission_router is not None:
    app.include_router(submission_router)


@app.exception_handler(HTTPException)
async def http_exception_handler(
    request: Request, exc: HTTPException
) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content={"code": exc.status_code, "message": str(exc.detail), "details": {}},
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "code": status.HTTP_422_UNPROCESSABLE_ENTITY,
            "message": "Request validation failed",
            "details": {"errors": jsonable_encoder(exc.errors())},
        },
    )


@app.get("/health")
async def health(current: Annotated[Settings, Depends(get_settings)]) -> dict[str, Any]:
    """Profile, preset and active provider per part. Never key values."""
    return await system_status(current)
