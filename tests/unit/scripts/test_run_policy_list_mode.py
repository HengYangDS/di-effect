"""Tests for list-mode short-circuit behavior in scripts.run.run_policy."""

# ============================================================================
# Imports
# ============================================================================

from types import SimpleNamespace

import di_effect_tooling.repo.policy.changes as policy_changes
import di_effect_tooling.repo.policy.listing as policy_listing
import di_effect_tooling.repo.policy.modes as policy_modes
import di_effect_tooling.repo.policy.shared as policy_shared
from scripts.run import run_policy

# ============================================================================
# Helpers
# ============================================================================


def _passthrough_prepare_cli_args(_ctx, **kwargs):
    return SimpleNamespace(**kwargs)


def _fail_if_called(name: str):
    def _inner(*_args, **_kwargs):
        raise AssertionError(f'{name} should not be called in list mode')

    return _inner


# ============================================================================
# Tests
# ============================================================================


def test_run_list_mode_skips_changed_scope_resolution_and_execution(monkeypatch, tmp_path):
    captured = {}

    monkeypatch.setattr(run_policy, 'prepare_cli_args', _passthrough_prepare_cli_args)
    monkeypatch.setattr(run_policy, 'validate_evidence_options', lambda *_args, **_kwargs: None)
    monkeypatch.setattr(run_policy, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(policy_changes, '_resolve_changed', _fail_if_called('_resolve_changed'))
    monkeypatch.setattr(
        policy_changes,
        '_resolve_docs_scoped_files',
        _fail_if_called('_resolve_docs_scoped_files'),
    )
    monkeypatch.setattr(run_policy, 'apply_pythonpath', _fail_if_called('apply_pythonpath'))
    monkeypatch.setattr(policy_shared, '_attach_step_groups', lambda steps: steps)
    monkeypatch.setattr(policy_modes, '_resolve_section_governance_stage', lambda _mode: 'validate')
    monkeypatch.setattr(
        run_policy,
        '_resolve_active_scope_legacy_terms_enabled',
        lambda _mode: False,
    )
    monkeypatch.setattr(run_policy, '_resolve_non_semantic_naming_enabled', lambda _mode: True)

    def fake_policy_steps(
        changed_only,
        base,
        head,
        root,
        changed_files,
        docs_scoped_files,
        docs_changed_only,
        mypy_changed_only,
        cli_changed_only,
        change_flags,
        policy_mode,
        *_rest,
        **_kwargs,
    ):
        captured['policy_steps'] = {
            'changed_only': changed_only,
            'base': base,
            'head': head,
            'root': root,
            'changed_files': changed_files,
            'docs_scoped_files': docs_scoped_files,
            'docs_changed_only': docs_changed_only,
            'mypy_changed_only': mypy_changed_only,
            'cli_changed_only': cli_changed_only,
            'change_flags': change_flags,
            'policy_mode': policy_mode,
        }
        return [{'label': 'Example gate', 'command': ['python', '-m', 'example']}]

    def fake_emit_gate_list(steps, **kwargs):
        captured['emit_gate_list'] = {
            'steps': steps,
            **kwargs,
        }

    monkeypatch.setattr(run_policy.policy_step_builder, '_policy_steps', fake_policy_steps)
    monkeypatch.setattr(policy_listing, '_emit_gate_list', fake_emit_gate_list)

    exit_code = run_policy.run(
        None,
        verbose_output=False,
        evidence_dir=None,
        evidence_tag=None,
        list_gates=True,
        list_json=False,
        list_verbose=False,
        policy_mode='full',
        fast=False,
        changed_only=True,
        base='origin/main',
        head='HEAD',
        docs_changed_only=False,
        mypy_changed_only=False,
        cli_changed_only=False,
    )

    assert exit_code == 0
    assert captured['policy_steps'] == {
        'changed_only': False,
        'base': 'origin/main',
        'head': 'HEAD',
        'root': tmp_path,
        'changed_files': None,
        'docs_scoped_files': None,
        'docs_changed_only': False,
        'mypy_changed_only': False,
        'cli_changed_only': False,
        'change_flags': {},
        'policy_mode': 'full',
    }
    assert captured['emit_gate_list'] == {
        'steps': [{'label': 'Example gate', 'command': ['python', '-m', 'example']}],
        'changed_only': False,
        'change_flags': {},
        'changed_files': None,
        'list_json': False,
        'policy_mode': 'full',
        'list_verbose': False,
    }
