"""CLI entrypoint helpers.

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
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple
from typing import cast

from lazy_object_proxy import Proxy
from typing_extensions import Protocol

from di_effect_compat.runtime.boundaries.sdk import call_sdk
from di_effect_compat.typing.dynamic import DynamicValue
from di_effect_compat.typing.dynamic import as_dynamic
from di_effect_tooling.cli.reporting.output import emit
from di_effect_tooling.cli.reporting.output import is_log_json
from di_effect_tooling.cli.reporting.presentation import render_report_payload
from di_effect_tooling.cli.reporting.presentation import section_payload

# ============================================================================
# Types and Constants
# ============================================================================

DEBUG_ENV = 'DI_EFFECT_CLI_DEBUG'
EVIDENCE_LOG_ENV = 'DI_EFFECT_EVIDENCE_LOG'
EVIDENCE_DIR_ENV = 'DI_EFFECT_EVIDENCE_DIR'
click = cast(
    DynamicValue,
    Proxy(
        lambda: _require_module(
            'click',
            missing_message='click is required for CLI execution support',
        )
    ),
)
typer = cast(
    DynamicValue,
    Proxy(
        lambda: _require_module(
            'typer',
            missing_message='typer is required for CLI command construction',
        )
    ),
)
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

# ============================================================================
# Exceptions
# ============================================================================


class CLIError(Exception):
    """User-facing CLI error with optional hint and exit code."""

    def __init__(self, message: str, *, exit_code: int = 1, hint: Optional[str] = None) -> None:
        """Initialize CLI error."""
        super().__init__(message)
        self.message = message
        self.exit_code = exit_code
        self.hint = hint


# ============================================================================
# Protocols
# ============================================================================


class TyperMain(Protocol):
    """Callable shape returned by ``typer_app_main``."""

    def __call__(self, argv: Optional[Sequence[str]] = None) -> int:
        """Run one Typer app."""
        ...


# ============================================================================
# Public API
# ============================================================================


def debug_enabled() -> bool:
    """Return True when CLI debug mode is enabled."""
    return _parse_env_bool(os.environ.get(DEBUG_ENV), default=False)


def evidence_pointer() -> Optional[str]:
    """Return evidence path from environment, if available."""
    return os.environ.get(EVIDENCE_LOG_ENV) or os.environ.get(EVIDENCE_DIR_ENV)


def report_cli_error(
    message: str,
    *,
    exit_code: int = 1,
    hint: Optional[str] = None,
    evidence: Optional[str] = None,
) -> int:
    """Report a CLI error and return the intended exit code."""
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
    summary_rows: List[Tuple[str, object]] = [('Message', message)]
    if exit_code != 1:
        summary_rows.append(('Exit code', exit_code))
    sections = [section_payload('Summary', rows=summary_rows)]
    if hint:
        sections.append(section_payload('Hint', bullets=[hint]))
    if evidence:
        sections.append(section_payload('Evidence', bullets=[evidence]))
    emit(render_report_payload('Error', sections), level='error', stream=sys.stderr)
    return exit_code


def run_app(app: object, *, prog_name: Optional[str] = None) -> int:
    """Run a typer app and normalize exit codes."""
    try:
        return _run_app_once(app, prog_name=prog_name)
    except CLIError as exc:
        return report_cli_error(exc.message, exit_code=exc.exit_code, hint=exc.hint)
    except KeyboardInterrupt:
        return report_cli_error('Interrupted.', exit_code=130)
    except SystemExit as exc:
        return _handle_system_exit(exc)
    except Exception as exc:  # noqa: BLE001
        return _handle_runtime_exception(exc)


def run_typer_app(
    app: object,
    argv: Optional[Sequence[str]] = None,
    *,
    prog_name: Optional[str] = None,
) -> int:
    """Run a Typer app after projecting an optional test argv onto ``sys.argv``."""
    previous_argv = list(sys.argv)
    if argv is not None:
        sys.argv = [sys.argv[0], *list(argv)]
    try:
        return run_app(app, prog_name=prog_name)
    finally:
        if argv is not None:
            sys.argv = previous_argv


def typer_app_main(
    app: object,
    *,
    prog_name: Optional[str] = None,
) -> TyperMain:
    """Return the standard ``main(argv=None)`` callable for one Typer app."""

    def main(argv: Optional[Sequence[str]] = None) -> int:
        """CLI entrypoint."""
        return run_typer_app(app, argv, prog_name=prog_name)

    return main


def get_typer_command(app: object) -> object:
    """Return the Click command object generated from a Typer app."""
    typer_main = _require_module(
        'typer.main',
        missing_message='typer is required for CLI command generation',
    )
    return as_dynamic(typer_main).get_command(app)


# ============================================================================
# Private Helpers
# ============================================================================


def _run_app_once(app: object, *, prog_name: Optional[str]) -> int:
    kwargs: Dict[str, object] = {'standalone_mode': False}
    if prog_name is not None:
        kwargs['prog_name'] = prog_name
    return _normalize_exit_code(call_sdk(app, **kwargs))


def _handle_system_exit(exc: SystemExit) -> int:
    code = exc.code
    if code is None or isinstance(code, int):
        return _normalize_exit_code(code)
    message = str(code).strip()
    if message:
        return report_cli_error(message, exit_code=1)
    return 1


def _handle_runtime_exception(exc: Exception) -> int:
    click_exit_code = _click_exception_exit_code(exc)
    if click_exit_code is not None:
        return click_exit_code
    if not isinstance(exc, _REPORTED_RUNTIME_EXCEPTIONS):
        raise exc
    if debug_enabled():
        raise exc
    return report_cli_error(str(exc))


def _import_optional_module(name: str) -> Optional[object]:
    try:
        return importlib.import_module(name)
    except ImportError:
        return None


def _require_module(name: str, *, missing_message: str) -> object:
    module = _import_optional_module(name)
    if module is None:
        raise ImportError(missing_message)
    return module


def _click_exception_types() -> Tuple[Optional[object], Optional[object]]:
    click_module = _import_optional_module('click')
    if click_module is None:
        return None, None
    click_exceptions = getattr(click_module, 'exceptions', None)
    return getattr(click_module, 'ClickException', None), getattr(click_exceptions, 'Exit', None)


def _click_exception_exit_code(exc: Exception) -> Optional[int]:
    click_exception, click_exit = _click_exception_types()
    if isinstance(click_exception, type) and isinstance(exc, click_exception):
        show = getattr(exc, 'show', None)
        if callable(show):
            call_sdk(show)
        return _normalize_exit_code(getattr(exc, 'exit_code', 1))
    if isinstance(click_exit, type) and isinstance(exc, click_exit):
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
