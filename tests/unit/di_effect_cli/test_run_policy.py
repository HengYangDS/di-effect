"""Tests for run_policy CLI listing."""

# ============================================================================
# Imports
# ============================================================================

import sys
from types import SimpleNamespace

import pytest

import di_effect_tooling.repo.policy.changes as policy_changes
from di_effect_tooling.lint.gate_policy import QUALITY_INVENTORY_POLICY_MODES
from scripts.run import run_policy as run_policy_module
from tests._json import parse_json_mapping_text

# ============================================================================
# Tests
# ============================================================================


def test_run_policy_list_json():
    from typer.testing import CliRunner

    result = CliRunner().invoke(run_policy_module.app, ['--list', '--json'])
    assert result.exit_code == 0
    payload = parse_json_mapping_text(result.output)
    assert payload['steps']
    labels = {step['label'] for step in payload['steps']}
    assert 'Check ADR code links' in labels


def test_policy_steps_include_no_shims_check(tmp_path):
    steps = run_policy_module.policy_step_builder._policy_steps(  # noqa: SLF001
        changed_only=True,
        base='origin/main',
        head='HEAD',
        root=tmp_path,
        changed_files=[],
        docs_scoped_files=[],
        docs_changed_only=True,
        mypy_changed_only=True,
        cli_changed_only=True,
        flags={},
        policy_mode='fast',
        mermaid_jobs=None,
        mermaid_cache=None,
        mermaid_config=None,
    )
    target = next(
        step for step in steps if step.get('label') == 'Check compatibility-marker keywords'
    )
    command = target['command']
    assert 'scripts/checks/check_no_shims_or_deprecated.py' in command
    assert '--changed-only' in command


def test_policy_steps_include_process_lifecycle_audit(tmp_path):
    steps = run_policy_module.policy_step_builder._policy_steps(  # noqa: SLF001
        changed_only=True,
        base='origin/main',
        head='HEAD',
        root=tmp_path,
        changed_files=['scripts/maintenance/manage_temporal_schedules.py'],
        docs_scoped_files=[],
        docs_changed_only=True,
        mypy_changed_only=True,
        cli_changed_only=True,
        flags={'text': True},
        policy_mode='fast',
        mermaid_jobs=None,
        mermaid_cache=None,
        mermaid_config=None,
    )
    target = next(
        step for step in steps if step.get('label') == 'Audit process lifecycle governance'
    )
    command = target['command']
    assert 'scripts/maintenance/audit_process_lifecycle.py' in command
    assert '--strict' in command


def test_policy_steps_include_temporal_runtime_governance_check(tmp_path):
    steps = run_policy_module.policy_step_builder._policy_steps(  # noqa: SLF001
        changed_only=True,
        base='origin/main',
        head='HEAD',
        root=tmp_path,
        changed_files=['scripts/maintenance/manage_temporal_schedules.py'],
        docs_scoped_files=[],
        docs_changed_only=True,
        mypy_changed_only=True,
        cli_changed_only=True,
        flags={'text': True},
        policy_mode='fast',
        mermaid_jobs=None,
        mermaid_cache=None,
        mermaid_config=None,
    )
    target = next(
        step for step in steps if step.get('label') == 'Check Temporal runtime governance'
    )
    command = target['command']
    assert command == [
        sys.executable,
        'scripts/checks/check_temporal_runtime_governance.py',
    ]


def test_policy_steps_include_temporal_domain_boundaries_check(tmp_path):
    steps = run_policy_module.policy_step_builder._policy_steps(  # noqa: SLF001
        changed_only=True,
        base='origin/main',
        head='HEAD',
        root=tmp_path,
        changed_files=['scripts/maintenance/manage_temporal_runtime.py'],
        docs_scoped_files=[],
        docs_changed_only=True,
        mypy_changed_only=True,
        cli_changed_only=True,
        flags={'text': True},
        policy_mode='fast',
        mermaid_jobs=None,
        mermaid_cache=None,
        mermaid_config=None,
    )
    target = next(step for step in steps if step.get('label') == 'Check Temporal domain boundaries')
    command = target['command']
    assert command == [
        sys.executable,
        'scripts/checks/check_temporal_domain_boundaries.py',
    ]


def test_policy_steps_include_path_resolution_wrapper_check(tmp_path):
    steps = run_policy_module.policy_step_builder._policy_steps(  # noqa: SLF001
        changed_only=True,
        base='origin/main',
        head='HEAD',
        root=tmp_path,
        changed_files=['scripts/maintenance/manage_temporal_schedules.py'],
        docs_scoped_files=[],
        docs_changed_only=True,
        mypy_changed_only=True,
        cli_changed_only=True,
        flags={'scripts': True},
        policy_mode='fast',
        mermaid_jobs=None,
        mermaid_cache=None,
        mermaid_config=None,
    )
    target = next(step for step in steps if step.get('label') == 'Check path-resolution wrappers')
    assert target['command'] == [
        sys.executable,
        'scripts/checks/check_path_resolution_wrappers.py',
    ]


