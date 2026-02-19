"""Smoke check for artifact hygiene (root artifact guard)."""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from typing import List

from scripts._shared._bootstrap import configure_pycache_prefix
from scripts._shared._script_utils import repo_root
from scripts.checks import check_root_artifacts

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = Path(__file__).resolve().parents[2]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))
configure_pycache_prefix(SCRIPT_ROOT)

# ============================================================================
# Helpers
# ============================================================================


def _collect_offenders(root: Path) -> List[Path]:
    """Internal helper for collect offenders."""
    offenders = [
        root / name for name in check_root_artifacts.ROOT_ARTIFACTS if (root / name).exists()
    ]
    for pattern in check_root_artifacts.ROOT_GLOBS:
        offenders.extend(root.glob(pattern))
    seen = set()
    unique = []
    for path in offenders:
        resolved = path.resolve()
        if resolved in seen:
            continue
        seen.add(resolved)
        unique.append(path)
    return unique


def main() -> int:
    root = repo_root()
    offenders = _collect_offenders(root)
    if offenders:
        print('Artifact hygiene smoke failed:')
        for path in offenders:
            print(f'- {path.relative_to(root)}')
        print('Use var/ for artifacts and clean root with RUN-51 when needed.')
        return 1
    print('Artifact hygiene smoke passed.')
    return 0


# ============================================================================
# Main
# ============================================================================

if __name__ == '__main__':
    raise SystemExit(main())
