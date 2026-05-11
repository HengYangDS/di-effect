"""Infer MCP smoke client Python interpreters from rendered config."""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from typing import Dict
from typing import Mapping
from typing import Optional
from typing import cast

# ============================================================================
# Public API
# ============================================================================


def infer_python_from_config(config: Dict[str, object], *, root: Path) -> Optional[str]:
    """Infer the client Python command from a concrete MCP server config."""
    servers = config.get('mcpServers')
    if not isinstance(servers, Mapping):
        return None
    server_payloads = cast(Mapping[str, object], servers)
    for server in server_payloads.values():
        if not isinstance(server, Mapping):
            continue
        server_mapping = cast(Mapping[str, object], server)
        command = server_mapping.get('command')
        if not isinstance(command, str):
            continue
        resolved = _config_python_command(command, root=root)
        if resolved:
            return resolved
    return None


# ============================================================================
# Private Helpers
# ============================================================================


def _config_python_command(command: str, *, root: Path) -> Optional[str]:
    token = command.strip()
    if not token:
        return None
    command_name = Path(token.replace('\\', '/')).name.lower()
    if not _is_python_command_name(command_name):
        return None
    if not _is_path_like_command(token):
        return token
    candidate = Path(token).expanduser()
    if not candidate.is_absolute():
        candidate = root / candidate
    return str(candidate.absolute())


def _is_python_command_name(name: str) -> bool:
    return name in {'python', 'python.exe'} or name.startswith('python3')


def _is_path_like_command(command: str) -> bool:
    return (
        command.startswith(('.', '~'))
        or '/' in command
        or '\\' in command
        or bool(re.match(r'^[A-Za-z]:[\\/]', command))
    )
