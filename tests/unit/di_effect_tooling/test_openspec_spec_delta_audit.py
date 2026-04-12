"""Tests for di_effect_tooling.repo.openspec_spec.delta_audit."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.repo.openspec_spec.delta_audit as module
from di_effect_tooling.repo.openspec_change.findings import OPENSPEC_CHANGE_FINDING_PROPOSAL
from di_effect_tooling.repo.openspec_change.findings import OPENSPEC_CHANGE_FINDING_REQUIRED
from di_effect_tooling.repo.openspec_change.findings import OPENSPEC_CHANGE_FINDING_TASKS
from di_effect_tooling.repo.openspec_spec.findings import OPENSPEC_SPEC_FINDING_LIVE_SPEC
from di_effect_tooling.repo.openspec_spec.findings import OPENSPEC_SPEC_FINDING_REQUIREMENT

# ============================================================================
# Helpers
# ============================================================================


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding='utf-8')


# ============================================================================
# Tests
# ============================================================================


def test_audit_openspec_spec_delta_detects_live_spec_content_issue(tmp_path: Path) -> None:
    _write(
        tmp_path / 'openspec' / 'specs' / 'change-lifecycle' / 'spec.md',
        '# Spec\n\n## Requirements\n\n### Requirement: Demo\nThe system MUST do x.\n',
    )

    audit = module.audit_openspec_spec_delta(
        tmp_path,
        ('packages/demo.py', 'openspec/specs/change-lifecycle/spec.md'),
        spec_prefixes=('openspec/specs/', 'openspec/changes/'),
        code_prefixes=('packages/',),
        ignored_prefixes=(),
    )

    assert audit.surface.code_touched is True
    assert audit.surface.spec_touched is True
    assert audit.surface_aggregate is not None
    assert audit.changed_spec_aggregate.spec_path_audits == audit.spec_path_audits
    assert audit.content_findings == audit.spec_findings
    assert audit.content_findings == audit.changed_spec_aggregate.findings
    assert len(audit.spec_path_audits) == 1
    assert any('missing required ## Purpose' in issue for issue in audit.content_issues)
    assert OPENSPEC_SPEC_FINDING_LIVE_SPEC in [
        finding.category for finding in audit.content_findings
    ]
    assert OPENSPEC_SPEC_FINDING_REQUIREMENT in [
        finding.category for finding in audit.content_findings
    ]
    assert audit.scaffold_issues == ()


def test_audit_openspec_spec_delta_detects_nested_change_scaffold_issue(
    tmp_path: Path,
) -> None:
    change_dir = tmp_path / 'openspec' / 'changes' / 'add-feature'
    change_dir.mkdir(parents=True)
    _write(change_dir / '.openspec.yaml', 'schema: spec-driven\ncreated-date: 2026-03-21\n')
    _write(change_dir / 'tasks.md', '# Tasks\n')
    _write(
        change_dir / 'specs' / 'openspec-validation' / 'spec.md',
        '# Delta\n\n## ADDED Requirements\n\n'
        '### Requirement: Demo\nThe system MUST add x.\n\n'
        '#### Scenario: Demo\n- GIVEN x\n- WHEN y\n- THEN z\n',
    )

    audit = module.audit_openspec_spec_delta(
        tmp_path,
        ('packages/demo.py', 'openspec/changes/add-feature/specs/openspec-validation/spec.md'),
        spec_prefixes=('openspec/specs/', 'openspec/changes/'),
        code_prefixes=('packages/',),
        ignored_prefixes=(),
    )

    assert audit.surface.active_change_dirs == (change_dir,)
    assert audit.surface_aggregate is not None
    assert len(audit.change_aggregates) == 1
    assert audit.change_aggregates[0].folder == change_dir
    assert audit.change_aggregates == audit.surface_aggregate.change_aggregates
    assert audit.changed_change_aggregate.change_aggregates == audit.change_aggregates
    assert audit.change_findings == audit.surface_aggregate.change_findings
    assert audit.change_findings == audit.changed_change_aggregate.findings
    assert audit.changed_spec_aggregate.spec_path_audits == audit.spec_path_audits
    assert audit.required_findings == audit.surface_aggregate.required_findings
    assert audit.routing_entries == ()
    assert any('missing required proposal.md' in issue for issue in audit.scaffold_issues)
    assert set(audit.scaffold_issues).issubset(set(audit.change_issues))
    assert audit.scaffold_findings == audit.surface_aggregate.required_findings
    assert audit.scaffold_findings == audit.changed_change_aggregate.required_findings
    assert [finding.category for finding in audit.scaffold_findings] == [
        OPENSPEC_CHANGE_FINDING_REQUIRED,
    ]


def test_audit_openspec_spec_delta_includes_proposal_findings_and_routing_entries(
    tmp_path: Path,
) -> None:
    _write(tmp_path / 'openspec' / 'specs' / 'openspec-validation' / 'spec.md', '# Live Spec\n')
    change_dir = tmp_path / 'openspec' / 'changes' / 'route-mismatch'
    change_dir.mkdir(parents=True)
    _write(change_dir / '.openspec.yaml', 'schema: spec-driven\ncreated-date: 2026-03-21\n')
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
                '- `openspec-validation`: subject=openspec-validation; reuse=extend; change=demo requirement update',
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
                '- Progress: 0/1 completed',
                '- Last Updated: 2026-03-24',
                '',
                '## 1. Work',
                '',
                '- [ ] 1.1 Item 1',
                '',
            ]
        ),
    )
    _write(
        change_dir / 'specs' / 'change-lifecycle' / 'spec.md',
        '# Delta\n\n## ADDED Requirements\n\n'
        '### Requirement: Demo\nThe system MUST add x.\n\n'
        '#### Scenario: Demo\n- GIVEN x\n- WHEN y\n- THEN z\n',
    )

    audit = module.audit_openspec_spec_delta(
        tmp_path,
        (
            'packages/demo.py',
            'openspec/changes/route-mismatch/specs/change-lifecycle/spec.md',
        ),
        spec_prefixes=('openspec/specs/', 'openspec/changes/'),
        code_prefixes=('packages/',),
        ignored_prefixes=(),
    )

    assert audit.surface_aggregate is not None
    assert audit.changed_spec_aggregate == audit.surface_aggregate.changed_spec_aggregate
    assert len(audit.routing_entries) == 1
    assert audit.routing_findings == ()
    assert audit.routing_entries[0].normalized_capability == 'openspec-validation'
    assert {finding.code for finding in audit.proposal_findings} == {
        'undeclared_delta_capability',
        'missing_delta_for_declared_capability',
    }
    assert all(
        finding.category == OPENSPEC_CHANGE_FINDING_PROPOSAL for finding in audit.proposal_findings
    )
    assert any(
        'delta capability `change-lifecycle` is not declared in proposal.md' in issue
        for issue in audit.change_issues
    )
    assert any(
        'proposal capability `openspec-validation` has no matching delta spec folder' in issue
        for issue in audit.change_issues
    )
    assert audit.issues == audit.change_issues


def test_audit_openspec_spec_delta_includes_tasks_findings_in_gate_issues(
    tmp_path: Path,
) -> None:
    _write(tmp_path / 'openspec' / 'specs' / 'openspec-validation' / 'spec.md', '# Live Spec\n')
    change_dir = tmp_path / 'openspec' / 'changes' / 'implemented-change'
    change_dir.mkdir(parents=True)
    _write(change_dir / '.openspec.yaml', 'schema: spec-driven\ncreated-date: 2026-03-21\n')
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
                '- `openspec-validation`: subject=openspec-validation; reuse=extend; change=demo requirement update',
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
                '- State: implemented',
                '- Progress: 1/1 completed',
                '- Last Updated: 2026-03-24',
                '',
                '## 1. Work',
                '',
                '- [x] 1.1 Item 1',
                '',
            ]
        ),
    )
    _write(
        change_dir / 'specs' / 'openspec-validation' / 'spec.md',
        '# Delta\n\n## ADDED Requirements\n\n'
        '### Requirement: Demo\nThe system MUST add x.\n\n'
        '#### Scenario: Demo\n- GIVEN x\n- WHEN y\n- THEN z\n',
    )

    audit = module.audit_openspec_spec_delta(
        tmp_path,
        (
            'packages/demo.py',
            'openspec/changes/implemented-change/specs/openspec-validation/spec.md',
        ),
        spec_prefixes=('openspec/specs/', 'openspec/changes/'),
        code_prefixes=('packages/',),
        ignored_prefixes=(),
    )

    assert [finding.category for finding in audit.tasks_findings] == [OPENSPEC_CHANGE_FINDING_TASKS]
    assert audit.blocking_change_findings == audit.changed_change_aggregate.blocking_findings
    assert audit.changed_spec_aggregate == audit.surface_aggregate.changed_spec_aggregate
    assert any('archive the change with' in issue for issue in audit.change_issues)
    assert any('archive the change with' in issue for issue in audit.issues)


def test_audit_openspec_spec_delta_surfaces_routing_findings_without_changing_gate_issues(
    tmp_path: Path,
) -> None:
    _write(
        tmp_path / 'openspec' / 'specs' / 'openspec-validation' / 'spec.md',
        '# Live Spec\n',
    )
    _write(
        tmp_path / 'openspec' / 'specs' / 'openspec-validation' / 'capability.toml',
        '\n'.join(
            [
                'family = "spec-governance"',
                'owner_object = "repo-openspec-validation-layer"',
                'primary_invariant = "repo-local validation"',
                'routing_question = "validation?"',
                'decision_axes = ["lifecycle", "surface", "consumer", "authority"]',
                'aliases = ["legacy-validation"]',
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
    _write(change_dir / '.openspec.yaml', 'schema: spec-driven\ncreated-date: 2026-03-21\n')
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
                '- `legacy-validation`: primary invariant=demo proof behavior; change=demo requirement update',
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
                '- Progress: 0/1 completed',
                '- Last Updated: 2026-03-24',
                '',
                '## 1. Work',
                '',
                '- [ ] 1.1 Item 1',
                '',
            ]
        ),
    )
    _write(
        change_dir / 'specs' / 'legacy-validation' / 'spec.md',
        '# Delta\n\n## ADDED Requirements\n\n'
        '### Requirement: Demo\nThe system MUST add x.\n\n'
        '#### Scenario: Demo\n- GIVEN x\n- WHEN y\n- THEN z\n',
    )

    audit = module.audit_openspec_spec_delta(
        tmp_path,
        ('packages/demo.py', 'openspec/changes/alias-change/specs/legacy-validation/spec.md'),
        spec_prefixes=('openspec/specs/', 'openspec/changes/'),
        code_prefixes=('packages/',),
        ignored_prefixes=(),
    )

    assert audit.surface_aggregate is not None
    assert audit.changed_spec_aggregate == audit.surface_aggregate.changed_spec_aggregate
    assert len(audit.routing_surfaces) == 1
    assert audit.routing_surface_aggregate.routing_surfaces == audit.routing_surfaces
    assert audit.routing_surfaces[0].entries == audit.routing_entries
    assert [finding.code for finding in audit.change_aggregates[0].routing_governance_findings] == [
        'modified_capability_uses_alias',
    ]
    assert [finding.code for finding in audit.surface_aggregate.routing_governance_findings] == [
        'modified_capability_uses_alias',
    ]
    assert [finding.code for finding in audit.routing_governance_findings] == [
        'modified_capability_uses_alias',
    ]
    assert [finding.code for finding in audit.routing_findings] == ['alias_normalized']
    assert audit.routing_entries[0].normalized_capability == 'openspec-validation'
    assert any(
        finding.code == 'modified_capability_uses_alias' for finding in audit.proposal_findings
    )
    assert any(
        'proposal modifies live capability `openspec-validation` through alias `legacy-validation`'
        in issue
        for issue in audit.change_issues
    )
    assert audit.routing_issues == (
        'openspec/changes/alias-change/proposal.md: capability `legacy-validation` normalizes to live capability `openspec-validation` through declared alias',
    )
    assert audit.routing_governance_issues == (
        'openspec/changes/alias-change/proposal.md: proposal modifies live capability `openspec-validation` through alias `legacy-validation`; route active changes directly by live capability name',
    )
    assert not any(
        issue in audit.issues for issue in audit.routing_issues + audit.routing_governance_issues
    )


def test_audit_openspec_spec_delta_skips_archived_openspec_paths(tmp_path: Path) -> None:
    _write(tmp_path / 'openspec/changes/archive/2026-03/old-change/proposal.md', '# Old Proposal\n')
    _write(
        tmp_path / 'openspec' / 'specs' / 'change-lifecycle' / 'spec.md',
        '# Spec\n\n## Purpose\nx\n\n## Requirements\n\n'
        '### Requirement: Demo\nThe system MUST do x.\n\n'
        '#### Scenario: Demo\n- GIVEN x\n- WHEN y\n- THEN z\n',
    )

    audit = module.audit_openspec_spec_delta(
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

    assert audit.surface_aggregate is not None
    assert audit.issues == ()


def test_audit_openspec_spec_delta_ignores_spec_validation_when_spec_not_touched(
    tmp_path: Path,
) -> None:
    audit = module.audit_openspec_spec_delta(
        tmp_path,
        ('packages/demo.py',),
        spec_prefixes=('openspec/specs/', 'openspec/changes/'),
        code_prefixes=('packages/',),
        ignored_prefixes=(),
    )

    assert audit.surface.code_touched is True
    assert audit.surface.spec_touched is False
    assert audit.surface_aggregate is not None
    assert audit.issues == ()
