"""Shared config helpers for repo scripts."""

# ============================================================================
# Imports
# ============================================================================

import json
import os
import re
from pathlib import Path
from typing import Any
from typing import Dict
from typing import Iterable
from typing import Optional
from typing import Sequence

from scripts._shared._cli import CLIError
from scripts._shared._logging import configure_logging
from scripts._shared._script_utils import repo_root
from scripts._shared._text_io import read_text
from scripts._shared._toml import load_toml
from scripts._shared._typer import typer

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'CONFIG_OPTION',
    'CONFIG_SECTION_OPTION',
    'LOG_JSON_OPTION',
    'apply_cli_options',
    'apply_config',
    'env_prefix_for_path',
]

# ============================================================================
# Config
# ============================================================================

try:
    from click.core import ParameterSource
except ImportError:  # pragma: no cover - click fallback
    ParameterSource = None  # type: ignore

# ============================================================================
# CLI
# ============================================================================

CONFIG_OPTION = typer.Option(None, '--config', help='Config file path (TOML/JSON).')

CONFIG_SECTION_OPTION = typer.Option(
    None, '--config-section', help='Config section or JSON key path.'
)

LOG_JSON_OPTION = typer.Option(False, '--log-json', help='Emit JSON logs.')

# ============================================================================
# Public API
# ============================================================================


def env_prefix_for_path(path: Path) -> str:
    stem = path.stem
    slug = re.sub(r'[^A-Za-z0-9]+', '_', stem).strip('_').upper()
    return 'DI_EFFECT_' + (slug or 'SCRIPT') + '_'


def apply_config(
    ctx,
    args,
    *,
    config_path: Optional[str],
    config_section: Optional[str],
    env_prefix: Optional[str] = None,
    script_path: Optional[Path] = None,
    ignore: Optional[Iterable[str]] = None,
) -> Dict[str, str]:
    values = vars(args)
    ignored = set(ignore or ())
    keys = [key for key in values if key not in ignored]
    explicit = _explicit_params(ctx, keys)

    config_values: Dict[str, Any] = {}
    if config_path:
        config_file = _resolve_config_path(config_path)
        config_values = _load_config_file(config_file, section=config_section)

    if env_prefix is None and script_path is not None:
        env_prefix = env_prefix_for_path(script_path)
    env_values: Dict[str, Any] = {}
    if env_prefix:
        env_values = _env_overrides(env_prefix, keys)

    applied: Dict[str, str] = {}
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


def apply_cli_options(
    ctx,
    args,
    *,
    config_path: Optional[str],
    config_section: Optional[str],
    log_json: bool,
    env_prefix: Optional[str] = None,
    script_path: Optional[Path] = None,
    ignore: Optional[Iterable[str]] = None,
) -> Dict[str, str]:
    configure_logging(log_json)
    return apply_config(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        env_prefix=env_prefix,
        script_path=script_path,
        ignore=ignore,
    )


# ============================================================================
# Helpers
# ============================================================================


def _truthy(value: str) -> bool:
    """Return truthy."""
    return value.strip().lower() in ('1', 'true', 'yes', 'on')


def _parse_env_value(raw: str) -> Any:
    """Parse env value."""
    if raw is None:
        return None
    stripped = raw.strip()
    if not stripped:
        return ''
    if _truthy(stripped):
        return True
    if stripped.lower() in ('0', 'false', 'no', 'off'):
        return False
    try:
        return json.loads(stripped)
    except (TypeError, ValueError):
        return stripped


def _resolve_config_section(data: Any, section: Optional[str]) -> Dict[str, Any]:
    """Resolve config section."""
    if not section:
        if isinstance(data, dict):
            return data
        raise CLIError('Config file must contain a mapping at the top level.', exit_code=2)
    current: Any = data
    for part in section.split('.'):
        if not isinstance(current, dict) or part not in current:
            raise CLIError(f'Config section not found: {section}', exit_code=2)
        current = current[part]
    if not isinstance(current, dict):
        raise CLIError(f'Config section {section!r} must be a mapping.', exit_code=2)
    return current


def _load_config_file(path: Path, *, section: Optional[str]) -> Dict[str, Any]:
    """Load config file."""
    suffix = path.suffix.lower()
    if suffix in ('.toml', '.tml'):
        try:
            data = load_toml(path)
        except OSError as exc:
            raise CLIError(f'Failed to read config file: {path}', exit_code=2) from exc
    elif suffix in ('.json',):
        try:
            content = read_text(path, encoding='utf-8-sig')
        except OSError as exc:
            raise CLIError(f'Failed to read config file: {path}', exit_code=2) from exc
        try:
            data = json.loads(content)
        except json.JSONDecodeError as exc:
            raise CLIError(f'Invalid JSON in config file: {path}', exit_code=2) from exc
    else:
        raise CLIError('Config file must be .toml or .json', exit_code=2)
    return _resolve_config_section(data, section)


def _resolve_config_path(raw: str) -> Path:
    """Resolve config path."""
    path = Path(raw).expanduser()
    if path.is_absolute():
        return path
    return (repo_root() / path).resolve()


def _explicit_params(ctx, keys: Iterable[str]) -> set:
    """Return explicit params."""
    explicit = set()
    if ctx is None or ParameterSource is None:
        return explicit
    get_source = getattr(ctx, 'get_parameter_source', None)
    if get_source is None:
        return explicit
    for key in keys:
        source = get_source(key)
        if source is None:
            continue
        if source != ParameterSource.DEFAULT:
            explicit.add(key)
    return explicit


def _env_overrides(prefix: str, keys: Sequence[str]) -> Dict[str, Any]:
    """Read env overrides."""
    values: Dict[str, Any] = {}
    for key in keys:
        env_key = prefix + key.upper()
        if env_key in os.environ:
            values[key] = _parse_env_value(os.environ.get(env_key, ''))
    return values
