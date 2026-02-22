"""Environment and artifacts helpers for data platform examples."""

# ============================================================================
# Imports
# ============================================================================

import os
from pathlib import Path
from typing import Tuple

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'cleanup_artifacts_dir',
    'env',
    'env_bool',
    'resolve_e2e_artifacts_dir',
]

# ============================================================================
# Types and Constants
# ============================================================================

REPO_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_E2E_ARTIFACTS_DIR = REPO_ROOT / 'var' / 'artifacts' / 'e2e'

# ============================================================================
# Public API
# ============================================================================


def env(name: str, default: str = '') -> str:
    """Read env var with a default fallback."""
    value = os.getenv(name)
    if value:
        return value
    return default


def env_bool(name: str, default: bool = False) -> bool:
    """Read env var as boolean."""
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in ('1', 'true', 'yes', 'on')


def resolve_e2e_artifacts_dir(subdir: str, *, keep_default: bool = True) -> Tuple[Path, bool]:
    """Resolve artifacts directory and keep policy."""
    base = env('DI_EFFECT_E2E_ARTIFACTS_DIR', str(DEFAULT_E2E_ARTIFACTS_DIR))
    path = Path(base) / subdir
    path.mkdir(parents=True, exist_ok=True)
    keep = env_bool('DI_EFFECT_E2E_KEEP_ARTIFACTS', default=keep_default)
    return path, keep


def cleanup_artifacts_dir(path: Path) -> None:
    """Remove artifacts dir contents and directory."""
    for item in path.iterdir():
        if item.is_file():
            item.unlink()
    path.rmdir()
