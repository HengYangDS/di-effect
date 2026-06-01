"""Cyclopts CLI entrypoint helpers.

Responsibility: provide runtime wrappers for governed Cyclopts pilot commands.
Usage: use cyclopts_app_main for leaf command entrypoints and run_cyclopts_app for delegation.
Boundary: Cyclopts-only adapter logic; shared error presentation remains in entrypoint.
"""

# ============================================================================
# Imports
# ============================================================================

import importlib
from collections.abc import Sequence
from typing import Protocol
from typing import cast

from lazy_object_proxy import Proxy

from di_effect_core.runtime.sdk.boundary import call_sdk
from di_effect_core.typing.dynamic import DynamicValue
from di_effect_tooling.cli.runtime_support.entrypoint import CLIError
from di_effect_tooling.cli.runtime_support.entrypoint import _handle_runtime_exception
from di_effect_tooling.cli.runtime_support.entrypoint import _handle_system_exit
from di_effect_tooling.cli.runtime_support.entrypoint import _normalize_exit_code
from di_effect_tooling.cli.runtime_support.entrypoint import report_cli_error

# ============================================================================
# Types and Constants
# ============================================================================

cyclopts = cast(
    DynamicValue,
    Proxy(
        lambda: _require_module(
            'cyclopts',
            missing_message='cyclopts is required for Cyclopts pilot CLI command construction',
        )
    ),
)

# ============================================================================
# Protocols
# ============================================================================


class CycloptsMain(Protocol):
    """Callable shape returned by ``cyclopts_app_main``."""

    def __call__(self, argv: Sequence[str] | None = None) -> int:
        """Run one Cyclopts app."""
        ...


# ============================================================================
# Public API
# ============================================================================


def run_cyclopts_app(app: object, argv: Sequence[str] | None = None) -> int:
    """Run a Cyclopts app and normalize repo CLI exit behavior."""
    try:
        return _run_cyclopts_app_once(app, argv=argv)
    except CLIError as exc:
        return report_cli_error(exc.message, exit_code=exc.exit_code, hint=exc.hint)
    except KeyboardInterrupt:
        return report_cli_error('Interrupted.', exit_code=130)
    except SystemExit as exc:
        return _handle_system_exit(exc)
    except Exception as exc:  # noqa: BLE001
        cyclopts_code = _cyclopts_exception_exit_code(exc)
        if cyclopts_code is not None:
            return cyclopts_code
        return _handle_runtime_exception(exc)


def cyclopts_app_main(app: object) -> CycloptsMain:
    """Return the standard ``main(argv=None)`` callable for one Cyclopts app."""

    def main(argv: Sequence[str] | None = None) -> int:
        """CLI entrypoint."""
        return run_cyclopts_app(app, argv)

    return main


# ============================================================================
# Private Helpers
# ============================================================================


def _run_cyclopts_app_once(app: object, *, argv: Sequence[str] | None) -> int:
    kwargs: dict[str, object] = {
        'exit_on_error': False,
        'print_error': False,
        'result_action': 'return_int_as_exit_code_else_zero',
    }
    if argv is None:
        return _normalize_exit_code(call_sdk(app, **kwargs))
    return _normalize_exit_code(call_sdk(app, list(argv), **kwargs))


def _cyclopts_exception_exit_code(exc: Exception) -> int | None:
    cyclopts_exceptions = _import_optional_module('cyclopts.exceptions')
    if cyclopts_exceptions is None:
        return None
    cyclopts_error = getattr(cyclopts_exceptions, 'CycloptsError', None)
    if not isinstance(cyclopts_error, type) or not isinstance(exc, cyclopts_error):
        return None
    return report_cli_error(str(exc), exit_code=2)


def _import_optional_module(name: str) -> object | None:
    try:
        return importlib.import_module(name)
    except ImportError:
        return None


def _require_module(name: str, *, missing_message: str) -> object:
    module = _import_optional_module(name)
    if module is None:
        raise ImportError(missing_message)
    return module
