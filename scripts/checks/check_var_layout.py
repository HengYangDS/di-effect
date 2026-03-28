"""Fail if var/ contains non-canonical top-level entries."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List

from di_effect_tooling.artifacts.policy import VAR_CANONICAL_DIRS
from di_effect_tooling.cli.check_reporting import emit_check_skip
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
        emit_line('Unexpected entries found under var/:')
        for entry in offenders:
            emit_line(f'- {entry.relative_to(root)}')
        emit_line('Use RUN-50 to normalize the var/ layout.')
        return 1

    emit_line('var/ layout check passed.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
