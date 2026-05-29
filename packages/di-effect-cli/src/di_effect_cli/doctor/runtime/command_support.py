"""Doctor command support helpers.

Responsibility: Load Typer apps and injectors for doctor commands.
Usage: Use to resolve command-source apps and templates.
Boundary: Does not execute CLI commands directly.
"""

# ============================================================================
# Imports
# ============================================================================

import importlib
import importlib.util
import re
import sys
from collections.abc import Iterable
from collections.abc import Mapping
from pathlib import Path
from typing import Protocol
from typing import cast

from typing_extensions import runtime_checkable

from di_effect_cli.doctor.output.serializers import safe_json
from di_effect_core.injector.variants.core import Injector
from di_effect_tooling.cli.runtime_support.entrypoint import click
from di_effect_tooling.cli.runtime_support.entrypoint import get_typer_command

# ============================================================================
# Public API
# ============================================================================


def load_injector(factory: str | None) -> '_InjectorLike':
    """Load an injector instance from a factory reference."""
    if not factory:
        return Injector()
    module_name, sep, attr = factory.partition(':')
    if not sep or not module_name or not attr:
        raise ValueError('factory must be in module:attribute format')
    module = importlib.import_module(module_name)
    target = getattr(module, attr, None)
    if not callable(target):
        raise TypeError('factory must be callable')
    injector = target()
    if not isinstance(injector, _InjectorLike):
        raise TypeError('factory must return an injector-like instance')
    return injector


def load_command_app(path: Path) -> object:
    """Load a Typer app from one command-source path."""

    def _module_name_from_path(value: Path) -> str:
        slug = re.sub(r'[^A-Za-z0-9]+', '_', str(value)).strip('_').lower()
        return 'cli_' + (slug or 'command')

    if not path.exists():
        raise ValueError(f'Command source not found: {path}')
    if path.name == 'doctor.py' and 'di_effect_cli' in path.parts:
        from di_effect_cli.doctor.runtime.app import build_app

        return build_app()
    module_name = _module_name_from_path(path)
    spec = importlib.util.spec_from_file_location(module_name, str(path))
    if spec is None or spec.loader is None:
        raise ValueError(f'Unable to load command source: {path}')
    module = importlib.util.module_from_spec(spec)
    # Dataclass/type-introspection during import expects the module to be
    # visible in sys.modules while decorators execute.
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    app = getattr(module, 'app', None)
    if app is None:
        raise ValueError(f'Command source does not define a Typer app: {path}')
    return app


def select_command(app: object, command_name: str | None) -> object:
    """Select a Typer command from an app."""
    command = get_typer_command(app)
    children = command_children(command)
    if children is not None:
        if command_name:
            selected = children.get(command_name)
            if selected is None:
                available = ', '.join(sorted(children))
                raise ValueError(f'Unknown command: {command_name} (available: {available})')
            return selected
        if len(children) == 1:
            return next(iter(children.values()))
        available = ', '.join(sorted(children))
        raise ValueError(f'Multiple commands available: {available}. Use --command.')
    return command


def command_children(command: object) -> Mapping[str, object] | None:
    """Return child commands when a command object exposes a command-map shape."""
    children = getattr(command, 'commands', None)
    if isinstance(children, Mapping):
        return cast(Mapping[str, object], children)
    return None


def template_values_from_command(  # noqa: C901
    command: object, *, ignore_keys: Iterable[str]
) -> dict[str, object]:
    """Return template values from a Typer command."""

    def _is_unset_default(value: object) -> bool:
        if value is None:
            return True
        value_type = type(value)
        if value_type.__name__ == 'Sentinel' and getattr(value, 'name', None) == 'UNSET':
            return True
        return repr(value) == 'Sentinel.UNSET'

    def _template_value_for_param(param: object) -> object:
        default = getattr(param, 'default', None)
        if _is_unset_default(default):
            default = None
        multiple = bool(getattr(param, 'multiple', False))
        if isinstance(default, tuple) and multiple:
            return list(default) if default else []
        if default is not None:
            return default
        if multiple:
            return []
        param_type = getattr(param, 'type', None)
        if param_type is click.BOOL:
            return False
        if param_type is click.INT:
            return 0
        if param_type is click.FLOAT:
            return 0.0
        return ''

    ignored = set(ignore_keys)
    values: dict[str, object] = {}
    for param in getattr(command, 'params', []):
        if not isinstance(param, click.Option):
            continue
        name = getattr(param, 'name', None)
        if not name or name in ignored:
            continue
        values[name] = safe_json(_template_value_for_param(param))
    return values


def option_names_from_command(command: object, *, ignore_keys: Iterable[str]) -> list[str]:
    """Return option names from a Typer command."""
    ignored = set(ignore_keys)
    names: list[str] = []
    for param in getattr(command, 'params', []):
        if not isinstance(param, click.Option):
            continue
        name = getattr(param, 'name', None)
        if not name or name in ignored:
            continue
        names.append(name)
    return sorted(set(names))


# ============================================================================
# Private Helpers
# ============================================================================


@runtime_checkable
class _InjectorLike(Protocol):
    """Runtime-checkable injector contract required by doctor commands."""

    def diagnostics(self) -> dict:
        """Return injector diagnostics."""
        ...

    @property
    def dependency_graph(self) -> object:
        """Return the dependency graph facade."""
        ...

    def plan_cache_prune(self, *, strict: bool | None = None) -> dict:
        """Prune plan cache entries."""
        ...

    def plan_cache_snapshot(self) -> dict:
        """Return the plan cache snapshot."""
        ...
