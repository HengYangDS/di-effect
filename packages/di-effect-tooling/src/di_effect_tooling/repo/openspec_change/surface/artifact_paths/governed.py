"""OpenSpec artifact-path governed text discovery helpers.

Responsibility: discover the governed text files scanned by artifact-path policy.
Usage: imported by artifact-path inspection and cache helpers.
Boundary: governed path collection only; artifact inspection and cache logic stay elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List

# ============================================================================
# Types and Constants
# ============================================================================

_GOVERNED_GLOBS = (
    'docs/**/*.md',
    'openspec/**/*.md',
    '.config/ci/**/*.md',
    '.config/ci/**/*.yml',
    '.config/ci/**/*.yaml',
    '.github/workflows/*.yml',
    '.github/workflows/*.yaml',
    '.gitlab-ci.yml',
)

# ============================================================================
# Public API
# ============================================================================


def collect_governed_paths(root: Path) -> List[Path]:
    """Return unique governed text paths for OpenSpec artifact-path validation."""
    paths: List[Path] = []
    seen = set()
    for pattern in _GOVERNED_GLOBS:
        for path in root.glob(pattern):
            if not path.is_file():
                continue
            rel = path.relative_to(root).as_posix()
            if rel in seen:
                continue
            seen.add(rel)
            paths.append(path)
    return sorted(paths)
