import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path
from contextvars import ContextVar

from rich.console import Console
from rich.logging import RichHandler

request_id_context: ContextVar[str | None] = ContextVar("request_id", default=None)


class RequestIdFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        record.request_id = (
            request_id_context.get() or getattr(record, "request_id", None) or "-"
        )
        return True


class SafeExceptionFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        record.exc_info = None
        record.exc_text = None
        return True


def configure_logging() -> None:
    log_directory = Path(__file__).resolve().parents[2] / "logs"
    log_directory.mkdir(parents=True, exist_ok=True)

    console_handler = RichHandler(
        console=Console(stderr=True),
        show_time=True,
        show_level=True,
        show_path=False,
        rich_tracebacks=True,
        tracebacks_show_locals=False,
        markup=False,
    )
    console_handler.setLevel(logging.INFO)
    console_handler.addFilter(RequestIdFilter())
    console_handler.addFilter(SafeExceptionFilter())
    console_handler.setFormatter(
        logging.Formatter("%(name)s [request_id=%(request_id)s] %(message)s")
    )

    file_handler = RotatingFileHandler(
        log_directory / "backend.log",
        maxBytes=5 * 1024 * 1024,
        backupCount=3,
        encoding="utf-8",
    )
    file_handler.setLevel(logging.INFO)
    file_handler.addFilter(RequestIdFilter())
    file_handler.addFilter(SafeExceptionFilter())
    file_handler.setFormatter(
        logging.Formatter(
            "%(asctime)s %(levelname)s %(name)s "
            "[request_id=%(request_id)s] %(message)s"
        )
    )

    closed_handlers: set[logging.Handler] = set()
    for logger_name in ("backend", "uvicorn.error"):
        application_logger = logging.getLogger(logger_name)
        application_logger.setLevel(logging.INFO)
        application_logger.propagate = False
        for existing_handler in tuple(application_logger.handlers):
            application_logger.removeHandler(existing_handler)
            if existing_handler not in closed_handlers:
                existing_handler.close()
                closed_handlers.add(existing_handler)
        application_logger.addHandler(console_handler)
        application_logger.addHandler(file_handler)

    logging.getLogger("uvicorn.access").disabled = True
