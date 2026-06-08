"""Unified public workflow commands for the di-effect CLI.

Responsibility: bind stable repo workflow apps onto the root ``di-effect`` command plane.
Usage: register the command-plane groups on the root Typer app.
Boundary: CLI routing and public naming only; implementations stay in canonical command modules.
"""

# ============================================================================
# Imports
# ============================================================================

import importlib
import inspect
import io
from collections.abc import Callable
from collections.abc import Mapping
from collections.abc import Sequence
from contextlib import redirect_stderr
from contextlib import redirect_stdout
from typing import Protocol
from typing import SupportsInt
from typing import cast

from di_effect_cli.command_plane.governance import frontloaded_governance_context
from di_effect_cli.command_plane.registry.catalog import iter_command_plane_command_specs
from di_effect_cli.command_plane.registry.catalog import iter_command_plane_group_specs
from di_effect_tooling.cli.runtime_support.entrypoint import CLIError
from di_effect_tooling.cli.runtime_support.entrypoint import report_cli_error
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import run_cyclopts_app
from di_effect_tooling.repo.runtime.command_plane_registry.model.command_spec import (
    CommandPlaneCommandSpec,
)
from di_effect_tooling.repo.runtime.command_plane_registry.model.constants import (
    COMMAND_PLANE_KIND_CALLABLE,
)
from di_effect_tooling.repo.runtime.command_plane_registry.model.constants import (
    COMMAND_PLANE_KIND_CYCLOPTS_APP,
)
from di_effect_tooling.repo.runtime.command_plane_registry.model.constants import (
    COMMAND_PLANE_KIND_TYPER_APP,
)
from di_effect_tooling.repo.runtime.command_plane_registry.model.constants import (
    COMMAND_PLANE_PUBLIC_ENTRYPOINT,
)
from di_effect_tooling.repo.runtime.command_plane_registry.model.group_spec import (
    CommandPlaneGroupSpec,
)

# ============================================================================
# Types and Constants
# ============================================================================

_PASSTHROUGH_CONTEXT_SETTINGS = {
    'allow_extra_args': True,
    'ignore_unknown_options': True,
}
_HELP_TOKENS = frozenset({'-h', '--help'})
_PYTHON_LAUNCHERS = frozenset({'python', 'python3', 'py'})
_MODULE_OPTION = '-m'
_INTERNAL_DOCTOR_MODULE = 'di_effect_cli.doctor'
_PYTHON_MODULE_LAUNCH_TOKEN_COUNT = 3
_CommandCallback = Callable[..., object]

# ============================================================================
# Definition Support
# ============================================================================


class _TyperApp(Protocol):
    registered_commands: Sequence['_TyperCommandInfo']

    def add_typer(self, typer_instance: '_TyperApp', *, name: str) -> object:
        """Add a nested Typer app."""
        ...

    def command(
        self, *args: object, **kwargs: object
    ) -> Callable[[_CommandCallback], _CommandCallback]:
        """Return a Typer command decorator."""
        ...


class _TyperModule(Protocol):
    Context: type[object]
    Exit: '_TyperExit'
    Typer: Callable[..., _TyperApp]
    main: '_TyperMain'

    def echo(self, message: object = '', **kwargs: object) -> None:
        """Emit CLI output."""
        ...


# ============================================================================
# Public API
# ============================================================================


def register_command_plane_commands(
    app: _TyperApp,
    typer: _TyperModule,
    *,
    prebuilt_groups: Mapping[tuple[str, ...], _TyperApp] | None = None,
) -> None:
    """Register unified public workflow commands on one Typer app."""
    groups: dict[tuple[str, ...], _TyperApp] = {(): app}
    if prebuilt_groups:
        groups.update(prebuilt_groups)
    for group_spec in iter_command_plane_group_specs():
        _register_group(groups, group_spec, typer)
    for command_spec in iter_command_plane_command_specs():
        _register_command(groups, command_spec, typer)


# ============================================================================
# Private Helpers
# ============================================================================


class _TyperCommandInfo(Protocol):
    name: object


class _TyperContext(Protocol):
    args: Sequence[str]
    command_path: str


