"""Enforce OpenSpec active change completeness and proposal-capability consistency."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Sequence

from di_effect_tooling.cli.check_reporting import emit_check_skip
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.cli.output import emit_report
from di_effect_tooling.cli.presentation import render_report
from di_effect_tooling.cli.presentation import render_section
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

    if all_errors:
        emit_report(
            _render_report(
                status='failed',
                active_changes=len(aggregates),
                errors=all_errors,
                warnings=all_warnings,
            ),
            level='error',
        )
        return 1

    if all_warnings:
        emit_report(
            _render_report(
                status='warning',
                active_changes=len(aggregates),
                warnings=all_warnings,
            )
        )
        emit_check_success(
            'OpenSpec change completeness',
            detail='validated {0} active change folder(s) with {1}'.format(
                len(aggregates),
                _pluralize(len(all_warnings), singular='advisory', plural='advisories'),
            ),
        )
        return 0

    emit_check_success(
        'OpenSpec change completeness',
        detail='validated {0} active change folder(s)'.format(len(aggregates)),
    )
    return 0


def _guidance_text() -> str:
    """Return remediation guidance for incomplete active changes."""
    return (
        'Each active change folder must contain at least: '
        + ', '.join(REQUIRED_ARTIFACTS)
        + ', one delta spec under specs/<capability>/spec.md, a valid proposal capability contract, '
        'optional dynamic facet metadata that matches the tracked registry, and a synchronized tasks.md status block.'
    )


def _pluralize(count: int, *, singular: str, plural: str) -> str:
    """Return one count-qualified label."""
    label = singular if count == 1 else plural
    return '{0} {1}'.format(count, label)


def _render_report(
    *,
    status: str,
    active_changes: int,
    errors: Sequence[str] = (),
    warnings: Sequence[str] = (),
) -> str:
    """Render one structured OpenSpec completeness report."""
    sections = [
        render_section(
            'Summary',
            rows=[
                ('Status', status),
                ('Active changes', active_changes),
                ('Errors', len(errors)),
                ('Warnings', len(warnings)),
            ],
        )
    ]
    if errors:
        sections.append(render_section('Errors', bullets=errors))
    if warnings:
        sections.append(render_section('Warnings', bullets=warnings))
    if errors:
        sections.append(render_section('Guidance', body=[_guidance_text()]))
    return render_report('OpenSpec Change Completeness', sections)


if __name__ == '__main__':
    raise SystemExit(main())
