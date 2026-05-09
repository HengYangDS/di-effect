"""Scoped batch cache helpers for workflow-backed quality tools.

Responsibility: own scoped target cache eligibility, fingerprint matching, and persistence.
Usage: import from scoped lint/type-check runners.
Boundary: batch-level cache lifecycle only; target collection and command execution stay upstream.
"""

# ============================================================================
# Imports
# ============================================================================

import hashlib
from pathlib import Path
from typing import Callable
from typing import Dict
from typing import FrozenSet
from typing import List
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Set
from typing import Tuple
from typing import Union

import di_effect_tooling.cli.runtime_support.cache as workflow_cache
from di_effect_compat.runtime.attrs import frozen
from di_effect_tooling.runtime.shape import mapping_or_empty

# ============================================================================
# Public API
# ============================================================================


@frozen
class ScopedBatchCacheSpec:
    """Configuration for one scoped batch cache surface."""

    cache_env: str
    cache_path_env: str
    default_path: Path
    version: int
    suffixes: FrozenSet[str] = frozenset()


def compute_target_cache_key(targets: Sequence[str]) -> str:
    """Return one stable cache key for an ordered target batch."""
    normalized = tuple(str(target).strip() for target in targets if str(target).strip())
    return '\n'.join(normalized)


def compute_file_fingerprint(
    root: Path,
    targets: Sequence[str],
    *,
    static_paths: Sequence[Path] = (),
    extra_tokens: Sequence[str] = (),
) -> str:
    """Return a content fingerprint for target files plus static config files."""
    digest = hashlib.sha256()
    for token in extra_tokens:
        digest.update(str(token).encode('utf-8'))
        digest.update(b'\0')
    for path in _fingerprint_paths(root, targets=targets, static_paths=static_paths):
        _update_digest_for_path(digest, path, root=root)
    return digest.hexdigest()


def all_batches_cached(
    targets: Sequence[str],
    cache_entries: Mapping[str, object],
    *,
    batch_builder: Callable[[Sequence[str]], Sequence[Sequence[str]]],
    fingerprint_for_targets: Callable[[Sequence[str]], Optional[str]],
) -> bool:
    """Return whether every resolved batch or the whole target set is cached."""
    batches = [list(batch) for batch in batch_builder(list(targets))]
    missing, _fingerprints = resolve_missing_batches(
        batches,
        cache_entries,
        fingerprint_for_targets=fingerprint_for_targets,
    )
    if not missing:
        return True
    whole_key = compute_target_cache_key(list(targets))
    whole_entry = cache_entries.get(whole_key)
    if not isinstance(whole_entry, Mapping):
        return False
    return _cache_entry_matches(
        mapping_or_empty(whole_entry), fingerprint_for_targets(list(targets))
    )


def can_cache_file_targets(
    root_or_targets: Union[Path, Sequence[str]],
    targets: Optional[Sequence[str]] = None,
    *,
    suffixes: Optional[Set[str]] = None,
) -> bool:
    """Return whether target strings are concrete cacheable file paths."""
    if targets is None:
        root = None
        selected_targets = () if isinstance(root_or_targets, Path) else root_or_targets
    else:
        root = root_or_targets if isinstance(root_or_targets, Path) else Path(str(root_or_targets))
        selected_targets = targets
    if not selected_targets:
        return False
    normalized_suffixes = _normalize_suffixes(suffixes)
    for raw in selected_targets:
        token = str(raw).strip()
        if not token:
            return False
        path = Path(token)
        if normalized_suffixes and path.suffix.lower() not in normalized_suffixes:
            return False
        if root is not None:
            candidate = path if path.is_absolute() else root / path
            if not candidate.is_file():
                return False
    return True


def resolve_missing_batches(
    batches: Sequence[Sequence[str]],
    cache_entries: Mapping[str, object],
    *,
    fingerprint_for_targets: Callable[[Sequence[str]], Optional[str]],
) -> Tuple[List[List[str]], Dict[str, str]]:
    """Return uncached batches and fingerprints computed for all batches."""
    missing: List[List[str]] = []
    fingerprints: Dict[str, str] = {}
    for batch in batches:
        items = [str(item) for item in batch]
        key = compute_target_cache_key(items)
        fingerprint = fingerprint_for_targets(items)
        fingerprints[key] = fingerprint or ''
        entry = cache_entries.get(key)
        entry_mapping = mapping_or_empty(entry)
        if not entry_mapping or not _cache_entry_matches(entry_mapping, fingerprint):
            missing.append(items)
    return missing, fingerprints


