"""Doctor plugin inspection.

Responsibility: Inspect plugin entrypoints and manifests for diagnostics.
Usage: Use to enumerate and validate doctor plugins.
Boundary: Does not execute plugin code beyond inspection.
"""

# ============================================================================
# Imports
# ============================================================================

import hashlib
import importlib.util
import json
import os
import sys
from pathlib import Path
from typing import Any
from typing import Callable
from typing import Iterable
from typing import List
from typing import Optional
from typing import Tuple
from typing import cast

from di_effect_cli.console import rich_print
from di_effect_cli.doctor.constants import EVIDENCE_DIR_ENV
from di_effect_cli.doctor.constants import PLUGIN_GROUP
from di_effect_cli.doctor.constants import PLUGIN_SNAPSHOT_NAME
from di_effect_cli.doctor.constants import RESERVED_COMMANDS
from di_effect_cli.doctor.models import PluginInfo
from di_effect_cli.doctor.serializers import write_json
from di_effect_compat.metadata import entry_points
from di_effect_core.config.env import get_env_raw
from di_effect_core.hooks.plugins import manifest_payload
from di_effect_core.hooks.plugins import validate_manifest_payload
from di_effect_core.optional.core import require_callable
from di_effect_tooling.cli.presentation import render_report_payload
from di_effect_tooling.cli.presentation import section_payload
from di_effect_tooling.repo.paths.cache import cache_file_path
from di_effect_tooling.repo.paths.directories import (
    resolve_evidence_dir as resolve_repo_evidence_dir,
)

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'compute_plugins_fingerprint',
    'inspect_plugins',
    'plugins_cache_hit',
    'register_plugins',
    'resolve_plugins_cache_context',
    'update_plugins_cache',
    'write_plugin_snapshot',
]

# ============================================================================
# Types and Constants
# ============================================================================

PLUGIN_CACHE_ENV = 'DI_EFFECT_CLI_PLUGINS_CACHE'
PLUGIN_CACHE_PATH_ENV = 'DI_EFFECT_CLI_PLUGINS_CACHE_PATH'
PLUGIN_CACHE_VERSION = 1
DEFAULT_PLUGIN_CACHE_PATH = cache_file_path('cli_plugins.json')

# ============================================================================
# Public API
# ============================================================================


def inspect_plugins(
    typer: Any,
    *,
    reserved: Optional[Iterable[str]] = None,
) -> List[PluginInfo]:
    """Inspect plugin entry points for status and manifests.

    Args:
        typer (Any): Typer module reference.
        reserved (Optional[Iterable[str]]): Optional set of reserved command names.

    Returns:
        List[PluginInfo]: Plugin inspection results.
    """
    return _inspect_plugins(typer, reserved=reserved)


def write_plugin_snapshot(payload: List[dict]) -> None:
    """Write plugin inspection payload to the evidence directory.

    Args:
        payload (List[dict]): Serialized plugin inspection payload.
    """
    _write_plugin_snapshot(payload)


def register_plugins(app: Any, typer: Any) -> None:
    """Register discovered plugins with the CLI app.

    Args:
        app (Any): Typer application to register plugins on.
        typer (Any): Typer module reference.
    """
    _register_plugins(app, typer)


def resolve_plugins_cache_context() -> Optional[dict]:
    """Return plugin cache context when enabled.

    Returns:
        Optional[dict]: Cache context payload with path and entries, or None.
    """
    if not _resolve_plugin_cache_enabled():
        return None
    cache_path = _resolve_plugin_cache_path()
    entries = _load_plugin_cache(cache_path)
    return {'path': cache_path, 'entries': entries}


def compute_plugins_fingerprint() -> Optional[str]:
    """Return plugins fingerprint for caching.

    Returns:
        Optional[str]: Fingerprint string for the current plugin set.
    """
    tokens = ['version:{0}'.format(PLUGIN_CACHE_VERSION)]
    entry_tokens = [_entrypoint_token(ep) for ep in _iter_entry_points(PLUGIN_GROUP)]
    tokens.extend(sorted(entry_tokens))
    return hashlib.sha256('\n'.join(tokens).encode('utf-8')).hexdigest()


