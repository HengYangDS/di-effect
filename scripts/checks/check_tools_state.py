"""Fail if tool state directories exist under tools/."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Iterable
from typing import List

from scripts._shared._artifact_policy import TOOLS_CACHE_PATTERNS
from scripts._shared._artifact_policy import TOOLS_STATE_PATTERNS
from scripts._shared._bootstrap import bootstrap_script
from scripts._shared._logging import emit_line
from scripts._shared._script_utils import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

# ============================================================================
# Helpers
# ============================================================================


def _expand_patterns(root: Path, patterns: Iterable[str]) -> List[Path]:
    """Expand patterns."""
    targets: List[Path] = []
    seen = set()
    for pattern in patterns:
        if any(char in pattern for char in '*?['):
            matches = list(root.glob(pattern))
        else:
            candidate = root / pattern
            matches = [candidate] if candidate.exists() else []
        for path in matches:
            if path == root or not path.exists():
                continue
            resolved = path.resolve()
            if resolved in seen:
                continue
            seen.add(resolved)
            targets.append(path)
    return targets


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    root = repo_root()
    state_targets = _expand_patterns(root, TOOLS_STATE_PATTERNS)
    cache_targets = _expand_patterns(root, TOOLS_CACHE_PATTERNS)
    if not state_targets and not cache_targets:
        emit_line('Tools state check passed.')
        return 0

    if state_targets:
        emit_line('Tool state detected under tools/:')
        for path in state_targets:
            emit_line(f'- {path.relative_to(root)}')
        emit_line('Move tool state under var/tools or run RUN-52 to normalize tool state.')
    if cache_targets:
        emit_line('Tool cache detected under tools/:')
        for path in cache_targets:
            emit_line(f'- {path.relative_to(root)}')
        emit_line('Remove tool cache directories (use RUN-51).')
    return 1


if __name__ == '__main__':
    raise SystemExit(main())
