from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional


class JsonFormatter(logging.Formatter):
    """
    Formats log records as a single-line JSON object.

    This is well-suited for internal automation because it is easy to:
    - grep locally
    - ship to log aggregation tools later
    - parse deterministically for audits
    """

    def format(self, record: logging.LogRecord) -> str:
        base: dict[str, Any] = {
            "ts": datetime.fromtimestamp(record.created, tz=timezone.utc)
            .isoformat(timespec="seconds")
            .replace("+00:00", "Z"),
            "level": record.levelname,
            "logger": record.name,
            "msg": record.getMessage(),
        }

        for key, value in record.__dict__.items():
            if key.startswith("_"):
                continue
            if key in {
                "name",
                "msg",
                "args",
                "levelname",
                "levelno",
                "pathname",
                "filename",
                "module",
                "exc_info",
                "exc_text",
                "stack_info",
                "lineno",
                "funcName",
                "created",
                "msecs",
                "relativeCreated",
                "thread",
                "threadName",
                "processName",
                "process",
            }:
                continue
            try:
                json.dumps(value)
                base[key] = value
            except TypeError:
                base[key] = str(value)

        if record.exc_info:
            base["exception"] = self.formatException(record.exc_info)

        return json.dumps(base, sort_keys=True)


class StructuredLogger:
    """
    Small wrapper that enables `logger.info("event", key=value)` style logging.

    The stdlib logging API requires structured fields to be passed via `extra=`.
    This wrapper keeps calling code clean while still using the stdlib only.
    """

    def __init__(self, logger: logging.Logger):
        self._logger = logger

    def info(self, msg: str, **fields: Any) -> None:
        self._logger.info(msg, extra=fields)

    def error(self, msg: str, **fields: Any) -> None:
        self._logger.error(msg, extra=fields)

    def exception(self, msg: str, **fields: Any) -> None:
        self._logger.exception(msg, extra=fields)


_CACHED_LOGGER: Optional[StructuredLogger] = None


def get_logger(log_dir: str | Path = "logs") -> StructuredLogger:
    """
    Returns an application logger configured for JSONL file output.

    The logger is cached so all modules share the same handler configuration.
    """

    global _CACHED_LOGGER
    if _CACHED_LOGGER is not None:
        return _CACHED_LOGGER

    log_path = Path(log_dir)
    log_path.mkdir(parents=True, exist_ok=True)
    file_path = log_path / "agentic_sales.log"

    base_logger = logging.getLogger("agentic_sales")
    base_logger.setLevel(logging.INFO)
    base_logger.propagate = False

    handler = logging.FileHandler(file_path, encoding="utf-8")
    handler.setFormatter(JsonFormatter())
    base_logger.addHandler(handler)

    _CACHED_LOGGER = StructuredLogger(base_logger)
    return _CACHED_LOGGER

