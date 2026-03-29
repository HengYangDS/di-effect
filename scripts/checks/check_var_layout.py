"""Fail if var/ contains non-canonical top-level entries."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List

from di_effect_tooling.artifacts.policy import VAR_CANONICAL_DIRS
from di_effect_tooling.cli.check_reporting import emit_check_failure_report
from di_effect_tooling.cli.check_reporting import emit_check_skip
from di_effect_tooling.cli.check_reporting import emit_check_success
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
    var_root = root / 'var'
    if not var_root.exists():
        emit_check_skip('Var layout', reason='var/ directory not found')
        return 0

    offenders: List[Path] = []
    for entry in sorted(var_root.iterdir()):
        name = entry.name
        if name in VAR_CANONICAL_DIRS:
            if entry.is_file():
                offenders.append(entry)
            continue
        offenders.append(entry)

    if offenders:
        emit_check_failure_report(
            'Var layout',
            issues=[entry.relative_to(root).as_posix() for entry in offenders],
            hint='use RUN-50 to normalize the var/ layout',
            issue_title='Unexpected entries',
        )
        return 1

    emit_check_success('Var layout')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
