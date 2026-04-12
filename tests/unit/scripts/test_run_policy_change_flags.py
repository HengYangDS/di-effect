"""Tests for run_policy change flags and runner wiring."""

# ============================================================================
# Imports
# ============================================================================

import importlib.util
from pathlib import Path
from types import SimpleNamespace

from scripts.run import run_policy
from scripts.run.policy import change_flags as policy_change_flags
from scripts.run.policy import changes as policy_changes
from scripts.run.policy import execution as policy_execution
from scripts.run.policy import modes as policy_modes
from scripts.run.policy import shared as policy_shared

# ============================================================================
# Tests
# ============================================================================


def _load_run_policy_support():
    support_path = Path(__file__).with_name('_run_policy_support.py')
    spec = importlib.util.spec_from_file_location('_run_policy_support', support_path)
    if spec is None or spec.loader is None:
        raise ImportError('Unable to load _run_policy_support module')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


_FakeEvidence = _load_run_policy_support()._FakeEvidence


def test_build_change_flags_includes_ci_templates_and_mcp_flags():
    flags = policy_change_flags.build_change_flags(  # noqa: SLF001
        [
            '.github/workflows/ci.yml',
            'tools/mcp/mcp.shared.json',
            'scripts/run/run_policy.py',
            'tests/unit/scripts/test_run_policy_change_flags.py',
            'docs/guide.md',
            '.config/tooling/repo/lint_gates.toml',
        ]
    )
    assert flags['ci_templates'] is True
    assert flags['hosted_ci'] is True
    assert flags['mcp'] is True
    assert flags['scripts'] is True
    assert flags['tools'] is True
    assert flags['tests'] is True
    assert flags['markdown'] is True
    assert flags['quality_inventory'] is True
    assert flags['governance_reporting'] is True


def test_build_change_flags_detects_hosted_ci_validator_scope():
    flags = policy_change_flags.build_change_flags(  # noqa: SLF001
        [
            'scripts/maintenance/hosted_ci_validation.py',
            'scripts/maintenance/gitlab_ci_validation.py',
        ]
    )

    assert flags['hosted_ci'] is True


def test_build_change_flags_keep_quality_and_governance_false_for_unrelated_markdown():
    flags = policy_change_flags.build_change_flags(  # noqa: SLF001
        [
            'docs/studies/guide.md',
        ]
    )
    assert flags['quality_inventory'] is False
    assert flags['governance_reporting'] is False


def test_build_change_flags_treat_tool_stack_registry_as_quality_and_governance_input():
    flags = policy_change_flags.build_change_flags(  # noqa: SLF001
        [
            '.config/tooling/repo/tool_stack_registry.toml',
        ]
    )
    assert flags['quality_inventory'] is True
    assert flags['governance_reporting'] is True


def test_build_change_flags_detects_governance_reporting_direct_policy_inputs():
    flags = policy_change_flags.build_change_flags(  # noqa: SLF001
        [
            '.config/tooling/repo/governance_reporting.toml',
            'packages/di-effect-tooling/src/di_effect_tooling/repo/governance_reporting_policy.py',
            '.config/tooling/repo/config_layout.toml',
            'packages/di-effect-tooling/src/di_effect_tooling/repo/config_layout_policy.py',
        ]
    )

    assert flags['governance_reporting'] is True


def test_build_change_flags_detects_section_governance_subpackage_scope():
    flags = policy_change_flags.build_change_flags(  # noqa: SLF001
        [
            'packages/di-effect-tooling/src/di_effect_tooling/repo/section_governance/policy.py',
        ]
    )

    assert flags['governance_reporting'] is True


def test_build_change_flags_detects_handoff_contract_scope():
    flags = policy_change_flags.build_change_flags(  # noqa: SLF001
        [
            'var/reports/agent_session_handoffs/2026-03-07/index.md',
        ]
    )
    assert flags['handoff'] is True


def test_build_change_flags_detects_doc_naming_policy_scope():
    flags = policy_change_flags.build_change_flags(  # noqa: SLF001
        [
            'docs/operations/release/CHANGELOG.md',
            '.config/tooling/repo/doc_naming.toml',
        ]
    )
    assert flags['docs_md'] is True
    assert flags['doc_naming_policy'] is True


