"""Shared runtime helpers for governance mapping generation.

Responsibility: own cache keys, fingerprint inputs, and output hashing for governance mapping.
Usage: import from the generator script and policy preflight cache helpers.
Boundary: local filesystem reads only; no CLI or process execution.
"""

# ============================================================================
# Imports
# ============================================================================

import hashlib
from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence

from di_effect_tooling.repo.config_layout_policy import CONFIG_LAYOUT_POLICY_PATH
from di_effect_tooling.repo.governance_reporting_policy import GOVERNANCE_REPORTING_POLICY_PATH

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'CACHE_ENV',
    'CACHE_PATH_ENV',
    'CACHE_VERSION',
    'DEFAULT_CACHE_PATH',
    'abs_output_path',
    'cache_key',
    'compute_fingerprint',
    'compute_output_fingerprints',
]

# ============================================================================
# Types and Constants
# ============================================================================

_SCAN_ROOTS = (
    Path('scripts'),
    Path('packages/di-effect-tooling/src'),
)
_CACHE_INPUT_PATHS = (
    Path(CONFIG_LAYOUT_POLICY_PATH),
    Path(GOVERNANCE_REPORTING_POLICY_PATH),
    Path('packages/di-effect-tooling/src/di_effect_tooling/repo/governance_mapping_runtime.py'),
)
CACHE_ENV = 'DI_EFFECT_GOVERNANCE_MAPPING_CACHE'
CACHE_PATH_ENV = 'DI_EFFECT_GOVERNANCE_MAPPING_CACHE_PATH'
CACHE_VERSION = 1
DEFAULT_CACHE_PATH = Path('var/cache/governance/governance_mapping.json')

# ============================================================================
# Public API
# ============================================================================


def abs_output_path(root: Path, path: Path) -> Path:
    """Return one absolute artifact path without creating parent directories."""
    return path if path.is_absolute() else (root / path)


def cache_key(output_json: Path, output_md: Path, docs_output: Path) -> str:
    """Return cache key for one output artifact set."""
    return '{0}|{1}|{2}'.format(
        output_json.as_posix(),
        output_md.as_posix(),
        docs_output.as_posix(),
    )


def compute_fingerprint(root: Path) -> Optional[str]:
    """Compute a fingerprint for governance mapping inputs."""
    tokens: List[str] = []
    for path in _iter_cache_input_paths(root):
        try:
            resolved = path.resolve()
            stat = resolved.stat()
        except OSError:
            return None
        tokens.append('{0}:{1}:{2}'.format(resolved.as_posix(), stat.st_mtime_ns, stat.st_size))
    if not tokens:
        return None
    return hashlib.sha256('\n'.join(tokens).encode('utf-8')).hexdigest()


def compute_output_fingerprints(paths: Sequence[Path]) -> Optional[Dict[str, str]]:
    """Return content fingerprints for output artifacts."""
    fingerprints: Dict[str, str] = {}
    for path in paths:
        if not path.is_file():
            return None
        try:
            data = path.read_bytes()
        except OSError:
            return None
        fingerprints[path.as_posix()] = hashlib.sha256(data).hexdigest()
    return fingerprints


# ============================================================================
# Private Helpers
# ============================================================================


def _iter_cache_input_paths(root: Path) -> List[Path]:
    """Return sorted input paths that affect governance mapping artifacts."""
    paths: List[Path] = []
    for rel_root in _SCAN_ROOTS:
        scan_root = root / rel_root
        if not scan_root.exists():
            continue
        paths.extend(path for path in sorted(scan_root.rglob('*.py')) if path.is_file())
    for rel_path in _CACHE_INPUT_PATHS:
        path = root / rel_path
        if path.is_file():
            paths.append(path)
    return paths
