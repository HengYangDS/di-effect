"""CLI config helpers for package-owned repo workflows.

Responsibility: Resolve config file and environment overrides for CLI options.
Usage: Call prepare_cli_args/apply_config in Typer entrypoints.
Boundary: No command execution; parses config and env only.
"""

# ============================================================================
# Imports
# ============================================================================

import ast
from collections.abc import Iterable
from functools import cache
from pathlib import Path
from typing import Any

from di_effect_core.exceptions.configuration.config import ConfigError
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.reporting.output import configure_logging
from di_effect_tooling.cli.runtime_support.binding import resolve_callsite_namespace
from di_effect_tooling.cli.runtime_support.binding import resolve_runtime_path
from di_effect_tooling.cli.runtime_support.entrypoint import CLIError
from di_effect_tooling.cli.runtime_support.entrypoint import click
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.config.env import DEFAULT_ENV_FALLBACK
from di_effect_tooling.config.env import DEFAULT_ENV_PREFIX
from di_effect_tooling.config.env import env_overrides
from di_effect_tooling.config.env import env_prefix_from_path
from di_effect_tooling.config.files import load_config_mapping
from di_effect_tooling.repo.python_ast.resolution.literals import string_literal_value
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

_click_core = getattr(click, 'core', None)
ParameterSource = getattr(_click_core, 'ParameterSource', None)
_PROFILE_ENV_NAMES = frozenset({'_PROFILE_ENV', 'PROFILE_ENV'})
_PROFILE_ENV_SUFFIX = 'PROFILE_PATH'
_ACTION_PROFILE_ID_NAMES = frozenset({'_ACTION_PROFILE_ID', 'ACTION_PROFILE_ID'})

# ============================================================================
# CLI
# ============================================================================

CONFIG_OPTION: Any = typer.Option(
    None,
    '--config',
    help='Config file path (prefer TOML; JSON only for tool-native machine mappings).',
)
CONFIG_SECTION_OPTION: Any = typer.Option(
    None,
    '--config-section',
    help='Config section path (TOML tables; JSON key path only for compatibility).',
)
LOG_JSON_OPTION: Any = typer.Option(False, '--log-json', help='Emit JSON logs.')

# ============================================================================
# Public API
# ============================================================================


def apply_config(
    ctx: typer.Context,
    args: object,
    *,
    config_path: str | None,
    config_section: str | None,
    env_prefix: str | None = None,
    script_path: Path | None = None,
    base_dir: Path | None = None,
    ignore: Iterable[str] | None = None,
) -> dict[str, str]:
    """Apply config and env defaults to CLI args."""
    keys = _configurable_keys(args, ignore=ignore)
    explicit = _explicit_params(ctx, keys)
    return apply_config_defaults(
        args,
        explicit_keys=explicit,
        config_path=config_path,
        config_section=config_section,
        env_prefix=env_prefix,
        script_path=script_path,
        base_dir=base_dir,
        ignore=ignore,
    )


def apply_config_defaults(
    args: object,
    *,
    explicit_keys: Iterable[str],
    config_path: str | None,
    config_section: str | None,
    env_prefix: str | None = None,
    script_path: Path | None = None,
    base_dir: Path | None = None,
    ignore: Iterable[str] | None = None,
) -> dict[str, str]:
    """Apply config and env defaults while preserving explicitly provided CLI keys."""
    values = vars(args)
    keys = _configurable_keys(args, ignore=ignore)
    explicit = set(explicit_keys)

    config_values: dict[str, object] = {}
    if config_path:
        try:
            base_dir = base_dir or repo_root()
            config_values = load_config_mapping(
                config_path,
                section=config_section,
                base=base_dir,
            )
        except ConfigError as exc:
            raise CLIError(exc.message, exit_code=2) from exc

    if env_prefix is None and script_path is not None:
        env_prefix = resolve_env_prefix(script_path)
    env_values: dict[str, object] = {}
    if env_prefix:
        env_values = env_overrides(env_prefix, keys)

    applied: dict[str, str] = {}
    for key in keys:
        if key in explicit:
            continue
        if key in env_values:
            values[key] = env_values[key]
            applied[key] = 'env'
            continue
        if key in config_values:
            values[key] = config_values[key]
            applied[key] = 'file'
    return applied


