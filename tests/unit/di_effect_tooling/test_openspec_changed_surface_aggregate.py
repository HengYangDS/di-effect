"""Tests for di_effect_tooling.repo.openspec_changed.surface_aggregate."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.repo.openspec_changed.surface_aggregate as module

# ============================================================================
# Helpers
# ============================================================================


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding='utf-8')


# ============================================================================
# Tests
# ============================================================================


def test_read_openspec_changed_surface_aggregate_collects_change_and_spec_audits(
    tmp_path: Path,
) -> None:
    _write(tmp_path / 'openspec' / 'specs' / 'openspec-validation' / 'spec.md', '# Live Spec\n')
    change_dir = tmp_path / 'openspec' / 'changes' / 'add-feature'
    change_dir.mkdir(parents=True)
    _write(change_dir / '.openspec.yaml', 'schema: spec-driven\ncreated: 2026-03-21\n')
    _write(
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
    _write(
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
    _write(
        change_dir / 'specs' / 'openspec-validation' / 'spec.md',
        '# Delta\n\n## MODIFIED Requirements\n\n'
        '### Requirement: Demo\nThe system changes behavior.\n',
    )

    aggregate = module.read_openspec_changed_surface_aggregate(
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
    aggregate = module.read_openspec_changed_surface_aggregate(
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