def test_build_change_flags_detects_compat_import_scope_for_scripts_and_policy_inputs():
    flags = policy_change_flags.build_change_flags(  # noqa: SLF001
        [
            'scripts/run/demo.py',
            '.config/tooling/repo/compat_imports.toml',
        ]
    )

    assert flags['compat_imports'] is True


def test_build_change_flags_detects_resource_scopes_for_refs_and_policy_inputs():
    flags = policy_change_flags.build_change_flags(  # noqa: SLF001
        [
            'docs/guide.md',
            'scripts/checks/check_resource_script_locations.py',
        ]
    )

    assert flags['resource_uris'] is True
    assert flags['resources'] is True


def test_build_change_flags_detects_script_private_access_scope_for_scripts_and_policy_inputs():
    flags = policy_change_flags.build_change_flags(  # noqa: SLF001
        [
            'scripts/run/demo.py',
            '.config/tooling/repo/script_private_access.toml',
        ]
    )

    assert flags['script_private_access'] is True


def test_build_change_flags_detects_openspec_taxonomy_scope():
    flags = policy_change_flags.build_change_flags(  # noqa: SLF001
        [
            'openspec/specs/README.md',
            'openspec/specs/change-lifecycle/capability.toml',
            '.config/tooling/repo/openspec_dynamic_facets.toml',
        ]
    )

    assert flags['openspec_taxonomy'] is True


def test_collect_cli_smoke_targets_scopes_cli_package_to_changed_files(tmp_path: Path):
    package_file = (
        tmp_path / 'packages' / 'di-effect-cli' / 'src' / 'di_effect_cli' / 'doctor' / 'plugins.py'
    )
    package_file.parent.mkdir(parents=True, exist_ok=True)
    package_file.write_text('helper = 1\n', encoding='utf-8')

    targets = policy_change_flags.collect_cli_smoke_targets(
        tmp_path,
        ['packages/di-effect-cli/src/di_effect_cli/doctor/plugins.py'],
    )

    assert targets == ['packages/di-effect-cli/src/di_effect_cli/doctor/plugins.py']


def test_collect_cli_smoke_targets_falls_back_to_cli_package_when_only_deleted_file_changed(
    tmp_path: Path,
):
    package_dir = tmp_path / 'packages' / 'di-effect-cli'
    package_dir.mkdir(parents=True, exist_ok=True)

    targets = policy_change_flags.collect_cli_smoke_targets(
        tmp_path,
        ['packages/di-effect-cli/src/di_effect_cli/doctor/plugins.py'],
    )

    assert targets == ['packages/di-effect-cli']


def test_attach_step_groups_assigns_metadata_and_sorts_by_group_order():
    steps = [
        {
            'label': 'Check spec deltas',
            'command': ['python', 'scripts/checks/check_spec_deltas.py'],
        },
        {
            'label': 'Check dependency consistency',
            'command': ['python', 'scripts/checks/check_dependency_consistency.py'],
        },
        {'label': 'Check ruff lint', 'command': ['python', '-m', 'ruff', 'check']},
    ]

    grouped = policy_shared.attach_step_groups(steps)  # noqa: SLF001

    assert [step['label'] for step in grouped] == [
        'Check dependency consistency',
        'Check spec deltas',
        'Check ruff lint',
    ]
    assert all('group' in step for step in grouped)
    assert all('group_order' in step for step in grouped)
    assert all('sequence' in step for step in grouped)


def test_policy_steps_group_order_is_monotonic(tmp_path):
    changed_files = ['scripts/run/run_policy.py']
    flags = policy_change_flags.build_change_flags(changed_files)  # noqa: SLF001
    flags.update(policy_change_flags.resolve_cli_change_flags(tmp_path, changed_files))  # noqa: SLF001
    steps = run_policy.policy_step_builder.build_policy_steps(  # noqa: SLF001
        True,
        None,
        None,
        tmp_path,
        changed_files,
        changed_files,
        True,
        True,
        True,
        flags,
        'local',
        None,
        None,
        None,
    )
    grouped = policy_shared.attach_step_groups(steps)  # noqa: SLF001
    group_orders = [int(step['group_order']) for step in grouped]
    assert group_orders == sorted(group_orders)


