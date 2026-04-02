"""Tests for di_effect_tooling.repo.openspec_changed.change_aggregate."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.repo.openspec_changed.change_aggregate as module
from di_effect_tooling.repo.openspec_change.aggregate import OpenSpecChangeAggregate
from di_effect_tooling.repo.openspec_change.contract import OpenSpecChangeContract
from di_effect_tooling.repo.openspec_change.findings import OPENSPEC_CHANGE_FINDING_ADVISORY
from di_effect_tooling.repo.openspec_change.findings import OPENSPEC_CHANGE_FINDING_PROPOSAL
from di_effect_tooling.repo.openspec_change.findings import OPENSPEC_CHANGE_FINDING_REQUIRED
from di_effect_tooling.repo.openspec_change.findings import OPENSPEC_CHANGE_FINDING_TASKS
from di_effect_tooling.repo.openspec_change.findings import OpenSpecChangeFinding
from di_effect_tooling.repo.openspec_change.surface_aggregate import OpenSpecChangeSurfaceAggregate
from di_effect_tooling.repo.openspec_proposal_contract import ProposalCapabilityContract
from di_effect_tooling.repo.openspec_proposal_contract import empty_proposal_capability_sections
from di_effect_tooling.repo.openspec_proposal_metadata import MODIFIED_CAPABILITIES_SECTION
from di_effect_tooling.repo.openspec_proposal_metadata import NEW_CAPABILITIES_SECTION
from di_effect_tooling.repo.openspec_tasks_status import OpenSpecTasksStatus

# ============================================================================
# Helpers
# ============================================================================


def _change_aggregate(
    *,
    name: str,
    findings,
) -> OpenSpecChangeAggregate:
    folder = Path('openspec') / 'changes' / name
    contract = OpenSpecChangeContract(
        folder=folder,
        proposal_contract=ProposalCapabilityContract(
            exists=True,
            sections=empty_proposal_capability_sections(),
            section_capabilities={
                NEW_CAPABILITIES_SECTION: (),
                MODIFIED_CAPABILITIES_SECTION: (),
            },
        ),
        tasks_status=OpenSpecTasksStatus(exists=True),
        existing_artifacts={
            '.openspec.yaml': True,
            'proposal.md': True,
            'tasks.md': True,
        },
    )
    return OpenSpecChangeAggregate(
        surface_aggregate=OpenSpecChangeSurfaceAggregate(
            contract=contract,
            findings=findings,
        ),
    )


def _finding(
    *,
    relative_folder: str,
    category: str,
    code: str,
    severity: str,
) -> OpenSpecChangeFinding:
    return OpenSpecChangeFinding(
        relative_folder=relative_folder,
        severity=severity,
        category=category,
        code=code,
        message='demo message',
    )


# ============================================================================
# Tests
# ============================================================================


def test_build_changed_change_aggregate_flattens_findings() -> None:
    aggregate = module.build_changed_change_aggregate(
        (
            _change_aggregate(
                name='change-a',
                findings=(
                    _finding(
                        relative_folder='openspec/changes/change-a',
                        category=OPENSPEC_CHANGE_FINDING_REQUIRED,
                        code='missing_required_artifact',
                        severity='error',
                    ),
                    _finding(
                        relative_folder='openspec/changes/change-a',
                        category=OPENSPEC_CHANGE_FINDING_ADVISORY,
                        code='missing_design_advisory',
                        severity='warning',
                    ),
                ),
            ),
            _change_aggregate(
                name='change-b',
                findings=(
                    _finding(
                        relative_folder='openspec/changes/change-b',
                        category=OPENSPEC_CHANGE_FINDING_PROPOSAL,
                        code='missing_delta_for_declared_capability',
                        severity='error',
                    ),
                    _finding(
                        relative_folder='openspec/changes/change-b',
                        category=OPENSPEC_CHANGE_FINDING_TASKS,
                        code='tasks_complete_archive_required',
                        severity='error',
                    ),
                ),
            ),
        )
    )

    assert [change.folder.name for change in aggregate.change_aggregates] == [
        'change-a',
        'change-b',
    ]
    assert [finding.code for finding in aggregate.findings] == [
        'missing_required_artifact',
        'missing_design_advisory',
        'missing_delta_for_declared_capability',
        'tasks_complete_archive_required',
    ]
    assert [finding.code for finding in aggregate.required_findings] == [
        'missing_required_artifact',
    ]
    assert [finding.code for finding in aggregate.proposal_findings] == [
        'missing_delta_for_declared_capability',
    ]
    assert [finding.code for finding in aggregate.tasks_findings] == [
        'tasks_complete_archive_required',
    ]
    assert [finding.code for finding in aggregate.advisory_findings] == [
        'missing_design_advisory',
    ]
    assert [finding.code for finding in aggregate.blocking_findings] == [
        'missing_required_artifact',
        'missing_delta_for_declared_capability',
        'tasks_complete_archive_required',
    ]
