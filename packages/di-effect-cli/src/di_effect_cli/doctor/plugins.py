"""Doctor plugin inspection.

Responsibility: Inspect plugin entrypoints and manifests for diagnostics.
Usage: Use to enumerate and validate doctor plugins.
Boundary: Does not execute plugin code beyond inspection.
"""

# ============================================================================
# Imports
# ============================================================================

import json
import sys
from pathlib import Path
from typing import Any
from typing import Callable
from typing import Iterable
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_cli.cli import rich_print
from di_effect_cli.doctor.constants import EVIDENCE_DIR_ENV
from di_effect_cli.doctor.constants import PLUGIN_GROUP
from di_effect_cli.doctor.constants import PLUGIN_SNAPSHOT_NAME
from di_effect_cli.doctor.constants import RESERVED_COMMANDS
from di_effect_cli.doctor.models import PluginInfo
from di_effect_compat.metadata import entry_points
from di_effect_core.config.env import get_env_raw
from di_effect_core.hooks.plugins import manifest_payload
from di_effect_core.hooks.plugins import validate_manifest_payload
from di_effect_core.optional.core import require_callable

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'inspect_plugins',
    'register_plugins',
    'write_plugin_snapshot',
]

# ============================================================================
# Public API
# ============================================================================


def inspect_plugins(typer, *, reserved: Optional[Iterable[str]] = None) -> List[PluginInfo]:
    """Inspect plugin entry points for status and manifests.

    Args:
        typer: Typer module reference.
        reserved: Optional set of reserved command names.

    Returns:
        A list of plugin inspection results.
    """
    return _inspect_plugins(typer, reserved=reserved)


def write_plugin_snapshot(payload: List[dict]) -> None:
    """Write plugin inspection payload to the evidence directory.

    Args:
        payload: Serialized plugin inspection payload.
    """
    _write_plugin_snapshot(payload)


def register_plugins(app, typer) -> None:
    """Register discovered plugins with the CLI app.

    Args:
        app: Typer application to register plugins on.
        typer: Typer module reference.
    """
    _register_plugins(app, typer)


# ============================================================================
# Private Helpers
# ============================================================================


def _iter_entry_points(group: str) -> Iterable[object]:
    """Return iter entry points."""
    try:
        eps = entry_points()
    except (AttributeError, TypeError, ValueError):
        return []
    select = _optional_callable(getattr(eps, 'select', None), message='entry point selector')
    if select is not None:
        return select(group=group)
    if isinstance(eps, dict):
        return eps.get(group, [])
    try:
        return [ep for ep in eps if getattr(ep, 'group', None) == group]
    except TypeError:
        return []


def _entrypoint_details(ep: object) -> Tuple[Optional[str], Optional[str], Optional[str]]:
    """Return entrypoint details."""
    value = getattr(ep, 'value', None)
    if value is None:
        module = getattr(ep, 'module', None)
        attr = getattr(ep, 'attr', None)
        if module and attr:
            value = '{0}:{1}'.format(module, attr)
        elif module:
            value = module
    dist_name = None
    dist_version = None
    dist = getattr(ep, 'dist', None)
    if dist is not None:
        dist_name = getattr(dist, 'name', None)
        if not dist_name:
            try:
                metadata = dist.metadata
            except (AttributeError, KeyError, OSError, TypeError):
                metadata = None
            if metadata:
                dist_name = metadata.get('Name')
        dist_version = getattr(dist, 'version', None)
    return value, dist_name, dist_version


def _resolve_manifest(plugin: Optional[object]) -> Optional[dict]:
    """Resolve manifest."""
    if plugin is None:
        return None
    manifest_attr = getattr(plugin, 'manifest', None)
    if manifest_attr is None:
        return None
    manifest_fn = _optional_callable(manifest_attr, message='plugin manifest')
    if manifest_fn is not None:
        try:
            manifest = manifest_fn()
        except (AttributeError, RuntimeError, TypeError, ValueError):
            return None
    else:
        manifest = manifest_attr
    return manifest_payload(manifest)


