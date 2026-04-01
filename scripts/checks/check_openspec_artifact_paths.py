"""Fail when legacy OpenSpec artifact or workflow paths appear in governed text files."""

# ============================================================================
# Imports
# ============================================================================

import hashlib
import re
from pathlib import Path
from typing import Iterable
from typing import List
from typing import Optional

from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.check_reporting import emit_check_failure_report
from di_effect_tooling.cli.check_reporting import emit_check_skip
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.openspec_artifact_defaults import OPENSPEC_TOOLCHAIN_PROBE_REPORT_PREFIX
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.workflow.cache import load_cache_entries
from di_effect_tooling.workflow.cache import resolve_cache_enabled as workflow_resolve_cache_enabled
from di_effect_tooling.workflow.cache import resolve_cache_path as workflow_resolve_cache_path
from di_effect_tooling.workflow.cache import save_cache_entries

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
ARCHIVE_BUCKET_RE = re.compile(r'^\d{4}-\d{2}$')
CACHE_ENV = 'DI_EFFECT_OPENSPEC_ARTIFACT_PATHS_CACHE'
CACHE_PATH_ENV = 'DI_EFFECT_OPENSPEC_ARTIFACT_PATHS_CACHE_PATH'
CACHE_VERSION = 1
DEFAULT_CACHE_PATH = Path('var/cache/docs/openspec_artifact_paths.json')
_CACHE_KEY = 'openspec_artifact_paths'
_CACHE_INPUT_PATHS = (
    Path('packages/di-effect-stdlib/src/di_effect_stdlib/io/text.py'),
    Path('packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_artifact_defaults.py'),
)

LEGACY_PATH_PATTERNS = (
    (
        'artifacts/spec_toolchain_probe.live.json',
        re.compile(r'artifacts/spec_toolchain_probe\.live\.json'),
    ),
    (
        'var/artifacts/specs/spec_toolchain_probe',
        re.compile(r'var/artifacts/specs/spec_toolchain_probe'),
    ),
    (
        'openspec/changes/active/',
        re.compile(r'openspec/changes/active(?=/|`|\s|[),.;:!?]|$)'),
    ),
    (
        'openspec/specs/active/',
        re.compile(r'openspec/specs/active(?=/|`|\s|[),.;:!?]|$)'),
    ),
    (
        'openspec/specs/archive/',
        re.compile(r'openspec/specs/archive(?=/|`|\s|[),.;:!?]|$)'),
    ),
    (
        'openspec/decisions/active/',
        re.compile(r'openspec/decisions/active(?=/|`|\s|[),.;:!?]|$)'),
    ),
    (
        'openspec/decisions/archive/',
        re.compile(r'openspec/decisions/archive(?=/|`|\s|[),.;:!?]|$)'),
    ),
    (
        'openspec/changes/archive/YYYY-MM/',
        re.compile(r'openspec/changes/archive/\d{4}-\d{2}(?=/|`|\s|[),.;:!?]|$)'),
    ),
)

SCAN_GLOBS = (
    'docs/**/*.md',
    'openspec/**/*.md',
    'scripts/**/*.md',
    '.config/ci/**/*.md',
    '.config/ci/**/*.yml',
    '.config/ci/**/*.yaml',
    '.github/workflows/*.yml',
    '.github/workflows/*.yaml',
    '.gitlab-ci.yml',
)

# ============================================================================
# Helpers
# ============================================================================


def _safe_resolve(path: Path) -> Path:
    """Resolve a path and fall back to the raw value when resolution fails."""
    try:
        return path.resolve()
    except OSError:
        return path


def _resolve_cache_enabled() -> bool:
    """Return whether OpenSpec artifact-path cache is enabled."""
    return workflow_resolve_cache_enabled(value=None, env_name=CACHE_ENV, default=False)


def _resolve_cache_path(root: Path) -> Path:
    """Return the OpenSpec artifact-path cache path."""
    return workflow_resolve_cache_path(
        root=root,
        value=None,
        env_name=CACHE_PATH_ENV,
        default_path=DEFAULT_CACHE_PATH,
    )


def _scan_paths(root: Path) -> List[Path]:
    """Return unique scan paths covered by the contract."""
    paths: List[Path] = []
    seen = set()
    for pattern in SCAN_GLOBS:
        for path in root.glob(pattern):
            if not path.is_file():
                continue
            rel = path.relative_to(root).as_posix()
            if rel in seen:
                continue
            seen.add(rel)
            paths.append(path)
    return sorted(paths)