def plugins_cache_hit(cache_ctx: Optional[dict], fingerprint: Optional[str]) -> Optional[dict]:
    """Return cached entry when fingerprint matches and ok.

    Args:
        cache_ctx (Optional[dict]): Cache context dictionary (or None when cache is disabled).
        fingerprint (Optional[str]): Expected fingerprint to match.

    Returns:
        Optional[dict]: Cached entry when a valid hit is found.
    """
    if not cache_ctx or not fingerprint:
        return None
    entries = cache_ctx.get('entries')
    if not isinstance(entries, dict):
        return None
    cached = entries.get(_cache_key())
    if isinstance(cached, dict) and cached.get('fingerprint') == fingerprint and cached.get('ok'):
        return cached
    return None


def update_plugins_cache(cache_ctx: Optional[dict], fingerprint: Optional[str], ok: bool) -> None:
    """Update plugin cache entry.

    Args:
        cache_ctx (Optional[dict]): Cache context dictionary (or None when cache is disabled).
        fingerprint (Optional[str]): Fingerprint for the current plugin set.
        ok (bool): Whether the inspection succeeded.
    """
    if not cache_ctx or not fingerprint:
        return
    cache_ctx['entries'][_cache_key()] = {'fingerprint': fingerprint, 'ok': ok}
    _save_plugin_cache(cache_ctx['path'], cache_ctx['entries'])


# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_plugin_cache_enabled() -> bool:
    raw = os.environ.get(PLUGIN_CACHE_ENV)
    if raw is None:
        return False
    return raw.strip().lower() in {'1', 'true', 'yes', 'y', 'on'}


def _resolve_plugin_cache_path() -> Path:
    raw = os.environ.get(PLUGIN_CACHE_PATH_ENV)
    if raw:
        return Path(raw).expanduser().resolve()
    return (Path.cwd() / DEFAULT_PLUGIN_CACHE_PATH).resolve()


def _cache_key() -> str:
    return 'cli_plugins'


def _load_plugin_cache(path: Path) -> dict:
    try:
        content = path.read_text(encoding='utf-8')
    except OSError:
        return {}
    try:
        payload = json.loads(content)
    except json.JSONDecodeError:
        return {}
    if payload.get('version') != PLUGIN_CACHE_VERSION:
        return {}
    entries = payload.get('entries', {})
    return entries if isinstance(entries, dict) else {}


def _save_plugin_cache(path: Path, entries: dict) -> None:
    payload = {'version': PLUGIN_CACHE_VERSION, 'entries': entries}
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        write_json(path, payload)
    except OSError:
        return


def _entrypoint_token(ep: object) -> str:
    name = getattr(ep, 'name', None) or 'unknown'
    value, dist_name, dist_version = _entrypoint_details(ep)
    module = None
    if value:
        module = value.split(':', 1)[0]
    module = module or getattr(ep, 'module', None)
    origin_token = _entrypoint_origin_token(module)
    token = '{0}:{1}:{2}:{3}'.format(name, value or '', dist_name or '', dist_version or '')
    if origin_token:
        token = '{0}:{1}'.format(token, origin_token)
    return token


def _entrypoint_origin_token(module: Optional[str]) -> Optional[str]:
    if not module:
        return None
    try:
        spec = importlib.util.find_spec(module)
    except (ImportError, ValueError):
        return None
    if spec is None or not spec.origin:
        return None
    try:
        stat = Path(spec.origin).stat()
    except OSError:
        return None
    return '{0}:{1}:{2}'.format(spec.origin, stat.st_mtime_ns, stat.st_size)


def _iter_entry_points(group: str) -> Iterable[object]:
    """Return entry points for the configured plugin group.

    Args:
        group (str): Entry-point group name to inspect.

    Returns:
        Iterable[object]: Entry-point objects for the requested group.
    """
    try:
        eps = cast(Any, entry_points())
    except (AttributeError, TypeError, ValueError):
        return []
    select = getattr(eps, 'select', None)
    select_fn = _optional_callable(select, message='entry_points.select')
    if select_fn is not None:
        try:
            return list(select_fn(group=group))
        except (AttributeError, TypeError, ValueError):
            return []
    if isinstance(eps, dict):
        return list(eps.get(group, []))
    try:
        return [ep for ep in eps if getattr(ep, 'group', None) == group]
    except TypeError:
        return []


def _entrypoint_details(ep: object) -> Tuple[Optional[str], Optional[str], Optional[str]]:
    """Return value and distribution details for an entry point.

    Args:
        ep (object): Entry-point object to inspect.

    Returns:
        Tuple[Optional[str], Optional[str], Optional[str]]: Entry-point value,
            distribution name, and distribution version.
    """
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
    """Resolve a plugin manifest payload when available.

    Args:
        plugin (Optional[object]): Loaded plugin object or factory result.

    Returns:
        Optional[dict]: Normalized manifest payload, or None when unavailable.
    """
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


