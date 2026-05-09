"""Documentation directory depth check runtime."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Tuple

from di_effect_tooling.cli.reporting.checks.report import emit_check_error
from di_effect_tooling.docs.quality.scan_runtime import emit_findings

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_ROOT = 'docs'
DEFAULT_MAX_DEPTH = 3
EXEMPT_DIRS: Tuple[str, ...] = ('_build', '_generated', '_static', '_templates', 'research')

# ============================================================================
# Public API
# ============================================================================


def run(args: object) -> int:
    """Run the command workflow."""
    root = Path(str(getattr(args, 'root', DEFAULT_ROOT)))
    max_depth = int(getattr(args, 'max_depth', DEFAULT_MAX_DEPTH))
    if not root.is_dir():
        emit_check_error('Doc depth', reason=f'root directory does not exist: {root}')
        return 1
    violations = _find_deep_directories(root, max_depth=max_depth)
    return emit_findings(
        'Doc depth',
        [f'depth={depth} {rel.as_posix()}' for rel, depth in violations],
        rows=[('Root', root.as_posix()), ('Max depth', max_depth)],
        hint='flatten deep documentation directories or adjust exempt roots deliberately',
        success_detail=f'all directories under {root.as_posix()} are within depth {max_depth}',
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _find_deep_directories(
    root: Path, max_depth: int = DEFAULT_MAX_DEPTH, exempt: Tuple[str, ...] = EXEMPT_DIRS
) -> List[Tuple[Path, int]]:
    violations: List[Tuple[Path, int]] = []
    if not root.is_dir():
        return violations
    for dirpath in sorted(root.rglob('*')):
        if not dirpath.is_dir():
            continue
        rel = dirpath.relative_to(root)
        if rel.parts and rel.parts[0] in exempt:
            continue
        depth = len(rel.parts)
        if depth > max_depth:
            violations.append((rel, depth))
    return violations