class _ClickCommand(Protocol):
    def main(self, *args: object, **kwargs: object) -> object:
        """Run the click command."""
        ...


class _TyperMain(Protocol):
    def get_command(self, app: _TyperApp) -> _ClickCommand:
        """Return the click command backing a Typer app."""
        ...


class _TyperExit(Protocol):
    def __call__(self, *, code: int = 0) -> BaseException:
        """Create a Typer exit exception."""
        ...


class _CycloptsApp(Protocol):
    def __call__(self, tokens: Sequence[str] | None = None, **kwargs: object) -> object:
        """Run the Cyclopts app."""
        ...


def _register_group(
    groups: dict[tuple[str, ...], _TyperApp],
    group_spec: CommandPlaneGroupSpec,
    typer: _TyperModule,
) -> None:
    """Register one nested public command group."""
    if group_spec.path in groups:
        return
    parent = groups.get(group_spec.path[:-1])
    if parent is None:
        message = f'Missing parent command group for path {group_spec.path!r}'
        raise RuntimeError(message)
    group_app = typer.Typer(
        help=group_spec.help,
        add_completion=False,
        no_args_is_help=True,
    )
    groups[group_spec.path] = group_app
    parent.add_typer(group_app, name=group_spec.path[-1])


def _register_command(
    groups: dict[tuple[str, ...], _TyperApp],
    command_spec: CommandPlaneCommandSpec,
    typer: _TyperModule,
) -> None:
    """Register one concrete public command from the shared registry."""
    parent = groups.get(command_spec.path[:-1])
    if parent is None:
        message = f'Missing parent command group for path {command_spec.path!r}'
        raise RuntimeError(message)
    if _has_registered_command(parent, command_spec.path[-1]):
        return
    callback = _build_command_callback(command_spec, typer)
    parent.command(
        command_spec.path[-1],
        context_settings=_PASSTHROUGH_CONTEXT_SETTINGS,
        add_help_option=False,
        help=command_spec.help,
    )(callback)


def _has_registered_command(parent: _TyperApp, command_name: str) -> bool:
    """Return whether one prebuilt Typer group already owns a command name."""
    normalized = str(command_name or '').strip()
    if not normalized:
        return False
    for command_info in getattr(parent, 'registered_commands', ()) or ():
        if str(getattr(command_info, 'name', '') or '').strip() == normalized:
            return True
    return False


def _build_command_callback(
    command_spec: CommandPlaneCommandSpec,
    typer: _TyperModule,
) -> _CommandCallback:
    """Return the bound callback for one command-plane spec."""
    if command_spec.kind == COMMAND_PLANE_KIND_TYPER_APP:
        return _build_typer_app_callback(command_spec, typer)
    if command_spec.kind == COMMAND_PLANE_KIND_CYCLOPTS_APP:
        return _build_cyclopts_app_callback(command_spec, typer)
    if command_spec.kind == COMMAND_PLANE_KIND_CALLABLE:
        return _build_callable_callback(command_spec, typer)
    message = f'Unsupported command-plane binding kind {command_spec.kind!r}'
    raise RuntimeError(message)


def _build_typer_app_callback(
    command_spec: CommandPlaneCommandSpec,
    typer: _TyperModule,
) -> _CommandCallback:
    """Return one Typer-app passthrough callback."""

    def command(ctx: _TyperContext) -> None:
        with frontloaded_governance_context(command_spec, ctx):
            load_module = command_spec.load_module or command_spec.module
            command_app = cast('_TyperApp', _load_module_attr(load_module, command_spec.app_attr))
            result = _invoke_typer_app(
                ctx,
                typer_module=typer,
                command_app=command_app,
                prefix=command_spec.prefix,
            )
            _raise_for_exit_code(result, typer)

    return _with_typer_context_annotation(command, typer)