def test_policy_steps_enable_full_module_layout_env_in_full_mode(tmp_path):
    changed_files = ['scripts/run/run_policy.py']
    flags = policy_change_flags.build_change_flags(changed_files)  # noqa: SLF001
    flags.update(policy_change_flags.resolve_cli_change_flags(tmp_path, changed_files))  # noqa: SLF001
    steps = run_policy.policy_step_builder.build_policy_steps(  # noqa: SLF001
        False,
        None,
        None,
        tmp_path,
        changed_files,
        None,
        False,
        False,
        False,
        flags,
        'full',
        None,
        None,
        None,
    )
    module_layout_step = {step['label']: step for step in steps}['Check module layout']

    assert '--changed-only' not in module_layout_step['command']
    assert module_layout_step['env'] == {'DI_EFFECT_MODULE_LAYOUT_FULL': '1'}


def test_step_env_applies_step_specific_overrides():
    step_env = policy_shared.build_step_env(  # noqa: SLF001
        'Check module layout',
        {'PYTHONPATH': 'repo-root'},
        policy_mode='full',
        step={'env': {'DI_EFFECT_MODULE_LAYOUT_FULL': '1'}},
    )

    assert step_env['PYTHONPATH'] == 'repo-root'
    assert step_env['DI_EFFECT_MODULE_LAYOUT_FULL'] == '1'


def test_step_env_applies_safe_cache_overrides_in_full_mode():
    step_env = policy_shared.build_step_env(  # noqa: SLF001
        'Check markdown lint',
        {},
        policy_mode='full',
        step={},
    )

    assert step_env['DI_EFFECT_MARKDOWN_LINT_CACHE'] == '1'


def test_run_policy_materializes_changed_scope_manifest_for_steps(monkeypatch, tmp_path):
    captured = {}
    evidence_dir = tmp_path / 'var' / 'evidence' / 'policy-run'
    fake_evidence = _FakeEvidence(evidence_dir=evidence_dir)

    monkeypatch.setattr(run_policy, 'apply_cli_options', lambda *_args, **_kwargs: None)
    monkeypatch.setattr(run_policy, 'validate_evidence_options', lambda *_args, **_kwargs: None)
    monkeypatch.setattr(run_policy, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        policy_changes,
        'resolve_changed',
        lambda _root, _args: (
            ['.config/tooling/repo/config_layout_policy.toml', 'scripts/demo.py'],
            {'config': True, 'scripts': True},
        ),
    )
    monkeypatch.setattr(policy_changes, 'resolve_docs_scoped_files', lambda *_args: [])
    monkeypatch.setattr(
        run_policy.policy_step_builder,
        'build_policy_steps',
        lambda *_args, **_kwargs: [
            {
                'label': 'Check config layout',
                'command': ['python', 'scripts/checks/check_config_layout.py'],
            }
        ],
    )
    monkeypatch.setattr(
        policy_changes,
        'handle_changed_only',
        lambda **kwargs: (
            kwargs['changed_files'],
            kwargs['change_flags'],
            kwargs['docs_scoped_files'],
            kwargs['steps'],
        ),
    )
    monkeypatch.setattr(policy_shared, 'attach_step_groups', lambda steps: steps)
    monkeypatch.setattr(run_policy, 'apply_pythonpath', dict)
    monkeypatch.setattr(
        run_policy,
        'EvidenceSession',
        SimpleNamespace(from_args=lambda **_kwargs: fake_evidence),
    )
    monkeypatch.setattr(policy_execution, 'emit_timing_summary', lambda *_args, **_kwargs: None)
    monkeypatch.setattr(policy_execution, 'record_timing_telemetry', lambda **_kwargs: 0)
    monkeypatch.setattr(policy_modes, 'resolve_section_governance_stage', lambda _mode: 'changed')
    monkeypatch.setattr(
        run_policy,
        '_resolve_active_scope_legacy_terms_enabled',
        lambda _mode: False,
    )
    monkeypatch.setattr(run_policy, '_resolve_non_semantic_naming_enabled', lambda _mode: False)

    def _capture_run_steps(steps, *, args, env, root, evidence, change_flags, changed_files):  # noqa: ANN001
        _ = (steps, args, root, evidence, change_flags)
        captured['changed_files'] = list(changed_files or [])
        captured['manifest_path'] = env['DI_EFFECT_CHANGED_FILES_MANIFEST']
        captured['manifest_body'] = (
            Path(env['DI_EFFECT_CHANGED_FILES_MANIFEST']).read_text(encoding='utf-8').splitlines()
        )
        return 0, True, []

    monkeypatch.setattr(policy_execution, 'run_steps', _capture_run_steps)

    exit_code = run_policy.run(
        None,
        verbose_output=False,
        evidence_dir=None,
        evidence_tag=None,
        list_gates=False,
        list_json=False,
        list_verbose=False,
        policy_mode='fast',
        fast=False,
        changed_only=True,
        base='origin/main',
        head='HEAD',
        docs_changed_only=True,
        mypy_changed_only=True,
        cli_changed_only=True,
    )

    assert exit_code == 0
    assert Path(captured['manifest_path']).parent == evidence_dir
    assert captured['manifest_body'] == [
        '.config/tooling/repo/config_layout_policy.toml',
        'scripts/demo.py',
    ]
    assert captured['changed_files'] == [
        '.config/tooling/repo/config_layout_policy.toml',
        'scripts/demo.py',
    ]


