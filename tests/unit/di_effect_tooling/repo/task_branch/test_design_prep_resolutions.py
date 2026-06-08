"""Tests for design-prep resolution ledger."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.task_branch.design_prep.resolutions as module
from tests._toml import write_toml_mapping_text_file

# ============================================================================
# Tests
# ============================================================================


def test_design_prep_resolutions_apply_valid_tracked_decisions(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    policy_path = tmp_path / '.config' / 'tooling' / 'repo' / 'design_prep_resolutions.toml'
    write_toml_mapping_text_file(
        policy_path,
        """
        [[resolution]]
        path = ".aiassistant/rules/repo-baseline.md"
        decision = "rejected"
        reason = "stale entrypoint guidance"
        evidence = ["AGENTS.md"]
        resolved_by = "test"
        date = "2026-05-17"

        [[resolution]]
        path_prefix = "scripts/"
        decision = "manual_review"
        reason = "legacy script surface needs scoped follow-up"
        evidence = ["docs/operations/closeout/design-prep-terminal-absorption.md"]
        resolved_by = "test"
        date = "2026-05-17"
        """,
        ensure_parent=True,
    )
    monkeypatch.setattr(
        module,
        'build_design_prep_extraction_ledger',
        lambda _primary_root, **_kwargs: _ledger(
            tmp_path,
            entries=(
                {'path': '.aiassistant/rules/repo-baseline.md'},
                {'path': 'examples/README.md'},
                {'path': 'scripts/checks/check_doc.py'},
                {'path': 'scripts/run/run_doc_checks.py'},
            ),
        ),
    )

    payload = module.build_design_prep_resolution_ledger(tmp_path)

    assert payload['resolution_count'] == 2
    assert payload['applied_resolution_count'] == 2
    assert payload['stale_resolution_count'] == 0
    assert payload['error_count'] == 0
    assert payload['decision_counts']['rejected'] == 1
    assert payload['decision_counts']['manual_review'] == 1
    assert payload['entries'][0]['disposition'] == 'closed_rejected'
    assert payload['entries'][0]['applied_to_terminal'] is True
    assert payload['entries'][1]['selector_kind'] == 'path_prefix'
    assert payload['entries'][1]['applied_match_count'] == 2


def test_design_prep_resolutions_report_duplicate_and_invalid_entries(
    tmp_path: Path,
) -> None:
    policy_path = tmp_path / '.config' / 'tooling' / 'repo' / 'design_prep_resolutions.toml'
    write_toml_mapping_text_file(
        policy_path,
        """
        [[resolution]]
        path = "docs/a.md"
        decision = "rejected"
        reason = "first"
        evidence = ["docs/a.md"]
        resolved_by = "test"
        date = "2026-05-17"

        [[resolution]]
        path = "docs/a.md"
        decision = "unknown"
        reason = ""
        evidence = []
        resolved_by = ""
        date = ""
        """,
        ensure_parent=True,
    )

    payload = module.build_design_prep_resolution_ledger(tmp_path)

    assert payload['resolution_count'] == 2
    assert payload['applied_resolution_count'] == 0
    assert payload['error_count'] >= 2
    assert any('duplicate resolution selector' in error for error in payload['errors'])
    assert any('unsupported resolution decision' in error for error in payload['errors'])


def test_design_prep_resolution_for_path_prefers_exact_before_prefix() -> None:
    rules = (
        {
            'path_prefix': 'scripts/',
            'selector_kind': 'path_prefix',
            'selector': 'scripts/',
            'decision': 'manual_review',
        },
        {
            'path': 'scripts/checks/check_doc.py',
            'selector_kind': 'path',
            'selector': 'scripts/checks/check_doc.py',
            'decision': 'rejected',
        },
    )

    resolution = module.resolution_for_path('scripts/checks/check_doc.py', rules)

    assert resolution['decision'] == 'rejected'


def test_design_prep_resolution_for_entry_honors_match_filters() -> None:
    rules = (
        {
            'path_prefix': 'docs/',
            'selector_kind': 'path_prefix',
            'selector': 'docs/',
            'match_classification': 'useful_design_fact',
            'match_top_level': 'docs',
            'match_requires_openspec': False,
            'decision': 'absorbed',
        },
    )

    matched = module.resolution_for_entry(
        {
            'path': 'docs/decisions/adr/accepted/adr-001-immutability.md',
            'classification': 'useful_design_fact',
            'top_level': 'docs',
            'requires_openspec': False,
        },
        rules,
    )
    deferred = module.resolution_for_entry(
        {
            'path': 'docs/guides/future.md',
            'classification': 'post_lts_deferred',
            'top_level': 'docs',
            'requires_openspec': False,
        },
        rules,
    )

    assert matched['decision'] == 'absorbed'
    assert deferred == {}


def test_design_prep_resolution_for_entry_supports_filtered_owner_surface_batches() -> None:
    rules = (
        {
            'path_prefix': 'docs/operations/',
            'selector_kind': 'path_prefix',
            'selector': 'docs/operations/',
            'match_classification': 'useful_design_fact',
            'match_top_level': 'docs',
            'match_requires_openspec': False,
            'decision': 'absorbed',
        },
        {
            'path_prefix': 'openspec/',
            'selector_kind': 'path_prefix',
            'selector': 'openspec/',
            'match_classification': 'useful_design_fact',
            'match_top_level': 'openspec',
            'match_requires_openspec': True,
            'decision': 'absorbed',
        },
        {
            'path_prefix': 'rules/',
            'selector_kind': 'path_prefix',
            'selector': 'rules/',
            'match_classification': 'useful_design_fact',
            'match_top_level': 'rules',
            'match_requires_openspec': True,
            'decision': 'absorbed',
        },
        {
            'path_prefix': 'skills/',
            'selector_kind': 'path_prefix',
            'selector': 'skills/',
            'match_classification': 'useful_design_fact',
            'match_top_level': 'skills',
            'match_requires_openspec': True,
            'decision': 'absorbed',
        },
    )

    assert (
        module.resolution_for_entry(
            {
                'path': 'docs/operations/ci-contract.md',
                'classification': 'useful_design_fact',
                'top_level': 'docs',
                'requires_openspec': False,
            },
            rules,
        )['decision']
        == 'absorbed'
    )
    assert (
        module.resolution_for_entry(
            {
                'path': 'openspec/specs/kernel/spec.md',
                'classification': 'useful_design_fact',
                'top_level': 'openspec',
                'requires_openspec': True,
            },
            rules,
        )['decision']
        == 'absorbed'
    )
    assert (
        module.resolution_for_entry(
            {
                'path': 'rules/agents/protocol/coordination.md',
                'classification': 'useful_design_fact',
                'top_level': 'rules',
                'requires_openspec': True,
            },
            rules,
        )['decision']
        == 'absorbed'
    )
    assert (
        module.resolution_for_entry(
            {
                'path': 'skills/di-effect-openspec-governance/SKILL.md',
                'classification': 'useful_design_fact',
                'top_level': 'skills',
                'requires_openspec': True,
            },
            rules,
        )['decision']
        == 'absorbed'
    )
    assert (
        module.resolution_for_entry(
            {
                'path': 'packages/di-effect-cli/src/di_effect_cli/agents/cli.py',
                'classification': 'python_epoch_candidate',
                'top_level': 'packages',
                'requires_openspec': True,
            },
            rules,
        )
        == {}
    )


def test_design_prep_resolution_for_entry_supports_epoch_candidate_absorption() -> None:
    rules = (
        {
            'path_prefix': 'packages/di-effect-cli/src/di_effect_cli/agents/',
            'selector_kind': 'path_prefix',
            'selector': 'packages/di-effect-cli/src/di_effect_cli/agents/',
            'match_classification': 'python_epoch_candidate',
            'match_top_level': 'packages',
            'match_requires_openspec': True,
            'decision': 'rejected',
        },
        {
            'path': 'packages/di-effect-contracts/src/di_effect_contracts/repo/event_rows.py',
            'selector_kind': 'path',
            'selector': 'packages/di-effect-contracts/src/di_effect_contracts/repo/event_rows.py',
            'match_classification': 'python_epoch_candidate',
            'match_top_level': 'packages',
            'match_requires_openspec': True,
            'decision': 'absorbed',
        },
        {
            'path_prefix': 'tests/unit/di_effect_tooling/',
            'selector_kind': 'path_prefix',
            'selector': 'tests/unit/di_effect_tooling/',
            'match_classification': 'python_epoch_candidate',
            'match_top_level': 'tests',
            'match_requires_openspec': True,
            'decision': 'rejected',
        },
        {
            'path': 'tests/unit/di_effect_tooling/test_lint_gate_policy.py',
            'selector_kind': 'path',
            'selector': 'tests/unit/di_effect_tooling/test_lint_gate_policy.py',
            'match_classification': 'python_epoch_candidate',
            'match_top_level': 'tests',
            'match_requires_openspec': True,
            'decision': 'rejected',
        },
    )

    cli_match = module.resolution_for_entry(
        {
            'path': 'packages/di-effect-cli/src/di_effect_cli/agents/commands/tasks.py',
            'classification': 'python_epoch_candidate',
            'top_level': 'packages',
            'requires_openspec': True,
        },
        rules,
    )
    contract_match = module.resolution_for_entry(
        {
            'path': 'packages/di-effect-contracts/src/di_effect_contracts/repo/event_rows.py',
            'classification': 'python_epoch_candidate',
            'top_level': 'packages',
            'requires_openspec': True,
        },
        rules,
    )
    exact_test_match = module.resolution_for_entry(
        {
            'path': 'tests/unit/di_effect_tooling/test_lint_gate_policy.py',
            'classification': 'python_epoch_candidate',
            'top_level': 'tests',
            'requires_openspec': True,
        },
        rules,
    )
    deferred_entry = module.resolution_for_entry(
        {
            'path': 'packages/di-effect-cli/src/di_effect_cli/agents/commands/tasks.py',
            'classification': 'post_lts_deferred',
            'top_level': 'packages',
            'requires_openspec': True,
        },
        rules,
    )
    no_openspec_entry = module.resolution_for_entry(
        {
            'path': 'tests/unit/di_effect_tooling/test_docos_manifest.py',
            'classification': 'python_epoch_candidate',
            'top_level': 'tests',
            'requires_openspec': False,
        },
        rules,
    )

    assert cli_match['decision'] == 'rejected'
    assert contract_match['decision'] == 'absorbed'
    assert exact_test_match['selector_kind'] == 'path'
    assert deferred_entry == {}
    assert no_openspec_entry == {}


def _ledger(tmp_path: Path, *, entries: object = ()) -> object:
    return {
        'schema_version': 'di-effect.design-prep-extraction-ledger.v1',
        'primary_root': tmp_path.as_posix(),
        'design_prep_root': (tmp_path / 'design-prep').as_posix(),
        'design_prep_branch': 'task/kernel-convergence-design-prep',
        'present': True,
        'entry_count': len(entries),
        'entries': entries,
        'summary': {'classification_counts': {}},
    }
