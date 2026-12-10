import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import get_settings
from app.routes.app_config import router as app_config_router
from app.routes.ocr import router as ocr_router
from app.routes.rag import router as rag_router
from app.routes.verification import router as verification_router

logger = logging.getLogger(__name__)

try:
    from app.routes.submission import router as submission_router
except ImportError as exc:  # pragma: no cover - defensive; playwright is lazy
    logger.warning("Submission router not registered: %s", exc)
    submission_router = None

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield
    from app.services.submission import shutdown_playwright_executor

    shutdown_playwright_executor()


app = FastAPI(title="SSIP GovTech Platform API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(app_config_router)
app.include_router(ocr_router)
app.include_router(rag_router)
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
async def health() -> dict[str, str]:
    return {"status": "ok", "env": settings.app_env}
