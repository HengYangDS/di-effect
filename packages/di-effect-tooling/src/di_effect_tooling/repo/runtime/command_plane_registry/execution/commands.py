"""Command-plane registry command builders.

Responsibility: build canonical root-CLI argv vectors from tracked command-plane registry specs.
Usage: import from runtime and automation code that needs stable public command invocations.
Boundary: argv construction only; registry catalog and lookup live in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import List
from typing import Optional
from typing import Sequence

from di_effect_tooling.repo.runtime.command_plane_registry.catalog import (
    iter_command_plane_group_specs,
)
from di_effect_tooling.repo.runtime.command_plane_registry.model.constants import (
    COMMAND_PLANE_PUBLIC_ENTRYPOINT,
)
from di_effect_tooling.repo.runtime.command_plane_registry.resolution.lookup import (
    resolve_command_plane_command_spec_for_module,
)
from di_effect_tooling.repo.runtime.command_plane_registry.resolution.lookup import (
    resolve_command_plane_command_spec_for_tool,
)

# ============================================================================
# Public API
# ============================================================================


def build_command_plane_module_command(
    module: str,
    *args: str,
    python_executable: str = '',
    bootstrap_safe: bool = False,
) -> Optional[List[str]]:
    """Build one public root-CLI invocation for a registered command-plane module."""
    _ = (python_executable, bootstrap_safe)
    spec = resolve_command_plane_command_spec_for_module(module)
    if spec is None:
        return None
    return _build_public_command(spec.path, *args)


def build_required_command_plane_module_command(
    module: str,
    *args: str,
    python_executable: str = '',
    bootstrap_safe: bool = False,
) -> List[str]:
    """Build one public command-plane invocation or fail for an unregistered module."""
    command = build_command_plane_module_command(
        module,
        *args,
        python_executable=python_executable,
        bootstrap_safe=bootstrap_safe,
    )
    if command is None:
        message = f'module is not registered on the command plane: {module}'
        raise RuntimeError(message)
    return command


def build_command_plane_tool_command(
    tool_id: str,
    *args: str,
    python_executable: str = '',
    bootstrap_safe: bool = False,
) -> Optional[List[str]]:
    """Build one public root-CLI invocation for a registered semantic tool identifier."""
    _ = (python_executable, bootstrap_safe)
    spec = resolve_command_plane_command_spec_for_tool(tool_id)
    if spec is None:
        return None
    return _build_public_command(spec.path, *args)


def build_required_command_plane_tool_command(
    tool_id: str,
    *args: str,
    python_executable: str = '',
    bootstrap_safe: bool = False,
) -> List[str]:
    """Build one public command-plane invocation or fail for an unregistered tool id."""
    command = build_command_plane_tool_command(
        tool_id,
        *args,
        python_executable=python_executable,
        bootstrap_safe=bootstrap_safe,
    )
    if command is None:
        message = f'tool is not registered on the command plane: {tool_id}'
        raise RuntimeError(message)
    return command


def build_required_prefixed_command_plane_tool_command(
    tool_prefix: str,
    command_name: str,
    *args: str,
    python_executable: str = '',
    bootstrap_safe: bool = False,
) -> List[str]:
    """Build one required command-plane tool command from a semantic prefix plus suffix."""
    return build_required_command_plane_tool_command(
        _prefixed_tool_id(tool_prefix, command_name),
        *args,
        python_executable=python_executable,
        bootstrap_safe=bootstrap_safe,
    )


def build_command_plane_tool_text(tool_id: str, *args: str) -> str:
    """Build display text for one registered semantic tool id."""
    return _format_public_command(build_required_command_plane_tool_command(tool_id, *args))


def build_command_plane_group_text(*path: str) -> str:
    """Build display text for one registered command-plane group path."""
    normalized = _normalize_path(path)
    if normalized not in _COMMAND_PLANE_GROUP_PATHS:
        message = 'command-plane group is not registered: {}'.format(' '.join(normalized))
        raise RuntimeError(message)
    return _format_public_command(_build_public_command(normalized))


# ============================================================================
# Private Helpers
# ============================================================================


def _build_public_command(path: Sequence[str], *args: str) -> List[str]:
    return [COMMAND_PLANE_PUBLIC_ENTRYPOINT, *list(path), *list(args)]


def _prefixed_tool_id(prefix: str, command_name: str) -> str:
    normalized_prefix = str(prefix or '').strip().rstrip('.')
    token = str(command_name or '').strip()
    if token == normalized_prefix or token.startswith(f'{normalized_prefix}.'):
        return token
    return f'{normalized_prefix}.{token}'


def _normalize_path(path: Sequence[str]) -> Sequence[str]:
    return tuple(str(token or '').strip() for token in path if str(token or '').strip())


def _format_public_command(command: Sequence[str]) -> str:
    return ' '.join(str(part) for part in command if str(part))


# ============================================================================
# Module State
# ============================================================================

_COMMAND_PLANE_GROUP_PATHS = frozenset(
    tuple(group.path) for group in iter_command_plane_group_specs() if group.path
)