def test_run_policy_clears_inherited_changed_scope_manifest_in_full_mode(monkeypatch, tmp_path):
    captured = {}
    fake_evidence = _FakeEvidence(evidence_dir=tmp_path / 'var' / 'evidence' / 'policy-run')

    monkeypatch.setattr(run_policy, 'apply_cli_options', lambda *_args, **_kwargs: None)
    monkeypatch.setattr(run_policy, 'validate_evidence_options', lambda *_args, **_kwargs: None)
    monkeypatch.setattr(run_policy, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(policy_changes, 'resolve_changed', lambda _root, _args: (None, {}))
    monkeypatch.setattr(policy_changes, 'resolve_docs_scoped_files', lambda *_args: None)
    monkeypatch.setattr(
        run_policy.policy_step_builder,
        'build_policy_steps',
        lambda *_args, **_kwargs: [
            {
                'label': 'Check config layout',
                'command': ['python', 'scripts/checks/check_config_layout.py'],
            }
        ],
    )
    monkeypatch.setattr(
        policy_changes,
        'handle_changed_only',
        lambda **kwargs: (
            kwargs['changed_files'],
            kwargs['change_flags'],
            kwargs['docs_scoped_files'],
            kwargs['steps'],
        ),
    )
    monkeypatch.setattr(policy_shared, 'attach_step_groups', lambda steps: steps)
    monkeypatch.setattr(
        run_policy,
        'apply_pythonpath',
        lambda: {'DI_EFFECT_CHANGED_FILES_MANIFEST': str(tmp_path / 'stale-manifest.txt')},
    )
    monkeypatch.setattr(
        run_policy,
        'EvidenceSession',
        SimpleNamespace(from_args=lambda **_kwargs: fake_evidence),
    )
    monkeypatch.setattr(policy_execution, 'emit_timing_summary', lambda *_args, **_kwargs: None)
    monkeypatch.setattr(policy_execution, 'record_timing_telemetry', lambda **_kwargs: 0)
    monkeypatch.setattr(policy_modes, 'resolve_section_governance_stage', lambda _mode: 'full')
    monkeypatch.setattr(
        run_policy,
        '_resolve_active_scope_legacy_terms_enabled',
        lambda _mode: False,
    )
    monkeypatch.setattr(run_policy, '_resolve_non_semantic_naming_enabled', lambda _mode: False)

    def _capture_run_steps(steps, *, args, env, root, evidence, change_flags, changed_files):  # noqa: ANN001
        _ = (steps, args, root, evidence, change_flags, changed_files)
        captured['env'] = dict(env)
        return 0, True, []

    monkeypatch.setattr(policy_execution, 'run_steps', _capture_run_steps)

    exit_code = run_policy.run(
        None,
        verbose_output=False,
        evidence_dir=None,
        evidence_tag=None,
        list_gates=False,
        list_json=False,
        list_verbose=False,
        policy_mode='full',
        fast=False,
        changed_only=False,
        base=None,
        head=None,
        docs_changed_only=False,
        mypy_changed_only=False,
        cli_changed_only=False,
    )

    assert exit_code == 0
    assert 'DI_EFFECT_CHANGED_FILES_MANIFEST' not in captured['env']
