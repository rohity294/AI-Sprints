import logging
import os
import time
from collections import defaultdict, deque
from contextlib import asynccontextmanager
from collections.abc import Awaitable, Callable
from pathlib import Path
from uuid import uuid4

from dotenv import load_dotenv
from fastapi import FastAPI, Request, Response
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from backend.api.agent_router import agent_router
from backend.api.auth_router import is_authenticated
from backend.api.auth_router import router as auth_router
from backend.api.complaint_router import complaint_router
from backend.api.customer_router import customer_router
from backend.api.rag_router import rag_router
from backend.exceptions.custom_exceptions import (
    DatabaseException,
    ForbiddenRoleException,
    InvalidTransitionException,
    DataNotFoundException,
    ValidationException,
)
from backend.logging_config import configure_logging, request_id_context
from backend.rag.retrieval_service import RetrievalService
from backend.repository.db_manager import create_db_and_tables

load_dotenv()
configure_logging()
logger = logging.getLogger(__name__)
create_db_and_tables()

FRONTEND_DIST = Path(os.getenv("FRONTEND_DIST", "/app/frontend-dist"))
PROTECTED_PREFIXES = ("/complaint", "/complaints", "/customer", "/review")
RATE_LIMITED_PATHS = {"/complaint/create/agent", "/complaints/prompt"}
_rate_limit_hits = defaultdict(deque)


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.retrieval_service = RetrievalService()
    yield


app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)


@app.middleware("http")
async def request_logging_middleware(
    request: Request,
    call_next: Callable[[Request], Awaitable[Response]],
) -> Response:
    request_id = request.headers.get("X-Request-ID") or str(uuid4())
    token = request_id_context.set(request_id)
    start = time.perf_counter()
    logger.info("Request started: %s %s", request.method, request.url.path)
    try:
        response = await call_next(request)
    except Exception:
        logger.exception("Request failed: %s %s", request.method, request.url.path)
        raise
    finally:
        request_id_context.reset(token)
    duration_ms = (time.perf_counter() - start) * 1000
    response.headers["X-Request-ID"] = request_id
    logger.info(
        "Request completed: %s %s status=%s duration_ms=%.2f",
        request.method,
        request.url.path,
        response.status_code,
        duration_ms,
    )
    return response


@app.middleware("http")
async def demo_auth_middleware(request: Request, call_next):
    path = request.url.path
    if path.startswith(PROTECTED_PREFIXES):
        if not is_authenticated(request):
            return JSONResponse(status_code=401, content={"detail": "Authentication required"})
        if request.method == "POST" and path in RATE_LIMITED_PATHS:
            client = request.client.host if request.client else "unknown"
            now = time.time()
            hits = _rate_limit_hits[client + path]
            while hits and hits[0] < now - 3600:
                hits.popleft()
            if len(hits) >= 20:
                return JSONResponse(status_code=429, content={"detail": "Rate limit exceeded. Try again later."})
            hits.append(now)
    return await call_next(request)


@app.exception_handler(DatabaseException)
async def database_exception_handler(request: Request, exc: DatabaseException):
    return JSONResponse(status_code=500, content={"detail": exc.message})


@app.exception_handler(DataNotFoundException)
async def not_found_exception_handler(request: Request, exc: DataNotFoundException):
    return JSONResponse(status_code=404, content={"detail": exc.message})


@app.exception_handler(ValidationException)
async def validation_exception_handler(request: Request, exc: ValidationException):
    return JSONResponse(status_code=400, content={"detail": exc.message})


@app.exception_handler(InvalidTransitionException)
async def invalid_transition_exception_handler(request: Request, exc: InvalidTransitionException):
    return JSONResponse(status_code=409, content={"detail": exc.message})


@app.exception_handler(ForbiddenRoleException)
async def forbidden_role_exception_handler(request: Request, exc: ForbiddenRoleException):
    return JSONResponse(status_code=403, content={"detail": exc.message})


@app.get("/health", tags=["health"])
def health_check():
    # Public and minimal by design for Cloud Run health checks.
    return {"status": "healthy"}


app.include_router(auth_router)
app.include_router(customer_router)
app.include_router(complaint_router)
app.include_router(rag_router)
app.include_router(agent_router)

if (FRONTEND_DIST / "assets").is_dir():
    app.mount("/assets", StaticFiles(directory=FRONTEND_DIST / "assets"), name="assets")


@app.get("/", include_in_schema=False)
def frontend_index():
    index = FRONTEND_DIST / "index.html"
    if index.is_file():
        return FileResponse(index)
    return {"status": "healthy", "service": "BankCRS API"}


@app.get("/{full_path:path}", include_in_schema=False)
def frontend_spa_fallback(full_path: str):
    if full_path.startswith(("auth/", "complaint", "customer", "review", "health", "assets/", "docs", "openapi.json")):
        return JSONResponse(status_code=404, content={"detail": "Not found"})
    index = FRONTEND_DIST / "index.html"
    if index.is_file():
        return FileResponse(index)
    return JSONResponse(status_code=404, content={"detail": "Not found"})
