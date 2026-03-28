"""Enforce OpenSpec active change completeness and proposal-capability consistency."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List

from di_effect_tooling.cli.check_reporting import emit_check_skip
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.openspec_change_aggregate import read_active_change_aggregates
from di_effect_tooling.repo.openspec_change_contract import REQUIRED_ACTIVE_CHANGE_ARTIFACTS
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

REQUIRED_ARTIFACTS = REQUIRED_ACTIVE_CHANGE_ARTIFACTS

# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    root = repo_root()
    aggregates = read_active_change_aggregates(root)

    if not aggregates:
        emit_check_skip('OpenSpec change completeness', reason='no active change folders found')
        return 0

    all_errors: List[str] = []
    all_warnings: List[str] = []

    for aggregate in aggregates:
        all_errors.extend(aggregate.errors)
        all_warnings.extend(aggregate.warnings)

    for warning in all_warnings:
        emit_line(f'[WARN] {warning}')

    if all_errors:
        emit_line('')
        emit_line('OpenSpec change completeness check FAILED.')
        for error in all_errors:
            emit_line(f'  - {error}')
        emit_line('')
        emit_line(
            'Each active change folder must contain at least: '
            + ', '.join(REQUIRED_ARTIFACTS)
            + ', one delta spec under specs/<capability>/spec.md, a valid proposal capability contract, '
            'optional dynamic facet metadata that matches the tracked registry, and a synchronized tasks.md status block.'
        )
        return 1

    emit_line(f'All {len(aggregates)} active change folder(s) are complete.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
