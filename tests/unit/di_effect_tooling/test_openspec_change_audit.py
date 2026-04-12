"""Tests for di_effect_tooling.repo.openspec_change.audit."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.repo.openspec_change.audit as module
from di_effect_tooling.repo.openspec_change.findings import OPENSPEC_CHANGE_FINDING_ADVISORY
from di_effect_tooling.repo.openspec_change.findings import OPENSPEC_CHANGE_FINDING_PROPOSAL
from di_effect_tooling.repo.openspec_change.findings import OPENSPEC_CHANGE_FINDING_REQUIRED
from di_effect_tooling.repo.openspec_change.findings import OPENSPEC_CHANGE_FINDING_TASKS
from di_effect_tooling.repo.openspec_change.findings import render_change_findings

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


def _write_live_spec(tmp_path: Path, capability: str = 'quality') -> None:
    _write(
        tmp_path / 'openspec' / 'specs' / capability / 'spec.md',
        '# Live Spec\n',
    )


def _write_delta_spec(folder: Path, capability: str = 'quality') -> None:
    _write(
        folder / 'specs' / capability / 'spec.md',
        '# Delta\n\n## ADDED Requirements\n\n'
        '### Requirement: Demo\nThe system MUST change behavior.\n\n'
        '#### Scenario: Demo\n- GIVEN x\n- WHEN y\n- THEN z\n',
    )


def _write_proposal(
    path: Path,
    *,
    new=(),
    modified=('quality',),
    new_metadata='subject=demo-topology; reuse=new; primary invariant=demo top-level concern; reason=demo routing',
    modified_metadata='subject=demo-proof-runtime; reuse=extend; change=demo requirement update',
) -> None:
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
    lines.extend(['', '## Impact', '', '- Docs and checks.'])
    path.write_text('\n'.join(lines) + '\n', encoding='utf-8')


def _write_active_tasks(
    path: Path,
    *,
    checked: int = 1,
    total: int = 2,
    state: str = 'ready-for-implementation',
    progress_done=None,
    progress_total=None,
) -> None:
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
    path.write_text('\n'.join(lines) + '\n', encoding='utf-8')


# ============================================================================
# Tests
# ============================================================================


def test_audit_active_change_folders_returns_all_active_results(tmp_path: Path) -> None:
    _change_folder(tmp_path, 'change-a')
    _change_folder(tmp_path, 'change-b')
    (tmp_path / 'openspec' / 'changes' / 'archive' / 'old-change').mkdir(parents=True)

    audits = module.audit_active_change_folders(tmp_path)

    assert [audit.folder.name for audit in audits] == ['change-a', 'change-b']


def test_audit_required_change_scaffold_reports_missing_artifacts(tmp_path: Path) -> None:
    folder = _change_folder(tmp_path)
    _write(folder / '.openspec.yaml', 'schema: spec-driven\ncreated: 2026-03-21\n')
    _write(folder / 'tasks.md', '# Tasks\n')

    issues = module.audit_required_change_scaffold(folder)

    assert any('missing required proposal.md' in issue for issue in issues)
    assert any('missing required spec delta' in issue for issue in issues)


def test_audit_required_change_scaffold_passes_complete_minimum(tmp_path: Path) -> None:
    folder = _change_folder(tmp_path)
    _write(folder / '.openspec.yaml', 'schema: spec-driven\ncreated: 2026-03-21\n')
    _write_proposal(folder / 'proposal.md')
    _write(folder / 'tasks.md', '# Tasks\n')
    _write_delta_spec(folder, 'quality')

    issues = module.audit_required_change_scaffold(folder)

    assert issues == ()


def test_audit_openspec_change_folder_passes_complete_change(tmp_path: Path) -> None:
    _write_live_spec(tmp_path, 'quality')
    folder = _change_folder(tmp_path)
    _write(folder / '.openspec.yaml', 'schema: spec-driven\ncreated: 2026-03-21\n')
    _write_proposal(folder / 'proposal.md')
    _write_active_tasks(folder / 'tasks.md')
    _write(folder / 'design.md', '# Design\n')
    _write_delta_spec(folder, 'quality')

    audit = module.audit_openspec_change_folder(folder)

    assert audit.surface_aggregate.folder == folder
    assert audit.findings == ()
    assert len(audit.routing_entries) == 1
    assert audit.routing_entries[0].normalized_capability == 'quality'
    assert audit.routing_surface.entries == audit.routing_entries
    assert audit.surface_aggregate.routing_surface is audit.routing_surface
    assert audit.routing_governance_findings == ()
    assert audit.routing_findings == ()
    assert audit.errors == ()
    assert audit.warnings == ()


def test_audit_openspec_change_folder_reports_required_and_proposal_mismatches(
    tmp_path: Path,
) -> None:
    _write_live_spec(tmp_path, 'quality')
    folder = _change_folder(tmp_path)
    _write(folder / '.openspec.yaml', 'schema: spec-driven\ncreated: 2026-03-21\n')
    _write_proposal(folder / 'proposal.md', modified=('governance',))
    _write_active_tasks(folder / 'tasks.md')
    _write_delta_spec(folder, 'quality')

    audit = module.audit_openspec_change_folder(folder)

    assert all(
        finding.category == OPENSPEC_CHANGE_FINDING_PROPOSAL for finding in audit.proposal_findings
    )
    assert any(
        'proposal marks unknown capability `governance` as modified' in error
        for error in audit.errors
    )
    assert any(
        'delta capability `quality` is not declared in proposal.md' in error
        for error in audit.errors
    )
    assert any(
        'proposal capability `governance` has no matching delta spec folder' in error
        for error in audit.errors
    )


def test_audit_openspec_change_folder_requires_design_for_new_capability(
    tmp_path: Path,
) -> None:
    folder = _change_folder(tmp_path)
    _write(folder / '.openspec.yaml', 'schema: spec-driven\ncreated: 2026-03-21\n')
    _write_proposal(folder / 'proposal.md', new=('new-capability',), modified=())
    _write_active_tasks(folder / 'tasks.md')
    _write_delta_spec(folder, 'new-capability')

    audit = module.audit_openspec_change_folder(folder)

    assert len(audit.proposal_findings) == 1
    assert audit.proposal_findings[0].code == 'missing_design_for_new_capabilities'
    assert any(
        'design.md is required when introducing new capabilities' in error for error in audit.errors
    )
    assert audit.warnings == ()


def test_audit_openspec_change_folder_requires_design_for_extract_transition(
    tmp_path: Path,
) -> None:
    _write_live_spec(tmp_path, 'quality')
    folder = _change_folder(tmp_path)
    _write(folder / '.openspec.yaml', 'schema: spec-driven\ncreated: 2026-03-21\n')
    _write_proposal(
        folder / 'proposal.md',
        new=(),
        modified=('quality',),
        modified_metadata='subject=demo-proof-runtime; reuse=extract; change=extract proof owner',
    )
    _write_active_tasks(folder / 'tasks.md')
    _write_delta_spec(folder, 'quality')

    audit = module.audit_openspec_change_folder(folder)

    assert any(
        finding.code == 'missing_design_for_extract_transition'
        for finding in audit.proposal_findings
    )
    assert any(
        'design.md is required when proposal declares `reuse=extract`' in error
        and 'quality' in error
        for error in audit.errors
    )
    assert audit.warnings == ()


def test_audit_openspec_change_folder_rejects_modified_capability_alias(
    tmp_path: Path,
) -> None:
    _write_live_spec(tmp_path, 'openspec-validation')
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
    folder = _change_folder(tmp_path)
    _write(folder / '.openspec.yaml', 'schema: spec-driven\ncreated: 2026-03-21\n')
    _write_proposal(folder / 'proposal.md', modified=('legacy-validation',))
    _write_active_tasks(folder / 'tasks.md')
    _write_delta_spec(folder, 'legacy-validation')

    audit = module.audit_openspec_change_folder(folder)

    assert any(
        finding.code == 'modified_capability_uses_alias' for finding in audit.proposal_findings
    )
    assert [finding.code for finding in audit.routing_governance_findings] == [
        'modified_capability_uses_alias',
    ]
    assert [finding.code for finding in audit.routing_findings] == ['alias_normalized']
    assert any(
        'proposal modifies live capability `openspec-validation` through alias `legacy-validation`'
        in error
        for error in audit.errors
    )


def test_audit_openspec_change_folder_rejects_new_capability_alias_for_live_capability(
    tmp_path: Path,
) -> None:
    _write_live_spec(tmp_path, 'openspec-validation')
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
    folder = _change_folder(tmp_path)
    _write(folder / '.openspec.yaml', 'schema: spec-driven\ncreated: 2026-03-21\n')
    _write_proposal(folder / 'proposal.md', new=('legacy-validation',), modified=())
    _write_active_tasks(folder / 'tasks.md')
    _write_delta_spec(folder, 'legacy-validation')
    _write(folder / 'design.md', '# Design\n')

    audit = module.audit_openspec_change_folder(folder)

    assert any(
        finding.code == 'existing_capability_alias_marked_new'
        for finding in audit.proposal_findings
    )
    assert any(
        'proposal marks alias `legacy-validation` for existing live capability `openspec-validation` as new'
        in error
        for error in audit.errors
    )


def test_audit_openspec_change_folder_reports_tasks_status_and_advisory_warning(
    tmp_path: Path,
) -> None:
    _write_live_spec(tmp_path, 'quality')
    folder = _change_folder(tmp_path)
    _write(folder / '.openspec.yaml', 'schema: spec-driven\ncreated: 2026-03-21\n')
    _write_proposal(folder / 'proposal.md')
    _write_active_tasks(folder / 'tasks.md', checked=2, total=2, state='implemented')
    _write_delta_spec(folder, 'quality')

    audit = module.audit_openspec_change_folder(folder)

    assert all(
        finding.category == OPENSPEC_CHANGE_FINDING_TASKS for finding in audit.tasks_findings
    )
    assert all(
        finding.category == OPENSPEC_CHANGE_FINDING_ADVISORY for finding in audit.advisory_findings
    )
    assert any('archive the change with' in error for error in audit.errors)
    assert len(audit.warnings) == 1
    assert audit.warnings[0].endswith(
        'my-change: no design.md (advisory - required for cross-boundary changes)'
    )


def test_audit_required_change_scaffold_findings_expose_typed_category(
    tmp_path: Path,
) -> None:
    folder = _change_folder(tmp_path)
    _write(folder / '.openspec.yaml', 'schema: spec-driven\ncreated: 2026-03-21\n')
    _write(folder / 'tasks.md', '# Tasks\n')

    findings = module.audit_required_change_scaffold_findings(folder)

    assert [finding.category for finding in findings] == [
        OPENSPEC_CHANGE_FINDING_REQUIRED,
        OPENSPEC_CHANGE_FINDING_REQUIRED,
    ]
    assert [finding.code for finding in findings] == [
        'missing_required_artifact',
        'missing_delta_spec',
    ]
    assert render_change_findings(findings) == module.audit_required_change_scaffold(folder)
