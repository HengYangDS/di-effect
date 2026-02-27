"""ACP-2 path helpers."""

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
    '_ensure_layout',
    '_paths',
    '_repo_root',
]

# ============================================================================
# Helpers
# ============================================================================


def _repo_root() -> Path:
    candidate = Path(__file__).resolve()
    if candidate.is_file():
        candidate = candidate.parent
    for parent in (candidate, *candidate.parents):
        if (parent / 'pyproject.toml').is_file() or (parent / '.git').exists():
            return parent
    return candidate


@lru_cache(maxsize=1)
def _paths() -> SimpleNamespace:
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


def _ensure_layout() -> None:
    paths = _paths()
    paths.base_dir.mkdir(parents=True, exist_ok=True)
    paths.claims_dir.mkdir(parents=True, exist_ok=True)
    if not paths.events_file.exists():
        paths.events_file.write_text('', encoding='utf-8')
