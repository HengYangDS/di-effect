"""Tests for the OpenSpec change-surface aggregate reading owner module."""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Sequence
from pathlib import Path

import di_effect_tooling.repo.openspec_change.surface.aggregate as module
from di_effect_tooling.repo.openspec_change.model.findings import OPENSPEC_CHANGE_FINDING_ADVISORY
from di_effect_tooling.repo.openspec_change.model.findings import OPENSPEC_CHANGE_FINDING_PROPOSAL
from di_effect_tooling.repo.openspec_change.model.findings import OPENSPEC_CHANGE_FINDING_TASKS
from tests._factories import write_text_fixture

# ============================================================================
# Private Helpers
# ============================================================================


def _change_folder(tmp_path: Path, name: str = 'my-change') -> Path:
    """Create one active OpenSpec change folder."""
    folder = tmp_path / 'openspec' / 'changes' / name
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def _write_live_spec(root: Path, capability: str = 'openspec-validation') -> None:
    """Write one minimal live spec file for aggregate-reading tests."""
    write_text_fixture(root / 'openspec' / 'specs' / capability / 'spec.md', '# Live Spec\n')


def _write_delta_spec(folder: Path, capability: str = 'openspec-validation') -> None:
    """Write one canonical delta spec file for aggregate-reading tests."""
    write_text_fixture(
        folder / 'specs' / capability / 'spec.md',
        '# Delta\n\n## ADDED Requirements\n\n'
        '### Requirement: Demo\nThe system MUST change behavior.\n\n'
        '#### Scenario: Demo\n- GIVEN x\n- WHEN y\n- THEN z\n',
    )


