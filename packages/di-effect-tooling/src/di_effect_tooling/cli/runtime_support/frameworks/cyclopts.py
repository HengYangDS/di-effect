"""Cyclopts CLI entrypoint helpers.

Responsibility: provide runtime wrappers for governed Cyclopts pilot commands.
Usage: use cyclopts_app_main for leaf command entrypoints and run_cyclopts_app for delegation.
Boundary: Cyclopts-only adapter logic; shared error presentation remains in entrypoint.
"""

# ============================================================================
# Imports
# ============================================================================

import importlib
import shlex
import sys
from collections.abc import Callable
from collections.abc import Iterable
from collections.abc import Mapping
from collections.abc import Sequence
from contextvars import ContextVar
from pathlib import Path
from typing import TYPE_CHECKING
from typing import Protocol
from typing import cast

from lazy_object_proxy import Proxy

from di_effect_core.normalize.strings import normalize_optional_str
from di_effect_core.runtime.sdk.boundary import call_sdk
from di_effect_tooling.cli.reporting.output import configure_logging
from di_effect_tooling.cli.runtime_support.binding import resolve_callsite_namespace
from di_effect_tooling.cli.runtime_support.binding import resolve_runtime_path
from di_effect_tooling.cli.runtime_support.config import apply_config_defaults
from di_effect_tooling.cli.runtime_support.entrypoint import CLIError
from di_effect_tooling.cli.runtime_support.entrypoint import _handle_runtime_exception
from di_effect_tooling.cli.runtime_support.entrypoint import _handle_system_exit
from di_effect_tooling.cli.runtime_support.entrypoint import _normalize_exit_code
from di_effect_tooling.cli.runtime_support.entrypoint import report_cli_error
from di_effect_tooling.python.docstring_parser.runtime import (
    install_docstring_parser_runtime_adapter,
)
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace

if TYPE_CHECKING:
    from di_effect_core.typing.dynamic import DynamicValue

# ============================================================================
# Types and Constants
# ============================================================================

_CONTROL_FIELDS = frozenset({'config_path', 'config_section', 'log_json'})
_CURRENT_CYCLOPTS_TOKENS: ContextVar[tuple[str, ...] | None] = ContextVar(
    'di_effect_current_cyclopts_tokens',
    default=None,
)
cyclopts = cast(
    'DynamicValue',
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
    token = _CURRENT_CYCLOPTS_TOKENS.set(_normalize_cyclopts_tokens(argv))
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
    finally:
        _CURRENT_CYCLOPTS_TOKENS.reset(token)


def cyclopts_app_main(app: object) -> CycloptsMain:
    """Return the standard ``main(argv=None)`` callable for one Cyclopts app."""

    def main(argv: Sequence[str] | None = None) -> int:
        """CLI entrypoint."""
        return run_cyclopts_app(app, argv)

    return main


def active_cyclopts_tokens() -> tuple[str, ...]:
    """Return the active Cyclopts argv tokens for callback-time config precedence."""
    tokens = _CURRENT_CYCLOPTS_TOKENS.get()
    if tokens is None:
        return tuple(sys.argv[1:])
    return tokens


def prepare_cyclopts_callback_args(
    command_locals: Mapping[str, object],
    *,
    explicit_options: Mapping[str, Iterable[str]],
    script_path: Path | None = None,
    namespace: object | None = None,
    ignore: Iterable[str] = (),
    applied_attr: str | None = None,
) -> RuntimeNamespace:
    """Project Cyclopts callback locals into a config/env-prepared namespace."""
    locals_map = dict(command_locals)
    resolved_namespace = resolve_callsite_namespace(namespace=namespace, stacklevel=1)
    resolved_script_path = resolve_runtime_path(
        path=script_path,
        namespace=resolved_namespace,
        role='script_path',
    )
    args = RuntimeNamespace(
        **{key: value for key, value in locals_map.items() if key not in _CONTROL_FIELDS}
    )
    configure_logging(_local_bool(locals_map, 'log_json'))
    applied = apply_config_defaults(
        args,
        explicit_keys=explicit_cyclopts_keys(explicit_options),
        config_path=_local_optional_str(locals_map, 'config_path'),
        config_section=_local_optional_str(locals_map, 'config_section'),
        script_path=resolved_script_path,
        ignore=ignore,
    )
    if applied_attr is not None:
        setattr(args, applied_attr, dict(applied))
    return args


def run_cyclopts_prepared_command(
    command_locals: Mapping[str, object],
    *,
    explicit_options: Mapping[str, Iterable[str]],
    runner: Callable[[object], int],
    script_path: Path | None = None,
    namespace: object | None = None,
    ignore: Iterable[str] = (),
    post_prepare: Callable[[object], object] | None = None,
) -> int:
    """Prepare Cyclopts callback locals and dispatch one repo-local runner."""
    args = prepare_cyclopts_callback_args(
        command_locals,
        explicit_options=explicit_options,
        script_path=script_path,
        namespace=namespace,
        ignore=ignore,
    )
    if post_prepare is not None:
        prepared_args = post_prepare(args)
        if prepared_args is not None and isinstance(prepared_args, type(args)):
            args = prepared_args
    return runner(args)


def explicit_cyclopts_keys(
    explicit_options: Mapping[str, Iterable[str]],
    *,
    tokens: Sequence[str] | None = None,
) -> set[str]:
    """Return config-protected keys that were explicitly present in Cyclopts argv tokens."""
    active_tokens = tuple(tokens) if tokens is not None else active_cyclopts_tokens()
    return {
        key
        for key, option_names in explicit_options.items()
        if _tokens_include_option(active_tokens, tuple(option_names))
    }


# ============================================================================
# Private Helpers
# ============================================================================


def _run_cyclopts_app_once(app: object, *, argv: Sequence[str] | None) -> int:
    install_docstring_parser_runtime_adapter()
    kwargs: dict[str, object] = {
        'exit_on_error': False,
        'print_error': False,
        'result_action': 'return_int_as_exit_code_else_zero',
    }
    if argv is None:
        return _normalize_exit_code(call_sdk(app, **kwargs))
    return _normalize_exit_code(call_sdk(app, list(argv), **kwargs))


def _normalize_cyclopts_tokens(argv: Sequence[str] | None) -> tuple[str, ...]:
    if argv is None:
        return tuple(sys.argv[1:])
    if isinstance(argv, str):
        return tuple(shlex.split(argv))
    return tuple(argv)


def _tokens_include_option(tokens: Sequence[str], option_names: Sequence[str]) -> bool:
    for token in tokens:
        for option_name in option_names:
            if token == option_name or token.startswith(f'{option_name}='):
                return True
    return False


def _local_bool(locals_map: Mapping[str, object], key: str) -> bool:
    return bool(locals_map.get(key))


def _local_optional_str(locals_map: Mapping[str, object], key: str) -> str | None:
    return normalize_optional_str(locals_map.get(key), field=key)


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