def _build_cyclopts_app_callback(
    command_spec: CommandPlaneCommandSpec,
    typer: _TyperModule,
) -> _CommandCallback:
    """Return one Cyclopts-app passthrough callback."""

    def command(ctx: _TyperContext) -> None:
        with frontloaded_governance_context(command_spec, ctx):
            load_module = command_spec.load_module or command_spec.module
            command_app = cast(
                '_CycloptsApp', _load_module_attr(load_module, command_spec.app_attr)
            )
            result = _invoke_cyclopts_app(ctx, command_app=command_app)
            _raise_for_exit_code(result, typer)

    return _with_typer_context_annotation(command, typer)


def _build_callable_callback(
    command_spec: CommandPlaneCommandSpec,
    typer: _TyperModule,
) -> _CommandCallback:
    """Return one callable-backed passthrough callback."""

    def command(ctx: _TyperContext) -> None:
        args = list(getattr(ctx, 'args', ()) or ())
        if _args_request_help(args):
            if _try_emit_callable_help(command_spec, ctx, typer):
                return
            _emit_callable_help(command_spec, ctx, typer)
            return
        with frontloaded_governance_context(command_spec, ctx):
            command_main = _load_callable_attr(command_spec.module, command_spec.callable_attr)
            result = _coerce_exit_code(
                _invoke_callable(
                    command_main,
                    args=args,
                    command_name=_display_command_path(ctx),
                )
            )
            _raise_for_exit_code(result, typer)

    return _with_typer_context_annotation(command, typer)


def _with_typer_context_annotation(
    callback: _CommandCallback,
    typer: _TyperModule,
) -> _CommandCallback:
    """Expose the real Typer context type at runtime while keeping protocol typing local."""
    annotations = dict(getattr(callback, '__annotations__', {}) or {})
    annotations['ctx'] = typer.Context
    callback.__annotations__ = annotations
    return callback


def _args_request_help(args: Sequence[str]) -> bool:
    """Return whether passthrough args request command-plane help."""
    return any(str(arg).strip() in _HELP_TOKENS for arg in args)


def _emit_callable_help(
    command_spec: CommandPlaneCommandSpec,
    ctx: _TyperContext,
    typer: _TyperModule,
) -> None:
    """Emit registry-backed help for callable command surfaces."""
    command_path = _display_command_path(ctx)
    typer.echo(f'Usage: {command_path} [ARGS]...')
    typer.echo('')
    typer.echo(command_spec.help or 'Run the command.')
    typer.echo('')
    typer.echo('Options:')
    typer.echo('  --help  Show this message and exit.')


def _try_emit_callable_help(
    command_spec: CommandPlaneCommandSpec,
    ctx: _TyperContext,
    typer: _TyperModule,
) -> bool:
    """Delegate help to the canonical callable when it supports ``--help``."""
    args = list(getattr(ctx, 'args', ()) or ())
    command_main = _load_callable_attr(command_spec.module, command_spec.callable_attr)
    stdout = io.StringIO()
    stderr = io.StringIO()
    try:
        with redirect_stdout(stdout), redirect_stderr(stderr):
            result = _coerce_exit_code(
                _invoke_callable(
                    command_main,
                    args=args,
                    command_name=_display_command_path(ctx),
                )
            )
    except SystemExit as exc:
        result = _coerce_exit_code(exc.code)
    if result != 0:
        return False
    stdout_text = stdout.getvalue()
    stderr_text = stderr.getvalue()
    if stdout_text:
        typer.echo(stdout_text, nl=False)
    if stderr_text:
        typer.echo(stderr_text, err=True, nl=False)
    return True


def _load_module_attr(module: str, attr: str) -> object:
    """Load one attribute from a dotted module path."""
    loaded = importlib.import_module(module)
    register_commands = getattr(loaded, '_register_commands', None)
    if callable(register_commands):
        register_commands()
    return getattr(loaded, attr)


def _load_callable_attr(module: str, attr: str) -> Callable[..., object]:
    """Load one callable attribute from a dotted module path."""
    value = _load_module_attr(module, attr)
    if not callable(value):
        message = f'{module}.{attr} is not callable'
        raise TypeError(message)
    return cast('Callable[..., object]', value)


