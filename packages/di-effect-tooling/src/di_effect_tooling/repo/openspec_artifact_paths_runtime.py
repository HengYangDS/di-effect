"""Shared runtime helpers for the OpenSpec artifact-path contract.

Responsibility: own cache and fingerprint logic for OpenSpec artifact-path checks.
Usage: import from preflight cache helpers and the script entrypoint.
Boundary: local filesystem reads only; no CLI or process execution.
"""

# ============================================================================
# Imports
# ============================================================================

import hashlib
import re
from pathlib import Path
from typing import Iterable
from typing import List
from typing import Optional
from typing import Pattern
from typing import Tuple

from di_effect_stdlib.io.text import read_lines

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'CACHE_ENV',
    'CACHE_KEY',
    'CACHE_PATH_ENV',
    'CACHE_VERSION',
    'DEFAULT_CACHE_PATH',
    'collect_issues',
    'compute_fingerprint',
    'scan_paths',
]

# ============================================================================
# Types and Constants
# ============================================================================

_ARCHIVE_BUCKET_RE = re.compile(r'^\d{4}-\d{2}$')
_CACHE_INPUT_PATHS = (
    Path('packages/di-effect-stdlib/src/di_effect_stdlib/io/text.py'),
    Path('packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_artifact_defaults.py'),
    Path(
        'packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_artifact_paths_runtime.py'
    ),
)
_LEGACY_PATH_PATTERNS: Tuple[Tuple[str, Pattern[str]], ...] = (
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
_SCAN_GLOBS = (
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
CACHE_ENV = 'DI_EFFECT_OPENSPEC_ARTIFACT_PATHS_CACHE'
CACHE_PATH_ENV = 'DI_EFFECT_OPENSPEC_ARTIFACT_PATHS_CACHE_PATH'
CACHE_VERSION = 1
DEFAULT_CACHE_PATH = Path('var/cache/docs/openspec_artifact_paths.json')
CACHE_KEY = 'openspec_artifact_paths'

# ============================================================================
# Public API
# ============================================================================


def scan_paths(root: Path) -> List[Path]:
    """Return unique governed text files covered by the contract."""
    paths: List[Path] = []
    seen = set()
    for pattern in _SCAN_GLOBS:
        for path in root.glob(pattern):
            if not path.is_file():
                continue
            rel = path.relative_to(root).as_posix()
            if rel in seen:
                continue
            seen.add(rel)
            paths.append(path)
    return sorted(paths)


def compute_fingerprint(root: Path) -> Optional[str]:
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


def collect_issues(root: Path, paths: Iterable[Path]) -> List[str]:
    """Return legacy OpenSpec artifact-path issues from governed files."""
    issues: List[str] = []
    for path in paths:
        try:
            lines = read_lines(path, encoding='utf-8')
        except OSError:
            continue
        rel = path.relative_to(root).as_posix()
        for idx, line in enumerate(lines, 1):
            for marker, pattern in _LEGACY_PATH_PATTERNS:
                if pattern.search(line) is None:
                    continue
                issues.append("{0}:{1} contains legacy marker '{2}'".format(rel, idx, marker))
    issues.extend(_collect_noncanonical_archive_structure_issues(root))
    return issues


# ============================================================================
# Private Helpers
# ============================================================================


def _safe_resolve(path: Path) -> Path:
    """Resolve a path and fall back to the raw value when resolution fails."""
    try:
        return path.resolve()
    except OSError:
        return path


def _archive_bucket_paths(root: Path) -> List[Path]:
    """Return legacy monthly archive bucket directories under the archive root."""
    archive_root = root / 'openspec' / 'changes' / 'archive'
    if not archive_root.is_dir():
        return []
    return sorted(
        bucket
        for bucket in archive_root.iterdir()
        if bucket.is_dir() and _ARCHIVE_BUCKET_RE.match(bucket.name)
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

    for path in scan_paths(root):
        _add(path)
    for bucket in _archive_bucket_paths(root):
        _add(bucket)
    for rel_path in _CACHE_INPUT_PATHS:
        _add(root / rel_path)
    return sorted(inputs)


def _collect_noncanonical_archive_structure_issues(root: Path) -> List[str]:
    """Return issues for legacy monthly archive bucket directories."""
    issues: List[str] = []
    for bucket in _archive_bucket_paths(root):
        rel = bucket.relative_to(root).as_posix()
        issues.append('{0} uses legacy OpenSpec archive bucket layout'.format(rel))
    return issues
