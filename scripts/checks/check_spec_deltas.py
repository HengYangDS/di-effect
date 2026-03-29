"""Require OpenSpec capability deltas when code changes."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Tuple

from di_effect_tooling.cli.check_reporting import emit_check_skip
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.cli.output import emit_report
from di_effect_tooling.cli.presentation import render_report
from di_effect_tooling.cli.presentation import render_section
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


def _routing_diagnostics(
    surface_aggregate: OpenSpecChangedSurfaceAggregate,
) -> Tuple[Tuple[str, ...], Tuple[str, ...]]:
    """Return supplemental routing diagnostics for the report."""
    governance_issues = tuple(
        render_routing_findings(surface_aggregate.routing_surface_aggregate.governance_findings)
    )
    routing_issues = tuple(
        render_routing_findings(surface_aggregate.routing_surface_aggregate.findings)
    )
    return governance_issues, routing_issues


def _render_validation_failure_report(
    surface_aggregate: OpenSpecChangedSurfaceAggregate,
    issues: Tuple[str, ...],
) -> str:
    """Render one structured failure report for invalid OpenSpec deltas."""
    surface = surface_aggregate.surface
    governance_issues, routing_issues = _routing_diagnostics(surface_aggregate)
    sections = [
        render_section(
            'Summary',
            rows=[
                ('Status', 'failed'),
                ('Changed paths', len(surface.normalized_paths)),
                ('Code touched', surface.code_touched),
                ('Spec touched', surface.spec_touched),
                ('Blocking issues', len(issues)),
                ('Routing governance diagnostics', len(governance_issues)),
                ('Routing diagnostics', len(routing_issues)),
            ],
        ),
        render_section('Blocking issues', bullets=issues),
    ]
    if governance_issues:
        sections.append(
            render_section(
                'Supplemental routing governance diagnostics',
                bullets=governance_issues,
            )
        )
    if routing_issues:
        sections.append(
            render_section(
                'Supplemental routing diagnostics',
                bullets=routing_issues,
            )
        )
    sections.append(
        render_section(
            'Hint',
            bullets=[
                'fix blocking OpenSpec findings first; routing diagnostics are supplemental but should be cleared before merge'
            ],
        )
    )
    return render_report('Spec delta', sections)


def _render_missing_delta_report(surface_aggregate: OpenSpecChangedSurfaceAggregate) -> str:
    """Render one structured failure report when code changes lack a spec delta."""
    surface = surface_aggregate.surface
    sections = [
        render_section(
            'Summary',
            rows=[
                ('Status', 'failed'),
                ('Changed paths', len(surface.normalized_paths)),
                ('Code touched', surface.code_touched),
                ('Spec touched', surface.spec_touched),
                ('Active change directories', len(surface.active_change_dirs)),
            ],
        ),
        render_section(
            'Requirement',
            bullets=['code changes require a tracked OpenSpec delta'],
        ),
        render_section(
            'How to comply',
            bullets=[
                'create openspec/changes/<slug>/proposal.md',
                'create openspec/changes/<slug>/tasks.md',
                'add specs/<capability>/spec.md under the change, or update openspec/specs/<capability>/spec.md',
            ],
        ),
    ]
    return render_report('Spec delta', sections)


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
            emit_report(
                _render_validation_failure_report(surface_aggregate, issues),
                level='error',
            )
            return 1
        emit_check_success('Spec delta', detail='spec changes cover code changes')
        return 0

    emit_report(_render_missing_delta_report(surface_aggregate), level='error')
    return 1


if __name__ == '__main__':
    raise SystemExit(main())
