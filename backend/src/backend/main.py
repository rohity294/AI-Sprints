import logging
from dotenv import load_dotenv
import logging
import time
from contextlib import asynccontextmanager
from collections.abc import Awaitable, Callable
from uuid import uuid4

from backend.repository.db_manager import create_db_and_tables
from fastapi import FastAPI, Request, Response
from fastapi.responses import JSONResponse
from backend.exceptions.custom_exceptions import DatabaseException, ForbiddenRoleException, InvalidTransitionException
from backend.api.customer_router import customer_router
from backend.api.complaint_router import complaint_router
from backend.api.rag_router import rag_router
from backend.api.agent_router import agent_router
from backend.logging_config import configure_logging, request_id_context
from backend.rag.retrieval_service import RetrievalService

load_dotenv()
configure_logging()
logger = logging.getLogger(__name__)
create_db_and_tables()


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.retrieval_service = RetrievalService()
    yield


app = FastAPI(lifespan=lifespan)


@app.middleware("http")
async def request_logging_middleware(
    request: Request,
    call_next: Callable[[Request], Awaitable[Response]],
) -> Response:
    request_id = uuid4().hex
    token = request_id_context.set(request_id)
    request.scope["request_id"] = request_id
    status_code = 500
    started_at = time.perf_counter()

    try:
        response = await call_next(request)
        status_code = response.status_code
        return response
    finally:
        try:
            route = request.scope.get("route")
            route_template = getattr(route, "path", "unmatched")
            duration_ms = (time.perf_counter() - started_at) * 1000

            if status_code >= 500:
                level = logging.ERROR
            elif status_code >= 400:
                level = logging.WARNING
            else:
                level = logging.INFO

            logger.log(
                level,
                "api_request method=%s route=%s status=%s duration_ms=%.2f",
                request.method,
                route_template,
                status_code,
                duration_ms,
            )
        finally:
            request_id_context.reset(token)


app.include_router(customer_router)
app.include_router(complaint_router)
app.include_router(rag_router)
app.include_router(agent_router)


def _log_http_exception(request: Request, error: Exception, status_code: int) -> None:
    level = logging.ERROR if status_code >= 500 else logging.WARNING
    logger.log(
        level,
        "http_exception status=%s error_type=%s",
        status_code,
        type(error).__name__,
        extra={"request_id": request.scope.get("request_id")},
    )


@app.get("/")
def health_check():
    return {"status": "healthy"}

@app.exception_handler(DatabaseException)
def database_exception_handler(request: Request, error: DatabaseException):
    _log_http_exception(request, error, error.http_code)
    return JSONResponse(
        status_code=error.http_code,
        content={
            "status": error.http_status, 
            "code": error.http_code,
            "message": error.message},
    )

@app.exception_handler(ForbiddenRoleException)
def forbidden_role_exception_handler(request: Request, error: ForbiddenRoleException):
    _log_http_exception(request, error, error.http_code)
    return JSONResponse(
        status_code=error.http_code,
        content={
            "status": error.http_status, 
            "code": error.http_code,
            "message": error.message},
    )

@app.exception_handler(InvalidTransitionException)
def invalid_transition_exception_handler(request: Request, error: InvalidTransitionException):
    _log_http_exception(request, error, error.http_code)
    return JSONResponse(
        status_code=error.http_code,
        content={
            "status": error.http_status, 
            "code": error.http_code,
            "message": error.message},
    )

@app.exception_handler(Exception)
def generic_exception_handler(request: Request, error: Exception):
    _log_http_exception(request, error, 500)
    return JSONResponse(
        status_code=500,
        content={
            "status": "error", 
            "code": 500,
            "message": "An unexpected error occurred."},
    )