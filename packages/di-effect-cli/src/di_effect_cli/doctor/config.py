"""Doctor config resolution.

Responsibility: Normalize config sources and render doctor config exports.
Usage: Use to load, format, and emit config views for doctor.
Boundary: Does not validate project-specific semantics.
"""

# ============================================================================
# Imports
# ============================================================================

import json
import os
import re
from pathlib import Path
from typing import Any
from typing import Dict
from typing import List
from typing import Optional

from di_effect_cli.cli import require_typer
from di_effect_cli.cli import rich_print
from di_effect_cli.doctor.models import ConfigValue
from di_effect_cli.doctor.serializers import emit_json
from di_effect_cli.doctor.serializers import format_value
from di_effect_cli.doctor.serializers import safe_json
from di_effect_compat.toml import tomllib

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'collect_env_keys',
    'env_overrides',
    'env_prefix_from_script',
    'load_config_file',
    'merge_keys',
    'parse_overrides',
    'render_config',
    'render_config_template',
    'render_export_config',
    'resolve_values',
]

# ============================================================================
# Public API
# ============================================================================


def env_prefix_from_script(script: Optional[str]) -> Optional[str]:
    """Derive the config env prefix from a script path.

    Args:
        script: Script path used to infer a prefix.

    Returns:
        The derived env prefix, or None when unavailable.
    """
    return _env_prefix_from_script(script)


def render_config_template(
    values: Dict[str, Any],
    *,
    prefix: str,
    config_section: Optional[str],
    template_format: str,
    script_path: Optional[Path] = None,
) -> str:
    """Render a config template payload.

    Args:
        values: Config values to include.
        prefix: Environment prefix for template metadata.
        config_section: Optional config section to target.
        template_format: Output format (toml or json).
        script_path: Optional script path for template metadata.

    Returns:
        Rendered template payload.
    """
    return _render_config_template(
        values,
        prefix=prefix,
        config_section=config_section,
        template_format=template_format,
        script_path=script_path,
    )


def render_export_config(
    values: Dict[str, Any],
    *,
    config_section: Optional[str],
    export_format: str,
) -> str:
    """Render exported config values.

    Args:
        values: Resolved config values.
        config_section: Optional config section to target.
        export_format: Output format (toml or json).

    Returns:
        Rendered export payload.
    """
    return _render_export_config(
        values,
        config_section=config_section,
        export_format=export_format,
    )


def load_config_file(path: Optional[str], *, section: Optional[str]) -> Dict[str, Any]:
    """Load config values from a file.

    Args:
        path: Config file path.
        section: Optional config section to extract.

    Returns:
        Parsed config values.
    """
    return _load_config_file(path, section=section)


def parse_overrides(values: Optional[List[str]]) -> Dict[str, Any]:
    """Parse CLI overrides into a mapping.

    Args:
        values: List of key=value overrides.

    Returns:
        Parsed overrides mapping.
    """
    return _parse_overrides(values)


def collect_env_keys(prefix: str) -> List[str]:
    """Collect config keys from the environment.

    Args:
        prefix: Environment variable prefix to scan.

    Returns:
        List of discovered config keys.
    """
    return _collect_env_keys(prefix)


def merge_keys(
    requested_keys: List[str],
    env_keys: List[str],
    config_values: Dict[str, Any],
    cli_overrides: Dict[str, Any],
) -> List[str]:
    """Merge requested keys with discovered config sources.

    Args:
        requested_keys: Keys requested explicitly.
        env_keys: Keys discovered from the environment.
        config_values: Values from config files.
        cli_overrides: Values provided via CLI overrides.

    Returns:
        Sorted list of merged keys.
    """
    return _merge_keys(requested_keys, env_keys, config_values, cli_overrides)


def env_overrides(prefix: str, keys: List[str]) -> Dict[str, Any]:
    """Collect environment overrides for keys.

    Args:
        prefix: Environment variable prefix to scan.
        keys: Keys to resolve from the environment.

    Returns:
        Environment override mapping.
    """
    return _env_overrides(prefix, keys)


def resolve_values(
    keys: List[str],
    overrides: Dict[str, Any],
    env_values: Dict[str, Any],
    config_values: Dict[str, Any],
) -> List[ConfigValue]:
    """Resolve config values in precedence order.

    Args:
        keys: Keys to resolve.
        overrides: CLI overrides mapping.
        env_values: Environment overrides mapping.
        config_values: Config file values mapping.

    Returns:
        Ordered list of resolved config values.
    """
    return _resolve_values(keys, overrides, env_values, config_values)