def test_policy_steps_include_compat_capability_authority_check(tmp_path):
    steps = run_policy_module.policy_step_builder._policy_steps(  # noqa: SLF001
        changed_only=True,
        base='origin/main',
        head='HEAD',
        root=tmp_path,
        changed_files=[
            'packages/di-effect-core/src/di_effect_core/injector/services/async_resolver.py'
        ],
        docs_scoped_files=[],
        docs_changed_only=True,
        mypy_changed_only=True,
        cli_changed_only=True,
        flags={'packages': True},
        policy_mode='fast',
        mermaid_jobs=None,
        mermaid_cache=None,
        mermaid_config=None,
    )
    target = next(
        step for step in steps if step.get('label') == 'Check compat capability authority'
    )
    assert target['command'] == [
        sys.executable,
        'scripts/checks/check_compat_capability_authority.py',
    ]


def test_policy_steps_include_artifact_path_defaults_check(tmp_path):
    steps = run_policy_module.policy_step_builder._policy_steps(  # noqa: SLF001
        changed_only=True,
        base='origin/main',
        head='HEAD',
        root=tmp_path,
        changed_files=['scripts/maintenance/manage_temporal_runtime.py'],
        docs_scoped_files=[],
        docs_changed_only=True,
        mypy_changed_only=True,
        cli_changed_only=True,
        flags={'scripts': True},
        policy_mode='fast',
        mermaid_jobs=None,
        mermaid_cache=None,
        mermaid_config=None,
    )
    target = next(step for step in steps if step.get('label') == 'Check artifact path defaults')
    assert target['command'] == [
        sys.executable,
        'scripts/checks/check_artifact_path_defaults.py',
    ]


def test_policy_steps_include_script_private_access_check(tmp_path):
    steps = run_policy_module.policy_step_builder._policy_steps(  # noqa: SLF001
        changed_only=True,
        base='origin/main',
        head='HEAD',
        root=tmp_path,
        changed_files=['scripts/maintenance/manage_temporal_schedules.py'],
        docs_scoped_files=[],
        docs_changed_only=True,
        mypy_changed_only=True,
        cli_changed_only=True,
        flags={'scripts': True},
        policy_mode='fast',
        mermaid_jobs=None,
        mermaid_cache=None,
        mermaid_config=None,
    )
    target = next(step for step in steps if step.get('label') == 'Check script private-access')
    assert target['command'] == [
        sys.executable,
        'scripts/checks/check_script_private_access.py',
        'scripts/maintenance/manage_temporal_schedules.py',
    ]


def test_policy_steps_include_public_private_alias_shim_check(tmp_path):
    steps = run_policy_module.policy_step_builder._policy_steps(  # noqa: SLF001
        changed_only=True,
        base='origin/main',
        head='HEAD',
        root=tmp_path,
        changed_files=['packages/di-effect-tooling/src/di_effect_tooling/repo/policy_loader.py'],
        docs_scoped_files=[],
        docs_changed_only=True,
        mypy_changed_only=True,
        cli_changed_only=True,
        flags={'python': True},
        policy_mode='fast',
        mermaid_jobs=None,
        mermaid_cache=None,
        mermaid_config=None,
    )
    target = next(step for step in steps if step.get('label') == 'Check public/private alias shims')
    assert target['command'] == [
        sys.executable,
        'scripts/checks/check_public_private_alias_shims.py',
    ]


def test_policy_steps_include_quality_inventory_check(tmp_path):
    steps = run_policy_module.policy_step_builder._policy_steps(  # noqa: SLF001
        changed_only=False,
        base=None,
        head=None,
        root=tmp_path,
        changed_files=None,
        docs_scoped_files=None,
        docs_changed_only=False,
        mypy_changed_only=False,
        cli_changed_only=False,
        flags={},
        policy_mode='full',
        mermaid_jobs=None,
        mermaid_cache=None,
        mermaid_config=None,
    )
    target = next(step for step in steps if step.get('label') == 'Check quality tooling inventory')
    assert target['command'] == [
        sys.executable,
        'scripts/generate/generate_quality_tool_inventory.py',
        '--check',
    ]
    assert target['modes'] == list(QUALITY_INVENTORY_POLICY_MODES)


