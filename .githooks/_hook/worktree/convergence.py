"""Shared hook worktree convergence helpers."""

# ============================================================================
# Imports
# ============================================================================

import sys
from collections.abc import Callable
from pathlib import Path

from _hook.repo.surfaces.mcp import _load_repo_local_mcp_clients_module

# ============================================================================
# Private Helpers
# ============================================================================


def _sync_repo_local_mcp_after_checkout(
    repo_root: Path,
    *,
    emit_warning: Callable[[str], None],
) -> None:
    """Best-effort repo-local MCP convergence after one checkout change."""
    local_clients = _load_repo_local_mcp_clients_module()
    if not _has_existing_repo_local_mcp_target(
        local_clients=local_clients,
        repo_root=repo_root,
        emit_warning=emit_warning,
    ):
        return
    try:
        inspection = local_clients.inspect_repo_local_configs(
            root=repo_root,
            profile=local_clients.authoritative_repo_local_profile(),
            python_cmd=sys.executable,
            ensure_venv_flag=False,
        )
    except (OSError, RuntimeError, TypeError, ValueError) as exc:
        emit_warning(
            f'Post-checkout repo-local MCP inspection failed: '
            f'{str(exc).strip() or exc.__class__.__name__}'
        )
        return
    if not bool(inspection.get('repair_required')):
        return
    try:
        result = local_clients.sync_repo_local_configs(
            root=repo_root,
            check=False,
            profile=str(
                inspection.get('profile') or local_clients.authoritative_repo_local_profile()
            ),
            python_cmd=sys.executable,
            ensure_venv_flag=False,
        )
    except (OSError, RuntimeError, TypeError, ValueError) as exc:
        emit_warning(
            f'Post-checkout repo-local MCP sync failed: '
            f'{str(exc).strip() or exc.__class__.__name__}'
        )
        return
    error = str(result.get('error') or '').strip()
    if error:
        emit_warning(f'Post-checkout repo-local MCP sync failed: {error}')


def _has_existing_repo_local_mcp_target(
    *,
    local_clients: object,
    repo_root: Path,
    emit_warning: Callable[[str], None],
) -> bool:
    """Return whether checkout-time MCP repair should inspect and sync configs."""
    try:
        targets = tuple(local_clients.repo_local_config_paths(root=repo_root))
    except (AttributeError, OSError, RuntimeError, TypeError, ValueError) as exc:
        emit_warning(
            f'Post-checkout repo-local MCP target discovery failed: '
            f'{str(exc).strip() or exc.__class__.__name__}'
        )
        return False
    return any(_path_is_file(path) for path in targets)


def _path_is_file(path: object) -> bool:
    """Return whether one candidate path is an existing file."""
    try:
        return Path(path).is_file()
    except (OSError, TypeError, ValueError):
        return False
