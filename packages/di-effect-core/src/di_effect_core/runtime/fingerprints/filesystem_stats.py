"""Filesystem stat fingerprints."""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Iterable
from pathlib import Path

from di_effect_core.runtime.fingerprints.content import fingerprint_tokens
from di_effect_core.runtime.fingerprints.filesystem_paths import resolve_fingerprint_path

# ============================================================================
# Public API
# ============================================================================


def path_stat_token(path: Path, *, label: str | None = None) -> str | None:
    """Return one deterministic stat token for a path, or ``None`` when unavailable."""
    resolved = resolve_fingerprint_path(path)
    try:
        stat = resolved.stat()
    except OSError:
        return None
    path_label = label or resolved.as_posix()
    return f'{path_label}:{stat.st_mtime_ns}:{stat.st_size}'


def path_stat_tokens(
    paths: Iterable[Path],
    *,
    label: str | None = None,
) -> tuple[str, ...] | None:
    """Return stat tokens for every path, or ``None`` when any path is unavailable."""
    tokens = []
    for path in paths:
        token = path_stat_token(path, label=label)
        if token is None:
            return None
        tokens.append(token)
    return tuple(tokens)


def append_path_stat_tokens(
    tokens: list[str],
    paths: Iterable[Path],
    *,
    label: str | None = None,
) -> bool:
    """Append stat tokens to a token list, returning ``False`` when any path is unavailable."""
    stat_tokens = path_stat_tokens(paths, label=label)
    if stat_tokens is None:
        return False
    tokens.extend(stat_tokens)
    return True


def path_stat_fingerprint(
    paths: Iterable[Path],
    *,
    label: str | None = None,
) -> str | None:
    """Return a fingerprint for path stat tokens, or ``None`` when unavailable."""
    tokens = path_stat_tokens(paths, label=label)
    if tokens is None:
        return None
    return fingerprint_tokens(tokens)