def _coerce_plugin(plugin: object, typer: Any) -> Optional[object]:
    """Coerce a loaded object into a Typer application.

    Args:
        plugin (object): Loaded plugin object or plugin factory.
        typer (Any): Typer module reference used for instance checks.

    Returns:
        Optional[object]: Typer application instance, or None when coercion fails.
    """
    if isinstance(plugin, typer.Typer):
        plugin_object: object = plugin
        return plugin_object
    plugin_factory = _optional_callable(plugin, message='plugin factory')
    if plugin_factory is not None:
        try:
            candidate = plugin_factory()
        except (AttributeError, RuntimeError, TypeError, ValueError):
            return None
        if isinstance(candidate, typer.Typer):
            candidate_object: object = candidate
            return candidate_object
    return None


def _optional_callable(
    value: Any,
    *,
    message: str,
) -> Optional[Callable[..., Any]]:
    """Return a callable object for optional call paths.

    Args:
        value (Any): Candidate object to validate as callable.
        message (str): Error context for callable validation.

    Returns:
        Optional[Callable[..., Any]]: Callable object, or None when unavailable.
    """
    if value is None:
        return None
    try:
        return require_callable(value, message=message)
    except AttributeError:
        return None


def _resolve_evidence_dir() -> Optional[Path]:
    """Resolve the evidence directory for plugin snapshots.

    Returns:
        Optional[Path]: Evidence directory path, or None when unavailable.
    """
    env_dir = get_env_raw(EVIDENCE_DIR_ENV)
    if env_dir:
        return Path(env_dir).expanduser()
    cwd = Path.cwd()
    evidence_dir = resolve_repo_evidence_dir(cwd)
    if evidence_dir.parent.exists():
        return evidence_dir
    return None


def _write_plugin_snapshot(payload: List[dict]) -> None:
    """Write the plugin snapshot payload to disk.

    Args:
        payload (List[dict]): Serialized plugin inspection payload.
    """
    evidence_dir = _resolve_evidence_dir()
    if evidence_dir is None:
        return
    try:
        evidence_dir.mkdir(parents=True, exist_ok=True)
        snapshot_path = evidence_dir / PLUGIN_SNAPSHOT_NAME
        write_json(snapshot_path, {'plugins': payload})
    except OSError:
        return


def _inspect_plugins(
    typer: Any,
    *,
    reserved: Optional[Iterable[str]] = None,
) -> List[PluginInfo]:
    """Inspect plugins and return detailed status models.

    Args:
        typer (Any): Typer module reference.
        reserved (Optional[Iterable[str]]): Reserved command names.

    Returns:
        List[PluginInfo]: Plugin inspection results.
    """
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
        loader = getattr(ep, 'load', None)
        loader_fn = _optional_callable(loader, message='entry point load')
        if loader_fn is None:
            plugins.append(
                PluginInfo(
                    name,
                    'invalid',
                    message='entry point does not provide a callable load()',
                    entrypoint=entrypoint,
                    distribution=dist_name,
                    version=dist_version,
                )
            )
            continue
        try:
            loaded = loader_fn()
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


def _register_plugins(app: Any, typer: Any) -> None:
    """Register inspected plugins on the root Typer application.

    Args:
        app (Any): Root Typer application.
        typer (Any): Typer module reference.
    """
    infos = _inspect_plugins(typer, reserved=RESERVED_COMMANDS)
    warnings = []
    for info in infos:
        if info.status == 'loaded' and info.app is not None:
            app.add_typer(info.app, name=info.name)
            if info.manifest_errors:
                warnings.append((info.name, 'manifest invalid'))
            continue
        message = info.message or info.status
        warnings.append((info.name, message))
    if warnings:
        rich_print(_render_plugin_registration_warnings(warnings), file=sys.stderr)


def _render_plugin_registration_warnings(warnings: List[Tuple[str, str]]) -> str:
    """Render plugin registration warnings for stderr output.

    Args:
        warnings (List[Tuple[str, str]]): Plugin name and warning message pairs.

    Returns:
        str: Rendered report text written to stderr by the caller.
    """
    return render_report_payload(
        'Plugin Registration Warnings',
        [
            section_payload(
                'Summary',
                rows=[('Warnings', len(warnings))],
            ),
            section_payload(
                'Plugins',
                bullets=['{0}: {1}'.format(name, message) for name, message in warnings],
            ),
        ],
    )
