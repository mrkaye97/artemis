import json
import logging
from datetime import datetime
from typing import Any


class JSONFormatter(logging.Formatter):
    def __init__(self, **kwargs: Any) -> None:
        super().__init__()
        self.extras = kwargs

    def format(self, record: logging.LogRecord) -> str:
        log_data = {
            "timestamp": datetime.fromtimestamp(record.created).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno,
        }

        if record.exc_info:
            log_data["exception"] = self.formatException(record.exc_info)

        if hasattr(record, "extra_fields"):
            log_data.update(record.extra_fields)

        log_data.update(self.extras)

        return json.dumps(log_data)


class StructuredLogger(logging.Logger):
    def _log(
        self,
        level: int,
        msg: object,
        args: Any,
        exc_info: Any = None,
        extra: Any = None,
        stack_info: bool = False,
        stacklevel: int = 1,
    ) -> None:
        if extra is None:
            extra = {}

        if isinstance(msg, dict):
            extra["extra_fields"] = msg.copy()
            for k, v in msg.items():
                if k != "message":
                    extra[f"attribute_{k}"] = v
            msg = msg.get("message", "")

        super()._log(level, msg, args, exc_info, extra, stack_info, stacklevel + 1)
