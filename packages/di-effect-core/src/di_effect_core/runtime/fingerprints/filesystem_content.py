"""Filesystem content fingerprints."""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Iterable
from pathlib import Path

from di_effect_core.runtime.fingerprints.content import digest_chunks
from di_effect_core.runtime.fingerprints.content import fingerprint_tokens
from di_effect_core.runtime.fingerprints.filesystem_paths import fingerprint_path_label
from di_effect_core.runtime.fingerprints.filesystem_paths import resolve_fingerprint_path

# ============================================================================
# Public API
# ============================================================================


def file_content_digest(path: Path, *, chunk_size: int = 1024 * 1024) -> str | None:
    """Return a SHA256 digest for file contents, or ``None`` when the file cannot be read."""
    try:
        with path.open('rb') as handle:
            digest = digest_chunks(iter(lambda: handle.read(chunk_size), b''))
    except OSError:
        return None
    return digest


def file_content_digests(paths: Iterable[Path]) -> dict[str, str] | None:
    """Return content digests keyed by path, or ``None`` when any file cannot be read."""
    digests: dict[str, str] = {}
    for path in paths:
        if not path.is_file():
            return None
        digest = file_content_digest(path)
        if digest is None:
            return None
        digests[path.as_posix()] = digest
    return digests


def path_content_token(
    path: Path,
    *,
    root: Path | None = None,
    label: str | None = None,
) -> str | None:
    """Return one deterministic path/content token, or ``None`` when unavailable."""
    resolved = resolve_fingerprint_path(path)
    path_label = fingerprint_path_label(resolved, root=root)
    prefix = f'{label}:' if label else ''
    if resolved.is_dir():
        return f'{prefix}dir:{path_label}'
    if not resolved.is_file():
        return None
    digest = file_content_digest(resolved)
    if digest is None:
        return None
    return f'{prefix}file:{path_label}:{digest}'


def path_content_tokens(
    paths: Iterable[Path],
    *,
    root: Path | None = None,
    label: str | None = None,
) -> tuple[str, ...] | None:
    """Return path/content tokens for every path, or ``None`` when unavailable."""
    tokens = []
    for path in paths:
        token = path_content_token(path, root=root, label=label)
        if token is None:
            return None
        tokens.append(token)
    return tuple(sorted(tokens))


def append_path_content_tokens(
    tokens: list[str],
    paths: Iterable[Path],
    *,
    root: Path | None = None,
    label: str | None = None,
) -> bool:
    """Append path/content tokens, returning ``False`` when any path is unavailable."""
    content_tokens = path_content_tokens(paths, root=root, label=label)
    if content_tokens is None:
        return False
    tokens.extend(content_tokens)
    return True


def path_content_fingerprint(
    paths: Iterable[Path],
    *,
    root: Path | None = None,
    label: str | None = None,
) -> str | None:
    """Return a fingerprint for path/content tokens, or ``None`` when unavailable."""
    tokens = path_content_tokens(paths, root=root, label=label)
    if tokens is None:
        return None
    return fingerprint_tokens(tokens)
