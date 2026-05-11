"""Process command builder helpers.

Responsibility: build canonical external module and public command-plane argv payloads.
Usage: import from process and rollout modules that need canonical argv payloads.
Boundary: command construction only; execution and reporting stay in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from typing import List
from typing import Optional

from di_effect_tooling.process.commands.rendering import format_command
from di_effect_tooling.repo.runtime.command_plane_registry.model.constants import (
    COMMAND_PLANE_PUBLIC_ENTRYPOINT,
)

# ============================================================================
# Types and Constants
# ============================================================================

_ROOT_MODULE_COMMANDS = {
    'di_effect_cli.control_plane': (COMMAND_PLANE_PUBLIC_ENTRYPOINT, 'control-plane'),
    'di_effect_cli.doctor': (COMMAND_PLANE_PUBLIC_ENTRYPOINT, 'doctor'),
}

# ============================================================================
# Public API
# ============================================================================


def build_module_command(
    module: str,
    *args: str,
    python_executable: str = sys.executable,
) -> List[str]:
    """Build a command for one module, routing repo-owned modules through ``di-effect``."""
    module_token = str(module or '').strip()
    public_command = _build_repo_owned_public_command(module_token, *args)
    if public_command is not None:
        return public_command
    if _is_repo_owned_module(module_token):
        message = (
            f'repo-owned module is not registered in the command-plane catalog: {module_token}'
        )
        raise ValueError(message)
    return [python_executable, '-m', module_token, *args]


def build_di_effect_command(
    *parts: str,
    executable: str = COMMAND_PLANE_PUBLIC_ENTRYPOINT,
) -> List[str]:
    """Build a public ``di-effect`` command-plane invocation."""
    return [executable, *parts]


def repo_local_di_effect_executable(root: Path) -> Path:
    """Return the repo-local public command-plane wrapper path."""
    return root / COMMAND_PLANE_PUBLIC_ENTRYPOINT


def build_repo_local_di_effect_command(root: Path, *parts: str) -> List[str]:
    """Build a repo-local public command-plane invocation."""
    return build_di_effect_command(*parts, executable=str(repo_local_di_effect_executable(root)))


def build_di_effect_command_text(
    *parts: str,
    executable: str = COMMAND_PLANE_PUBLIC_ENTRYPOINT,
) -> str:
    """Build a public ``di-effect`` command-plane invocation string."""
    return ' '.join(build_di_effect_command(*parts, executable=executable))


def build_control_plane_cli_command(
    *parts: str,
    python_executable: str = sys.executable,
) -> List[str]:
    """Build a public control-plane CLI command."""
    _ = python_executable
    return build_di_effect_command('control-plane', *parts)


def build_control_plane_cli_command_text(*parts: str) -> str:
    """Build display text for a public control-plane CLI command."""
    return format_command(build_control_plane_cli_command(*parts))


# ============================================================================
# Private Helpers
# ============================================================================


def _build_repo_owned_public_command(module: str, *args: str) -> Optional[List[str]]:
    root_command = _ROOT_MODULE_COMMANDS.get(module)
    if root_command is not None:
        return [*root_command, *args]
    from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
        build_command_plane_module_command,
    )

    return build_command_plane_module_command(module, *args)


def _is_repo_owned_module(module: str) -> bool:
    return module.startswith('di_effect_')