def _write_proposal(
    path: Path,
    *,
    new: Sequence[str] = (),
    modified: Sequence[str] = ('openspec-validation',),
    new_metadata: str = (
        'subject=demo-topology; reuse=new; primary invariant=demo top-level concern; '
        'reason=demo routing; facet:lifecycle=authoring; facet:surface=docs; '
        'facet:authority=repo-local'
    ),
    modified_metadata: str = (
        'subject=demo-proof-runtime; reuse=extend; change=demo requirement update; '
        'facet:lifecycle=validation; facet:surface=docs; facet:authority=repo-local'
    ),
) -> None:
    """Write one proposal file with configurable capability sections."""
    lines = [
        '# Proposal: Demo Change',
        '',
        '## Why',
        '',
        'Need a governed change.',
        '',
        '## What Changes',
        '',
        '- Update OpenSpec surfaces.',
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
    lines.extend(['', '## Impact', '', '- Docs and checks.', ''])
    path.write_text('\n'.join(lines), encoding='utf-8')


def _write_active_tasks(
    path: Path,
    *,
    checked: int = 1,
    total: int = 2,
    state: str = 'ready-for-implementation',
    progress_done: int | None = None,
    progress_total: int | None = None,
) -> None:
    """Write one tasks file with configurable status/progress."""
    lines = [
        '# Tasks: Demo Change',
        '',
        '## Status',
        '',
        f'- State: {state}',
        (
            f'- Progress: {checked if progress_done is None else progress_done}/'
            f'{total if progress_total is None else progress_total} completed'
        ),
        '- Last Updated: 2026-03-24',
        '',
        '## 1. Work',
        '',
    ]
    for index in range(total):
        mark = 'x' if index < checked else ' '
        lines.append(f'- [{mark}] 1.{index + 1} Item {index + 1}')
    lines.append('')
    path.write_text('\n'.join(lines), encoding='utf-8')


# ============================================================================
# Tests
# ============================================================================


def test_read_active_change_surface_aggregates_returns_only_active_changes(
    tmp_path: Path,
) -> None:
    first = _change_folder(tmp_path, 'change-a')
    second = _change_folder(tmp_path, 'change-b')
    (tmp_path / 'openspec' / 'changes' / 'archive' / 'old-change').mkdir(parents=True)

    aggregates = module.read_active_change_surface_aggregates(tmp_path)

    assert [aggregate.folder for aggregate in aggregates] == [first, second]


def test_read_change_surface_aggregate_reads_one_change_folder(tmp_path: Path) -> None:
    write_text_fixture(
        tmp_path / 'openspec' / 'specs' / 'openspec-validation' / 'spec.md', '# Live Spec\n'
    )
    folder = _change_folder(tmp_path)
    write_text_fixture(folder / '.openspec.yaml', 'schema: spec-driven\ncreated: 2026-03-21\n')
    _write_proposal(folder / 'proposal.md')
    _write_active_tasks(folder / 'tasks.md')
    write_text_fixture(
        folder / 'specs' / 'openspec-validation' / 'spec.md',
        '# Delta\n\n## ADDED Requirements\n\n'
        '### Requirement: Demo\nThe system MUST change behavior.\n\n'
        '#### Scenario: Demo\n- GIVEN x\n- WHEN y\n- THEN z\n',
    )

    aggregate = module.read_change_surface_aggregate(folder)

    assert aggregate.folder == folder
    assert aggregate.snapshot.folder == folder
    assert aggregate.relative_folder.endswith('openspec/changes/my-change')
    assert len(aggregate.delta_spec_audits) == 1
    assert len(aggregate.routing_entries) == 1
    assert aggregate.routing_entries[0].normalized_capability == 'openspec-validation'
    assert aggregate.delta_spec_findings == ()


def test_read_change_surface_aggregate_reports_required_and_proposal_mismatches(
    tmp_path: Path,
) -> None:
    _write_live_spec(tmp_path, 'quality')
    folder = _change_folder(tmp_path)
    write_text_fixture(folder / '.openspec.yaml', 'schema: spec-driven\ncreated: 2026-03-21\n')
    _write_proposal(folder / 'proposal.md', modified=('governance',))
    _write_active_tasks(folder / 'tasks.md')
    _write_delta_spec(folder, 'quality')

    aggregate = module.read_change_surface_aggregate(folder)

    assert all(
        finding.category == OPENSPEC_CHANGE_FINDING_PROPOSAL
        for finding in aggregate.proposal_findings
    )
    assert any(
        'proposal marks unknown capability `governance` as modified' in error
        for error in aggregate.errors
    )
    assert any(
        'delta capability `quality` is not declared in proposal.md' in error
        for error in aggregate.errors
    )
    assert any(
        'proposal capability `governance` has no matching delta spec folder' in error
        for error in aggregate.errors
    )


def test_read_change_surface_aggregate_requires_design_for_new_capability(
    tmp_path: Path,
) -> None:
    folder = _change_folder(tmp_path)
    write_text_fixture(folder / '.openspec.yaml', 'schema: spec-driven\ncreated: 2026-03-21\n')
    _write_proposal(folder / 'proposal.md', new=('new-capability',), modified=())
    _write_active_tasks(folder / 'tasks.md')
    _write_delta_spec(folder, 'new-capability')

    aggregate = module.read_change_surface_aggregate(folder)

    assert len(aggregate.proposal_findings) == 1
    assert aggregate.proposal_findings[0].code == 'missing_design_for_new_capabilities'
    assert any(
        'design.md is required when introducing new capabilities' in error
        for error in aggregate.errors
    )


def test_read_change_surface_aggregate_rejects_noncanonical_modified_capability(
    tmp_path: Path,
) -> None:
    _write_live_spec(tmp_path, 'openspec-validation')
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
    folder = _change_folder(tmp_path)
    write_text_fixture(folder / '.openspec.yaml', 'schema: spec-driven\ncreated: 2026-03-21\n')
    _write_proposal(folder / 'proposal.md', modified=('retired-validation',))
    _write_active_tasks(folder / 'tasks.md')
    _write_delta_spec(folder, 'retired-validation')

    aggregate = module.read_change_surface_aggregate(folder)

    assert any(
        finding.code == 'unknown_capability_marked_modified'
        for finding in aggregate.proposal_findings
    )
    assert [finding.code for finding in aggregate.routing_governance_findings] == [
        'unknown_capability_marked_modified',
    ]
    assert [finding.code for finding in aggregate.routing_findings] == ['unknown_route']
    assert any(
        'proposal marks unknown capability `retired-validation` as modified' in error
        for error in aggregate.errors
    )


def test_read_change_surface_aggregate_rejects_existing_capability_marked_new(
    tmp_path: Path,
) -> None:
    _write_live_spec(tmp_path, 'openspec-validation')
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
    folder = _change_folder(tmp_path)
    write_text_fixture(folder / '.openspec.yaml', 'schema: spec-driven\ncreated: 2026-03-21\n')
    _write_proposal(folder / 'proposal.md', new=('openspec-validation',), modified=())
    _write_active_tasks(folder / 'tasks.md')
    _write_delta_spec(folder, 'openspec-validation')
    write_text_fixture(folder / 'design.md', '# Design\n')

    aggregate = module.read_change_surface_aggregate(folder)

    assert any(
        finding.code == 'existing_capability_marked_new' for finding in aggregate.proposal_findings
    )
    assert any(
        'proposal marks existing capability `openspec-validation` as new' in error
        for error in aggregate.errors
    )


def test_read_change_surface_aggregate_reports_tasks_status_and_advisory_warning(
    tmp_path: Path,
) -> None:
    _write_live_spec(tmp_path, 'quality')
    folder = _change_folder(tmp_path)
    write_text_fixture(folder / '.openspec.yaml', 'schema: spec-driven\ncreated: 2026-03-21\n')
    _write_proposal(folder / 'proposal.md', modified=('quality',))
    _write_active_tasks(folder / 'tasks.md', checked=2, total=2, state='implemented')
    _write_delta_spec(folder, 'quality')

    aggregate = module.read_change_surface_aggregate(folder)

    assert [finding.category for finding in aggregate.tasks_findings] == [
        OPENSPEC_CHANGE_FINDING_TASKS
    ]
    assert all(
        finding.category == OPENSPEC_CHANGE_FINDING_ADVISORY
        for finding in aggregate.advisory_findings
    )
    assert any('archive the change with' in error for error in aggregate.errors)
    assert len(aggregate.warnings) == 1
    assert aggregate.warnings[0].endswith(
        'my-change: no design.md (advisory - required for cross-boundary changes)'
    )
