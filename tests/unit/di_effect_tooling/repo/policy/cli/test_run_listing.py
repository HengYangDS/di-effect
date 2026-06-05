"""Tests for policy CLI listing contracts."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.policy.cli.groups as policy_groups
import di_effect_tooling.repo.policy.cli.run as module
from tests._namespace import TestNamespace

# ============================================================================
# Private Helpers
# ============================================================================


def _list_args() -> TestNamespace:
    """Return one fast JSON list-mode argument payload."""
    return TestNamespace(
        verbose_output=False,
        evidence_dir=None,
        evidence_tag=None,
        profile=None,
        list_gates=True,
        list_json=True,
        list_verbose=False,
        policy_mode='fast',
        fast=False,
        changed_only=False,
        base='HEAD',
        head='HEAD',
        governance_facts_manifest=None,
        working_tree_scope=False,
        docs_changed_only=False,
        mypy_changed_only=False,
        ty_changed_only=False,
        cli_changed_only=False,
        mermaid_jobs=None,
        mermaid_cache=None,
        mermaid_config=None,
        config_path=None,
        config_section=None,
        log_json=False,
    )


def _feature_flags() -> TestNamespace:
    """Return inert feature flags for list-mode planning."""
    return TestNamespace(
        work_tracking_lock_strict_readiness=False,
        work_tracking_reconcile_enabled=False,
        work_tracking_stability_window_enabled=False,
        work_tracking_master_switch_enabled=False,
        work_tracking_master_switch_snapshot_enabled=False,
        work_tracking_ops_cycle_enabled=False,
        active_scope_retired_terms_enabled=False,
        planning_archive_candidate_queue_dry_run_enabled=False,
        non_semantic_naming_enabled=False,
    )


# ============================================================================
# Tests
# ============================================================================


def test_policy_list_mode_keeps_agent_directive_gate(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    captured = {}

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'validate_evidence_options', lambda *_args: None)
    monkeypatch.setattr(module, '_resolve_policy_feature_flags', lambda _mode: _feature_flags())
    monkeypatch.setattr(
        module,
        '_policy_step_builder',
        lambda: (
            lambda *_args: [
                {
                    'label': 'Check agent directives',
                    'command': ['di-effect', 'repo', 'check', 'governance', 'agent-directives'],
                    'requires': ['docs', 'text', 'packages'],
                }
            ]
        ),
    )
    monkeypatch.setattr(
        module.policy_listing,
        '_emit_gate_list',
        lambda steps, **kwargs: captured.update({'steps': steps, **kwargs}),
    )

    assert module._run_policy_gates(_list_args()) == 0  # noqa: SLF001
    assert captured['policy_mode'] == 'fast'
    assert any(step['label'] == 'Check agent directives' for step in captured['steps'])


def test_policy_list_mode_materializes_kernel_convergence_closure_profile(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    captured = {}
    args = _list_args()
    args.profile = 'kernel-convergence-closure'
    args.policy_mode = None
    args.docs_changed_only = None
    args.mypy_changed_only = None
    args.ty_changed_only = None
    args.cli_changed_only = None
    args.mermaid_cache = None

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'validate_evidence_options', lambda *_args: None)
    monkeypatch.setattr(module, '_resolve_policy_feature_flags', lambda _mode: _feature_flags())
    monkeypatch.setattr(module, '_policy_step_builder', lambda: lambda *_args: [])
    monkeypatch.setattr(
        module.policy_listing,
        '_emit_gate_list',
        lambda steps, **kwargs: captured.update({'steps': steps, **kwargs}),
    )

    assert module._run_policy_gates(args) == 0  # noqa: SLF001
    assert captured['policy_mode'] == 'full'
    assert captured['profile_name'] == 'kernel-convergence-closure'
    assert [step['label'] for step in captured['steps']] == [
        'Check repo-local MCP client projections',
        'Run kernel-convergence close-first regression',
    ]


def test_policy_list_mode_applies_uncached_profile_runtime_contract(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    captured = {}
    args = _list_args()
    args.profile = 'kernel-convergence-closure-uncached'
    args.policy_mode = None
    args.docs_changed_only = None
    args.mypy_changed_only = None
    args.ty_changed_only = None
    args.cli_changed_only = None
    args.mermaid_cache = None

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'validate_evidence_options', lambda *_args: None)
    monkeypatch.setattr(module, '_resolve_policy_feature_flags', lambda _mode: _feature_flags())
    monkeypatch.setattr(
        module,
        '_policy_step_builder',
        lambda: (
            lambda *_args: [
                {
                    'label': 'Check CLI smoke',
                    'command': ['di-effect', 'repo', 'check', 'cli', 'smoke', '--cache'],
                    'requires': ['packages'],
                    'modes': [],
                }
            ]
        ),
    )
    monkeypatch.setattr(
        module.policy_listing,
        '_emit_gate_list',
        lambda steps, **kwargs: captured.update({'steps': steps, **kwargs}),
    )

    assert module._run_policy_gates(args) == 0  # noqa: SLF001
    assert captured['policy_mode'] == 'full'
    smoke_step = next(step for step in captured['steps'] if step['label'] == 'Check CLI smoke')
    assert smoke_step['command'][-1] == '--no-cache'
    assert captured['profile_name'] == 'kernel-convergence-closure-uncached'


def test_policy_list_mode_passes_full_cached_ty_scope_to_step_builder(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    captured = {}
    builder_args = {}
    args = _list_args()
    args.profile = 'full-cached'
    args.policy_mode = None
    args.docs_changed_only = None
    args.mypy_changed_only = None
    args.ty_changed_only = None
    args.cli_changed_only = None
    args.mermaid_cache = None

    def _build_steps(*step_args: object) -> list[dict[str, object]]:
        builder_args['ty_changed_only'] = step_args[-1]
        return []

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'validate_evidence_options', lambda *_args: None)
    monkeypatch.setattr(module, '_resolve_policy_feature_flags', lambda _mode: _feature_flags())
    monkeypatch.setattr(module, '_policy_step_builder', lambda: _build_steps)
    monkeypatch.setattr(
        module.policy_listing,
        '_emit_gate_list',
        lambda steps, **kwargs: captured.update({'steps': steps, **kwargs}),
    )

    assert module._run_policy_gates(args) == 0  # noqa: SLF001
    assert captured['policy_mode'] == 'full'
    assert builder_args['ty_changed_only'] is False


def test_policy_grouping_frontloads_triage_checks() -> None:
    grouped = policy_groups._attach_step_groups(  # noqa: SLF001
        [
            {
                'label': 'Check mypy',
                'command': ['di-effect', 'repo', 'check', 'quality', 'mypy'],
                'requires': ['python'],
            },
            {
                'label': 'Check markdown format (mdformat)',
                'command': ['di-effect', 'docs', 'format', 'markdown', '--check'],
                'requires': ['markdown', 'lint_config'],
            },
            {
                'label': 'Check MCP/service invocation evidence',
                'command': ['di-effect', 'repo', 'check', 'mcp', 'service-evidence', '--refresh'],
                'requires': [],
            },
        ]
    )

    assert [step['label'] for step in grouped[:2]] == [
        'Check markdown format (mdformat)',
        'Check MCP/service invocation evidence',
    ]
    assert all(step['group_key'] == 'triage' for step in grouped[:2])
