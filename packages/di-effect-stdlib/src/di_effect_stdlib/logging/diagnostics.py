"""Diagnostics logging for commands.

Responsibility: Configure Python logging once for command diagnostics on standard error.
Usage: Call configure_diagnostics() at a command entry and log through diagnostic_logger(__name__).
Boundary: Diagnostics only; command results are rendered by the presentation module, never logged.
"""

# ============================================================================
# Imports
# ============================================================================

import logging
import os
import sys
from collections.abc import Mapping

from di_effect_stdlib.logging.formatting import format_json_message
from di_effect_stdlib.logging.formatting import format_message

# ============================================================================
# Types and Constants
# ============================================================================

LOG_FORMAT_ENV = "LOG_FORMAT"
_LOGGER_NAME = "di_effect.diagnostics"
_LEVELS = {
    "debug": logging.DEBUG,
    "info": logging.INFO,
    "warn": logging.WARNING,
    "warning": logging.WARNING,
    "error": logging.ERROR,
}
_LEVEL_NAMES = {
    logging.DEBUG: "debug",
    logging.INFO: "info",
    logging.WARNING: "warn",
    logging.ERROR: "error",
    logging.CRITICAL: "error",
}
_STREAM_ERRORS = (OSError, ValueError)

# ============================================================================
# Public API
# ============================================================================


def configure_diagnostics(level: str = "info") -> None:
    """Attach the standard-error handler to the diagnostics logger once and set its level."""
    logger = logging.getLogger(_LOGGER_NAME)
    logger.propagate = False
    logger.setLevel(_LEVELS.get(str(level).strip().lower(), logging.INFO))
    if not any(isinstance(handler, _StderrHandler) for handler in logger.handlers):
        logger.addHandler(_StderrHandler())


def diagnostic_logger(name: str) -> logging.Logger:
    """Return a diagnostics logger; pass structured fields in extra={"fields": {...}}."""
    return logging.getLogger(f"{_LOGGER_NAME}.{name}")


# ============================================================================
# Private Helpers
# ============================================================================


class _StderrHandler(logging.Handler):
    def emit(self, record: logging.LogRecord) -> None:
        fields = getattr(record, "fields", None)
        attributes = fields if isinstance(fields, Mapping) else {}
        level = _LEVEL_NAMES.get(record.levelno, "info")
        message = _record_message(record)
        if _json_format():
            text = format_json_message(message, level, attributes)
        else:
            text = format_message(f"{level}: {message}", attributes)
        try:
            stream = sys.stderr
            stream.write(f"{text}\n")
            stream.flush()
        except _STREAM_ERRORS:
            return


def _record_message(record: logging.LogRecord) -> str:
    message = record.getMessage()
    if record.exc_info and record.exc_info[1] is not None:
        detail = str(record.exc_info[1])
        return f"{message}: {detail}" if message else detail
    return message


def _json_format() -> bool:
    override = os.environ.get(LOG_FORMAT_ENV, "").strip().lower()
    if override in ("human", "json"):
        return override == "json"
    isatty = getattr(sys.stderr, "isatty", None)
    if not callable(isatty):
        return True
    try:
        return not bool(isatty())
    except _STREAM_ERRORS:
        return True
