import logging
import logging.config
from typing import Any

from artemis.telemetry.logging.formatter import JSONFormatter, StructuredLogger
from artemis.types.shared import BaseModel

LOGGER_NAME: str = "zen"


class LogConfig(BaseModel):
    LOG_LEVEL: str = "INFO"

    version: int = 1
    disable_existing_loggers: bool = False
    formatters: dict[str, Any] = {
        "json": {
            "()": JSONFormatter,
            "service": "zen",
        },
    }
    handlers: dict[str, Any] = {
        "default": {
            "formatter": "json",
            "class": "logging.StreamHandler",
            "stream": "ext://sys.stderr",
        },
    }
    loggers: dict[str, Any] = {
        LOGGER_NAME: {
            "handlers": ["default", "otlp"],
            "level": LOG_LEVEL,
            "propagate": False,
        },
    }


logging.setLoggerClass(StructuredLogger)


logging.config.dictConfig(LogConfig().model_dump())

logger = logging.getLogger(LOGGER_NAME)
