from __future__ import annotations

import json
import logging
from typing import Any

try:
    import structlog
except ImportError:  # Unit-test fallback; production image installs structlog.
    structlog = None  # type: ignore[assignment]


class StandardLogger:
    def __init__(self, name: str) -> None:
        self.logger = logging.getLogger(name)

    @staticmethod
    def _message(event: str, values: dict[str, Any]) -> str:
        return json.dumps({"event": event, **values}, default=str)

    def info(self, event: str, **values: Any) -> None:
        self.logger.info(self._message(event, values))

    def exception(self, event: str, **values: Any) -> None:
        self.logger.exception(self._message(event, values))


def configure_logging() -> None:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    if structlog is not None:
        structlog.configure(
            processors=[
                structlog.contextvars.merge_contextvars,
                structlog.processors.add_log_level,
                structlog.processors.TimeStamper(fmt="iso"),
                structlog.processors.StackInfoRenderer(),
                structlog.processors.format_exc_info,
                structlog.processors.JSONRenderer(),
            ],
            wrapper_class=structlog.make_filtering_bound_logger(logging.INFO),
            cache_logger_on_first_use=True,
        )


def get_logger(name: str):
    if structlog is not None:
        return structlog.get_logger(name)
    return StandardLogger(name)