def prepare_cli_args(
    ctx: typer.Context,
    *,
    config_path: str | None,
    config_section: str | None,
    log_json: bool,
    script_path: Path | None = None,
    env_prefix: str | None = None,
    base_dir: Path | None = None,
    ignore: Iterable[str] | None = None,
    applied_attr: str | None = None,
    **values: object,
) -> object:
    """Build a namespace args object and apply governed CLI config defaults."""
    resolved_script_path = resolve_runtime_path(
        path=script_path,
        namespace=resolve_callsite_namespace(namespace=None, stacklevel=1),
        role='script_path',
    )
    args = RuntimeNamespace(**values)
    configure_logging(log_json)
    applied = apply_config(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        env_prefix=env_prefix,
        script_path=resolved_script_path,
        base_dir=base_dir,
        ignore=ignore,
    )
    if applied_attr:
        setattr(args, applied_attr, dict(applied))
    return args


def resolve_env_prefix(
    path: Path | None,
    *,
    prefix: str = DEFAULT_ENV_PREFIX,
    fallback: str = DEFAULT_ENV_FALLBACK,
) -> str | None:
    """Resolve one CLI env prefix from a script path."""
    if path is None:
        return None
    profile_env_key = _profile_env_key_from_source(path)
    if profile_env_key is not None:
        profile_prefix = _profile_env_prefix(profile_env_key, prefix=prefix)
        if profile_prefix is not None:
            return profile_prefix
    return env_prefix_from_path(path, prefix=prefix, fallback=fallback)


def param_uses_default(ctx: typer.Context, key: str) -> bool:
    """Return True when one CLI parameter still uses its declared default."""
    if ctx is None or ParameterSource is None:
        return True
    get_source = getattr(ctx, 'get_parameter_source', None)
    if get_source is None:
        return True
    source = get_source(key)
    if source is None:
        return True
    return source == ParameterSource.DEFAULT


def resolve_cli_path(raw_path: str | None, *, cwd: Path | None = None) -> Path | None:
    """Resolve one optional CLI path override into one absolute path."""
    token = str(raw_path or '').strip()
    if not token:
        return None
    candidate = Path(token).expanduser()
    if candidate.is_absolute():
        return candidate.resolve()
    base = (cwd or Path.cwd()).resolve()
    return (base / candidate).resolve()


# ============================================================================
# Private Helpers
# ============================================================================


def _explicit_params(ctx: typer.Context, keys: Iterable[str]) -> set[str]:
    explicit = set()
    for key in keys:
        if not param_uses_default(ctx, key):
            explicit.add(key)
    return explicit


def _configurable_keys(args: object, *, ignore: Iterable[str] | None) -> list[str]:
    values = vars(args)
    ignored = set(ignore or ())
    return [key for key in values if key not in ignored]


def _profile_env_key_from_source(path: Path) -> str | None:
    source_path = _resolve_source_path(path)
    if source_path is None:
        return None
    profile_env_key = _cached_profile_env_key(str(source_path))
    if profile_env_key is not None:
        return profile_env_key
    action_profile_id = _cached_action_profile_id(str(source_path))
    if action_profile_id is None:
        return _command_surface_profile_env_key(source_path)
    return _action_profile_env_key(action_profile_id)


@cache
def _cached_profile_env_key(path_text: str) -> str | None:
    path = Path(path_text)
    try:
        tree = ast.parse(read_text(path, encoding='utf-8'))
    except (OSError, SyntaxError, UnicodeDecodeError):
        return None
    for node in tree.body:
        value = _declared_profile_env_key(node)
        if value is not None:
            return value
    return None


