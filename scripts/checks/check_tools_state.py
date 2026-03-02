"""Fail if tool state directories exist under tools/."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_stdlib.io.path_scan import iter_paths_by_root_glob
from di_effect_tooling.artifacts.policy import TOOLS_CACHE_PATTERNS
from di_effect_tooling.artifacts.policy import TOOLS_STATE_PATTERNS
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    root = repo_root()
    state_targets = iter_paths_by_root_glob(root, TOOLS_STATE_PATTERNS)
    cache_targets = iter_paths_by_root_glob(root, TOOLS_CACHE_PATTERNS)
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
