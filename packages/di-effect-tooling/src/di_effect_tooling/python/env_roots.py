"""Python interpreter environment-root helpers.

Responsibility: resolve repo-local and explicitly configured interpreter env roots.
Usage: import from Python runtimes or matrix tooling that need deterministic env discovery.
Boundary: path discovery only; no interpreter probing or process execution.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from pathlib import Path

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_ENV_ROOT_RELS = (
    Path('var/cache/tox'),
    Path('.pixi/envs'),
)

# ============================================================================
# Public API
# ============================================================================


def explicit_env_roots_from_env(
    root: Path | None = None,
    *,
    env_name: str,
) -> list[Path]:
    """Return explicit interpreter env roots from one env override."""
    raw = os.environ.get(env_name, '').strip()
    if not raw:
        return []
    dirs: list[Path] = []
    separator = ';' if ';' in raw else os.pathsep
    tokens = raw.split(separator) if separator in raw else [raw]
    for token in tokens:
        candidate = token.strip()
        if not candidate:
            continue
        path = _resolve_candidate_root(Path(candidate), root)
        if path is not None and path not in dirs:
            dirs.append(path)
    return dirs


def repo_env_roots(
    root: Path,
    *,
    rel_paths: tuple[Path, ...] = DEFAULT_ENV_ROOT_RELS,
) -> list[Path]:
    """Return tracked repo-local interpreter env roots."""
    roots: list[Path] = []
    for relative_path in rel_paths:
        candidate = _resolve_candidate_root(relative_path, root)
        if candidate is not None:
            _append_unique_path(roots, candidate)
    return roots


def build_env_roots(
    root: Path,
    *,
    env_name: str,
    rel_paths: tuple[Path, ...] = DEFAULT_ENV_ROOT_RELS,
) -> list[Path]:
    """Return ordered interpreter env roots from explicit and repo-local sources."""
    roots = explicit_env_roots_from_env(root, env_name=env_name)
    for candidate in repo_env_roots(root, rel_paths=rel_paths):
        _append_unique_path(roots, candidate)
    return roots


def python_env_executable(env_root: Path, name: str) -> Path:
    """Return the canonical Python executable path for one named env."""
    if os.name == 'nt':
        return env_root / name / 'python.exe'
    return env_root / name / 'bin' / 'python'


# ============================================================================
# Private Helpers
# ============================================================================


def _append_unique_path(paths: list[Path], candidate: Path) -> None:
    if candidate not in paths:
        paths.append(candidate)


def _normalize_root(value: Path | None) -> Path | None:
    if value is None:
        return None
    try:
        resolved = value.expanduser().resolve()
    except OSError:
        return None
    return resolved if resolved.exists() else None


def _resolve_candidate_root(path: Path, root: Path | None = None) -> Path | None:
    candidate = path.expanduser()
    if not candidate.is_absolute() and root is not None:
        candidate = root / candidate
    return _normalize_root(candidate)
