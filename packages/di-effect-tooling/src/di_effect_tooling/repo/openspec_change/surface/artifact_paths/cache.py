"""OpenSpec artifact-path cache helpers.

Responsibility: define cache contract constants and derive stable cache fingerprints.
Usage: imported by the artifact-path package facade and policy preflight/runtime surfaces.
Boundary: cache metadata and fingerprint inputs only; governed text scanning stays elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Optional

from di_effect_stdlib.io.paths import safe_resolve
from di_effect_tooling.repo.policy.contracts.fingerprint import compute_path_fingerprint

from .archive import _archive_bucket_paths
from .governed import collect_governed_paths

# ============================================================================
# Types and Constants
# ============================================================================

CACHE_ENV = 'DI_EFFECT_OPENSPEC_ARTIFACT_PATHS_CACHE'
CACHE_PATH_ENV = 'DI_EFFECT_OPENSPEC_ARTIFACT_PATHS_CACHE_PATH'
CACHE_VERSION = 1
DEFAULT_CACHE_PATH = Path('var/cache/docs/openspec_artifact_paths.json')
CACHE_KEY = 'openspec_artifact_paths'
_CACHE_INPUT_PATHS = (
    Path('packages/di-effect-stdlib/src/di_effect_stdlib/io/text.py'),
    Path('packages/di-effect-tooling/src/di_effect_tooling/repo/artifact_defaults.py'),
)

# ============================================================================
# Public API
# ============================================================================


def compute_fingerprint(root: Path) -> Optional[str]:
    """Return a fingerprint for one OpenSpec artifact-path validation scope."""
    return compute_path_fingerprint(_iter_cache_input_paths(root))


# ============================================================================
# Private Helpers
# ============================================================================


def _iter_cache_input_paths(root: Path) -> List[Path]:
    inputs: List[Path] = []
    seen = set()

    def _add(path: Path) -> None:
        resolved = safe_resolve(path)
        if not resolved.exists() or resolved in seen:
            return
        seen.add(resolved)
        inputs.append(resolved)

    for path in collect_governed_paths(root):
        _add(path)
    for bucket in _archive_bucket_paths(root):
        _add(bucket)
    for rel_path in _CACHE_INPUT_PATHS:
        _add(root / rel_path)
    _add(Path(__file__))
    return sorted(inputs)