def _invoke_callable(
    command_main: Callable[..., object], *, args: Sequence[str], command_name: str
) -> object:
    """Invoke a callable-backed command across retained historical main signatures."""
    try:
        signature = inspect.signature(command_main)
    except (TypeError, ValueError):
        return command_main(args, command_name=command_name)
    parameters = signature.parameters
    accepts_kwargs = any(
        parameter.kind == inspect.Parameter.VAR_KEYWORD for parameter in parameters.values()
    )
    accepts_args = any(
        parameter.kind
        in {
            inspect.Parameter.POSITIONAL_ONLY,
            inspect.Parameter.POSITIONAL_OR_KEYWORD,
            inspect.Parameter.VAR_POSITIONAL,
        }
        for parameter in parameters.values()
    )
    kwargs = {}
    if accepts_kwargs or 'command_name' in parameters:
        kwargs['command_name'] = command_name
    if accepts_args:
        return command_main(args, **kwargs)
    if args:
        return report_cli_error(
            'unexpected argument(s): {}'.format(' '.join(args)),
            exit_code=2,
        )
    return command_main(**kwargs)


def _raise_for_exit_code(code: object, typer: _TyperModule) -> None:
    """Raise Typer exit for non-zero delegated command results."""
    normalized = _coerce_exit_code(code)
    if normalized != 0:
        raise typer.Exit(code=normalized)


def _display_command_path(ctx: _TyperContext) -> str:
    """Return one stable public command path for delegated help output."""
    tokens = str(getattr(ctx, 'command_path', '') or '').split()
    tokens = list(_strip_internal_entrypoint_prefix(tokens))
    if tokens[:1] == ['root']:
        tokens = tokens[1:]
    if not tokens:
        return COMMAND_PLANE_PUBLIC_ENTRYPOINT
    if tokens[:1] == [COMMAND_PLANE_PUBLIC_ENTRYPOINT]:
        return ' '.join(tokens)
    return '{} {}'.format(COMMAND_PLANE_PUBLIC_ENTRYPOINT, ' '.join(tokens))


def _strip_internal_entrypoint_prefix(tokens: Sequence[str]) -> Sequence[str]:
    """Remove implementation entrypoint tokens from public command display paths."""
    normalized = tuple(tokens)
    if (
        len(normalized) >= _PYTHON_MODULE_LAUNCH_TOKEN_COUNT
        and normalized[0] in _PYTHON_LAUNCHERS
        and normalized[1] == _MODULE_OPTION
        and normalized[2] == _INTERNAL_DOCTOR_MODULE
    ):
        return normalized[3:]
    return normalized


def _invoke_typer_app(
    ctx: _TyperContext,
    *,
    typer_module: _TyperModule,
    command_app: _TyperApp,
    prefix: Sequence[str],
) -> int:
    """Invoke one canonical Typer app behind a unified root command."""
    click_command = typer_module.main.get_command(command_app)
    args = list(getattr(ctx, 'args', ()) or ())
    if prefix and hasattr(click_command, 'commands'):
        click_command = _resolve_prefixed_click_command(click_command, prefix)
    try:
        result = click_command.main(
            args=args,
            prog_name=_display_command_path(ctx),
            standalone_mode=False,
        )
    except CLIError as exc:
        return report_cli_error(exc.message, exit_code=exc.exit_code, hint=exc.hint)
    return _coerce_exit_code(result)


def _invoke_cyclopts_app(
    ctx: _TyperContext,
    *,
    command_app: _CycloptsApp,
) -> int:
    """Invoke one canonical Cyclopts app behind a unified root command."""
    args = list(getattr(ctx, 'args', ()) or ())
    return run_cyclopts_app(command_app, args)


def _resolve_prefixed_click_command(
    click_command: _ClickCommand, prefix: Sequence[str]
) -> _ClickCommand:
    """Resolve one nested click command from a retained public-prefix path."""
    resolved: object = click_command
    for token in prefix:
        commands = getattr(resolved, 'commands', None)
        if not isinstance(commands, dict) or token not in commands:
            return click_command
        resolved = commands[token]
    return cast('_ClickCommand', resolved)


def _coerce_exit_code(value: object) -> int:
    """Normalize delegated command result values into process exit codes."""
    if value is None:
        return 0
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        return int(value.strip() or 0)
    return int(cast('SupportsInt', value))
