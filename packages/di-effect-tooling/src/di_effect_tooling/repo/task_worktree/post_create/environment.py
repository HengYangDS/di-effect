"""Task-worktree post-create child process environment.

Responsibility: build sanitized command environments for post-create child commands.
Usage: import from post-create command execution modules.
Boundary: environment projection only; command construction and execution live in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import Iterable
from typing import Mapping
from typing import Optional

from di_effect_tooling.repo.runtime.paths.pythonpath import apply_pythonpath

# ============================================================================
# Types and Constants
# ============================================================================

_CHILD_PYTHON_ENV_KEYS = (
    'CONDA_DEFAULT_ENV',
    'CONDA_PREFIX',
    'DI_EFFECT_PYTHON',
    'PYENV_VERSION',
    'VIRTUAL_ENV',
)
_MISSING_PATH_ENV_KEYS = (
    'PIP_CERT',
    'REQUESTS_CA_BUNDLE',
    'SSL_CERT_FILE',
)

# ============================================================================
# Public API
# ============================================================================


def build_post_create_command_env(
    worktree_root: Path,
    env: Optional[Mapping[str, str]],
) -> Dict[str, str]:
    """Return a target-worktree environment for post-create child commands."""
    command_env = apply_pythonpath(
        env=dict(env) if env is not None else None,
        root=worktree_root,
        bind_current_python=False,
    )
    command_env['DI_EFFECT_REPO_ROOT'] = str(worktree_root)
    for key in _CHILD_PYTHON_ENV_KEYS:
        command_env.pop(key, None)
    _drop_missing_path_env(command_env, _MISSING_PATH_ENV_KEYS)
    return command_env


# ============================================================================
# Private Helpers
# ============================================================================


def _drop_missing_path_env(command_env: Dict[str, str], keys: Iterable[str]) -> None:
    """Drop path-valued environment entries that point at missing local files."""
    for key in keys:
        name = str(key)
        raw = str(command_env.get(name) or '').strip()
        if not raw:
            continue
        if Path(raw).expanduser().exists():
            continue
        command_env.pop(name, None)
