"""CLI target path normalization helpers.

Responsibility: normalize CLI command source target paths for filtering and checks.
Usage: shared by completion generation and completion freshness checks.
Boundary: pure path normalization only; no CLI execution or filesystem writes.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Tuple

# ============================================================================
# Public API
# ============================================================================


def normalize_targets(root: Path, paths: List[Path]) -> Tuple[List[Tuple[str, bool]], bool]:
    """Normalize path targets for CLI-entry filtering."""
    targets: List[Tuple[str, bool]] = []
    include_cli_package = False
    for raw in paths:
        path = raw if raw.is_absolute() else (root / raw).resolve()
        if not path.exists():
            continue
        try:
            rel = path.relative_to(root).as_posix()
        except ValueError:
            continue
        if rel == 'packages/di-effect-cli' or rel.startswith('packages/di-effect-cli/'):
            include_cli_package = True
        if path.is_dir():
            prefix = rel.rstrip('/') + '/'
            targets.append((prefix, True))
        else:
            targets.append((rel, False))
    return targets, include_cli_package
