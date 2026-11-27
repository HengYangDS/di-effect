"""CLI stream output.

Responsibility: Write lines and rendered reports to a stream, as JSON log records on request.
Usage: Call emit_line/emit_report from commands; set the mode once with configure_logging.
Boundary: Stream emission only; no report layout, CLI parsing or filesystem access.
"""

# ============================================================================
# Imports
# ============================================================================

import os
import sys
from collections.abc import Sequence
from typing import TextIO

from di_effect_cli.report import render_report_payload
from di_effect_core.exceptions.configuration.config import ConfigError
from di_effect_stdlib.config.env import get_env_bool
from di_effect_stdlib.logging.formatting import format_json_message

# ============================================================================
# Types and Constants
# ============================================================================

LOG_JSON_ENV = "DI_EFFECT_LOG_JSON"

# ============================================================================
# Public API
# ============================================================================


def configure_logging(*, log_json: bool) -> None:
    """Select JSON or text output for this process and the commands it starts."""
    if log_json:
        os.environ[LOG_JSON_ENV] = "1"
    else:
        os.environ.pop(LOG_JSON_ENV, None)


def is_log_json() -> bool:
    """Return True when JSON logging is enabled."""
    try:
        return get_env_bool(LOG_JSON_ENV, default=False)
    except ConfigError:
        return False


def emit_line(
    message: str,
    *,
    stream: TextIO | None = None,
    level: str = "info",
    **fields: object,
) -> None:
    """Write one line; in JSON mode it becomes a log record carrying the fields."""
    target = stream or sys.stdout
    line = format_json_message(message, level, fields) if is_log_json() else message
    target.write(line + "\n")
    target.flush()


def emit_report(
    title: str,
    sections: Sequence[dict[str, object]],
    *,
    report_type: str,
    stream: TextIO | None = None,
    level: str = "info",
) -> None:
    """Write one rendered report; in JSON mode the record keeps its structured sections."""
    emit_line(
        render_report_payload(title, sections),
        stream=stream,
        level=level,
        report_type=report_type,
        report_title=title,
        report_sections=sections,
    )
