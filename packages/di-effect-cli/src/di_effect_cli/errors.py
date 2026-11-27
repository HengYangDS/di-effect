"""CLI error mapping.

Responsibility: Run the Cyclopts app and map every outcome to an exit code and an error report.
Usage: The console entry calls run_app; commands raise CliError or UsageError for failures.
Boundary: No command registration; unexpected exception types propagate unchanged.
"""

# ============================================================================
# Imports
# ============================================================================

import os
import sys
from collections.abc import Sequence

from cyclopts import App
from cyclopts import CycloptsError

from di_effect_cli.output import emit_line
from di_effect_cli.output import is_log_json
from di_effect_cli.report import render_report_payload
from di_effect_cli.report import section_payload

# ============================================================================
# Types and Constants
# ============================================================================

DEBUG_ENV = "DI_EFFECT_CLI_DEBUG"
EVIDENCE_LOG_ENV = "DI_EFFECT_EVIDENCE_LOG"
EVIDENCE_DIR_ENV = "DI_EFFECT_EVIDENCE_DIR"
USAGE_EXIT_CODE = 2
_INTERRUPTED_EXIT_CODE = 130
_DEBUG_ENABLED = frozenset({"1", "true", "yes", "y", "on"})
_REPORTED_RUNTIME_EXCEPTIONS = (
    AttributeError,
    KeyError,
    OSError,
    RuntimeError,
    TypeError,
    ValueError,
)

# ============================================================================
# Exceptions
# ============================================================================


class CliError(Exception):
    """User-facing CLI error with optional hint and exit code."""

    def __init__(self, message: str, *, exit_code: int = 1, hint: str | None = None) -> None:
        """Initialize CLI error."""
        super().__init__(message)
        self.message = message
        self.exit_code = exit_code
        self.hint = hint


class UsageError(CliError):
    """Options that parse but cannot be used together or carry an invalid value."""

    def __init__(self, message: str) -> None:
        """Initialize usage error with the usage exit code."""
        super().__init__(message, exit_code=USAGE_EXIT_CODE)


# ============================================================================
# Public API
# ============================================================================


def run_app(app: App, argv: Sequence[str]) -> int:
    """Run the app on one argument vector and return its exit code, reporting failures on stderr.

    A command returns its exit code, or nothing for success. Cyclopts prints its own panel for
    arguments it cannot parse; that outcome maps to the usage exit code.
    """
    try:
        result = app(
            list(argv),
            exit_on_error=False,
            result_action="return_int_as_exit_code_else_zero",
        )
    except CycloptsError:
        return USAGE_EXIT_CODE
    except CliError as exc:
        return report_cli_error(exc.message, exit_code=exc.exit_code, hint=exc.hint)
    except KeyboardInterrupt:
        return report_cli_error("Interrupted.", exit_code=_INTERRUPTED_EXIT_CODE)
    except SystemExit as exc:
        return _system_exit_code(exc)
    except _REPORTED_RUNTIME_EXCEPTIONS as exc:
        if _debug_enabled():
            raise
        return report_cli_error(str(exc))
    return _exit_code(result)


def report_cli_error(message: str, *, exit_code: int = 1, hint: str | None = None) -> int:
    """Report a CLI error on stderr and return the intended exit code."""
    evidence = os.environ.get(EVIDENCE_LOG_ENV) or os.environ.get(EVIDENCE_DIR_ENV)
    if is_log_json():
        emit_line(
            message,
            stream=sys.stderr,
            level="error",
            exit_code=exit_code,
            hint=hint,
            evidence=evidence,
        )
        return exit_code
    summary_rows: list[tuple[str, object]] = [("Message", message)]
    if exit_code != 1:
        summary_rows.append(("Exit code", exit_code))
    sections = [section_payload("Summary", rows=summary_rows)]
    if hint:
        sections.append(section_payload("Hint", bullets=[hint]))
    if evidence:
        sections.append(section_payload("Evidence", bullets=[evidence]))
    emit_line(render_report_payload("Error", sections), stream=sys.stderr, level="error")
    return exit_code


# ============================================================================
# Private Helpers
# ============================================================================


def _exit_code(value: object) -> int:
    """Return an exit code for one command result: none is success, a non-integer fails."""
    if value is None:
        return 0
    if isinstance(value, int):
        return value
    return 1


def _system_exit_code(exc: SystemExit) -> int:
    """Return the exit code of one SystemExit, reporting a text payload as the error."""
    code = exc.code
    if code is None or isinstance(code, int):
        return _exit_code(code)
    message = str(code).strip()
    if message:
        return report_cli_error(message, exit_code=1)
    return 1


def _debug_enabled() -> bool:
    """Return True when CLI debug mode asks for the original traceback."""
    return os.environ.get(DEBUG_ENV, "").strip().lower() in _DEBUG_ENABLED
