"""Fail if tool state directories exist under tools/."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List

from di_effect_stdlib.io.path_scan import iter_paths_by_root_glob
from di_effect_tooling.artifacts.policy import TOOLS_CACHE_PATTERNS
from di_effect_tooling.artifacts.policy import TOOLS_STATE_PATTERNS
from di_effect_tooling.cli.check_reporting import emit_check_failure_report
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

# ============================================================================
# Helpers
# ============================================================================


def _sorted_paths(paths: List[Path]) -> List[Path]:
    """Return paths sorted by stable POSIX rendering."""
    return sorted(paths, key=lambda path: path.as_posix())


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    root = repo_root()
    state_targets = _sorted_paths(iter_paths_by_root_glob(root, TOOLS_STATE_PATTERNS))
    cache_targets = _sorted_paths(iter_paths_by_root_glob(root, TOOLS_CACHE_PATTERNS))
    if not state_targets and not cache_targets:
        emit_check_success('Tools state')
        return 0

    issues = ['tool state: {0}'.format(path.relative_to(root).as_posix()) for path in state_targets]
    issues.extend(
        'tool cache: {0}'.format(path.relative_to(root).as_posix()) for path in cache_targets
    )
    emit_check_failure_report(
        'Tools state',
        issues=issues,
        hint='move tool state under var/tools and remove tool cache directories from tools/',
        issue_title='Unexpected entries',
    )
    return 1


if __name__ == '__main__':
    raise SystemExit(main())
