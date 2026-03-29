"""Fail if non-canonical artifact paths appear in docs."""

# ============================================================================
# Imports
# ============================================================================

import hashlib
from pathlib import Path
from typing import Optional

from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.check_reporting import emit_check_failure_report
from di_effect_tooling.cli.check_reporting import emit_check_skip
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.docs.paths import resolve_doc_paths
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.e2e_artifact_defaults import E2E_ARTIFACTS_ROOT
from di_effect_tooling.repo.noncanonical_artifact_paths_policy import (
    NONCANONICAL_ARTIFACT_PATHS_CACHE_ENV,
)
from di_effect_tooling.repo.noncanonical_artifact_paths_policy import (
    NONCANONICAL_ARTIFACT_PATHS_CACHE_PATH_ENV,
)
from di_effect_tooling.repo.noncanonical_artifact_paths_policy import (
    NONCANONICAL_ARTIFACT_PATHS_CACHE_VERSION,
)
from di_effect_tooling.repo.noncanonical_artifact_paths_policy import (
    NONCANONICAL_ARTIFACT_PATHS_DEFAULT_CACHE_PATH,
)
from di_effect_tooling.repo.noncanonical_artifact_paths_policy import (
    NONCANONICAL_ARTIFACT_PATHS_MARKERS,
)
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.workflow.cache import load_cache_entries
from di_effect_tooling.workflow.cache import resolve_cache_enabled
from di_effect_tooling.workflow.cache import resolve_cache_path
from di_effect_tooling.workflow.cache import save_cache_entries

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))


NONCANONICAL_MARKERS = tuple(NONCANONICAL_ARTIFACT_PATHS_MARKERS)
CACHE_ENV = NONCANONICAL_ARTIFACT_PATHS_CACHE_ENV
CACHE_PATH_ENV = NONCANONICAL_ARTIFACT_PATHS_CACHE_PATH_ENV
CACHE_VERSION = NONCANONICAL_ARTIFACT_PATHS_CACHE_VERSION
DEFAULT_CACHE_PATH = Path(NONCANONICAL_ARTIFACT_PATHS_DEFAULT_CACHE_PATH)

# ============================================================================
# Helpers
# ============================================================================


def _resolve_cache_enabled() -> bool:
    """Return True when cache usage is enabled via environment."""
    return resolve_cache_enabled(value=None, env_name=CACHE_ENV, default=False)


def _resolve_cache_path(root: Path) -> Path:
    """Resolve the cache file path."""
    return resolve_cache_path(
        root=root,
        value=None,
        env_name=CACHE_PATH_ENV,
        default_path=DEFAULT_CACHE_PATH,
    )


def _cache_key() -> str:
    """Return the cache key for artifact marker entries."""
    return 'artifact_path_markers'


def _load_cache(path: Path) -> dict:
    """Load cached entries from disk."""
    return load_cache_entries(path, expected_version=CACHE_VERSION)


def _save_cache(path: Path, entries: dict) -> None:
    """Write cache entries to disk."""
    save_cache_entries(path=path, entries=entries, version=CACHE_VERSION)


def _append_stat_tokens(tokens: list, paths: list) -> bool:
    """Append file stat tokens for cache fingerprinting."""
    for path in paths:
        try:
            stat = path.stat()
        except OSError:
            return False
        tokens.append('{0}:{1}:{2}'.format(path.as_posix(), stat.st_mtime_ns, stat.st_size))
    return True


def _compute_fingerprint(root: Path, docs_root: Path) -> Optional[str]:
    """Compute a fingerprint of the docs inputs for cache validation."""
    tokens = ['version:{0}'.format(CACHE_VERSION)]
    if not _append_stat_tokens(tokens, [Path(__file__).resolve()]):
        return None
    doc_paths = resolve_doc_paths(docs_root, repo_root=root)
    if doc_paths and not _append_stat_tokens(tokens, sorted(doc_paths)):
        return None
    if not doc_paths:
        tokens.append('docs:none')
    return hashlib.sha256('\n'.join(tokens).encode('utf-8')).hexdigest()


# ============================================================================
# Main
# ============================================================================


def main() -> int:  # noqa: C901
    """Run the non-canonical artifact path check."""
    root = repo_root()
    docs_root = root / 'docs'
    if not docs_root.exists():
        emit_check_skip('Non-canonical artifact paths', reason='docs/ directory not found')
        return 0
    cache_enabled = _resolve_cache_enabled()
    cache_path = _resolve_cache_path(root) if cache_enabled else None
    cache_entries = _load_cache(cache_path) if cache_enabled and cache_path else None
    fingerprint = None
    if cache_entries is not None:
        fingerprint = _compute_fingerprint(root, docs_root)
        if fingerprint:
            cached = cache_entries.get(_cache_key(), {})
            if cached.get('fingerprint') == fingerprint:
                emit_check_skip('Non-canonical artifact paths', reason='cache hit')
                return 0

    offenders = []
    for path in resolve_doc_paths(docs_root, repo_root=root):
        try:
            lines = read_text(path, encoding='utf-8-sig', errors='replace').splitlines()
        except OSError:
            continue
        for idx, line in enumerate(lines, 1):
            for marker in NONCANONICAL_MARKERS:
                if marker in line:
                    rel = path.relative_to(root).as_posix()
                    offenders.append(f"{rel}:{idx} contains non-canonical path '{marker}'")
                    break

    if offenders:
        emit_check_failure_report(
            'Non-canonical artifact paths',
            issues=offenders,
            hint='use var/evidence and {0}/* instead'.format(E2E_ARTIFACTS_ROOT),
        )
        return 1

    if cache_entries is not None and cache_path is not None and fingerprint:
        cache_entries[_cache_key()] = {'fingerprint': fingerprint}
        _save_cache(cache_path, cache_entries)
    emit_check_success('Non-canonical artifact paths')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
