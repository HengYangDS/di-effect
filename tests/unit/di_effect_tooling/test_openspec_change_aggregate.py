"""Tests for di_effect_tooling.repo.openspec_change.aggregate."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.repo.openspec_change.aggregate as module

# ============================================================================
# Helpers
# ============================================================================


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding='utf-8')


def _change_folder(tmp_path: Path, name: str = 'my-change') -> Path:
    folder = tmp_path / 'openspec' / 'changes' / name
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def _write_delta_spec(folder: Path, capability: str = 'openspec-validation') -> None:
    _write(
        folder / 'specs' / capability / 'spec.md',
        '# Delta\n\n## ADDED Requirements\n\n'
        '### Requirement: Demo\nThe system MUST change behavior.\n\n'
        '#### Scenario: Demo\n- GIVEN x\n- WHEN y\n- THEN z\n',
    )


def _write_proposal(path: Path) -> None:
    path.write_text(
        '\n'.join(
            [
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
                'None.',
                '',
                '### Modified Capabilities',
                '- `openspec-validation`: subject=openspec-validation; reuse=extend; primary invariant=demo proof behavior; change=demo requirement update',
                '',
                '## Impact',
                '',
                '- Docs and checks.',
                '',
            ]
        ),
        encoding='utf-8',
    )


def _write_active_tasks(path: Path) -> None:
    path.write_text(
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
        encoding='utf-8',
    )


# ============================================================================
# Tests
# ============================================================================


def test_read_active_change_aggregate_reuses_contract_and_audit(tmp_path: Path) -> None:
    _write(tmp_path / 'openspec' / 'specs' / 'openspec-validation' / 'spec.md', '# Live Spec\n')
    folder = _change_folder(tmp_path)
    _write(folder / '.openspec.yaml', 'schema: spec-driven\ncreated-date: 2026-03-21\n')
    _write_proposal(folder / 'proposal.md')
    _write_active_tasks(folder / 'tasks.md')
    _write_delta_spec(folder)

    aggregate = module.read_active_change_aggregate(folder)

    assert aggregate.folder == folder
    assert aggregate.surface_aggregate.folder == folder
    assert aggregate.contract.folder == folder
    assert aggregate.audit.folder == folder
    assert aggregate.audit.surface_aggregate == aggregate.surface_aggregate
    assert aggregate.relative_folder.endswith('openspec/changes/my-change')
    assert len(aggregate.delta_spec_audits) == 1
    assert (
        aggregate.delta_spec_audits[0].relative_path
        == 'openspec/changes/my-change/specs/openspec-validation/spec.md'
    )
    assert len(aggregate.routing_entries) == 1
    assert aggregate.routing_entries[0].proposal_path == 'openspec/changes/my-change/proposal.md'
    assert aggregate.routing_entries[0].normalized_capability == 'openspec-validation'
    assert aggregate.routing_surface is aggregate.audit.routing_surface
    assert aggregate.routing_surface.entries == aggregate.routing_entries
    assert aggregate.routing_governance_findings == ()
    assert aggregate.routing_surface.governance_findings == aggregate.routing_governance_findings
    assert aggregate.routing_findings == ()
    assert aggregate.routing_surface.findings == aggregate.routing_findings
    assert aggregate.delta_spec_findings == ()
    assert aggregate.errors == ()
    assert aggregate.warnings == (
        'openspec/changes/my-change: no design.md (advisory - required for cross-boundary changes)',
    )


def test_read_active_change_aggregate_exposes_delta_spec_findings(tmp_path: Path) -> None:
    _write(tmp_path / 'openspec' / 'specs' / 'openspec-validation' / 'spec.md', '# Live Spec\n')
    folder = _change_folder(tmp_path)
    _write(folder / '.openspec.yaml', 'schema: spec-driven\ncreated-date: 2026-03-21\n')
    _write_proposal(folder / 'proposal.md')
    _write_active_tasks(folder / 'tasks.md')
    _write(
        folder / 'specs' / 'openspec-validation' / 'spec.md',
        '# Delta\n\n## MODIFIED Requirements\n\n'
        '### Requirement: Demo\nThe system changes behavior.\n',
    )

    aggregate = module.read_active_change_aggregate(folder)

    assert len(aggregate.delta_spec_audits) == 1
    assert any(
        'must contain MUST or SHALL' in issue for issue in aggregate.delta_spec_audits[0].issues
    )
    assert aggregate.delta_spec_findings


def test_read_active_change_aggregates_returns_only_active_changes(tmp_path: Path) -> None:
    first = _change_folder(tmp_path, 'change-a')
    second = _change_folder(tmp_path, 'change-b')
    (tmp_path / 'openspec' / 'changes' / 'archive' / 'old-change').mkdir(parents=True)

    aggregates = module.read_active_change_aggregates(tmp_path)

    assert [aggregate.folder for aggregate in aggregates] == [first, second]