def run_cached_batches(
    *,
    targets: Sequence[str],
    cache_entries: Mapping[str, object],
    batch_builder: Callable[[Sequence[str]], Sequence[Sequence[str]]],
    fingerprint_for_targets: Callable[[Sequence[str]], Optional[str]],
    run_batches: Callable[[List[List[str]]], int],
    save_batches: Callable[[List[List[str]], Dict[str, str]], None],
    emit_cache_hit: Callable[[], None],
) -> int:
    """Run only uncached target batches and persist fingerprints after success."""
    batches = [list(batch) for batch in batch_builder(list(targets))]
    missing_batches, fingerprints = resolve_missing_batches(
        batches,
        cache_entries,
        fingerprint_for_targets=fingerprint_for_targets,
    )
    if not missing_batches or _whole_target_cache_hit(
        targets,
        cache_entries,
        fingerprint_for_targets=fingerprint_for_targets,
    ):
        emit_cache_hit()
        return 0

    exit_code = run_batches(missing_batches)
    if exit_code == 0:
        save_batches(missing_batches, fingerprints)
    return exit_code


def update_batch_cache_entries(
    *,
    path: Optional[Path],
    entries: Dict[str, object],
    version: int,
    batches: Sequence[Sequence[str]],
    fingerprints: Mapping[str, str],
    save_entries: Callable[..., None] = workflow_cache.save_cache_entries,
) -> None:
    """Persist successful batch fingerprints into the shared cache payload."""
    for batch in batches:
        key = compute_target_cache_key([str(item) for item in batch])
        fingerprint = str(fingerprints.get(key) or '')
        if not fingerprint:
            continue
        entries[key] = {'fingerprint': fingerprint}
    save_entries(path=path, entries=entries, version=version)


def run_scoped_batch_cache_if_possible(
    *,
    root: Path,
    targets: Sequence[str],
    spec: ScopedBatchCacheSpec,
    batch_builder: Callable[[Sequence[str]], Sequence[Sequence[str]]],
    fingerprint_for_targets: Callable[[Sequence[str]], Optional[str]],
    run_batches: Callable[[List[List[str]]], int],
    emit_cache_hit: Callable[[], None],
    cache_enabled_value: Optional[bool] = None,
    cache_path_value: Optional[str] = None,
    can_cache_context: Optional[Callable[[], bool]] = None,
) -> Optional[int]:
    """Run one scoped batch cache lifecycle when enabled and target-safe."""
    if not workflow_cache.resolve_cache_enabled(
        value=cache_enabled_value,
        env_name=spec.cache_env,
        default=False,
    ):
        return None
    if not can_cache_file_targets(root, targets, suffixes=set(spec.suffixes)):
        return None
    if can_cache_context is not None and not can_cache_context():
        return None
    cache_path = workflow_cache.resolve_cache_path(
        root=root,
        value=cache_path_value,
        env_name=spec.cache_path_env,
        default_path=spec.default_path,
    )
    cache_entries = workflow_cache.load_cache_entries(cache_path, expected_version=spec.version)
    return run_cached_batches(
        targets=targets,
        cache_entries=cache_entries,
        batch_builder=batch_builder,
        fingerprint_for_targets=fingerprint_for_targets,
        run_batches=run_batches,
        save_batches=lambda batches, fingerprints: update_batch_cache_entries(
            path=cache_path,
            entries=cache_entries,
            version=spec.version,
            batches=batches,
            fingerprints=fingerprints,
        ),
        emit_cache_hit=emit_cache_hit,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _fingerprint_paths(
    root: Path,
    *,
    targets: Sequence[str],
    static_paths: Sequence[Path],
) -> List[Path]:
    paths: List[Path] = []
    for path in static_paths:
        paths.append(Path(path))
    for target in targets:
        paths.append(root / str(target))
    return paths


def _normalize_suffixes(suffixes: Optional[Set[str]]) -> Set[str]:
    if not suffixes:
        return set()
    normalized = set()
    for raw in suffixes:
        suffix = str(raw or '').strip().lower()
        if suffix == '':
            normalized.add('')
            continue
        if not suffix.startswith('.'):
            suffix = '.' + suffix
        normalized.add(suffix)
    return normalized


def _whole_target_cache_hit(
    targets: Sequence[str],
    cache_entries: Mapping[str, object],
    *,
    fingerprint_for_targets: Callable[[Sequence[str]], Optional[str]],
) -> bool:
    whole_key = compute_target_cache_key(list(targets))
    whole_entry = cache_entries.get(whole_key)
    if not isinstance(whole_entry, Mapping):
        return False
    return _cache_entry_matches(
        mapping_or_empty(whole_entry), fingerprint_for_targets(list(targets))
    )


def _cache_entry_matches(entry: Mapping[str, object], fingerprint: Optional[str]) -> bool:
    return bool(fingerprint) and str(entry.get('fingerprint') or '') == fingerprint


def _update_digest_for_path(digest: 'hashlib._Hash', path: Path, *, root: Path) -> None:
    resolved = path if path.is_absolute() else root / path
    try:
        rel = resolved.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        rel = resolved.as_posix()
    digest.update(rel.encode('utf-8'))
    digest.update(b'\0')
    if not resolved.is_file():
        digest.update(b'MISSING')
        digest.update(b'\0')
        return
    digest.update(resolved.read_bytes())
    digest.update(b'\0')
