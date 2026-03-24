"""Doctor script helpers.

Responsibility: Load Typer apps and injectors for doctor commands.
Usage: Use to resolve script entrypoints and templates.
Boundary: Does not execute CLI commands directly.
"""

# ============================================================================
# Imports
# ============================================================================

import importlib
import importlib.util
import re
import sys
from pathlib import Path
from typing import Any
from typing import Dict
from typing import Iterable
from typing import List
from typing import Optional

from di_effect_cli.doctor.serializers import safe_json
from di_effect_core.injector.core import Injector
from di_effect_core.injector.protocols import InjectorLike
from di_effect_tooling.cli.runtime import click
from di_effect_tooling.cli.runtime import get_typer_command

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'load_injector',
    'load_script_app',
    'option_names_from_command',
    'select_command',
    'template_values_from_command',
]

# ============================================================================
# Public API
# ============================================================================


def load_injector(factory: Optional[str]) -> InjectorLike:
    """Load an injector instance from a factory reference.

    Args:
        factory (Optional[str]): Factory reference in module:attribute format.

    Returns:
        InjectorLike: Loaded injector instance.

    Raises:
        ValueError: When the factory reference is malformed.
        TypeError: When the factory is not callable or returns a non-injector.
    """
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
    if not isinstance(injector, InjectorLike):
        raise TypeError('factory must return an injector-like instance')
    return injector


def load_script_app(path: Path) -> object:
    """Load a Typer app from a script path.

    Args:
        path (Path): Path to the script file.

    Returns:
        object: The Typer application object defined by the script.

    Raises:
        ValueError: When the script cannot be loaded or lacks a Typer app.
    """

    def _module_name_from_path(value: Path) -> str:
        slug = re.sub(r'[^A-Za-z0-9]+', '_', str(value)).strip('_').lower()
        return 'cli_' + (slug or 'script')

    if not path.exists():
        raise ValueError(f'Script not found: {path}')
    if path.name == 'doctor.py' and 'di_effect_cli' in path.parts:
        from di_effect_cli.doctor.app import build_app

        return build_app()
    module_name = _module_name_from_path(path)
    spec = importlib.util.spec_from_file_location(module_name, str(path))
    if spec is None or spec.loader is None:
        raise ValueError(f'Unable to load script: {path}')
    module = importlib.util.module_from_spec(spec)
    # Dataclass/type-introspection during import expects the module to be
    # visible in sys.modules while decorators execute.
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    app = getattr(module, 'app', None)
    if app is None:
        raise ValueError(f'Script does not define a Typer app: {path}')
    return app


def select_command(app: Any, command_name: Optional[str]) -> object:
    """Select a Typer command from an app.

    Args:
        app (Any): Typer application object.
        command_name (Optional[str]): Optional command name to select.

    Returns:
        object: The selected Click command.

    Raises:
        ValueError: When command selection is ambiguous or invalid.
    """
    command = get_typer_command(app)
    if isinstance(command, click.core.Group):
        if command_name:
            selected = command.commands.get(command_name)
            if selected is None:
                available = ', '.join(sorted(command.commands))
                raise ValueError(f'Unknown command: {command_name} (available: {available})')
            return selected
        if len(command.commands) == 1:
            return next(iter(command.commands.values()))
        available = ', '.join(sorted(command.commands))
        raise ValueError(f'Multiple commands available: {available}. Use --command.')
    return command


def template_values_from_command(  # noqa: C901
    command: object, *, ignore_keys: Iterable[str]
) -> Dict[str, Any]:
    """Return template values from a Typer command.

    Args:
        command (object): Click command to inspect.
        ignore_keys (Iterable[str]): Option names to ignore.

    Returns:
        Dict[str, Any]: Mapping of option names to template values.
    """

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
    values: Dict[str, Any] = {}
    for param in getattr(command, 'params', []):
        if not isinstance(param, click.Option):
            continue
        name = getattr(param, 'name', None)
        if not name or name in ignored:
            continue
        values[name] = safe_json(_template_value_for_param(param))
    return values


def option_names_from_command(command: object, *, ignore_keys: Iterable[str]) -> List[str]:
    """Return option names from a Typer command.

    Args:
        command (object): Click command to inspect.
        ignore_keys (Iterable[str]): Option names to ignore.

    Returns:
        List[str]: Sorted list of option names.
    """
    ignored = set(ignore_keys)
    names: List[str] = []
    for param in getattr(command, 'params', []):
        if not isinstance(param, click.Option):
            continue
        name = getattr(param, 'name', None)
        if not name or name in ignored:
            continue
        names.append(name)
    return sorted(set(names))
