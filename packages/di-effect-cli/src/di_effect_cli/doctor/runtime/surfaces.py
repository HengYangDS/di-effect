"""Doctor command-surface helpers.

Responsibility: resolve canonical command-plane surfaces for doctor config and init workflows.
Usage: import to introspect option defaults and env prefixes by semantic surface id.
Boundary: surface lookup and command introspection only; no CLI execution.
"""

# ============================================================================
# Imports
# ============================================================================

import importlib
from pathlib import Path
from typing import Dict
from typing import Iterable
from typing import List
from typing import Optional
from typing import Sequence

import di_effect_cli.doctor.runtime.command_support as script_introspection
from di_effect_tooling.cli.runtime_support.config import resolve_env_prefix
from di_effect_tooling.cli.runtime_support.entrypoint import click
from di_effect_tooling.cli.runtime_support.entrypoint import get_typer_command
from di_effect_tooling.config.env import default_env_prefix
from di_effect_tooling.repo.runtime.command_plane_registry.model.command_spec import (
    CommandPlaneCommandSpec,
)
from di_effect_tooling.repo.runtime.command_plane_registry.model.constants import (
    COMMAND_PLANE_KIND_TYPER_APP,
)
from di_effect_tooling.repo.runtime.command_plane_registry.resolution.lookup import (
    resolve_command_plane_command_spec_for_surface,
)

# ============================================================================
# Public API
# ============================================================================


def resolve_surface_spec(surface: Optional[str]) -> CommandPlaneCommandSpec:
    """Resolve one canonical command-plane surface spec."""
    token = str(surface or '').strip()
    if not token:
        raise ValueError('surface is required')
    spec = resolve_command_plane_command_spec_for_surface(token)
    if spec is None:
        message = f'Unknown command surface: {token}'
        raise ValueError(message)
    return spec


def resolve_surface_env_prefix(surface: str) -> str:
    """Resolve the environment prefix for one canonical command surface."""
    module_path = _resolve_surface_module_path(resolve_surface_spec(surface))
    if module_path is None:
        return default_env_prefix()
    prefix = resolve_env_prefix(module_path)
    return prefix or default_env_prefix()


def resolve_surface_config_stem(surface: str) -> str:
    """Return the default config filename stem for one surface."""
    path_tokens = list(resolve_surface_spec(surface).path)
    if len(path_tokens) > 1 and path_tokens[-1] == 'run':
        path_tokens = path_tokens[:-1]
    return '-'.join(path_tokens) or 'config'


def load_surface_command(surface: str, command_name: Optional[str]) -> object:
    """Load one concrete Click command from a canonical command surface."""
    spec = resolve_surface_spec(surface)
    if spec.kind != COMMAND_PLANE_KIND_TYPER_APP:
        message = f'Command surface does not expose a Typer app: {surface}'
        raise ValueError(message)
    command_app = _load_module_attr(spec.load_module or spec.module, spec.app_attr)
    return _resolve_surface_command(command_app, prefix=spec.prefix, command_name=command_name)


def template_values_from_surface(
    surface: str,
    *,
    command_name: Optional[str],
    ignore_keys: Iterable[str],
) -> Dict[str, object]:
    """Return template values for one canonical command surface."""
    command = load_surface_command(surface, command_name)
    return script_introspection.template_values_from_command(command, ignore_keys=ignore_keys)


def option_names_from_surface(
    surface: str,
    *,
    command_name: Optional[str],
    ignore_keys: Iterable[str],
) -> List[str]:
    """Return option names for one canonical command surface."""
    command = load_surface_command(surface, command_name)
    return script_introspection.option_names_from_command(command, ignore_keys=ignore_keys)


# ============================================================================
# Private Helpers
# ============================================================================


def _load_module_attr(module: str, attr: str) -> object:
    """Load one attribute from a dotted module path."""
    loaded = importlib.import_module(module)
    return getattr(loaded, attr)


def _resolve_surface_module_path(spec: CommandPlaneCommandSpec) -> Optional[Path]:
    """Return the source file path for one command surface module."""
    module = importlib.import_module(spec.load_module or spec.module)
    module_file = getattr(module, '__file__', None)
    if not module_file:
        return None
    return Path(str(module_file)).resolve()


def _resolve_surface_command(
    app: object,
    *,
    prefix: Sequence[str],
    command_name: Optional[str],
) -> object:
    """Resolve one concrete command after traversing the surface prefix."""
    command = get_typer_command(app)
    for token in prefix:
        command = _select_child_command(command, token)
    return _select_optional_child(command, command_name)


def _select_child_command(command: object, token: str) -> object:
    """Select one named child command from a Click group."""
    if getattr(command, 'name', None) == token:
        return command
    if not isinstance(command, click.core.Group):
        message = f'Command surface prefix is not available: {token}'
        raise TypeError(message)
    selected = command.commands.get(token)
    if selected is None:
        available = ', '.join(sorted(command.commands))
        message = f'Unknown command: {token} (available: {available})'
        raise ValueError(message)
    return selected


def _select_optional_child(command: object, command_name: Optional[str]) -> object:
    """Resolve one optional subcommand selection after prefix traversal."""
    if command_name:
        return _select_child_command(command, command_name)
    if isinstance(command, click.core.Group):
        if len(command.commands) == 1:
            return next(iter(command.commands.values()))
        available = ', '.join(sorted(command.commands))
        raise ValueError(f'Multiple commands available: {available}. Use --command.')
    return command
