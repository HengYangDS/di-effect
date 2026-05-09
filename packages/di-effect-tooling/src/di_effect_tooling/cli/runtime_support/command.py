"""Typer command-kernel helpers.

Responsibility: build repeated command shells and dispatch prepared CLI args from declarative locals.
Usage: import ``build_check_command``, ``prepare_callback_args``, or ``run_prepared_command`` in entrypoint modules.
Boundary: constructs and dispatches Typer command wrappers plus callback config application only; business logic stays in the caller-provided runner.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Callable
from typing import Dict
from typing import Iterable
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Tuple
from typing import Type
from typing import cast

from di_effect_compat.runtime.boundaries.sdk import call_sdk
from di_effect_core.normalize.strings import normalize_optional_str
from di_effect_tooling.cli.runtime_support.binding import resolve_callsite_namespace
from di_effect_tooling.cli.runtime_support.binding import resolve_runtime_callable
from di_effect_tooling.cli.runtime_support.binding import resolve_runtime_path
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.config import prepare_cli_args
from di_effect_tooling.cli.runtime_support.contracts.surface import check_option
from di_effect_tooling.cli.runtime_support.entrypoint import run_typer_app
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main

# ============================================================================
# Types and Constants
# ============================================================================

_CONTROL_FIELDS = frozenset({'ctx', 'config_path', 'config_section', 'log_json'})

# ============================================================================
# Public API
# ============================================================================


def prepare_callback_args(
    command_locals: Mapping[str, object],
    *,
    script_path: Optional[Path] = None,
    namespace: Optional[object] = None,
    prepare_args_attr: Optional[str] = None,
    prepare_args: Optional[Callable[..., object]] = None,
    rename: Optional[Mapping[str, str]] = None,
    exclude: Iterable[str] = (),
    overrides: Optional[Mapping[str, object]] = None,
    post_prepare: Optional[Callable[[object], object]] = None,
) -> object:
    """Project callback locals into ``prepare_cli_args(...)`` without dispatching a runner."""
    locals_map = dict(command_locals)
    if 'ctx' not in locals_map:
        raise ValueError('command_locals must include ctx')
    resolved_namespace = resolve_callsite_namespace(namespace=namespace, stacklevel=1)
    resolved_script_path = resolve_runtime_path(
        path=script_path,
        namespace=resolved_namespace,
        role='script_path',
    )
    return _prepare_callback_args(
        ctx=locals_map['ctx'],
        config_path=_local_optional_str(locals_map, 'config_path'),
        config_section=_local_optional_str(locals_map, 'config_section'),
        log_json=_local_bool(locals_map, 'log_json'),
        script_path=resolved_script_path,
        prepare_kwargs=_build_prepare_kwargs(
            locals_map,
            rename=rename,
            exclude=exclude,
            overrides=overrides,
        ),
        namespace=resolved_namespace,
        prepare_args_attr=prepare_args_attr,
        prepare_args=prepare_args,
        post_prepare=post_prepare,
    )


def run_prepared_command(
    command_locals: Mapping[str, object],
    *,
    script_path: Optional[Path] = None,
    namespace: Optional[object] = None,
    prepare_args_attr: Optional[str] = None,
    prepare_args: Optional[Callable[..., object]] = None,
    runner_attr: Optional[str] = None,
    runner: Optional[Callable[..., int]] = None,
    rename: Optional[Mapping[str, str]] = None,
    exclude: Iterable[str] = (),
    overrides: Optional[Mapping[str, object]] = None,
    post_prepare: Optional[Callable[[object], object]] = None,
    bad_parameter_errors: Sequence[Type[Exception]] = (),
    runner_args: Sequence[object] = (),
    runner_kwargs: Optional[Mapping[str, object]] = None,
) -> int:
    """Project command locals into ``prepare_cli_args(...)`` and dispatch the runner.

    ``post_prepare`` may either mutate ``args`` in place or return a normalized args object of
    the same runtime type for downstream dispatch.
    """
    locals_map = dict(command_locals)
    if 'ctx' not in locals_map:
        raise ValueError('command_locals must include ctx')
    resolved_namespace = resolve_callsite_namespace(namespace=namespace, stacklevel=1)
    resolved_script_path = resolve_runtime_path(
        path=script_path,
        namespace=resolved_namespace,
        role='script_path',
    )

    return _dispatch_prepared_command(
        ctx=locals_map['ctx'],
        config_path=_local_optional_str(locals_map, 'config_path'),
        config_section=_local_optional_str(locals_map, 'config_section'),
        log_json=_local_bool(locals_map, 'log_json'),
        script_path=resolved_script_path,
        prepare_kwargs=_build_prepare_kwargs(
            locals_map,
            rename=rename,
            exclude=exclude,
            overrides=overrides,
        ),
        namespace=resolved_namespace,
        prepare_args_attr=prepare_args_attr,
        prepare_args=prepare_args,
        runner_attr=runner_attr,
        runner=runner,
        post_prepare=post_prepare,
        bad_parameter_errors=bad_parameter_errors,
        runner_args=runner_args,
        runner_kwargs=runner_kwargs,
    )


def run_local_prepared_command(
    command_locals: Mapping[str, object],
    *,
    runner: Callable[..., int],
    script_path: Optional[Path] = None,
    namespace: Optional[object] = None,
    prepare_args_attr: Optional[str] = None,
    prepare_args: Optional[Callable[..., object]] = None,
    rename: Optional[Mapping[str, str]] = None,
    exclude: Iterable[str] = (),
    overrides: Optional[Mapping[str, object]] = None,
    post_prepare: Optional[Callable[[object], object]] = None,
    bad_parameter_errors: Sequence[Type[Exception]] = (),
    runner_args: Sequence[object] = (),
    runner_kwargs: Optional[Mapping[str, object]] = None,
) -> int:
    """Project command locals into ``prepare_cli_args(...)`` and dispatch one local runner."""
    locals_map = dict(command_locals)
    if 'ctx' not in locals_map:
        raise ValueError('command_locals must include ctx')
    resolved_namespace = resolve_callsite_namespace(namespace=namespace, stacklevel=1)
    resolved_script_path = resolve_runtime_path(
        path=script_path,
        namespace=resolved_namespace,
        role='script_path',
    )

    return _dispatch_prepared_command(
        ctx=locals_map['ctx'],
        config_path=_local_optional_str(locals_map, 'config_path'),
        config_section=_local_optional_str(locals_map, 'config_section'),
        log_json=_local_bool(locals_map, 'log_json'),
        script_path=resolved_script_path,
        prepare_kwargs=_build_prepare_kwargs(
            locals_map,
            rename=rename,
            exclude=exclude,
            overrides=overrides,
        ),
        namespace=resolved_namespace,
        prepare_args_attr=prepare_args_attr,
        prepare_args=prepare_args,
        runner=runner,
        post_prepare=post_prepare,
        bad_parameter_errors=bad_parameter_errors,
        runner_args=runner_args,
        runner_kwargs=runner_kwargs,
        allow_local_boundary_runner=True,
    )


def build_check_command(
    *,
    app_help: str,
    script_path: Optional[Path] = None,
    namespace: Optional[object] = None,
    prepare_args_attr: Optional[str] = None,
    prepare_args: Optional[Callable[..., object]] = None,
    runner_attr: Optional[str] = None,
    runner: Optional[Callable[[object], int]] = None,
    check_help: str = 'Check without writing changes.',
) -> Tuple[object, Callable[..., int]]:
    """Return a Typer app plus its standard ``run(...)`` command wrapper."""
    resolved_namespace = resolve_callsite_namespace(namespace=namespace, stacklevel=1)
    resolved_script_path = resolve_runtime_path(
        path=script_path,
        namespace=resolved_namespace,
        role='script_path',
    )
    app = typer.Typer(help=app_help, add_completion=False)

    @app.command(help=app_help)
    def run(
        ctx: typer.Context,
        check: bool = check_option(help_text=check_help),
        config_path: Optional[str] = CONFIG_OPTION,
        config_section: Optional[str] = CONFIG_SECTION_OPTION,
        log_json: bool = LOG_JSON_OPTION,
    ) -> int:
        """Run one standard generate/check command."""
        return _dispatch_prepared_command(
            ctx=ctx,
            config_path=config_path,
            config_section=config_section,
            log_json=log_json,
            script_path=resolved_script_path,
            prepare_kwargs={'check': check},
            namespace=resolved_namespace,
            prepare_args_attr=prepare_args_attr,
            prepare_args=prepare_args,
            runner_attr=runner_attr,
            runner=runner,
        )

    return app, run


def build_prepared_command_entrypoint(
    *,
    app_help: str,
    script_path: Optional[Path] = None,
    namespace: Optional[object] = None,
    runner_attr: Optional[str] = None,
    runner: Optional[Callable[..., int]] = None,
    command_help: Optional[str] = None,
) -> Tuple[object, Callable[..., int], Callable[..., int]]:
    """Return a no-domain-option prepared command app, ``run(...)``, and ``main(...)``."""
    resolved_namespace = resolve_callsite_namespace(namespace=namespace, stacklevel=1)
    resolved_script_path = resolve_runtime_path(
        path=script_path,
        namespace=resolved_namespace,
        role='script_path',
    )
    app = typer.Typer(help=app_help, add_completion=False)

    @app.command(help=command_help)
    def run(
        ctx: typer.Context,
        config_path: Optional[str] = CONFIG_OPTION,
        config_section: Optional[str] = CONFIG_SECTION_OPTION,
        log_json: bool = LOG_JSON_OPTION,
    ) -> int:
        """Run one prepared no-domain-option command."""
        return _dispatch_prepared_command(
            ctx=ctx,
            config_path=config_path,
            config_section=config_section,
            log_json=log_json,
            script_path=resolved_script_path,
            prepare_kwargs={},
            namespace=resolved_namespace,
            runner_attr=runner_attr,
            runner=runner,
        )

    main = typer_app_main(app)

    return app, run, main


def build_single_command_entrypoint(
    *,
    app_help: str,
    command: Callable[..., int],
    add_completion: bool = False,
    command_name: Optional[str] = None,
    command_kwargs: Optional[Mapping[str, object]] = None,
    default_script_path: Optional[Path] = None,
) -> Tuple[object, Callable[..., int], Callable[[], Optional[Path]]]:
    """Return one single-command Typer app, ``main(...)``, and active entrypoint-path resolver."""
    app = typer.Typer(help=app_help, add_completion=add_completion)
    command_decorator = call_sdk(app.command, name=command_name, **dict(command_kwargs or {}))
    call_sdk(command_decorator, command)

    resolved_default_script_path = (
        default_script_path.resolve() if default_script_path is not None else None
    )
    active_entrypoint_path: Optional[Path] = None

    def entrypoint_script_path() -> Optional[Path]:
        """Return the currently active script identity for config/env resolution."""
        return active_entrypoint_path or resolved_default_script_path

    def main(
        argv: Optional[Sequence[str]] = None,
        *,
        entrypoint_path: Optional[Path] = None,
    ) -> int:
        """Run the single-command app with optional argv and forwarded script identity."""
        nonlocal active_entrypoint_path
        previous_entrypoint_path = active_entrypoint_path
        active_entrypoint_path = (
            entrypoint_path.resolve()
            if entrypoint_path is not None
            else resolved_default_script_path
        )
        try:
            return run_typer_app(app, argv)
        finally:
            active_entrypoint_path = previous_entrypoint_path

    return app, main, entrypoint_script_path


# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_prepare_args_builder(
    *,
    namespace: Optional[object],
    prepare_args_attr: Optional[str],
    prepare_args: Optional[Callable[..., object]],
) -> Callable[..., object]:
    args_builder_attr = prepare_args_attr
    args_builder_fallback = prepare_args
    if namespace is not None and prepare_args is None and args_builder_attr is None:
        args_builder_attr = 'prepare_cli_args'
        args_builder_fallback = prepare_cli_args
    return resolve_runtime_callable(
        namespace=namespace,
        attr_name=args_builder_attr,
        fallback=args_builder_fallback,
        role='prepare args',
    )


def _resolve_command_bindings(
    *,
    namespace: Optional[object],
    prepare_args_attr: Optional[str],
    prepare_args: Optional[Callable[..., object]],
    runner_attr: Optional[str],
    runner: Optional[Callable[..., int]],
    allow_local_boundary_runner: bool = False,
) -> Tuple[Callable[..., object], Callable[..., int]]:
    if runner is None and runner_attr is None:
        raise ValueError('command runner is required; pass runner= or runner_attr=')

    args_builder = _resolve_prepare_args_builder(
        namespace=namespace,
        prepare_args_attr=prepare_args_attr,
        prepare_args=prepare_args,
    )
    command_runner = cast(
        Callable[..., int],
        resolve_runtime_callable(
            namespace=namespace,
            attr_name=runner_attr,
            fallback=runner,
            role='command runner',
        ),
    )
    if not allow_local_boundary_runner:
        _assert_local_runner_not_cli_boundary(namespace=namespace, command_runner=command_runner)
    return args_builder, command_runner


def _apply_post_prepare(args: object, post_prepare: Optional[Callable[[object], object]]) -> object:
    if post_prepare is None:
        return args
    prepared_args = post_prepare(args)
    if prepared_args is not None and isinstance(prepared_args, type(args)):
        return prepared_args
    return args


def _assert_local_runner_not_cli_boundary(
    *,
    namespace: Optional[object],
    command_runner: Callable[..., int],
) -> None:
    if namespace is None:
        return
    namespace_name = _resolve_namespace_name(namespace)
    if namespace_name is None:
        return
    runner_module = getattr(command_runner, '__module__', None)
    if runner_module != namespace_name:
        return
    runner_name = str(getattr(command_runner, '__name__', '') or '').strip()
    if not runner_name or runner_name.startswith('_'):
        return
    message = (
        'same-module command runner must be private when using '
        'run_prepared_command/build_check_command; '
        f'use run_local_prepared_command for exported local runners: {runner_name}'
    )
    raise ValueError(message)


def _prepare_callback_args(
    *,
    ctx: object,
    config_path: Optional[str],
    config_section: Optional[str],
    log_json: bool,
    script_path: Path,
    prepare_kwargs: Mapping[str, object],
    namespace: Optional[object] = None,
    prepare_args_attr: Optional[str] = None,
    prepare_args: Optional[Callable[..., object]] = None,
    post_prepare: Optional[Callable[[object], object]] = None,
) -> object:
    args_builder = _resolve_prepare_args_builder(
        namespace=namespace,
        prepare_args_attr=prepare_args_attr,
        prepare_args=prepare_args,
    )
    args = args_builder(
        ctx,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=script_path,
        **dict(prepare_kwargs),
    )
    return _apply_post_prepare(args, post_prepare)


def _dispatch_prepared_command(
    *,
    ctx: object,
    config_path: Optional[str],
    config_section: Optional[str],
    log_json: bool,
    script_path: Path,
    prepare_kwargs: Mapping[str, object],
    namespace: Optional[object] = None,
    prepare_args_attr: Optional[str] = None,
    prepare_args: Optional[Callable[..., object]] = None,
    runner_attr: Optional[str] = None,
    runner: Optional[Callable[..., int]] = None,
    post_prepare: Optional[Callable[[object], object]] = None,
    bad_parameter_errors: Sequence[Type[Exception]] = (),
    runner_args: Sequence[object] = (),
    runner_kwargs: Optional[Mapping[str, object]] = None,
    allow_local_boundary_runner: bool = False,
) -> int:
    _, command_runner = _resolve_command_bindings(
        namespace=namespace,
        prepare_args_attr=prepare_args_attr,
        prepare_args=prepare_args,
        runner_attr=runner_attr,
        runner=runner,
        allow_local_boundary_runner=allow_local_boundary_runner,
    )
    args = _prepare_callback_args(
        ctx=ctx,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=script_path,
        prepare_kwargs=prepare_kwargs,
        namespace=namespace,
        prepare_args_attr=prepare_args_attr,
        prepare_args=prepare_args,
        post_prepare=post_prepare,
    )
    try:
        return command_runner(args, *tuple(runner_args), **dict(runner_kwargs or {}))
    except tuple(bad_parameter_errors) as exc:
        raise typer.BadParameter(str(exc)) from exc


def _build_prepare_kwargs(
    command_locals: Mapping[str, object],
    *,
    rename: Optional[Mapping[str, str]] = None,
    exclude: Iterable[str] = (),
    overrides: Optional[Mapping[str, object]] = None,
) -> Dict[str, object]:
    renamed = dict(rename or {})
    excluded = set(_CONTROL_FIELDS)
    excluded.update(exclude)

    prepare_kwargs = {}
    for key, value in command_locals.items():
        if key in excluded:
            continue
        prepare_kwargs[renamed.get(key, key)] = _local_runtime_default(value)
    if overrides is not None:
        prepare_kwargs.update(dict(overrides))
    return prepare_kwargs


def _local_optional_str(command_locals: Mapping[str, object], key: str) -> Optional[str]:
    """Return one optional string control value from command locals."""
    return normalize_optional_str(_local_runtime_default(command_locals.get(key)), field=key)


def _local_bool(command_locals: Mapping[str, object], key: str) -> bool:
    """Return one boolean control value from command locals."""
    return bool(_local_runtime_default(command_locals.get(key, False)))


def _local_runtime_default(value: object) -> object:
    """Materialize Typer declaration defaults when command functions are called directly."""
    if not _is_typer_declaration(value):
        return value
    default = getattr(value, 'default', None)
    if default is Ellipsis:
        return None
    return default


def _is_typer_declaration(value: object) -> bool:
    value_type = type(value)
    return getattr(value_type, '__module__', '') == 'typer.models' and getattr(
        value_type, '__name__', ''
    ) in {'OptionInfo', 'ArgumentInfo'}


def _resolve_namespace_name(namespace: object) -> Optional[str]:
    if isinstance(namespace, Mapping):
        value = cast(Mapping[object, object], namespace).get('__name__')
    else:
        value = getattr(namespace, '__name__', None)
    if value is None:
        return None
    token = str(value).strip()
    return token or None