def test_policy_steps_include_repo_ontology_and_docos_artifact_checks(tmp_path):
    steps = run_policy_module.policy_step_builder._policy_steps(  # noqa: SLF001
        changed_only=False,
        base=None,
        head=None,
        root=tmp_path,
        changed_files=None,
        docs_scoped_files=None,
        docs_changed_only=False,
        mypy_changed_only=False,
        cli_changed_only=False,
        flags={},
        policy_mode='full',
        mermaid_jobs=None,
        mermaid_cache=None,
        mermaid_config=None,
    )
    by_label = {step['label']: step for step in steps}

    assert by_label['Check Repo ontology compiled view']['command'] == [
        sys.executable,
        'scripts/generate/generate_repo_ontology_view.py',
        '--check',
    ]
    assert by_label['Check DocOS artifacts']['command'] == [
        sys.executable,
        '-m',
        'scripts.docs.generate_docos_artifacts',
        '--check',
    ]


def test_policy_steps_section_governance_warn_stage(monkeypatch, tmp_path):
    monkeypatch.setenv('DI_EFFECT_SECTION_GOVERNANCE_STAGE', 'warn')
    steps = run_policy_module.policy_step_builder._policy_steps(  # noqa: SLF001
        changed_only=True,
        base='origin/main',
        head='HEAD',
        root=tmp_path,
        changed_files=[],
        docs_scoped_files=[],
        docs_changed_only=True,
        mypy_changed_only=True,
        cli_changed_only=True,
        flags={},
        policy_mode='fast',
        mermaid_jobs=None,
        mermaid_cache=None,
        mermaid_config=None,
    )
    target = next(step for step in steps if step.get('label') == 'Check section governance')
    assert '--warn-only' in target['command']
    assert '--changed-only' not in target['command']


def test_policy_steps_section_governance_full_stage(monkeypatch, tmp_path):
    monkeypatch.setenv('DI_EFFECT_SECTION_GOVERNANCE_STAGE', 'full')
    steps = run_policy_module.policy_step_builder._policy_steps(  # noqa: SLF001
        changed_only=True,
        base='origin/main',
        head='HEAD',
        root=tmp_path,
        changed_files=[],
        docs_scoped_files=[],
        docs_changed_only=True,
        mypy_changed_only=True,
        cli_changed_only=True,
        flags={},
        policy_mode='full',
        mermaid_jobs=None,
        mermaid_cache=None,
        mermaid_config=None,
    )
    target = next(step for step in steps if step.get('label') == 'Check section governance')
    assert '--trend-baseline' not in target['command']
    assert '--fail-on-regression' not in target['command']


def test_policy_steps_include_ty_gate_when_supported(tmp_path):
    if sys.version_info < (3, 8):
        pytest.skip('ty gate requires Python 3.8+')
    target = tmp_path / 'packages' / 'demo' / 'src' / 'demo.py'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text('x = 1\n', encoding='utf-8')
    steps = run_policy_module.policy_step_builder._policy_steps(  # noqa: SLF001
        changed_only=True,
        base='origin/main',
        head='HEAD',
        root=tmp_path,
        changed_files=['packages/demo/src/demo.py'],
        docs_scoped_files=[],
        docs_changed_only=True,
        mypy_changed_only=True,
        cli_changed_only=False,
        flags={},
        policy_mode='fast',
        mermaid_jobs=None,
        mermaid_cache=None,
        mermaid_config=None,
    )
    labels = {step['label'] for step in steps}
    assert 'Check ty' in labels


def test_handle_changed_only_fallback_passes_cli_changed_only(monkeypatch, tmp_path):
    captured = {}

    def _fake_policy_steps(*args):  # noqa: ANN001
        captured['args'] = args
        return [{'label': 'fallback', 'command': ['python']}]

    args = run_policy_module.SimpleNamespace(
        changed_only=True,
        base=None,
        head=None,
        docs_changed_only=True,
        mypy_changed_only=True,
        cli_changed_only=True,
        policy_mode='fast',
        mermaid_jobs=None,
        mermaid_cache=None,
        mermaid_config=None,
    )
    evidence = SimpleNamespace(
        evidence_dir=tmp_path / 'var' / 'evidence',
        emit=lambda _m: None,
    )
    changed, flags, docs_scoped, steps = policy_changes._handle_changed_only(  # noqa: SLF001
        args=args,
        changed_files=None,
        change_flags={'python': True},
        docs_scoped_files=[],
        root=tmp_path,
        steps=[],
        evidence=evidence,
        build_steps=_fake_policy_steps,
        assumption_recorder=lambda *_args, **_kwargs: None,
    )
    assert changed is None
    assert flags == {}
    assert docs_scoped == []
    assert steps == [{'label': 'fallback', 'command': ['python']}]
    assert args.changed_only is False
    assert captured['args'][8] is True
