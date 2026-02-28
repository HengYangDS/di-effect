"""ACP-2 path layout helpers.

Responsibility: Resolve ACP-2 storage paths and ensure the on-disk layout exists.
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
    """Return cached ACP-2 path locations.

    Returns:
        SimpleNamespace: Namespace with repo root and ACP-2 storage paths.
    """
    root = _repo_root()
    base_dir = Path(os.environ.get('AGENTS_DIR') or (root / 'var' / 'tools' / 'agents'))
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
    """Ensure the ACP-2 on-disk layout exists.

    Notes:
        Creates the base directory, claims directory, and empty event log when missing.
    """
    paths = get_paths()
    paths.base_dir.mkdir(parents=True, exist_ok=True)
    paths.claims_dir.mkdir(parents=True, exist_ok=True)
    if not paths.events_file.exists():
        paths.events_file.write_text('', encoding='utf-8', newline='\n')


# ============================================================================
# Private Helpers
# ============================================================================


def _repo_root() -> Path:
    candidate = Path(__file__).resolve()
    if candidate.is_file():
        candidate = candidate.parent
    pyproject_root = None
    for parent in (candidate, *candidate.parents):
        if (parent / '.git').exists():
            return parent
        if pyproject_root is None and (parent / 'pyproject.toml').is_file():
            pyproject_root = parent
    return pyproject_root or candidate
