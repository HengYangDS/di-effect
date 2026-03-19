"""control-plane path layout helpers.

Responsibility: Resolve control-plane storage paths and ensure the on-disk layout exists.
Usage: Call get_paths() for path references and ensure_layout() before writes.
Boundary: Only creates layout artifacts when explicitly invoked.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from functools import lru_cache
from pathlib import Path
from types import SimpleNamespace

from di_effect_tooling.repo.paths.tools_state import resolve_tools_state_subdir
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'ensure_layout',
    'get_paths',
]

# ============================================================================
# Public API
# ============================================================================


@lru_cache(maxsize=1)
def get_paths() -> SimpleNamespace:
    """Return cached control-plane path locations.

    Returns:
        SimpleNamespace: Namespace with repo root and control-plane storage paths.
    """
    root = repo_root()
    base_dir = Path(os.environ.get('AGENTS_DIR') or resolve_tools_state_subdir(root, 'agents'))
    return SimpleNamespace(
        root=root,
        base_dir=base_dir,
        events_file=base_dir / 'events.log',
        board_file=base_dir / 'board.md',
        claims_dir=base_dir / 'claims',
        lock_file=base_dir / '.lock',
        git_lock_file=base_dir / 'git.lock',
    )


def ensure_layout() -> None:
    """Ensure the control-plane on-disk layout exists.

    Notes:
        Creates the base directory, claims directory, and empty event log when missing.
    """
    paths = get_paths()
    paths.base_dir.mkdir(parents=True, exist_ok=True)
    paths.claims_dir.mkdir(parents=True, exist_ok=True)
    if not paths.events_file.exists():
        with paths.events_file.open('w', encoding='utf-8', newline='\n') as handle:
            handle.write('')

