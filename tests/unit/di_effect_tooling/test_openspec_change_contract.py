"""Tests for di_effect_tooling.repo.openspec_change_contract."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.repo.openspec_change_contract as module

# ============================================================================
# Helpers
# ============================================================================


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding='utf-8')


def _write_change_basics(change_root: Path) -> None:
    _write(change_root / '.openspec.yaml', 'schema: spec-driven\ncreated: 2026-03-27\n')
    _write(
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
    _write(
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


def test_read_openspec_change_contract_reports_missing_artifacts_and_no_delta_specs(
    tmp_path: Path,
) -> None:
    change_root = tmp_path / 'openspec' / 'changes' / 'demo'
    change_root.mkdir(parents=True)

    contract = module.read_openspec_change_contract(change_root)

    assert contract.required_artifacts == module.REQUIRED_ACTIVE_CHANGE_ARTIFACTS
    assert contract.missing_required_artifacts == module.REQUIRED_ACTIVE_CHANGE_ARTIFACTS
    assert contract.has_delta_specs is False
    assert contract.delta_capabilities == ()
    assert contract.proposal_contract.exists is False
    assert contract.tasks_status.exists is False


def test_read_openspec_change_contract_collects_delta_capabilities_and_paths(
    tmp_path: Path,
) -> None:
    change_root = tmp_path / 'openspec' / 'changes' / 'demo'
    _write_change_basics(change_root)
    _write(change_root / 'specs' / 'openspec-validation' / 'spec.md', '# Delta\n')
    _write(change_root / 'specs' / 'change-lifecycle' / 'spec.md', '# Delta\n')

    contract = module.read_openspec_change_contract(change_root)

    assert contract.missing_required_artifacts == ()
    assert contract.has_delta_specs is True
    assert contract.delta_capabilities == ('change-lifecycle', 'openspec-validation')
    assert [path.relative_to(change_root).as_posix() for path in contract.delta_spec_paths] == [
        'specs/change-lifecycle/spec.md',
        'specs/openspec-validation/spec.md',
    ]


def test_read_openspec_change_contract_ignores_noncanonical_root_spec_file(
    tmp_path: Path,
) -> None:
    change_root = tmp_path / 'openspec' / 'changes' / 'demo'
    _write_change_basics(change_root)
    _write(change_root / 'specs' / 'spec.md', '# Noncanonical\n')

    contract = module.read_openspec_change_contract(change_root)

    assert contract.has_delta_specs is False
    assert contract.delta_capabilities == ()


def test_read_openspec_change_contract_exposes_nested_contracts(tmp_path: Path) -> None:
    change_root = tmp_path / 'openspec' / 'changes' / 'demo'
    _write_change_basics(change_root)
    _write(change_root / 'specs' / 'openspec-validation' / 'spec.md', '# Delta\n')

    contract = module.read_openspec_change_contract(change_root)

    assert contract.modified_capabilities == ('openspec-validation',)
    assert contract.new_capabilities == ()
    assert contract.tasks_status.state_normalized == 'implemented'
    assert contract.tasks_status.progress_matches_checklist is True
