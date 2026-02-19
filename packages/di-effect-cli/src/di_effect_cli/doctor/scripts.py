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
from pathlib import Path
from typing import Any
from typing import Dict
from typing import Iterable
from typing import List
from typing import Optional

from di_effect_cli.doctor.serializers import _safe_json
from di_effect_core.injector.core import Injector

# ============================================================================
# Exports
# ============================================================================

__all__ = []

# ============================================================================
# Private Helpers
# ============================================================================


def _load_injector(factory: Optional[str]) -> Injector:
    """Load injector."""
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
    if not isinstance(injector, Injector):
        raise TypeError('factory must return Injector')
    return injector


def _module_name_from_path(path: Path) -> str:
    """Internal helper for module name from path."""
    slug = re.sub(r'[^A-Za-z0-9]+', '_', str(path)).strip('_').lower()
    return 'cli_' + (slug or 'script')


def _load_script_app(path: Path) -> object:
    """Load script app."""
    if not path.exists():
        raise ValueError(f'Script not found: {path}')
    if path.name == 'doctor.py' and 'di_effect_cli' in path.parts:
        from di_effect_cli.doctor.app import _build_app

        return _build_app()
    module_name = _module_name_from_path(path)
    spec = importlib.util.spec_from_file_location(module_name, str(path))
    if spec is None or spec.loader is None:
        raise ValueError(f'Unable to load script: {path}')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    app = getattr(module, 'app', None)
    if app is None:
        raise ValueError(f'Script does not define a Typer app: {path}')
    return app


def _select_command(app: object, command_name: Optional[str]) -> object:
    """Select command."""
    import click
    from typer.main import get_command

    command = get_command(app)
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


def _is_unset_default(value: object) -> bool:
    """Return whether unset default."""
    if value is None:
        return True
    value_type = type(value)
    if value_type.__name__ == 'Sentinel' and getattr(value, 'name', None) == 'UNSET':
        return True
    return repr(value) == 'Sentinel.UNSET'


def _template_value_for_param(param: object) -> object:
    """Internal helper for template value for param."""
    import click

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


def _template_values_from_command(command: object, *, ignore_keys: Iterable[str]) -> Dict[str, Any]:
    """Internal helper for template values from command."""
    import click

    ignored = set(ignore_keys)
    values: Dict[str, Any] = {}
    for param in getattr(command, 'params', []):
        if not isinstance(param, click.Option):
            continue
        name = getattr(param, 'name', None)
        if not name or name in ignored:
            continue
        values[name] = _safe_json(_template_value_for_param(param))
    return values


def _option_names_from_command(command: object, *, ignore_keys: Iterable[str]) -> List[str]:
    """Internal helper for option names from command."""
    import click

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
