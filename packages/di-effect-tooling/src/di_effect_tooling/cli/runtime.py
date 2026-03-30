"""CLI runtime helpers.

Responsibility: Provide CLI execution wrappers and error reporting.
Usage: Use run_app and CLIError in CLI entrypoints.
Boundary: No command registration or side effects on import.
"""

# ============================================================================
# Imports
# ============================================================================

import importlib
import os
import sys
from typing import Any
from typing import Callable
from typing import List
from typing import Optional
from typing import Tuple
from typing import cast

from di_effect_tooling.cli.output import emit
from di_effect_tooling.cli.output import is_log_json
from di_effect_tooling.cli.presentation import render_report_payload
from di_effect_tooling.cli.presentation import section_payload

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'CLIError',
    'click',
    'debug_enabled',
    'evidence_pointer',
    'get_typer_command',
    'report_cli_error',
    'run_app',
    'typer',
]

# ============================================================================
# Types and Constants
# ============================================================================

DEBUG_ENV = 'DI_EFFECT_CLI_DEBUG'
EVIDENCE_LOG_ENV = 'DI_EFFECT_EVIDENCE_LOG'
EVIDENCE_DIR_ENV = 'DI_EFFECT_EVIDENCE_DIR'

_BOOL_TRUE = {'1', 'true', 'yes', 'y', 'on'}
_BOOL_FALSE = {'0', 'false', 'no', 'n', 'off'}

click = cast(Any, importlib.import_module('click'))
typer = cast(Any, importlib.import_module('typer'))

# ============================================================================
# Public API
# ============================================================================


def debug_enabled() -> bool:
    """Return True when CLI debug mode is enabled.

    Returns:
        bool: True when CLI debug mode is enabled.
    """
    return _parse_env_bool(os.environ.get(DEBUG_ENV), default=False)


def evidence_pointer() -> Optional[str]:
    """Return evidence path from environment, if available.

    Returns:
        Optional[str]: Evidence path when set.
    """
    return _get_env(EVIDENCE_LOG_ENV) or _get_env(EVIDENCE_DIR_ENV)


class CLIError(Exception):
    """User-facing CLI error with optional hint and exit code."""

    def __init__(self, message: str, *, exit_code: int = 1, hint: Optional[str] = None) -> None:
        """Initialize CLI error.

        Args:
            message (str): Error message to display.
            exit_code (int): Exit code to return.
            hint (Optional[str]): Optional hint for remediation.
        """
        super().__init__(message)
        self.message = message
        self.exit_code = exit_code
        self.hint = hint


def report_cli_error(
    message: str,
    *,
    exit_code: int = 1,
    hint: Optional[str] = None,
    evidence: Optional[str] = None,
) -> int:
    """Report a CLI error and return the intended exit code.

    Args:
        message (str): Error message to report.
        exit_code (int): Exit code to return.
        hint (Optional[str]): Optional hint for remediation.
        evidence (Optional[str]): Evidence pointer override.

    Returns:
        int: Exit code for the CLI.
    """
    evidence = evidence or evidence_pointer()
    if is_log_json():
        emit(
            message,
            level='error',
            stream=sys.stderr,
            exit_code=exit_code,
            hint=hint,
            evidence=evidence,
        )
        return exit_code
    summary_rows: List[Tuple[str, Any]] = [('Message', message)]
    if exit_code != 1:
        summary_rows.append(('Exit code', exit_code))
    sections = [section_payload('Summary', rows=summary_rows)]
    if hint:
        sections.append(section_payload('Hint', bullets=[hint]))
    if evidence:
        sections.append(section_payload('Evidence', bullets=[evidence]))
    emit(render_report_payload('Error', sections), level='error', stream=sys.stderr)
    return exit_code


def run_app(app: Callable[..., Optional[int]]) -> int:  # noqa: PLR0911
    """Run a typer app and normalize exit codes.

    Args:
        app (Callable[..., Optional[int]]): Typer app callable.

    Returns:
        int: Normalized exit code.

    Raises:
        AttributeError: When debug mode is enabled and an attribute error occurs.
        KeyError: When debug mode is enabled and a key error occurs.
        OSError: When debug mode is enabled and an OS error occurs.
        RuntimeError: When debug mode is enabled and a runtime error occurs.
        TypeError: When debug mode is enabled and a type error occurs.
        ValueError: When debug mode is enabled and a value error occurs.
    """
    try:
        result = app(standalone_mode=False)
        return _normalize_exit_code(result)
    except CLIError as exc:
        return report_cli_error(exc.message, exit_code=exc.exit_code, hint=exc.hint)
    except click.ClickException as exc:
        exc.show()
        return _normalize_exit_code(exc.exit_code)
    except click.exceptions.Exit as exc:
        return _normalize_exit_code(exc.exit_code)
    except KeyboardInterrupt:
        return report_cli_error('Interrupted.', exit_code=130)
    except SystemExit as exc:
        code = exc.code
        if code is None or isinstance(code, int):
            return _normalize_exit_code(code)
        message = str(code).strip()
        if message:
            return report_cli_error(message, exit_code=1)
        return 1
    except (AttributeError, KeyError, OSError, RuntimeError, TypeError, ValueError) as exc:
        if debug_enabled():
            raise
        return report_cli_error(str(exc))


def get_typer_command(app: Callable[..., Optional[int]]) -> object:
    """Return the Click command object generated from a Typer app.

    Args:
        app (Callable[..., Optional[int]]): Typer app callable.

    Returns:
        object: Click command object generated from the app.
    """
    typer_main = cast(Any, importlib.import_module('typer.main'))
    return typer_main.get_command(app)


# ============================================================================
# Private Helpers
# ============================================================================


def _get_env(key: str, default: Optional[str] = None) -> Optional[str]:
    return os.environ.get(key, default)


def _parse_env_bool(value: Optional[str], *, default: bool) -> bool:
    if value is None:
        return default
    normalized = value.strip().lower()
    if normalized in _BOOL_TRUE:
        return True
    if normalized in _BOOL_FALSE:
        return False
    return default


def _normalize_exit_code(value: object) -> int:
    if value is None:
        return 0
    if isinstance(value, int):
        return value
    return 1
