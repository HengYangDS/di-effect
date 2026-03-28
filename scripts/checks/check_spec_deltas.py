"""Require OpenSpec capability deltas when code changes."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Tuple

from di_effect_tooling.cli.check_reporting import emit_check_skip
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.git.commands import git_changed_files
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.openspec_change_findings import render_change_findings
from di_effect_tooling.repo.openspec_changed_surface_aggregate import (
    OpenSpecChangedSurfaceAggregate,
)
from di_effect_tooling.repo.openspec_changed_surface_aggregate import (
    read_openspec_changed_surface_aggregate,
)
from di_effect_tooling.repo.openspec_routing_findings import render_routing_findings
from di_effect_tooling.repo.openspec_spec_findings import render_spec_findings
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

# ============================================================================
# Helpers
# ============================================================================


def _gate_issues(surface_aggregate: OpenSpecChangedSurfaceAggregate) -> Tuple[str, ...]:
    """Return rendered blocking issues for the spec-delta gate."""
    return render_spec_findings(surface_aggregate.changed_spec_aggregate.blocking_findings) + (
        render_change_findings(surface_aggregate.changed_change_aggregate.blocking_findings)
    )


def _emit_routing_diagnostics(surface_aggregate: OpenSpecChangedSurfaceAggregate) -> None:
    """Emit supplemental routing diagnostics without affecting the gate result."""
    governance_issues = render_routing_findings(
        surface_aggregate.routing_surface_aggregate.governance_findings
    )
    if governance_issues:
        emit_line('Supplemental OpenSpec routing governance diagnostics (non-gating):')
        for issue in governance_issues:
            emit_line(f'- {issue}')

    routing_issues = render_routing_findings(surface_aggregate.routing_surface_aggregate.findings)
    if routing_issues:
        emit_line('Supplemental OpenSpec routing diagnostics (non-gating):')
        for issue in routing_issues:
            emit_line(f'- {issue}')


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    root = repo_root()
    changed = git_changed_files(root, base=None, head=None)
    if not changed:
        emit_check_skip('Spec delta', reason='no changed files')
        return 0

    surface_aggregate = read_openspec_changed_surface_aggregate(root, changed)
    surface = surface_aggregate.surface

    if not surface.code_touched:
        emit_check_skip('Spec delta', reason='no code changes')
        return 0

    if surface.spec_touched:
        issues = _gate_issues(surface_aggregate)
        if issues:
            emit_line('OpenSpec validation failed.')
            for issue in issues:
                emit_line(f'- {issue}')
            _emit_routing_diagnostics(surface_aggregate)
            return 1
        emit_line('Spec delta detected.')
        return 0

    emit_line('Spec delta required for code changes.')
    emit_line(
        'Create a change folder under openspec/changes/<slug>/ with proposal.md, tasks.md, '
        'and a delta spec under specs/<capability>/spec.md, or update a live capability spec at '
        'openspec/specs/<capability>/spec.md.'
    )
    return 1


if __name__ == '__main__':
    raise SystemExit(main())
