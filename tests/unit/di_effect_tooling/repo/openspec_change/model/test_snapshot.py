"""Tests for di_effect_tooling.repo.openspec_change.model.snapshot."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.repo.openspec_change.model.snapshot as model_module
import di_effect_tooling.repo.openspec_change.model.snapshot as reading_module
from tests._factories import write_text_fixture

# ============================================================================
# Private Helpers
# ============================================================================


def _write_change_basics(change_root: Path) -> None:
    write_text_fixture(change_root / '.openspec.yaml', 'schema: spec-driven\ncreated: 2026-03-27\n')
    write_text_fixture(
        change_root / 'proposal.md',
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
                '- `openspec-validation`: primary invariant=repo proof behavior; change=demo update',
                '',
                '## Impact',
                '',
                'Demo.',
                '',
            ]
        ),
    )
    write_text_fixture(
        change_root / 'tasks.md',
        '\n'.join(
            [
                '# Tasks: Demo Change',
                '',
                '## Status',
                '',
                '- State: implemented',
                '- Progress: 1/2 completed',
                '- Last Updated: 2026-03-27',
                '',
                '## 1. Work',
                '',
                '- [x] 1.1 Done',
                '- [ ] 1.2 Pending',
                '',
            ]
        ),
    )


# ============================================================================
# Tests
# ============================================================================


def test_read_openspec_change_snapshot_reports_missing_artifacts_and_no_delta_specs(
    tmp_path: Path,
) -> None:
    change_root = tmp_path / 'openspec' / 'changes' / 'demo'
    change_root.mkdir(parents=True)

    snapshot = reading_module.read_openspec_change_snapshot(change_root)

    assert snapshot.required_artifacts == model_module.REQUIRED_ACTIVE_CHANGE_ARTIFACTS
    assert snapshot.missing_required_artifacts == model_module.REQUIRED_ACTIVE_CHANGE_ARTIFACTS
    assert snapshot.has_delta_specs is False
    assert snapshot.delta_capabilities == ()
    assert snapshot.proposal_contract.exists is False
    assert snapshot.tasks_status.exists is False


def test_read_openspec_change_snapshot_collects_delta_capabilities_and_paths(
    tmp_path: Path,
) -> None:
    change_root = tmp_path / 'openspec' / 'changes' / 'demo'
    _write_change_basics(change_root)
    write_text_fixture(change_root / 'specs' / 'openspec-validation' / 'spec.md', '# Delta\n')
    write_text_fixture(change_root / 'specs' / 'change-lifecycle' / 'spec.md', '# Delta\n')

    snapshot = reading_module.read_openspec_change_snapshot(change_root)

    assert snapshot.missing_required_artifacts == ()
    assert snapshot.has_delta_specs is True
    assert snapshot.delta_capabilities == ('change-lifecycle', 'openspec-validation')
    assert [path.relative_to(change_root).as_posix() for path in snapshot.delta_spec_paths] == [
        'specs/change-lifecycle/spec.md',
        'specs/openspec-validation/spec.md',
    ]


def test_read_openspec_change_snapshot_ignores_noncanonical_root_spec_file(
    tmp_path: Path,
) -> None:
    change_root = tmp_path / 'openspec' / 'changes' / 'demo'
    _write_change_basics(change_root)
    write_text_fixture(change_root / 'specs' / 'spec.md', '# Noncanonical\n')

    snapshot = reading_module.read_openspec_change_snapshot(change_root)

    assert snapshot.has_delta_specs is False
    assert snapshot.delta_capabilities == ()


def test_read_openspec_change_snapshot_exposes_nested_models(tmp_path: Path) -> None:
    change_root = tmp_path / 'openspec' / 'changes' / 'demo'
    _write_change_basics(change_root)
    write_text_fixture(change_root / 'specs' / 'openspec-validation' / 'spec.md', '# Delta\n')

    snapshot = reading_module.read_openspec_change_snapshot(change_root)

    assert snapshot.modified_capabilities == ('openspec-validation',)
    assert snapshot.new_capabilities == ()
    assert snapshot.tasks_status.state_normalized == 'implemented'
    assert snapshot.tasks_status.progress_matches_checklist is True
