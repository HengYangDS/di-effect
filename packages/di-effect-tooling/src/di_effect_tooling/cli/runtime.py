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
_REPORTED_RUNTIME_EXCEPTIONS = (
    AttributeError,
    KeyError,
    OSError,
    RuntimeError,
    TypeError,
    ValueError,
)


class _DeferredModuleProxy:
    """Lazily resolve one CLI framework module when a CLI path touches it."""

    def __init__(self, module_name: str, *, missing_message: str) -> None:
        """Initialize one deferred module proxy."""
        self._module_name = module_name
        self._missing_message = missing_message
        self._module: Optional[Any] = None

    def __getattr__(self, name: str) -> Any:
        """Resolve one attribute from the deferred module."""
        return getattr(self._require_module(), name)

    def _require_module(self) -> Any:
        """Return the wrapped module or raise one explicit import error."""
        if self._module is not None:
            return self._module
        module = _import_optional_module(self._module_name)
        if module is None:
            raise ImportError(self._missing_message)
        self._module = module
        return module


click = cast(
    Any,
    _DeferredModuleProxy(
        'click',
        missing_message='click is required for CLI execution support',
    ),
)
typer = cast(
    Any,
    _DeferredModuleProxy(
        'typer',
        missing_message='typer is required for CLI command construction',
    ),
)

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


def run_app(app: Callable[..., Optional[int]]) -> int:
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
    except Exception as exc:
        click_exit_code = _click_exception_exit_code(exc)
        if click_exit_code is not None:
            return click_exit_code
        if isinstance(exc, _REPORTED_RUNTIME_EXCEPTIONS):
            if debug_enabled():
                raise
            return report_cli_error(str(exc))
        raise


def get_typer_command(app: Callable[..., Optional[int]]) -> object:
    """Return the Click command object generated from a Typer app.

    Args:
        app (Callable[..., Optional[int]]): Typer app callable.

    Returns:
        object: Click command object generated from the app.
    """
    typer_main = _require_module(
        'typer.main',
        missing_message='typer is required for CLI command generation',
    )
    return typer_main.get_command(app)


# ============================================================================
# Private Helpers
# ============================================================================


def _get_env(key: str, default: Optional[str] = None) -> Optional[str]:
    return os.environ.get(key, default)


def _import_optional_module(name: str) -> Optional[Any]:
    """Return one imported module or None when unavailable."""
    try:
        return importlib.import_module(name)
    except ImportError:
        return None


def _require_module(name: str, *, missing_message: str) -> Any:
    """Return one required module or raise one explicit import error."""
    module = _import_optional_module(name)
    if module is None:
        raise ImportError(missing_message)
    return module


def _click_exception_types() -> Tuple[Optional[Any], Optional[Any]]:
    """Return click exception classes when click is available."""
    click_module = _import_optional_module('click')
    if click_module is None:
        return None, None
    click_exceptions = getattr(click_module, 'exceptions', None)
    return getattr(click_module, 'ClickException', None), getattr(click_exceptions, 'Exit', None)


def _click_exception_exit_code(exc: Exception) -> Optional[int]:
    """Return one normalized click exit code when the exception came from click."""
    click_exception, click_exit = _click_exception_types()
    if click_exception is not None and isinstance(exc, click_exception):
        exc.show()
        return _normalize_exit_code(getattr(exc, 'exit_code', 1))
    if click_exit is not None and isinstance(exc, click_exit):
        return _normalize_exit_code(getattr(exc, 'exit_code', None))
    return None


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
