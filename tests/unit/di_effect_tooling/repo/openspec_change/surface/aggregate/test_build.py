"""Tests for OpenSpec change-surface aggregate build."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.repo.openspec_change.surface.aggregate as module
from di_effect_tooling.repo.openspec_change.model.findings import OPENSPEC_CHANGE_FINDING_REQUIRED
from di_effect_tooling.repo.openspec_change.model.findings import relative_change_folder
from di_effect_tooling.repo.openspec_change.model.findings import render_change_findings
from di_effect_tooling.repo.openspec_change.model.snapshot import read_openspec_change_snapshot
from di_effect_tooling.repo.openspec_change.routing.surface import OpenSpecChangeRoutingSurface
from di_effect_tooling.repo.openspec_change.surface.changed import infer_repo_root_from_change_dir
from di_effect_tooling.repo.openspec_spec.delta.path_audit import audit_openspec_markdown_path
from di_effect_tooling.repo.paths.strings import normalize_slash_path
from tests._factories import write_text_fixture

# ============================================================================
# Private Helpers
# ============================================================================


def _change_folder(tmp_path: Path, name: str = 'my-change') -> Path:
    folder = tmp_path / 'openspec' / 'changes' / name
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def _write_delta_spec(folder: Path, capability: str = 'openspec-validation') -> None:
    write_text_fixture(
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
                '- `openspec-validation`: subject=demo-proof-runtime; reuse=extend; '
                'change=demo requirement update; facet:lifecycle=validation; '
                'facet:surface=docs; facet:authority=repo-local',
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


def _relative_path_under_folder(folder: Path, path: Path) -> str:
    return f'{relative_change_folder(folder)}/{normalize_slash_path(str(path.relative_to(folder)))}'


def _build_aggregate(folder: Path) -> object:
    snapshot = read_openspec_change_snapshot(folder)
    root = infer_repo_root_from_change_dir(folder)
    return module.build_change_surface_aggregate(
        snapshot,
        delta_spec_audits=tuple(
            audit_openspec_markdown_path(root, _relative_path_under_folder(folder, path))
            for path in snapshot.delta_spec_paths
        ),
    )


def _build_required_scaffold_aggregate(folder: Path) -> object:
    snapshot = read_openspec_change_snapshot(folder)
    return module.build_change_surface_aggregate(
        snapshot,
        routing_surface=OpenSpecChangeRoutingSurface(),
    )


# ============================================================================
# Tests
# ============================================================================


def test_build_change_surface_aggregate_collects_surface_facts(tmp_path: Path) -> None:
    write_text_fixture(
        tmp_path / 'openspec' / 'specs' / 'openspec-validation' / 'spec.md', '# Live Spec\n'
    )
    folder = _change_folder(tmp_path)
    write_text_fixture(folder / '.openspec.yaml', 'schema: spec-driven\ncreated: 2026-03-21\n')
    _write_proposal(folder / 'proposal.md')
    _write_active_tasks(folder / 'tasks.md')
    _write_delta_spec(folder)

    aggregate = _build_aggregate(folder)

    assert aggregate.folder == folder
    assert aggregate.snapshot.folder == folder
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


def test_build_change_surface_aggregate_exposes_delta_spec_findings(tmp_path: Path) -> None:
    write_text_fixture(
        tmp_path / 'openspec' / 'specs' / 'openspec-validation' / 'spec.md', '# Live Spec\n'
    )
    folder = _change_folder(tmp_path)
    write_text_fixture(folder / '.openspec.yaml', 'schema: spec-driven\ncreated: 2026-03-21\n')
    _write_proposal(folder / 'proposal.md')
    _write_active_tasks(folder / 'tasks.md')
    write_text_fixture(
        folder / 'specs' / 'openspec-validation' / 'spec.md',
        '# Delta\n\n## MODIFIED Requirements\n\n'
        '### Requirement: Demo\nThe system changes behavior.\n',
    )

    aggregate = _build_aggregate(folder)

    assert len(aggregate.delta_spec_audits) == 1
    assert aggregate.delta_spec_findings
    assert any(
        'must contain MUST or SHALL' in issue for issue in aggregate.delta_spec_audits[0].issues
    )


def test_build_change_surface_aggregate_requires_design_for_extract_transition(
    tmp_path: Path,
) -> None:
    write_text_fixture(
        tmp_path / 'openspec' / 'specs' / 'openspec-validation' / 'spec.md', '# Live Spec\n'
    )
    folder = _change_folder(tmp_path)
    write_text_fixture(folder / '.openspec.yaml', 'schema: spec-driven\ncreated: 2026-03-21\n')
    write_text_fixture(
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
                '- `openspec-validation`: subject=demo-proof-runtime; reuse=extract; '
                'change=extract validation owner; facet:lifecycle=validation; '
                'facet:surface=docs; facet:authority=repo-local',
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

    aggregate = _build_aggregate(folder)

    assert any(
        finding.code == 'missing_design_for_extract_transition'
        for finding in aggregate.proposal_findings
    )
    assert any(
        'design.md is required when proposal declares `reuse=extract`' in error
        for error in aggregate.errors
    )
    assert aggregate.warnings == ()


def test_build_change_surface_aggregate_exposes_required_findings_for_incomplete_change(
    tmp_path: Path,
) -> None:
    folder = _change_folder(tmp_path)
    write_text_fixture(folder / '.openspec.yaml', 'schema: spec-driven\ncreated: 2026-03-21\n')
    write_text_fixture(folder / 'tasks.md', '# Tasks\n')

    aggregate = _build_required_scaffold_aggregate(folder)

    assert [finding.category for finding in aggregate.required_findings] == [
        OPENSPEC_CHANGE_FINDING_REQUIRED,
        OPENSPEC_CHANGE_FINDING_REQUIRED,
    ]
    assert [finding.code for finding in aggregate.required_findings] == [
        'missing_required_artifact',
        'missing_delta_spec',
    ]
    rendered = render_change_findings(aggregate.required_findings)
    assert any('missing required proposal.md' in issue for issue in rendered)
    assert any('missing required spec delta' in issue for issue in rendered)


def test_build_change_surface_aggregate_passes_complete_minimum_required_scaffold(
    tmp_path: Path,
) -> None:
    folder = _change_folder(tmp_path)
    write_text_fixture(folder / '.openspec.yaml', 'schema: spec-driven\ncreated: 2026-03-21\n')
    _write_proposal(folder / 'proposal.md')
    write_text_fixture(folder / 'tasks.md', '# Tasks\n')
    _write_delta_spec(folder, 'quality')

    aggregate = _build_required_scaffold_aggregate(folder)

    assert aggregate.required_findings == ()
    assert render_change_findings(aggregate.required_findings) == ()