def _coerce_plugin(plugin: object, typer) -> Optional[object]:
    """Coerce plugin."""
    if isinstance(plugin, typer.Typer):
        return plugin
    plugin_factory = _optional_callable(plugin, message='plugin factory')
    if plugin_factory is not None:
        try:
            candidate = plugin_factory()
        except (AttributeError, RuntimeError, TypeError, ValueError):
            return None
        if isinstance(candidate, typer.Typer):
            return candidate
    return None


def _optional_callable(
    value: Any,
    *,
    message: str,
) -> Optional[Callable[..., Any]]:
    """Return a callable or None for optional call paths."""
    if value is None:
        return None
    try:
        return require_callable(value, message=message)
    except AttributeError:
        return None


def _resolve_evidence_dir() -> Optional[Path]:
    """Resolve evidence dir."""
    env_dir = get_env_raw(EVIDENCE_DIR_ENV)
    if env_dir:
        return Path(env_dir).expanduser()
    cwd = Path.cwd()
    var_dir = cwd / 'var'
    if var_dir.exists():
        return var_dir / 'evidence'
    return None


def _write_plugin_snapshot(payload: List[dict]) -> None:
    """Write plugin snapshot."""
    evidence_dir = _resolve_evidence_dir()
    if evidence_dir is None:
        return
    try:
        evidence_dir.mkdir(parents=True, exist_ok=True)
        snapshot_path = evidence_dir / PLUGIN_SNAPSHOT_NAME
        snapshot_path.write_text(
            json.dumps({'plugins': payload}, indent=2, sort_keys=True) + '\n',
            encoding='utf-8',
        )
    except OSError:
        return


def _inspect_plugins(typer, *, reserved: Optional[Iterable[str]] = None) -> List[PluginInfo]:
    """Return inspect plugins."""
    plugins: List[PluginInfo] = []
    reserved_names = set(reserved or ())
    for ep in _iter_entry_points(PLUGIN_GROUP):
        name = getattr(ep, 'name', None) or 'unknown'
        entrypoint, dist_name, dist_version = _entrypoint_details(ep)
        if name in reserved_names:
            plugins.append(
                PluginInfo(
                    name,
                    'reserved',
                    message='name is reserved',
                    entrypoint=entrypoint,
                    distribution=dist_name,
                    version=dist_version,
                )
            )
            continue
        try:
            loaded = ep.load()
        except (AttributeError, ImportError, OSError, RuntimeError, TypeError, ValueError) as exc:
            plugins.append(
                PluginInfo(
                    name,
                    'error',
                    message='failed to load: {0}'.format(exc),
                    entrypoint=entrypoint,
                    distribution=dist_name,
                    version=dist_version,
                )
            )
            continue
        app = _coerce_plugin(loaded, typer)
        if app is None:
            plugins.append(
                PluginInfo(
                    name,
                    'invalid',
                    message='did not return a Typer app',
                    entrypoint=entrypoint,
                    distribution=dist_name,
                    version=dist_version,
                )
            )
            continue
        manifest = _resolve_manifest(loaded)
        manifest_errors = None
        if manifest is not None:
            manifest_errors = validate_manifest_payload(manifest)
        status = 'loaded'
        message = None
        if manifest_errors:
            message = 'manifest invalid'
        plugins.append(
            PluginInfo(
                name,
                status,
                app=app,
                entrypoint=entrypoint,
                distribution=dist_name,
                version=dist_version,
                manifest=manifest,
                manifest_errors=manifest_errors or None,
                message=message,
            )
        )
    return plugins


def _register_plugins(app, typer) -> None:
    """Register plugins."""
    infos = _inspect_plugins(typer, reserved=RESERVED_COMMANDS)
    for info in infos:
        if info.status == 'loaded' and info.app is not None:
            app.add_typer(info.app, name=info.name)
            if info.manifest_errors:
                rich_print(
                    'warning: plugin {0} manifest invalid'.format(info.name),
                    file=sys.stderr,
                )
            continue
        message = info.message or info.status
        rich_print(
            'warning: plugin {0} {1}'.format(info.name, message),
            file=sys.stderr,
        )