def _archive_bucket_paths(root: Path) -> List[Path]:
    """Return legacy monthly archive bucket directories under the archive root."""
    archive_root = root / 'openspec' / 'changes' / 'archive'
    if not archive_root.is_dir():
        return []
    return sorted(
        bucket
        for bucket in archive_root.iterdir()
        if bucket.is_dir() and ARCHIVE_BUCKET_RE.match(bucket.name)
    )


def _iter_cache_input_paths(root: Path) -> List[Path]:
    """Return cache inputs for OpenSpec artifact-path scans."""
    inputs: List[Path] = []
    seen = set()

    def _add(path: Path) -> None:
        resolved = _safe_resolve(path)
        if not resolved.exists() or resolved in seen:
            return
        seen.add(resolved)
        inputs.append(resolved)

    for path in _scan_paths(root):
        _add(path)
    for bucket in _archive_bucket_paths(root):
        _add(bucket)
    for rel_path in _CACHE_INPUT_PATHS:
        _add(root / rel_path)
    _add(Path(__file__))
    return sorted(inputs)


def _compute_fingerprint(root: Path) -> Optional[str]:
    """Return a fingerprint for one OpenSpec artifact-path scan."""
    tokens: List[str] = []
    for path in _iter_cache_input_paths(root):
        try:
            stat = path.stat()
        except OSError:
            return None
        tokens.append('{0}:{1}:{2}'.format(path.as_posix(), stat.st_mtime_ns, stat.st_size))
    if not tokens:
        return None
    return hashlib.sha256('\n'.join(tokens).encode('utf-8')).hexdigest()


def _update_cache(cache_path: Path, cache_entries: dict, fingerprint: str) -> None:
    """Persist one successful OpenSpec artifact-path cache entry."""
    cache_entries[_CACHE_KEY] = {'fingerprint': fingerprint}
    save_cache_entries(path=cache_path, entries=cache_entries, version=CACHE_VERSION)


def _collect_issues(root: Path, paths: Iterable[Path]) -> List[str]:
    """Return legacy path issues from files."""
    issues: List[str] = []
    for path in paths:
        try:
            lines = read_text(path, encoding='utf-8-sig', errors='replace').splitlines()
        except OSError:
            continue
        rel = path.relative_to(root).as_posix()
        for idx, line in enumerate(lines, 1):
            for marker, pattern in LEGACY_PATH_PATTERNS:
                if pattern.search(line) is None:
                    continue
                issues.append("{0}:{1} contains legacy marker '{2}'".format(rel, idx, marker))
    issues.extend(_collect_noncanonical_archive_structure_issues(root))
    return issues


def _collect_noncanonical_archive_structure_issues(root: Path) -> List[str]:
    """Return issues for legacy monthly archive bucket directories."""
    issues: List[str] = []
    for bucket in _archive_bucket_paths(root):
        rel = bucket.relative_to(root).as_posix()
        issues.append('{0} uses legacy OpenSpec archive bucket layout'.format(rel))
    return issues


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    root = repo_root()
    cache_path: Optional[Path] = None
    cache_entries = None
    fingerprint: Optional[str] = None
    if _resolve_cache_enabled():
        cache_path = _resolve_cache_path(root)
        cache_entries = load_cache_entries(cache_path, expected_version=CACHE_VERSION)
        fingerprint = _compute_fingerprint(root)
        cached = cache_entries.get(_CACHE_KEY, {}) if fingerprint else {}
        if fingerprint and isinstance(cached, dict) and cached.get('fingerprint') == fingerprint:
            emit_check_skip('OpenSpec artifact path contract', reason='cache hit')
            return 0
    issues = _collect_issues(root, _scan_paths(root))
    if issues:
        emit_check_failure_report(
            'OpenSpec artifact path contract',
            issues=issues,
            hint='use {0}.<name>.json and canonical openspec change/spec/decision paths'.format(
                OPENSPEC_TOOLCHAIN_PROBE_REPORT_PREFIX
            ),
        )
        return 1
    if cache_path is not None and cache_entries is not None and fingerprint:
        _update_cache(cache_path, cache_entries, fingerprint)
    emit_check_success('OpenSpec artifact path contract')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