def _declared_profile_env_key(node: ast.stmt) -> str | None:
    if isinstance(node, ast.Assign):
        value = _string_literal(node.value)
        if value is None:
            return None
        for target in node.targets:
            if isinstance(target, ast.Name) and target.id in _PROFILE_ENV_NAMES:
                stripped = value.strip()
                return stripped or None
        return None
    if isinstance(node, ast.AnnAssign):
        if not isinstance(node.target, ast.Name) or node.target.id not in _PROFILE_ENV_NAMES:
            return None
        value = _string_literal(node.value)
        if value is None:
            return None
        stripped = value.strip()
        return stripped or None
    return None


@cache
def _cached_action_profile_id(path_text: str) -> str | None:
    path = Path(path_text)
    try:
        tree = ast.parse(read_text(path, encoding='utf-8'))
    except (OSError, SyntaxError, UnicodeDecodeError):
        return None
    for node in tree.body:
        value = _declared_action_profile_id(node)
        if value is not None:
            return value
    return None


def _declared_action_profile_id(node: ast.stmt) -> str | None:
    if isinstance(node, ast.Assign):
        value = _string_literal(node.value)
        if value is None:
            return None
        for target in node.targets:
            if isinstance(target, ast.Name) and target.id in _ACTION_PROFILE_ID_NAMES:
                stripped = value.strip()
                return stripped or None
        return None
    if isinstance(node, ast.AnnAssign):
        if not isinstance(node.target, ast.Name) or node.target.id not in _ACTION_PROFILE_ID_NAMES:
            return None
        value = _string_literal(node.value)
        if value is None:
            return None
        stripped = value.strip()
        return stripped or None
    return None


def _action_profile_env_key(action_profile_id: str) -> str | None:
    try:
        from di_effect_tooling.repo.runtime.policy.profiles.action import action_profile_env_key
    except (ImportError, ValueError):
        return None
    try:
        return action_profile_env_key(action_profile_id)
    except (TypeError, ValueError):
        return None


def _command_surface_profile_env_key(source_path: Path) -> str | None:
    try:
        from di_effect_tooling.repo.runtime.command_plane_registry.resolution.lookup import (
            resolve_command_plane_command_spec_for_module,
        )
        from di_effect_tooling.repo.runtime.policy.profiles.action import (
            action_profile_env_key_for_surface,
        )
        from di_effect_tooling.repo.runtime.surface_registry.module_paths import (
            surface_source_module_token,
        )
    except (ImportError, ValueError):
        return None
    module_token = surface_source_module_token(source_path.as_posix())
    if not module_token:
        try:
            module_token = surface_source_module_token(
                source_path.relative_to(repo_root()).as_posix()
            )
        except ValueError:
            return None
    spec = resolve_command_plane_command_spec_for_module(module_token)
    if spec is None:
        return None
    surface = f'command:{spec.surface_id}'
    try:
        return action_profile_env_key_for_surface(surface)
    except (TypeError, ValueError, RuntimeError):
        return None


def _string_literal(node: ast.AST | None) -> str | None:
    if node is None:
        return None
    return string_literal_value(node)


def _resolve_source_path(path: Path) -> Path | None:
    candidate = path.expanduser()
    if candidate.is_file():
        return candidate.resolve()
    if candidate.is_absolute():
        return None
    repo_candidate = (repo_root() / candidate).resolve()
    if repo_candidate.is_file():
        return repo_candidate
    return None


def _profile_env_prefix(env_key: str, *, prefix: str) -> str | None:
    if not env_key.startswith(DEFAULT_ENV_PREFIX) or not env_key.endswith(_PROFILE_ENV_SUFFIX):
        return None
    slug = env_key[len(DEFAULT_ENV_PREFIX) : -len(_PROFILE_ENV_SUFFIX)]
    if not slug:
        return None
    return prefix + slug
