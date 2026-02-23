"""Smoke check for artifact hygiene (root artifact guard)."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List

from scripts._shared._bootstrap import bootstrap_script
from scripts._shared._logging import emit_line
from scripts._shared._script_utils import repo_root
from scripts.checks import check_root_artifacts

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

# ============================================================================
# Helpers
# ============================================================================


def _collect_offenders(root: Path) -> List[Path]:
    """Return collect offenders."""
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


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    root = repo_root()
    offenders = _collect_offenders(root)
    if offenders:
        emit_line('Artifact hygiene smoke failed:')
        for path in offenders:
            emit_line(f'- {path.relative_to(root)}')
        emit_line('Use var/ for artifacts and clean root with RUN-51 when needed.')
        return 1
    emit_line('Artifact hygiene smoke passed.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
