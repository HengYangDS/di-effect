"""Tests for di_effect_tooling.repo.openspec_changed.surface."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.repo.openspec_changed.surface.reading as reading_module
from di_effect_tooling.repo.openspec_change.metadata.capabilities import (
    MODIFIED_CAPABILITIES_SECTION,
)
from di_effect_tooling.repo.openspec_change.metadata.capabilities import NEW_CAPABILITIES_SECTION
from di_effect_tooling.repo.openspec_change.model.findings import OPENSPEC_CHANGE_FINDING_ADVISORY
from di_effect_tooling.repo.openspec_change.model.findings import OPENSPEC_CHANGE_FINDING_PROPOSAL
from di_effect_tooling.repo.openspec_change.model.findings import OPENSPEC_CHANGE_FINDING_REQUIRED
from di_effect_tooling.repo.openspec_change.model.findings import OPENSPEC_CHANGE_FINDING_TASKS
from di_effect_tooling.repo.openspec_change.model.findings import OpenSpecChangeFinding
from di_effect_tooling.repo.openspec_change.model.proposal_contract.model import (
    ProposalCapabilityContract,
)
from di_effect_tooling.repo.openspec_change.model.proposal_contract.sections import (
    empty_proposal_capability_sections,
)
from di_effect_tooling.repo.openspec_change.model.snapshot import OpenSpecChangeSnapshot
from di_effect_tooling.repo.openspec_change.model.tasks_status import OpenSpecTasksStatus
from di_effect_tooling.repo.openspec_change.routing.entries.model import ChangeRoutingEntry
from di_effect_tooling.repo.openspec_change.routing.findings.model import OpenSpecRoutingFinding
from di_effect_tooling.repo.openspec_change.routing.surface import OpenSpecChangeRoutingSurface
from di_effect_tooling.repo.openspec_change.surface.aggregate import OpenSpecChangeSurfaceAggregate
from di_effect_tooling.repo.openspec_changed.surface.model.routing import (
    OpenSpecChangedRoutingSurfaceAggregate,
)
from di_effect_tooling.repo.openspec_spec.delta.path_audit import OpenSpecSpecPathAudit
from di_effect_tooling.repo.openspec_spec.validation.findings import (
    OPENSPEC_SPEC_FINDING_DELTA_SPEC,
)
from di_effect_tooling.repo.openspec_spec.validation.findings import OPENSPEC_SPEC_FINDING_ERROR
from di_effect_tooling.repo.openspec_spec.validation.findings import OPENSPEC_SPEC_FINDING_LAYOUT
from di_effect_tooling.repo.openspec_spec.validation.findings import OPENSPEC_SPEC_FINDING_LIVE_SPEC
from di_effect_tooling.repo.openspec_spec.validation.findings import (
    OPENSPEC_SPEC_FINDING_REQUIREMENT,
)
from di_effect_tooling.repo.openspec_spec.validation.findings import OpenSpecSpecFinding
from tests._factories import write_text_fixture
from tests._surface_governance import assert_docstring_only_package_boundaries
from tests._surface_governance import assert_modules_do_not_declare_export_noise

# ============================================================================
# Private Helpers
# ============================================================================


def _change_aggregate(
    *,
    name: str,
    findings: tuple[OpenSpecChangeFinding, ...],
) -> OpenSpecChangeSurfaceAggregate:
    folder = Path('openspec') / 'changes' / name
    snapshot = OpenSpecChangeSnapshot(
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
    return OpenSpecChangeSurfaceAggregate(
        snapshot=snapshot,
        findings=findings,
    )


def _change_finding(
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


def _routing_entry(
    *,
    capability: str,
    normalized_capability: str,
) -> ChangeRoutingEntry:
    return ChangeRoutingEntry(
        change_name='demo-change',
        state='active',
        section='Modified Capabilities',
        capability=capability,
        normalized_capability=normalized_capability,
        subject='demo-subject',
        reuse='extend',
        primary_invariant='demo invariant',
        change='demo change',
        reason=None,
        dynamic_facets={},
        facet_issues=(),
        proposal_path='openspec/changes/demo-change/proposal.md',
        route_resolution='direct',
    )


def _routing_finding(
    *,
    category: str,
    code: str,
    severity: str,
) -> OpenSpecRoutingFinding:
    return OpenSpecRoutingFinding(
        proposal_path='openspec/changes/demo-change/proposal.md',
        change_name='demo-change',
        state='active',
        capability='demo-capability',
        normalized_capability='demo-capability',
        severity=severity,
        category=category,
        code=code,
        message='demo message',
    )


def _spec_finding(*, relative_path: str, category: str, code: str) -> OpenSpecSpecFinding:
    return OpenSpecSpecFinding(
        relative_path=relative_path,
        severity=OPENSPEC_SPEC_FINDING_ERROR,
        category=category,
        code=code,
        message='demo message',
    )


def _write_proposal(
    path: Path,
    *,
    new: object = (),
    modified: object = ('openspec-validation',),
    new_metadata: object = (
        'subject=openspec-validation; reuse=new; change=demo capability add; '
        'facet:lifecycle=validation; facet:surface=docs; facet:authority=repo-local'
    ),
    modified_metadata: object = (
        'subject=openspec-validation; reuse=extend; change=demo requirement update; '
        'facet:lifecycle=validation; facet:surface=docs; facet:authority=repo-local'
    ),
) -> None:
    lines = [
        '# Proposal: Demo Change',
        '',
        '## Why',
        '',
        'Demo.',
        '',
        '## What Changes',
        '',
        'Demo.',
        '',
        '## Capabilities',
        '',
        '### New Capabilities',
    ]
    if new:
        for capability in new:
            lines.append(f'- `{capability}`: {new_metadata}')
    else:
        lines.append('None.')
    lines.extend(['', '### Modified Capabilities'])
    if modified:
        for capability in modified:
            lines.append(f'- `{capability}`: {modified_metadata}')
    else:
        lines.append('None.')
    lines.extend(['', '## Impact', '', 'Demo.', ''])
    write_text_fixture(path, '\n'.join(lines))


def _write_tasks(
    path: Path, *, checked: int = 1, total: int = 2, state: str = 'ready-for-implementation'
) -> None:
    lines = [
        '# Tasks: Demo Change',
        '',
        '## Status',
        '',
        f'- State: {state}',
        f'- Progress: {checked}/{total} completed',
        '- Last Updated: 2026-03-24',
        '',
        '## 1. Work',
        '',
    ]
    for index in range(total):
        mark = 'x' if index < checked else ' '
        lines.append(f'- [{mark}] 1.{index + 1} Item {index + 1}')
    lines.append('')
    write_text_fixture(path, '\n'.join(lines))


# ============================================================================
# Tests
# ============================================================================


def test_build_changed_change_aggregate_flattens_findings() -> None:
    aggregate = reading_module.build_changed_change_aggregate(
        (
            _change_aggregate(
                name='change-a',
                findings=(
                    _change_finding(
                        relative_folder='openspec/changes/change-a',
                        category=OPENSPEC_CHANGE_FINDING_REQUIRED,
                        code='missing_required_artifact',
                        severity='error',
                    ),
                    _change_finding(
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
                    _change_finding(
                        relative_folder='openspec/changes/change-b',
                        category=OPENSPEC_CHANGE_FINDING_PROPOSAL,
                        code='missing_delta_for_declared_capability',
                        severity='error',
                    ),
                    _change_finding(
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


def test_changed_routing_surface_aggregate_flattens_surfaces() -> None:
    aggregate = OpenSpecChangedRoutingSurfaceAggregate(
        routing_surfaces=(
            OpenSpecChangeRoutingSurface(
                entries=(_routing_entry(capability='quality', normalized_capability='quality'),),
                governance_findings=(
                    _routing_finding(
                        category='governance',
                        code='existing_capability_marked_new',
                        severity='error',
                    ),
                ),
                findings=(
                    _routing_finding(
                        category='resolution',
                        code='unknown_route',
                        severity='error',
                    ),
                ),
            ),
            OpenSpecChangeRoutingSurface(
                entries=(
                    _routing_entry(
                        capability='openspec-validation',
                        normalized_capability='openspec-validation',
                    ),
                ),
            ),
        )
    )

    assert [entry.capability for entry in aggregate.entries] == [
        'quality',
        'openspec-validation',
    ]
    assert [finding.code for finding in aggregate.governance_findings] == [
        'existing_capability_marked_new',
    ]
    assert [finding.code for finding in aggregate.findings] == ['unknown_route']


def test_build_changed_spec_aggregate_flattens_audits() -> None:
    aggregate = reading_module.build_changed_spec_aggregate(
        (
            OpenSpecSpecPathAudit(
                relative_path='openspec/specs/openspec-validation/spec.md',
                findings=(
                    _spec_finding(
                        relative_path='openspec/specs/openspec-validation/spec.md',
                        category=OPENSPEC_SPEC_FINDING_LAYOUT,
                        code='missing_purpose',
                    ),
                ),
            ),
            OpenSpecSpecPathAudit(
                relative_path='openspec/changes/add-feature/specs/openspec-validation/spec.md',
                findings=(
                    _spec_finding(
                        relative_path='openspec/changes/add-feature/specs/openspec-validation/spec.md',
                        category=OPENSPEC_SPEC_FINDING_DELTA_SPEC,
                        code='delta_missing_must',
                    ),
                ),
            ),
        )
    )

    assert [audit.relative_path for audit in aggregate.spec_path_audits] == [
        'openspec/specs/openspec-validation/spec.md',
        'openspec/changes/add-feature/specs/openspec-validation/spec.md',
    ]
    assert [finding.code for finding in aggregate.findings] == [
        'missing_purpose',
        'delta_missing_must',
    ]
    assert [finding.code for finding in aggregate.blocking_findings] == [
        'missing_purpose',
        'delta_missing_must',
    ]


def test_read_openspec_changed_surface_aggregate_collects_change_and_spec_audits(
    tmp_path: Path,
) -> None:
    write_text_fixture(
        tmp_path / 'openspec' / 'specs' / 'openspec-validation' / 'spec.md', '# Live Spec\n'
    )
    change_dir = tmp_path / 'openspec' / 'changes' / 'add-feature'
    change_dir.mkdir(parents=True)
    write_text_fixture(change_dir / '.openspec.yaml', 'schema: spec-driven\ncreated: 2026-03-21\n')
    write_text_fixture(
        change_dir / 'proposal.md',
        '\n'.join(
            [
                '# Proposal: Demo Change',
                '',
                '## Why',
                '',
                'Demo.',
                '',
                '## What Changes',
                '',
                'Demo.',
                '',
                '## Capabilities',
                '',
                '### New Capabilities',
                'None.',
                '',
                '### Modified Capabilities',
                '- `openspec-validation`: primary invariant=demo proof behavior; change=demo requirement update',
                '',
                '## Impact',
                '',
                'Demo.',
                '',
            ]
        ),
    )
    write_text_fixture(
        change_dir / 'tasks.md',
        '\n'.join(
            [
                '# Tasks: Demo Change',
                '',
                '## Status',
                '',
                '- State: ready-for-implementation',
                '- Progress: 1/2 completed',
                '- Last Updated: 2026-03-24',
                '',
                '## 1. Work',
                '',
                '- [x] 1.1 Item 1',
                '- [ ] 1.2 Item 2',
                '',
            ]
        ),
    )
    write_text_fixture(
        change_dir / 'specs' / 'openspec-validation' / 'spec.md',
        '# Delta\n\n## MODIFIED Requirements\n\n'
        '### Requirement: Demo\nThe system changes behavior.\n',
    )

    aggregate = reading_module.read_openspec_changed_surface_aggregate(
        tmp_path,
        (
            'packages/demo.py',
            'openspec/changes/add-feature/specs/openspec-validation/spec.md',
        ),
        spec_prefixes=('openspec/specs/', 'openspec/changes/'),
        code_prefixes=('packages/',),
        ignored_prefixes=(),
    )

    assert aggregate.surface.code_touched is True
    assert aggregate.surface.spec_touched is True
    assert aggregate.surface.active_change_dirs == (change_dir,)
    assert len(aggregate.change_aggregates) == 1
    assert aggregate.change_aggregates[0].folder == change_dir
    assert aggregate.changed_change_aggregate.change_aggregates == aggregate.change_aggregates
    assert aggregate.changed_spec_aggregate.spec_path_audits == aggregate.spec_path_audits
    assert len(aggregate.spec_path_audits) == 1
    assert len(aggregate.routing_surfaces) == 1
    assert aggregate.routing_surface_aggregate.routing_surfaces == aggregate.routing_surfaces
    assert len(aggregate.routing_entries) == 1
    assert aggregate.routing_surfaces[0].entries == aggregate.routing_entries
    assert aggregate.routing_governance_findings == ()
    assert aggregate.routing_findings == ()
    assert aggregate.routing_entries[0].proposal_path == 'openspec/changes/add-feature/proposal.md'
    assert (
        aggregate.spec_path_audits[0].relative_path
        == 'openspec/changes/add-feature/specs/openspec-validation/spec.md'
    )
    assert aggregate.required_findings == ()
    assert aggregate.change_findings == aggregate.changed_change_aggregate.findings
    assert aggregate.spec_findings == aggregate.changed_spec_aggregate.findings
    assert aggregate.spec_findings


def test_read_openspec_changed_surface_aggregate_returns_surface_only_when_spec_not_touched(
    tmp_path: Path,
) -> None:
    aggregate = reading_module.read_openspec_changed_surface_aggregate(
        tmp_path,
        ('packages/demo.py',),
        spec_prefixes=('openspec/specs/', 'openspec/changes/'),
        code_prefixes=('packages/',),
        ignored_prefixes=(),
    )

    assert aggregate.surface.code_touched is True
    assert aggregate.surface.spec_touched is False
    assert aggregate.change_aggregates == ()
    assert aggregate.changed_change_aggregate.change_aggregates == ()
    assert aggregate.changed_spec_aggregate.spec_path_audits == ()
    assert aggregate.spec_path_audits == ()


def test_read_openspec_changed_surface_aggregate_detects_live_spec_content_issue(
    tmp_path: Path,
) -> None:
    write_text_fixture(
        tmp_path / 'openspec' / 'specs' / 'change-lifecycle' / 'spec.md',
        '# Spec\n\n## Requirements\n\n### Requirement: Demo\nThe system MUST do x.\n',
    )

    aggregate = reading_module.read_openspec_changed_surface_aggregate(
        tmp_path,
        ('packages/demo.py', 'openspec/specs/change-lifecycle/spec.md'),
        spec_prefixes=('openspec/specs/', 'openspec/changes/'),
        code_prefixes=('packages/',),
        ignored_prefixes=(),
    )

    assert aggregate.surface.code_touched is True
    assert aggregate.surface.spec_touched is True
    assert aggregate.changed_spec_aggregate.spec_path_audits == aggregate.spec_path_audits
    assert aggregate.content_findings == aggregate.spec_findings
    assert aggregate.content_findings == aggregate.changed_spec_aggregate.findings
    assert len(aggregate.spec_path_audits) == 1
    assert any('missing required ## Purpose' in issue for issue in aggregate.content_issues)
    assert OPENSPEC_SPEC_FINDING_LIVE_SPEC in [
        finding.category for finding in aggregate.content_findings
    ]
    assert OPENSPEC_SPEC_FINDING_REQUIREMENT in [
        finding.category for finding in aggregate.content_findings
    ]
    assert aggregate.scaffold_issues == ()


def test_read_openspec_changed_surface_aggregate_detects_nested_change_scaffold_issue(
    tmp_path: Path,
) -> None:
    change_dir = tmp_path / 'openspec' / 'changes' / 'add-feature'
    change_dir.mkdir(parents=True)
    write_text_fixture(
        change_dir / '.openspec.yaml', 'schema: spec-driven\ncreated-date: 2026-03-21\n'
    )
    write_text_fixture(change_dir / 'tasks.md', '# Tasks\n')
    write_text_fixture(
        change_dir / 'specs' / 'openspec-validation' / 'spec.md',
        '# Delta\n\n## ADDED Requirements\n\n'
        '### Requirement: Demo\nThe system MUST add x.\n\n'
        '#### Scenario: Demo\n- GIVEN x\n- WHEN y\n- THEN z\n',
    )

    aggregate = reading_module.read_openspec_changed_surface_aggregate(
        tmp_path,
        ('packages/demo.py', 'openspec/changes/add-feature/specs/openspec-validation/spec.md'),
        spec_prefixes=('openspec/specs/', 'openspec/changes/'),
        code_prefixes=('packages/',),
        ignored_prefixes=(),
    )

    assert aggregate.surface.active_change_dirs == (change_dir,)
    assert len(aggregate.change_aggregates) == 1
    assert aggregate.change_aggregates[0].folder == change_dir
    assert aggregate.changed_change_aggregate.change_aggregates == aggregate.change_aggregates
    assert aggregate.change_findings == aggregate.changed_change_aggregate.findings
    assert aggregate.changed_spec_aggregate.spec_path_audits == aggregate.spec_path_audits
    assert aggregate.routing_entries == ()
    assert any('missing required proposal.md' in issue for issue in aggregate.scaffold_issues)
    assert set(aggregate.scaffold_issues).issubset(set(aggregate.change_issues))
    assert aggregate.scaffold_findings == aggregate.required_findings
    assert aggregate.scaffold_findings == aggregate.changed_change_aggregate.required_findings
    assert [finding.category for finding in aggregate.scaffold_findings] == [
        OPENSPEC_CHANGE_FINDING_REQUIRED,
    ]


def test_read_openspec_changed_surface_aggregate_includes_proposal_findings_and_routing_entries(
    tmp_path: Path,
) -> None:
    write_text_fixture(
        tmp_path / 'openspec' / 'specs' / 'openspec-validation' / 'spec.md', '# Live Spec\n'
    )
    change_dir = tmp_path / 'openspec' / 'changes' / 'route-mismatch'
    change_dir.mkdir(parents=True)
    write_text_fixture(
        change_dir / '.openspec.yaml', 'schema: spec-driven\ncreated-date: 2026-03-21\n'
    )
    _write_proposal(change_dir / 'proposal.md')
    _write_tasks(change_dir / 'tasks.md', checked=0, total=1)
    write_text_fixture(
        change_dir / 'specs' / 'change-lifecycle' / 'spec.md',
        '# Delta\n\n## ADDED Requirements\n\n'
        '### Requirement: Demo\nThe system MUST add x.\n\n'
        '#### Scenario: Demo\n- GIVEN x\n- WHEN y\n- THEN z\n',
    )

    aggregate = reading_module.read_openspec_changed_surface_aggregate(
        tmp_path,
        (
            'packages/demo.py',
            'openspec/changes/route-mismatch/specs/change-lifecycle/spec.md',
        ),
        spec_prefixes=('openspec/specs/', 'openspec/changes/'),
        code_prefixes=('packages/',),
        ignored_prefixes=(),
    )

    assert len(aggregate.routing_entries) == 1
    assert aggregate.routing_findings == ()
    assert aggregate.routing_entries[0].normalized_capability == 'openspec-validation'
    assert {finding.code for finding in aggregate.proposal_findings} == {
        'undeclared_delta_capability',
        'missing_delta_for_declared_capability',
    }
    assert all(
        finding.category == OPENSPEC_CHANGE_FINDING_PROPOSAL
        for finding in aggregate.proposal_findings
    )
    assert any(
        'delta capability `change-lifecycle` is not declared in proposal.md' in issue
        for issue in aggregate.change_issues
    )
    assert any(
        'proposal capability `openspec-validation` has no matching delta spec folder' in issue
        for issue in aggregate.change_issues
    )
    assert aggregate.issues == aggregate.change_issues


def test_read_openspec_changed_surface_aggregate_includes_tasks_findings_in_gate_issues(
    tmp_path: Path,
) -> None:
    write_text_fixture(
        tmp_path / 'openspec' / 'specs' / 'openspec-validation' / 'spec.md', '# Live Spec\n'
    )
    change_dir = tmp_path / 'openspec' / 'changes' / 'implemented-change'
    change_dir.mkdir(parents=True)
    write_text_fixture(
        change_dir / '.openspec.yaml', 'schema: spec-driven\ncreated-date: 2026-03-21\n'
    )
    _write_proposal(change_dir / 'proposal.md')
    _write_tasks(change_dir / 'tasks.md', checked=1, total=1, state='implemented')
    write_text_fixture(
        change_dir / 'specs' / 'openspec-validation' / 'spec.md',
        '# Delta\n\n## ADDED Requirements\n\n'
        '### Requirement: Demo\nThe system MUST add x.\n\n'
        '#### Scenario: Demo\n- GIVEN x\n- WHEN y\n- THEN z\n',
    )

    aggregate = reading_module.read_openspec_changed_surface_aggregate(
        tmp_path,
        (
            'packages/demo.py',
            'openspec/changes/implemented-change/specs/openspec-validation/spec.md',
        ),
        spec_prefixes=('openspec/specs/', 'openspec/changes/'),
        code_prefixes=('packages/',),
        ignored_prefixes=(),
    )

    assert [finding.category for finding in aggregate.tasks_findings] == [
        OPENSPEC_CHANGE_FINDING_TASKS
    ]
    assert (
        aggregate.blocking_change_findings == aggregate.changed_change_aggregate.blocking_findings
    )
    assert any('archive the change with' in issue for issue in aggregate.change_issues)
    assert any('archive the change with' in issue for issue in aggregate.issues)


def test_read_openspec_changed_surface_aggregate_surfaces_routing_findings_without_changing_gate_issues(
    tmp_path: Path,
) -> None:
    write_text_fixture(
        tmp_path / 'openspec' / 'specs' / 'openspec-validation' / 'spec.md', '# Live Spec\n'
    )
    write_text_fixture(
        tmp_path / 'openspec' / 'specs' / 'openspec-validation' / 'capability.toml',
        '\n'.join(
            [
                'family = "spec-governance"',
                'owner_object = "repo-openspec-validation-layer"',
                'primary_invariant = "repo-local validation"',
                'routing_question = "validation?"',
                'decision_axes = ["lifecycle", "surface", "consumer", "authority"]',
                '',
                '[recommended_facets]',
                'lifecycle = ["validation"]',
                'surface = ["docs"]',
                'consumer = ["human"]',
                'authority = ["repo-local"]',
                '',
            ]
        ),
    )
    change_dir = tmp_path / 'openspec' / 'changes' / 'alias-change'
    change_dir.mkdir(parents=True)
    write_text_fixture(
        change_dir / '.openspec.yaml', 'schema: spec-driven\ncreated-date: 2026-03-21\n'
    )
    _write_proposal(change_dir / 'proposal.md', modified=('retired-validation',))
    _write_tasks(change_dir / 'tasks.md', checked=0, total=1)
    write_text_fixture(
        change_dir / 'specs' / 'retired-validation' / 'spec.md',
        '# Delta\n\n## ADDED Requirements\n\n'
        '### Requirement: Demo\nThe system MUST add x.\n\n'
        '#### Scenario: Demo\n- GIVEN x\n- WHEN y\n- THEN z\n',
    )

    aggregate = reading_module.read_openspec_changed_surface_aggregate(
        tmp_path,
        ('packages/demo.py', 'openspec/changes/alias-change/specs/retired-validation/spec.md'),
        spec_prefixes=('openspec/specs/', 'openspec/changes/'),
        code_prefixes=('packages/',),
        ignored_prefixes=(),
    )

    assert len(aggregate.routing_surfaces) == 1
    assert aggregate.routing_surface_aggregate.routing_surfaces == aggregate.routing_surfaces
    assert aggregate.routing_surfaces[0].entries == aggregate.routing_entries
    assert [
        finding.code for finding in aggregate.change_aggregates[0].routing_governance_findings
    ] == [
        'unknown_capability_marked_modified',
    ]
    assert [finding.code for finding in aggregate.routing_governance_findings] == [
        'unknown_capability_marked_modified',
    ]
    assert [finding.code for finding in aggregate.routing_findings] == ['unknown_route']
    assert aggregate.routing_entries[0].normalized_capability is None
    assert any(
        finding.code == 'unknown_capability_marked_modified'
        for finding in aggregate.proposal_findings
    )
    assert any(
        'proposal marks unknown capability `retired-validation` as modified' in issue
        for issue in aggregate.change_issues
    )
    assert aggregate.routing_issues == (
        'openspec/changes/alias-change/proposal.md: capability `retired-validation` does not resolve to a live capability',
    )
    assert aggregate.routing_governance_issues == (
        'openspec/changes/alias-change/proposal.md: proposal marks unknown capability `retired-validation` as modified',
    )
    assert not any(
        issue in aggregate.issues
        for issue in aggregate.routing_issues + aggregate.routing_governance_issues
    )


def test_read_openspec_changed_surface_aggregate_skips_archived_openspec_paths(
    tmp_path: Path,
) -> None:
    write_text_fixture(
        tmp_path / 'openspec/changes/archive/2026-03/old-change/proposal.md', '# Old Proposal\n'
    )
    write_text_fixture(
        tmp_path / 'openspec' / 'specs' / 'change-lifecycle' / 'spec.md',
        '# Spec\n\n## Purpose\nx\n\n## Requirements\n\n'
        '### Requirement: Demo\nThe system MUST do x.\n\n'
        '#### Scenario: Demo\n- GIVEN x\n- WHEN y\n- THEN z\n',
    )

    aggregate = reading_module.read_openspec_changed_surface_aggregate(
        tmp_path,
        (
            'packages/demo.py',
            'openspec/changes/archive/2026-03/old-change/proposal.md',
            'openspec/specs/change-lifecycle/spec.md',
        ),
        spec_prefixes=('openspec/specs/', 'openspec/changes/'),
        code_prefixes=('packages/',),
        ignored_prefixes=(),
    )

    assert aggregate.issues == ()


def test_openspec_changed_package_boundaries_remain_docstring_only() -> None:
    assert_docstring_only_package_boundaries(
        Path('packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_changed')
    )


def test_openspec_changed_modules_do_not_declare_export_noise() -> None:
    assert_modules_do_not_declare_export_noise(
        Path('packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_changed')
    )
