"""Doctor config resolution.

Responsibility: Normalize config sources and render doctor config exports.
Usage: Use to load, format, and emit config views for doctor.
Boundary: Does not validate project-specific semantics.
"""

# ============================================================================
# Imports
# ============================================================================

import json
from pathlib import Path
from typing import Any
from typing import Dict
from typing import List
from typing import Optional

from di_effect_cli.console import rich_print
from di_effect_cli.doctor.models import ConfigValue
from di_effect_cli.doctor.serializers import emit_json
from di_effect_cli.doctor.serializers import format_value
from di_effect_cli.doctor.serializers import json_line
from di_effect_cli.doctor.serializers import safe_json
from di_effect_tooling.cli.presentation import render_report_payload
from di_effect_tooling.cli.presentation import section_payload
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.config.env import parse_env_value

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'format_toml_value',
    'merge_keys',
    'parse_overrides',
    'render_config',
    'render_config_template',
    'render_export_config',
    'resolve_values',
    'set_nested_section',
]

# ============================================================================
# Public API
# ============================================================================


def parse_overrides(values: Optional[List[str]]) -> Dict[str, Any]:
    """Parse CLI overrides into a mapping.

    Args:
        values (Optional[List[str]]): List of key=value overrides.

    Returns:
        Dict[str, Any]: Parsed overrides mapping.

    Raises:
        typer.BadParameter: When an override is not in key=value form.
    """
    overrides: Dict[str, Any] = {}
    if not values:
        return overrides
    for raw in values:
        if '=' not in raw:
            raise typer.BadParameter(f'Invalid --set value: {raw}')
        key, value = raw.split('=', 1)
        key = key.strip()
        if not key:
            raise typer.BadParameter(f'Invalid --set value: {raw}')
        overrides[key] = parse_env_value(value)
    return overrides


def merge_keys(
    requested_keys: List[str],
    env_keys: List[str],
    config_values: Dict[str, Any],
    cli_overrides: Dict[str, Any],
) -> List[str]:
    """Merge requested keys with discovered config sources.

    Args:
        requested_keys (List[str]): Keys requested explicitly.
        env_keys (List[str]): Keys discovered from the environment.
        config_values (Dict[str, Any]): Values from config files.
        cli_overrides (Dict[str, Any]): Values provided via CLI overrides.

    Returns:
        List[str]: Sorted list of merged keys.
    """
    if requested_keys:
        return requested_keys
    merged = set(env_keys)
    merged.update(config_values.keys())
    merged.update(cli_overrides.keys())
    return sorted(merged)


def resolve_values(
    keys: List[str],
    overrides: Dict[str, Any],
    env_values: Dict[str, Any],
    config_values: Dict[str, Any],
) -> List[ConfigValue]:
    """Resolve config values in precedence order.

    Args:
        keys (List[str]): Keys to resolve.
        overrides (Dict[str, Any]): CLI overrides mapping.
        env_values (Dict[str, Any]): Environment overrides mapping.
        config_values (Dict[str, Any]): Config file values mapping.

    Returns:
        List[ConfigValue]: Ordered list of resolved config values.
    """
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


def format_toml_value(value: object) -> str:
    """Format a TOML value for template and export output.

    Args:
        value (object): Value to format for TOML output.

    Returns:
        str: TOML-safe representation.
    """
    if value is None:
        return '""'
    if isinstance(value, bool):
        return 'true' if value else 'false'
    if isinstance(value, (int, float)):
        return str(value)
    if isinstance(value, (list, tuple)):
        return json.dumps([safe_json(item) for item in value], ensure_ascii=True)
    return json.dumps(str(value), ensure_ascii=True)


def set_nested_section(payload: Dict[str, Any], section: str, values: Dict[str, Any]) -> None:
    """Set nested config section values into a payload mapping.

    Args:
        payload (Dict[str, Any]): Target mapping to update.
        section (str): Dot-delimited section path.
        values (Dict[str, Any]): Values to insert into the section.
    """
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
        values (Dict[str, Any]): Config values to include.
        prefix (str): Environment prefix for template metadata.
        config_section (Optional[str]): Optional config section to target.
        template_format (str): Output format (toml or json).
        script_path (Optional[Path]): Optional script path for template metadata.

    Returns:
        str: Rendered template payload.
    """
    keys = sorted(values.keys())
    env_map = {key: prefix + key.upper() for key in keys}
    if template_format == 'json':
        payload: Dict[str, Any] = {'_meta': {'env_prefix': prefix, 'env_map': env_map}}
        section_values = {key: safe_json(values[key]) for key in keys}
        if config_section:
            set_nested_section(payload, config_section, section_values)
        else:
            payload.update(section_values)
        return json_line(payload)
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
        lines.append('{0} = {1}'.format(key, format_toml_value(values[key])))
    return '\n'.join(lines) + '\n'


def render_export_config(
    values: Dict[str, Any],
    *,
    config_section: Optional[str],
    export_format: str,
) -> str:
    """Render exported config values.

    Args:
        values (Dict[str, Any]): Resolved config values.
        config_section (Optional[str]): Optional config section to target.
        export_format (str): Output format (toml or json).

    Returns:
        str: Rendered export payload.
    """
    if export_format == 'json':
        payload: Dict[str, Any] = {}
        if config_section:
            set_nested_section(payload, config_section, values)
        else:
            payload.update(values)
        return json_line(payload)
    lines: List[str] = []
    if config_section:
        lines.append('[{0}]'.format(config_section))
    for key in sorted(values.keys()):
        lines.append('{0} = {1}'.format(key, format_toml_value(values[key])))
    return '\n'.join(lines) + '\n'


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
        resolved (List[ConfigValue]): Resolved config values.
        prefix (str): Environment variable prefix.
        config_path (Optional[str]): Config file path used in resolution.
        config_section (Optional[str]): Config section used in resolution.
        json_output (bool): Whether to emit JSON output.
    """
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
    sections = [
        section_payload(
            'Context',
            rows=[
                ('Precedence', 'cli -> env -> file -> default'),
                ('Env prefix', prefix),
                ('Config file', config_path or '-'),
                ('Config section', config_section or '-'),
            ],
        )
    ]
    if not resolved:
        sections.append(section_payload('Values', body=['No keys discovered.']))
        rich_print(render_report_payload('Config Resolution', sections))
        return
    sections.append(
        section_payload(
            'Values',
            rows=[
                (
                    item.key,
                    '{0} ({1})'.format(format_value(item.value), item.source),
                )
                for item in resolved
            ],
        )
    )
    rich_print(render_report_payload('Config Resolution', sections))
