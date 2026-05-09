"""Rendered MCP config contract helpers.

Responsibility: validate the rendered MCP payload shape required by inspector and adjacent gate workflows.
Usage: call ``collect_rendered_contract_issues(...)`` for file-backed payloads or ``validate_rendered_payload(...)`` for in-memory payloads.
Boundary: pure payload validation only; no process execution or profile resolution.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List

from di_effect_stdlib.config.loaders.formats.json.load import load_json_mapping
from di_effect_tooling.runtime.shape import mapping_or_empty

# ============================================================================
# Public API
# ============================================================================


def collect_rendered_contract_issues(path: Path) -> List[str]:
    """Collect rendered MCP payload contract issues from one JSON file path."""
    try:
        payload = load_json_mapping(path)
    except TypeError:
        return ['Rendered MCP config must be a JSON object.']
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        return [f'Unable to parse rendered config {path}: {exc}']
    return validate_rendered_payload(payload)


def validate_rendered_payload(payload: object) -> List[str]:
    """Validate one rendered MCP payload."""
    if not isinstance(payload, dict):
        return ['Rendered MCP config must be a JSON object.']

    payload_map = mapping_or_empty(payload)
    servers = payload_map.get('mcpServers')
    if not isinstance(servers, dict):
        return ['Rendered MCP config is missing object field "mcpServers".']
    server_map = mapping_or_empty(servers)
    if not server_map:
        return ['Rendered MCP config contains no MCP servers.']

    issues: List[str] = []
    for name, raw in sorted(server_map.items()):
        if not isinstance(raw, dict):
            issues.append(f'mcpServers.{name} must be an object.')
            continue
        raw_map = mapping_or_empty(raw)
        command_value = raw_map.get('command')
        url_value = raw_map.get('url')
        has_command = isinstance(command_value, str) and bool(command_value.strip())
        has_url = isinstance(url_value, str) and bool(url_value.strip())
        if not has_command and not has_url:
            issues.append(f'mcpServers.{name} must define a non-empty "command" or "url".')
        args_value = raw_map.get('args')
        if args_value is not None and not _is_str_list(args_value):
            issues.append(f'mcpServers.{name}.args must be a list of strings when present.')
        env_value = raw_map.get('env')
        if env_value is not None and not _is_str_mapping(env_value):
            issues.append(f'mcpServers.{name}.env must be an object with string values.')
        if isinstance(url_value, str) and '<your-gitlab-host>' in url_value:
            issues.append(f'mcpServers.{name}.url still contains placeholder <your-gitlab-host>.')
    return issues


# ============================================================================
# Private Helpers
# ============================================================================


def _is_str_list(value: object) -> bool:
    return isinstance(value, list) and all(isinstance(item, str) for item in value)


def _is_str_mapping(value: object) -> bool:
    if not isinstance(value, dict):
        return False
    return all(isinstance(key, str) and isinstance(item, str) for key, item in value.items())
