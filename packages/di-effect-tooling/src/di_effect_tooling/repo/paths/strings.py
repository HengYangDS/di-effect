"""Path string normalization helpers.

Responsibility: Normalize path string separators and render stable POSIX path strings.
Usage: Call the concrete normalization or rendering helper needed by one tooling flow.
Boundary: path rendering only; no filesystem mutation.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from pathlib import Path
from typing import Iterable
from typing import Tuple

# ============================================================================
# Public API
# ============================================================================


def normalize_slash_path(value: str) -> str:
    """Return a forward-slash normalized path string."""
    return value.replace('\\', '/')


def normalize_rel_path(value: str) -> str:
    """Normalize one repo-relative path token to POSIX form."""
    token = normalize_slash_path(value).strip()
    while '//' in token:
        token = token.replace('//', '/')
    if token.startswith('./'):
        token = token[2:]
    return token


def normalize_repo_path(value: object) -> str:
    """Normalize one generic repo path candidate to canonical relative form."""
    text = str(value or '').strip()
    if not text:
        return ''
    normalized = normalize_rel_path(text)
    return '' if normalized == '.' else normalized


def normalize_repo_paths(values: Iterable[object], *, dedupe: bool = True) -> Tuple[str, ...]:
    """Return normalized repo path tokens with empty entries removed."""
    paths = []
    seen = set()
    for value in values:
        token = normalize_repo_path(value)
        if not token:
            continue
        if dedupe and token in seen:
            continue
        seen.add(token)
        paths.append(token)
    return tuple(paths)


def normalize_pythonpath(value: str) -> str:
    """Normalize each entry in a PATH-like string to forward slashes."""
    if not value:
        return value
    parts = [part for part in value.split(os.pathsep) if part]
    normalized = [normalize_slash_path(part) for part in parts]
    return os.pathsep.join(normalized)


def relative_posix_path(root: Path, path: Path) -> str:
    """Return one POSIX path relative to the base path when possible."""
    root_resolved = root.resolve()
    candidate = path.resolve()
    try:
        return candidate.relative_to(root_resolved).as_posix()
    except ValueError:
        return path.as_posix()


def relative_posix_path_or_empty(root: Path, path: Path) -> str:
    """Return one POSIX path relative to the base path, or empty when outside it."""
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return ''
