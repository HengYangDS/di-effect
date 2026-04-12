"""Tests for di_effect_tooling.repo.openspec_change.surface_aggregate."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.repo.openspec_change.surface_aggregate as module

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
                '- `openspec-validation`: subject=demo-proof-runtime; reuse=extend; change=demo requirement update',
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


def test_read_change_surface_aggregate_collects_surface_facts(tmp_path: Path) -> None:
    _write(tmp_path / 'openspec' / 'specs' / 'openspec-validation' / 'spec.md', '# Live Spec\n')
    folder = _change_folder(tmp_path)
    _write(folder / '.openspec.yaml', 'schema: spec-driven\ncreated: 2026-03-21\n')
    _write_proposal(folder / 'proposal.md')
    _write_active_tasks(folder / 'tasks.md')
    _write_delta_spec(folder)

    aggregate = module.read_change_surface_aggregate(folder)

    assert aggregate.folder == folder
    assert aggregate.contract.folder == folder
    assert aggregate.relative_folder.endswith('openspec/changes/my-change')
    assert len(aggregate.delta_spec_audits) == 1
    assert (
        aggregate.delta_spec_audits[0].relative_path
        == 'openspec/changes/my-change/specs/openspec-validation/spec.md'
    )
    assert len(aggregate.routing_entries) == 1
    assert aggregate.routing_entries[0].normalized_capability == 'openspec-validation'
    assert aggregate.routing_governance_findings == ()
    assert aggregate.routing_findings == ()
    assert aggregate.findings == aggregate.warning_findings
    assert aggregate.errors == ()
    assert aggregate.warnings == (
        'openspec/changes/my-change: no design.md (advisory - required for cross-boundary changes)',
    )


def test_read_change_surface_aggregate_exposes_delta_spec_findings(tmp_path: Path) -> None:
    _write(tmp_path / 'openspec' / 'specs' / 'openspec-validation' / 'spec.md', '# Live Spec\n')
    folder = _change_folder(tmp_path)
    _write(folder / '.openspec.yaml', 'schema: spec-driven\ncreated: 2026-03-21\n')
    _write_proposal(folder / 'proposal.md')
    _write_active_tasks(folder / 'tasks.md')
    _write(
        folder / 'specs' / 'openspec-validation' / 'spec.md',
        '# Delta\n\n## MODIFIED Requirements\n\n'
        '### Requirement: Demo\nThe system changes behavior.\n',
    )

    aggregate = module.read_change_surface_aggregate(folder)

    assert len(aggregate.delta_spec_audits) == 1
    assert aggregate.delta_spec_findings
    assert any(
        'must contain MUST or SHALL' in issue for issue in aggregate.delta_spec_audits[0].issues
    )


def test_read_change_surface_aggregate_requires_design_for_extract_transition(
    tmp_path: Path,
) -> None:
    _write(tmp_path / 'openspec' / 'specs' / 'openspec-validation' / 'spec.md', '# Live Spec\n')
    folder = _change_folder(tmp_path)
    _write(folder / '.openspec.yaml', 'schema: spec-driven\ncreated: 2026-03-21\n')
    _write(
        folder / 'proposal.md',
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
                '- Extract one stable owner boundary.',
                '',
                '## Capabilities',
                '',
                '### New Capabilities',
                'None.',
                '',
                '### Modified Capabilities',
                '- `openspec-validation`: subject=demo-proof-runtime; reuse=extract; change=extract validation owner',
                '',
                '## Impact',
                '',
                '- Docs and checks.',
                '',
            ]
        )
        + '\n',
    )
    _write_active_tasks(folder / 'tasks.md')
    _write_delta_spec(folder)

    aggregate = module.read_change_surface_aggregate(folder)

    assert any(
        finding.code == 'missing_design_for_extract_transition'
        for finding in aggregate.proposal_findings
    )
    assert any(
        'design.md is required when proposal declares `reuse=extract`' in error
        for error in aggregate.errors
    )
    assert aggregate.warnings == ()
