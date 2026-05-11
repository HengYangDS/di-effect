"""Private pre-commit root-artifact step-runner helpers."""

# ============================================================================
# Imports
# ============================================================================

import subprocess
from pathlib import Path
from typing import Callable
from typing import Dict

from _hook.repo.surfaces.command_plane import _build_public_tool_command
from _hook.repo.surfaces.runtime import load_repo_pythonpath_module

# ============================================================================
# Private Helpers
# ============================================================================


def _repo_python_env(repo_root: Path) -> Dict[str, str]:
    """Return canonical repo Python env for host-side hook subprocesses."""
    pythonpath_module = load_repo_pythonpath_module()
    return dict(pythonpath_module.apply_pythonpath(root=repo_root, bind_current_python=False))


def _run_root_artifact_heal(
    repo_root: Path,
    *,
    host_mode: bool,
    run_command: Callable[..., subprocess.CompletedProcess],
) -> int:
    """Return success because root-artifact policy is the only active root-artifact step."""
    _ = (repo_root, host_mode, run_command)
    return 0


def _run_root_artifact_policy(
    repo_root: Path,
    *,
    host_mode: bool,
    run_command: Callable[..., subprocess.CompletedProcess],
    mark_root_artifact_check_success: Callable[[Path], None],
) -> int:
    """Run structural root-artifact policy on the host after healing."""
    _ = host_mode
    result = run_command(
        _build_public_tool_command('repo.check.artifacts.root'),
        cwd=repo_root,
        env=_repo_python_env(repo_root),
        capture=False,
    )
    code = int(result.returncode)
    if code == 0:
        mark_root_artifact_check_success(repo_root)
    return code
