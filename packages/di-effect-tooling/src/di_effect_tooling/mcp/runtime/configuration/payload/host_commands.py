"""MCP payload host-command normalization.

Responsibility: normalize MCP launcher commands for the current host wrapper policy.
Usage: import from MCP install, doctor, and projection flows.
Boundary: host-command normalization only; no JSON file IO.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from copy import deepcopy
from typing import TYPE_CHECKING
from typing import Dict
from typing import Optional
from typing import Tuple
from typing import cast

# ============================================================================
# Type Checking
# ============================================================================

if TYPE_CHECKING:
    from di_effect_tooling.mcp.runtime.configuration.runtime_spec.model import McpHostCommandPolicy
    from di_effect_tooling.mcp.runtime.configuration.runtime_spec.model import McpRuntimeSpec

# ============================================================================
# Public API
# ============================================================================


def normalize_mcp_payload_for_host(
    payload: Optional[Dict[str, object]],
    *,
    windows: Optional[bool] = None,
    runtime_spec: Optional['McpRuntimeSpec'] = None,
) -> Optional[Dict[str, object]]:
    """Return an MCP payload with host-specific command wrappers applied."""
    if payload is None:
        return None
    host_is_windows = _is_windows_host(windows=windows)
    policy = _resolve_host_command_policy(runtime_spec)
    rewrites = _collect_host_command_rewrites(
        payload,
        windows=host_is_windows,
        policy=policy,
    )
    if not rewrites:
        return payload
    adapted = deepcopy(payload)
    _apply_host_command_rewrites(adapted, rewrites)
    return adapted


# ============================================================================
# Private Helpers
# ============================================================================


def _is_windows_host(*, windows: Optional[bool]) -> bool:
    if windows is not None:
        return windows
    return os.name == 'nt'


def _normalize_mcp_command_for_host_policy(
    command: str,
    *,
    windows: bool,
    policy: 'McpHostCommandPolicy',
) -> str:
    normalized = command.strip()
    if not normalized:
        return normalized
    lower = normalized.lower()
    if '/' in normalized or '\\' in normalized:
        return normalized
    if windows:
        if _command_has_suffix(lower, policy.windows_preserve_suffixes):
            return normalized
        if lower in policy.wrapper_commands:
            return normalized + policy.windows_wrapper_suffix
        return normalized
    matched_suffix = _match_suffix(lower, policy.posix_strip_suffixes)
    if matched_suffix is not None:
        stem = lower[: -len(matched_suffix)]
        if stem in policy.wrapper_commands:
            return normalized[: -len(matched_suffix)]
    return normalized


def _resolve_host_command_policy(
    runtime_spec: Optional['McpRuntimeSpec'],
) -> 'McpHostCommandPolicy':
    if runtime_spec is None:
        from di_effect_tooling.mcp.runtime.configuration.runtime_spec.loading import (
            load_mcp_runtime_spec,
        )

        runtime_spec = load_mcp_runtime_spec()
    return runtime_spec.host_command_policy


def _command_has_suffix(command: str, suffixes: Tuple[str, ...]) -> bool:
    return _match_suffix(command, suffixes) is not None


def _match_suffix(command: str, suffixes: Tuple[str, ...]) -> Optional[str]:
    for suffix in suffixes:
        if command.endswith(suffix):
            return suffix
    return None


def _collect_host_command_rewrites(
    payload: Dict[str, object],
    *,
    windows: bool,
    policy: 'McpHostCommandPolicy',
) -> Dict[str, str]:
    servers = payload.get('mcpServers')
    if not isinstance(servers, dict):
        return {}
    rewrites: Dict[str, str] = {}
    server_payloads = cast(Dict[str, object], servers)
    for raw_server_name, server in server_payloads.items():
        if not isinstance(server, dict):
            continue
        server_name = raw_server_name.strip()
        server_payload = cast(Dict[str, object], server)
        command = server_payload.get('command')
        if not isinstance(command, str) or not command.strip():
            continue
        normalized_command = _normalize_mcp_command_for_host_policy(
            command,
            windows=windows,
            policy=policy,
        )
        if normalized_command != command:
            rewrites[server_name] = normalized_command
    return rewrites


def _apply_host_command_rewrites(payload: Dict[str, object], rewrites: Dict[str, str]) -> None:
    servers = payload.get('mcpServers')
    if not isinstance(servers, dict):
        return
    server_payloads = cast(Dict[str, object], servers)
    for server_name, normalized_command in rewrites.items():
        server = server_payloads.get(server_name)
        if isinstance(server, dict):
            server_payload = cast(Dict[str, object], server)
            server_payload['command'] = normalized_command