def render_config(
    resolved: List[ConfigValue],
    *,
    prefix: str,
    config_path: Optional[str],
    config_section: Optional[str],
    json_output: bool,
) -> None:
    """Render resolved config values for CLI output.

    Args:
        resolved: Resolved config values.
        prefix: Environment variable prefix.
        config_path: Config file path used in resolution.
        config_section: Config section used in resolution.
        json_output: Whether to emit JSON output.
    """
    _render_config(
        resolved,
        prefix=prefix,
        config_path=config_path,
        config_section=config_section,
        json_output=json_output,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _set_nested_section(payload: Dict[str, Any], section: str, values: Dict[str, Any]) -> None:
    """Return set nested section."""
    current: Dict[str, Any] = payload
    parts = [part for part in section.split('.') if part]
    if not parts:
        current.update(values)
        return
    for part in parts[:-1]:
        existing = current.get(part)
        if not isinstance(existing, dict):
            current[part] = {}
        current = current[part]
    current[parts[-1]] = values


def _format_toml_value(value: object) -> str:
    """Format TOML value."""
    if value is None:
        return '""'
    if isinstance(value, bool):
        return 'true' if value else 'false'
    if isinstance(value, (int, float)):
        return str(value)
    if isinstance(value, (list, tuple)):
        return json.dumps([safe_json(item) for item in value], ensure_ascii=True)
    return json.dumps(str(value), ensure_ascii=True)


def _render_config_template(
    values: Dict[str, Any],
    *,
    prefix: str,
    config_section: Optional[str],
    template_format: str,
    script_path: Optional[Path] = None,
) -> str:
    """Render config template."""
    keys = sorted(values.keys())
    env_map = {key: prefix + key.upper() for key in keys}
    if template_format == 'json':
        payload: Dict[str, Any] = {'_meta': {'env_prefix': prefix, 'env_map': env_map}}
        section_values = {key: safe_json(values[key]) for key in keys}
        if config_section:
            _set_nested_section(payload, config_section, section_values)
        else:
            payload.update(section_values)
        return json.dumps(payload, indent=2, sort_keys=True) + '\n'
    lines = [
        '# Config template generated by di-effect doctor config --template',
    ]
    if script_path is not None:
        lines.append('# Script: {0}'.format(script_path))
    lines.append('# Env prefix: {0}'.format(prefix))
    if keys:
        lines.append('# Env mapping:')
        for key in keys:
            lines.append('#   {0} -> {1}'.format(key, env_map[key]))
    if config_section:
        lines.append('[{0}]'.format(config_section))
    for key in keys:
        lines.append('{0} = {1}'.format(key, _format_toml_value(values[key])))
    return '\n'.join(lines) + '\n'


def _render_export_config(
    values: Dict[str, Any],
    *,
    config_section: Optional[str],
    export_format: str,
) -> str:
    """Render export config."""
    if export_format == 'json':
        payload: Dict[str, Any] = {}
        if config_section:
            _set_nested_section(payload, config_section, values)
        else:
            payload.update(values)
        return json.dumps(payload, indent=2, sort_keys=True) + '\n'
    lines: List[str] = []
    if config_section:
        lines.append('[{0}]'.format(config_section))
    for key in sorted(values.keys()):
        lines.append('{0} = {1}'.format(key, _format_toml_value(values[key])))
    return '\n'.join(lines) + '\n'


def _truthy(value: str) -> bool:
    """Return truthy."""
    return value.strip().lower() in ('1', 'true', 'yes', 'on')


def _parse_env_value(raw: Optional[str]) -> Any:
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


def _env_prefix_from_script(script: Optional[str]) -> Optional[str]:
    """Read env prefix from script."""
    if not script:
        return None
    stem = Path(script).stem
    slug = re.sub(r'[^A-Za-z0-9]+', '_', stem).strip('_').upper()
    return 'DI_EFFECT_' + (slug or 'SCRIPT') + '_'


def _collect_env_keys(prefix: str) -> List[str]:
    """Build collect env keys."""
    keys: List[str] = []
    for env_key in os.environ:
        if env_key.startswith(prefix):
            suffix = env_key[len(prefix) :]
            if suffix:
                keys.append(suffix.lower())
    return keys


def _merge_keys(
    requested: List[str],
    env_keys: List[str],
    config_values: Dict[str, Any],
    cli_overrides: Dict[str, Any],
) -> List[str]:
    """Merge keys."""
    if requested:
        return requested
    merged = set(env_keys)
    merged.update(config_values.keys())
    merged.update(cli_overrides.keys())
    return sorted(merged)


def _parse_overrides(values: Optional[List[str]]) -> Dict[str, Any]:
    """Parse overrides."""
    overrides: Dict[str, Any] = {}
    if not values:
        return overrides
    typer = require_typer('doctor')
    for raw in values:
        if '=' not in raw:
            raise typer.BadParameter(f'Invalid --set value: {raw}')
        key, value = raw.split('=', 1)
        key = key.strip()
        if not key:
            raise typer.BadParameter(f'Invalid --set value: {raw}')
        overrides[key] = _parse_env_value(value)
    return overrides


def _env_overrides(prefix: str, keys: List[str]) -> Dict[str, Any]:
    """Read env overrides."""
    values: Dict[str, Any] = {}
    for key in keys:
        env_key = prefix + key.upper()
        if env_key in os.environ:
            values[key] = _parse_env_value(os.environ.get(env_key, ''))
    return values


def _resolve_config_section(data: Any, section: Optional[str]) -> Dict[str, Any]:
    """Resolve config section."""
    if not section:
        if isinstance(data, dict):
            return data
        raise TypeError('Config file must contain a mapping at the top level.')
    current: Any = data
    for part in section.split('.'):
        if not isinstance(current, dict) or part not in current:
            raise ValueError(f'Config section not found: {section}')
        current = current[part]
    if not isinstance(current, dict):
        raise TypeError(f'Config section {section!r} must be a mapping.')
    return current


def _load_config_file(path: Optional[str], *, section: Optional[str]) -> Dict[str, Any]:
    """Load config file."""
    if not path:
        return {}
    config_path = Path(path).expanduser()
    try:
        content = config_path.read_text(encoding='utf-8-sig')
    except OSError as exc:
        raise ValueError(f'Failed to read config file: {config_path}') from exc
    suffix = config_path.suffix.lower()
    if suffix in ('.toml', '.tml'):
        try:
            data = tomllib.loads(content)
        except (TypeError, ValueError) as exc:
            raise ValueError(f'Invalid TOML in config file: {config_path}') from exc
    elif suffix in ('.json',):
        try:
            data = json.loads(content)
        except json.JSONDecodeError as exc:
            raise ValueError(f'Invalid JSON in config file: {config_path}') from exc
    else:
        raise ValueError('Config file must be .toml or .json')
    return _resolve_config_section(data, section)


def _resolve_values(
    keys: List[str],
    overrides: Dict[str, Any],
    env_values: Dict[str, Any],
    config_values: Dict[str, Any],
) -> List[ConfigValue]:
    """Resolve values."""
    resolved: List[ConfigValue] = []
    for key in keys:
        if key in overrides:
            resolved.append(ConfigValue(key, overrides[key], 'cli'))
            continue
        if key in env_values:
            resolved.append(ConfigValue(key, env_values[key], 'env'))
            continue
        if key in config_values:
            resolved.append(ConfigValue(key, config_values[key], 'file'))
            continue
        resolved.append(ConfigValue(key, None, 'default'))
    return resolved


def _render_config(
    resolved: List[ConfigValue],
    *,
    prefix: str,
    config_path: Optional[str],
    config_section: Optional[str],
    json_output: bool,
) -> None:
    """Render config."""
    if json_output:
        payload = {
            'precedence': ['cli', 'env', 'file', 'default'],
            'env_prefix': prefix,
            'config_path': config_path,
            'config_section': config_section,
            'values': {item.key: item.to_dict() for item in resolved},
        }
        emit_json(payload)
        return
    rich_print('Config precedence: CLI > env > file > default')
    rich_print('Env prefix: {0}'.format(prefix))
    if config_path:
        rich_print('Config file: {0}'.format(config_path))
    if config_section:
        rich_print('Config section: {0}'.format(config_section))
    if not resolved:
        rich_print('No keys discovered.')
        return
    for item in resolved:
        value = format_value(item.value)
        rich_print('{0}={1} ({2})'.format(item.key, value, item.source))
