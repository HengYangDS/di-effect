"""Tests for scripts.run.run_policy helpers."""

# ============================================================================
# Imports
# ============================================================================

from scripts.run import run_policy

# ============================================================================
# Tests
# ============================================================================


def test_build_change_flags_includes_ci_templates_and_mcp_flags():
    flags = run_policy._build_change_flags(  # noqa: SLF001
        [
            '.github/workflows/ci.yml',
            'tools/mcp/mcp.shared.json',
            'scripts/run/run_policy.py',
            'tests/unit/scripts/test_run_policy.py',
            'docs/guide.md',
            '.config/tooling/repo/lint_gates.toml',
        ]
    )
    assert flags['ci_templates'] is True
    assert flags['mcp'] is True
    assert flags['scripts'] is True
    assert flags['tools'] is True
    assert flags['tests'] is True
    assert flags['markdown'] is True
    assert flags['quality_inventory'] is True
    assert flags['governance_reporting'] is True


def test_build_change_flags_keep_quality_and_governance_false_for_unrelated_markdown():
    flags = run_policy._build_change_flags(  # noqa: SLF001
        [
            'docs/research/guide.md',
        ]
    )
    assert flags['quality_inventory'] is False
    assert flags['governance_reporting'] is False


def test_build_change_flags_detects_handoff_contract_scope():
    flags = run_policy._build_change_flags(  # noqa: SLF001
        [
            'var/reports/codex_session_handoffs/2026-03-07/INDEX.md',
        ]
    )
    assert flags['handoff'] is True


def test_policy_steps_local_mode_skips_full_warning_format_selection(tmp_path):
    docs_file = tmp_path / 'docs' / 'guide.md'
    docs_file.parent.mkdir(parents=True, exist_ok=True)
    docs_file.write_text('# guide\n', encoding='utf-8')
    changed_files = ['docs/guide.md']
    flags = run_policy._build_change_flags(changed_files)  # noqa: SLF001
    flags.update(run_policy._resolve_cli_change_flags(tmp_path, changed_files))  # noqa: SLF001
    steps = run_policy._policy_steps(  # noqa: SLF001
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
    by_label = {step['label']: step for step in steps}
    full_warning = by_label['Check format selection (full, warning)']
    changed_blocking = by_label['Check format selection (changed, blocking)']

    assert (
        run_policy._should_run_step(  # noqa: SLF001
            full_warning,
            changed_only=True,
            flags=flags,
            changed_files=changed_files,
            policy_mode='local',
        )
        is False
    )
    assert (
        run_policy._should_run_step(  # noqa: SLF001
            changed_blocking,
            changed_only=True,
            flags=flags,
            changed_files=changed_files,
            policy_mode='local',
        )
        is True
    )


def test_policy_steps_define_refined_requires_for_fast_mode(tmp_path):
    docs_file = tmp_path / 'docs' / 'guide.md'
    docs_file.parent.mkdir(parents=True, exist_ok=True)
    docs_file.write_text('# guide\n', encoding='utf-8')
    changed_files = ['docs/guide.md']
    flags = run_policy._build_change_flags(changed_files)  # noqa: SLF001
    flags.update(run_policy._resolve_cli_change_flags(tmp_path, changed_files))  # noqa: SLF001
    steps = run_policy._policy_steps(  # noqa: SLF001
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
    by_label = {step['label']: step for step in steps}

    assert by_label['Check CI template consistency']['requires'] == ['ci_templates']
    assert by_label['Check MCP render contract']['requires'] == ['mcp', 'config']
    assert by_label['Check tools state']['requires'] == ['tools', 'config']
    assert by_label['Check test layout']['requires'] == ['tests']
    assert by_label['Check non-canonical artifact paths']['requires'] == ['markdown']
    assert by_label['Check script literals']['requires'] == ['text']
    assert by_label['Check opportunity discovery scope']['requires'] == [
        'packages',
        'scripts',
        'tests',
        'examples',
        'tools',
    ]
    assert by_label['Check ty baseline policy']['requires'] == ['ty_baseline']
    assert by_label['Generate ty baseline report']['requires'] == ['ty_baseline']
    assert by_label['Generate ty baseline debt wave plan']['requires'] == ['ty_baseline']
    assert by_label['Check quality tooling inventory']['requires'] == ['quality_inventory']
    assert by_label['Check quality tooling inventory coverage']['requires'] == ['quality_inventory']
    assert by_label['Check governance mapping']['requires'] == ['governance_reporting']
    assert by_label['Generate governance scorecard']['requires'] == ['governance_reporting']
    assert by_label['Check internal imports policy sync']['requires'] == [
        'packages',
        'tests',
        'examples',
        'scripts',
        'tools',
        'config',
    ]
    assert by_label['Check internal imports']['requires'] == [
        'packages',
        'tests',
        'examples',
        'scripts',
        'tools',
        'config',
    ]


def test_policy_steps_run_pydoclint_and_docstring_coverage_for_script_python_changes(tmp_path):
    script_path = tmp_path / 'scripts' / 'run' / 'demo.py'
    script_path.parent.mkdir(parents=True, exist_ok=True)
    script_path.write_text('def demo() -> None:\n    return None\n', encoding='utf-8')
    changed_files = ['scripts/run/demo.py']
    flags = run_policy._build_change_flags(changed_files)  # noqa: SLF001
    flags.update(run_policy._resolve_cli_change_flags(tmp_path, changed_files))  # noqa: SLF001
    steps = run_policy._policy_steps(  # noqa: SLF001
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
    by_label = {step['label']: step for step in steps}
    pydoclint_step = by_label['Check pydoclint']
    docstr_step = by_label['Check docstring coverage']

    assert pydoclint_step['requires'] == ['python']
    assert docstr_step['requires'] == ['python']
    assert 'scripts/run/demo.py' in pydoclint_step['command']
    assert 'scripts/run/demo.py' in docstr_step['command']
    assert (
        run_policy._should_run_step(  # noqa: SLF001
            pydoclint_step,
            changed_only=True,
            flags=flags,
            changed_files=changed_files,
            policy_mode='local',
        )
        is True
    )
    assert (
        run_policy._should_run_step(  # noqa: SLF001
            docstr_step,
            changed_only=True,
            flags=flags,
            changed_files=changed_files,
            policy_mode='local',
        )
        is True
    )


def test_policy_steps_skip_ty_baseline_steps_without_ty_baseline_changes(tmp_path):
    script_path = tmp_path / 'scripts' / 'run' / 'demo.py'
    script_path.parent.mkdir(parents=True, exist_ok=True)
    script_path.write_text('def demo() -> None:\n    return None\n', encoding='utf-8')
    changed_files = ['scripts/run/demo.py']
    flags = run_policy._build_change_flags(changed_files)  # noqa: SLF001
    flags.update(run_policy._resolve_cli_change_flags(tmp_path, changed_files))  # noqa: SLF001
    steps = run_policy._policy_steps(  # noqa: SLF001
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
    by_label = {step['label']: step for step in steps}
    ty_baseline_policy = by_label['Check ty baseline policy']
    ty_baseline_report = by_label['Generate ty baseline report']
    ty_baseline_wave_plan = by_label['Generate ty baseline debt wave plan']

    assert flags['ty_baseline'] is False
    assert (
        run_policy._should_run_step(  # noqa: SLF001
            ty_baseline_policy,
            changed_only=True,
            flags=flags,
            changed_files=changed_files,
            policy_mode='local',
        )
        is False
    )
    assert (
        run_policy._should_run_step(  # noqa: SLF001
            ty_baseline_report,
            changed_only=True,
            flags=flags,
            changed_files=changed_files,
            policy_mode='local',
        )
        is False
    )
    assert (
        run_policy._should_run_step(  # noqa: SLF001
            ty_baseline_wave_plan,
            changed_only=True,
            flags=flags,
            changed_files=changed_files,
            policy_mode='local',
        )
        is False
    )


def test_policy_steps_skip_quality_inventory_and_governance_without_relevant_changes(tmp_path):
    script_path = tmp_path / 'scripts' / 'run' / 'demo.py'
    script_path.parent.mkdir(parents=True, exist_ok=True)
    script_path.write_text('def demo() -> None:\n    return None\n', encoding='utf-8')
    changed_files = ['scripts/run/demo.py']
    flags = run_policy._build_change_flags(changed_files)  # noqa: SLF001
    flags.update(run_policy._resolve_cli_change_flags(tmp_path, changed_files))  # noqa: SLF001
    steps = run_policy._policy_steps(  # noqa: SLF001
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
    by_label = {step['label']: step for step in steps}
    quality_inventory_step = by_label['Check quality tooling inventory']
    quality_inventory_coverage_step = by_label['Check quality tooling inventory coverage']
    governance_mapping_step = by_label['Check governance mapping']
    governance_scorecard_step = by_label['Generate governance scorecard']

    assert (
        run_policy._should_run_step(  # noqa: SLF001
            quality_inventory_step,
            changed_only=True,
            flags=flags,
            changed_files=changed_files,
            policy_mode='local',
        )
        is False
    )
    assert (
        run_policy._should_run_step(  # noqa: SLF001
            quality_inventory_coverage_step,
            changed_only=True,
            flags=flags,
            changed_files=changed_files,
            policy_mode='local',
        )
        is False
    )
    assert (
        run_policy._should_run_step(  # noqa: SLF001
            governance_mapping_step,
            changed_only=True,
            flags=flags,
            changed_files=changed_files,
            policy_mode='local',
        )
        is False
    )
    assert (
        run_policy._should_run_step(  # noqa: SLF001
            governance_scorecard_step,
            changed_only=True,
            flags=flags,
            changed_files=changed_files,
            policy_mode='local',
        )
        is False
    )


def test_policy_steps_run_quality_inventory_and_governance_when_relevant_inputs_change(tmp_path):
    lint_gate_path = tmp_path / '.config' / 'tooling' / 'repo' / 'lint_gates.toml'
    lint_gate_path.parent.mkdir(parents=True, exist_ok=True)
    lint_gate_path.write_text('[meta]\nversion = 1\n', encoding='utf-8')
    changed_files = ['.config/tooling/repo/lint_gates.toml']
    flags = run_policy._build_change_flags(changed_files)  # noqa: SLF001
    flags.update(run_policy._resolve_cli_change_flags(tmp_path, changed_files))  # noqa: SLF001
    steps = run_policy._policy_steps(  # noqa: SLF001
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
        'full',
        None,
        None,
        None,
    )
    by_label = {step['label']: step for step in steps}
    quality_inventory_step = by_label['Check quality tooling inventory']
    quality_inventory_coverage_step = by_label['Check quality tooling inventory coverage']
    governance_mapping_step = by_label['Check governance mapping']
    governance_scorecard_step = by_label['Generate governance scorecard']

    assert flags['quality_inventory'] is True
    assert flags['governance_reporting'] is True
    assert (
        run_policy._should_run_step(  # noqa: SLF001
            quality_inventory_step,
            changed_only=True,
            flags=flags,
            changed_files=changed_files,
            policy_mode='full',
        )
        is True
    )
    assert (
        run_policy._should_run_step(  # noqa: SLF001
            quality_inventory_coverage_step,
            changed_only=True,
            flags=flags,
            changed_files=changed_files,
            policy_mode='full',
        )
        is False
    )
    assert (
        run_policy._should_run_step(  # noqa: SLF001
            governance_mapping_step,
            changed_only=True,
            flags=flags,
            changed_files=changed_files,
            policy_mode='full',
        )
        is True
    )
    assert (
        run_policy._should_run_step(  # noqa: SLF001
            governance_scorecard_step,
            changed_only=True,
            flags=flags,
            changed_files=changed_files,
            policy_mode='full',
        )
        is True
    )


def test_policy_steps_skip_report_generation_in_local_mode(tmp_path):
    ssot_doc = tmp_path / 'docs' / 'ssot' / 'guide.md'
    ssot_doc.parent.mkdir(parents=True, exist_ok=True)
    ssot_doc.write_text('# guide\n', encoding='utf-8')
    changed_files = ['docs/ssot/guide.md']
    flags = run_policy._build_change_flags(changed_files)  # noqa: SLF001
    flags.update(run_policy._resolve_cli_change_flags(tmp_path, changed_files))  # noqa: SLF001
    steps = run_policy._policy_steps(  # noqa: SLF001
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
    by_label = {step['label']: step for step in steps}
    governance_mapping_step = by_label['Check governance mapping']
    governance_scorecard_step = by_label['Generate governance scorecard']
    compliance_report_step = by_label['Generate compliance report']
    format_migration_audit_step = by_label['Generate format migration audit']

    assert (
        run_policy._should_run_step(  # noqa: SLF001
            governance_mapping_step,
            changed_only=True,
            flags=flags,
            changed_files=changed_files,
            policy_mode='local',
        )
        is True
    )
    assert (
        run_policy._should_run_step(  # noqa: SLF001
            governance_scorecard_step,
            changed_only=True,
            flags=flags,
            changed_files=changed_files,
            policy_mode='local',
        )
        is False
    )
    assert (
        run_policy._should_run_step(  # noqa: SLF001
            compliance_report_step,
            changed_only=True,
            flags=flags,
            changed_files=changed_files,
            policy_mode='local',
        )
        is False
    )
    assert (
        run_policy._should_run_step(  # noqa: SLF001
            format_migration_audit_step,
            changed_only=True,
            flags=flags,
            changed_files=changed_files,
            policy_mode='local',
        )
        is False
    )


def test_policy_steps_run_ty_baseline_steps_when_ty_baseline_changes(tmp_path):
    baseline = tmp_path / 'rules' / 'lint' / 'baselines' / 'ty-baseline.json'
    baseline.parent.mkdir(parents=True, exist_ok=True)
    baseline.write_text(
        '{"version": 1, "tool": "ty", "format": "concise", "diagnostics": []}\n', encoding='utf-8'
    )
    changed_files = ['rules/lint/baselines/ty-baseline.json']
    flags = run_policy._build_change_flags(changed_files)  # noqa: SLF001
    flags.update(run_policy._resolve_cli_change_flags(tmp_path, changed_files))  # noqa: SLF001
    steps = run_policy._policy_steps(  # noqa: SLF001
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
    by_label = {step['label']: step for step in steps}
    ty_baseline_policy = by_label['Check ty baseline policy']
    ty_baseline_report = by_label['Generate ty baseline report']
    ty_baseline_wave_plan = by_label['Generate ty baseline debt wave plan']

    assert flags['ty_baseline'] is True
    assert (
        run_policy._should_run_step(  # noqa: SLF001
            ty_baseline_policy,
            changed_only=True,
            flags=flags,
            changed_files=changed_files,
            policy_mode='local',
        )
        is True
    )
    assert (
        run_policy._should_run_step(  # noqa: SLF001
            ty_baseline_report,
            changed_only=True,
            flags=flags,
            changed_files=changed_files,
            policy_mode='local',
        )
        is True
    )
    assert (
        run_policy._should_run_step(  # noqa: SLF001
            ty_baseline_wave_plan,
            changed_only=True,
            flags=flags,
            changed_files=changed_files,
            policy_mode='local',
        )
        is True
    )


def test_policy_steps_include_work_tracking_and_summary_contract_checks(tmp_path):
    changed_files = ['scripts/run/run_policy.py']
    flags = run_policy._build_change_flags(changed_files)  # noqa: SLF001
    flags.update(run_policy._resolve_cli_change_flags(tmp_path, changed_files))  # noqa: SLF001
    steps = run_policy._policy_steps(  # noqa: SLF001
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
    by_label = {step['label']: step for step in steps}
    lock_step = by_label['Check work-tracking control-plane lock']
    assert lock_step['command'] == [
        run_policy.sys.executable,
        'scripts/checks/check_work_tracking_control_plane_lock.py',
    ]
    summary_step = by_label['Check agentic workflow summary contract']
    assert summary_step['command'] == [
        run_policy.sys.executable,
        'scripts/checks/check_agentic_workflow_summary_contract.py',
    ]
    handoff_generate_step = by_label['Generate handoff recovery contract']
    assert handoff_generate_step['command'] == [
        run_policy.sys.executable,
        '-m',
        'scripts.maintenance.generate_handoff_recovery_contract',
    ]
    assert handoff_generate_step['requires'] == ['handoff', 'scripts']
    handoff_check_step = by_label['Check handoff recovery contract']
    assert handoff_check_step['command'] == [
        run_policy.sys.executable,
        'scripts/checks/check_handoff_recovery_contract.py',
    ]
    assert handoff_check_step['requires'] == ['handoff', 'scripts']
    backup_step = by_label['Check tracked backup/residual artifacts']
    assert backup_step['command'] == [
        run_policy.sys.executable,
        'scripts/checks/check_no_backup_artifacts.py',
    ]


def test_policy_steps_enable_strict_work_tracking_readiness_flag(tmp_path):
    changed_files = ['scripts/run/run_policy.py']
    flags = run_policy._build_change_flags(changed_files)  # noqa: SLF001
    flags.update(run_policy._resolve_cli_change_flags(tmp_path, changed_files))  # noqa: SLF001
    steps = run_policy._policy_steps(  # noqa: SLF001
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
        True,
    )
    by_label = {step['label']: step for step in steps}
    lock_step = by_label['Check work-tracking control-plane lock']
    assert lock_step['command'] == [
        run_policy.sys.executable,
        'scripts/checks/check_work_tracking_control_plane_lock.py',
        '--strict-readiness',
    ]


def test_policy_steps_enable_dual_track_reconcile_step(tmp_path, monkeypatch):
    changed_files = ['scripts/run/run_policy.py']
    flags = run_policy._build_change_flags(changed_files)  # noqa: SLF001
    flags.update(run_policy._resolve_cli_change_flags(tmp_path, changed_files))  # noqa: SLF001

    def _fake_get_env(name, default=None):  # noqa: ANN001
        mapping = {
            run_policy._POLICY_WORK_TRACKING_RECONCILE_SOURCE_ENV: 'gitlab',  # noqa: SLF001
            run_policy._POLICY_WORK_TRACKING_RECONCILE_TARGET_ENV: 'youtrack',  # noqa: SLF001
        }
        if name in mapping:
            return mapping[name]
        return default

    monkeypatch.setattr(run_policy, 'get_env', _fake_get_env)

    steps = run_policy._policy_steps(  # noqa: SLF001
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
        False,
        True,
    )
    by_label = {step['label']: step for step in steps}
    reconcile_step = by_label['Reconcile work-tracking dual-track state']
    assert reconcile_step['command'] == [
        run_policy.sys.executable,
        '-m',
        'scripts.run.run_work_tracking_dual_track_reconcile',
        '--source-provider',
        'gitlab',
        '--target-provider',
        'youtrack',
        '--output-json',
        'var/artifacts/work_tracking/dual_track_reconcile.policy.json',
        '--exit-on-drift',
    ]


def test_policy_steps_enable_work_tracking_stability_window_step(tmp_path, monkeypatch):
    changed_files = ['scripts/run/run_policy.py']
    flags = run_policy._build_change_flags(changed_files)  # noqa: SLF001
    flags.update(run_policy._resolve_cli_change_flags(tmp_path, changed_files))  # noqa: SLF001

    def _fake_get_env(name, default=None):  # noqa: ANN001
        mapping = {
            run_policy._POLICY_WORK_TRACKING_RECONCILE_SOURCE_ENV: 'youtrack',  # noqa: SLF001
            run_policy._POLICY_WORK_TRACKING_RECONCILE_TARGET_ENV: 'gitlab',  # noqa: SLF001
            run_policy._POLICY_WORK_TRACKING_STABILITY_REQUIRED_RUNS_ENV: '7',  # noqa: SLF001
            run_policy._POLICY_WORK_TRACKING_STABILITY_MAX_ALLOWED_DRIFT_ENV: '0',  # noqa: SLF001
            run_policy._POLICY_WORK_TRACKING_STABILITY_DAILY_INDEX_ENV: (  # noqa: SLF001
                'var/artifacts/work_tracking/daily_reconcile/switch_youtrack/index.ndjson'
            ),
            run_policy._POLICY_WORK_TRACKING_STABILITY_OUTPUT_JSON_ENV: (  # noqa: SLF001
                'var/artifacts/work_tracking/stability_window/switch_youtrack/policy.json'
            ),
        }
        if name in mapping:
            return mapping[name]
        return default

    def _fake_get_env_bool(name, default=False):  # noqa: ANN001
        mapping = {
            run_policy._POLICY_WORK_TRACKING_STABILITY_REQUIRE_OK_STATUS_ENV: True,  # noqa: SLF001
            run_policy._POLICY_WORK_TRACKING_STABILITY_RUN_DAILY_ENV: False,  # noqa: SLF001
            run_policy._POLICY_WORK_TRACKING_STABILITY_DAILY_EXIT_ON_DRIFT_ENV: False,  # noqa: SLF001
        }
        if name in mapping:
            return mapping[name]
        return bool(default)

    monkeypatch.setattr(run_policy, 'get_env', _fake_get_env)
    monkeypatch.setattr(run_policy, 'get_env_bool', _fake_get_env_bool)

    steps = run_policy._policy_steps(  # noqa: SLF001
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
        False,
        False,
        True,
    )
    by_label = {step['label']: step for step in steps}
    stability_step = by_label['Check work-tracking stability window']
    assert stability_step['command'] == [
        run_policy.sys.executable,
        '-m',
        'scripts.run.run_work_tracking_stability_window',
        '--source-provider',
        'youtrack',
        '--target-provider',
        'gitlab',
        '--required-runs',
        '7',
        '--max-allowed-drift',
        '0',
        '--daily-index-file',
        'var/artifacts/work_tracking/daily_reconcile/switch_youtrack/index.ndjson',
        '--output-json',
        'var/artifacts/work_tracking/stability_window/switch_youtrack/policy.json',
        '--require-ok-status',
        '--skip-daily-reconcile',
        '--daily-allow-drift',
    ]


def test_policy_steps_enable_work_tracking_master_switch_drill_step(tmp_path, monkeypatch):
    changed_files = ['scripts/run/run_policy.py']
    flags = run_policy._build_change_flags(changed_files)  # noqa: SLF001
    flags.update(run_policy._resolve_cli_change_flags(tmp_path, changed_files))  # noqa: SLF001

    def _fake_get_env(name, default=None):  # noqa: ANN001
        mapping = {
            run_policy._POLICY_WORK_TRACKING_MASTER_SWITCH_PRIMARY_ENV: 'youtrack',  # noqa: SLF001
            run_policy._POLICY_WORK_TRACKING_MASTER_SWITCH_SECONDARY_ENV: 'gitlab',  # noqa: SLF001
            run_policy._POLICY_WORK_TRACKING_MASTER_SWITCH_ENV_FILE_ENV: (  # noqa: SLF001
                '.config/env/tools/.env.switch.local'
            ),
            run_policy._POLICY_WORK_TRACKING_MASTER_SWITCH_OUTPUT_JSON_ENV: (  # noqa: SLF001
                'var/artifacts/work_tracking/master_switch_drill/switch_youtrack.policy.json'
            ),
        }
        if name in mapping:
            return mapping[name]
        return default

    def _fake_get_env_bool(name, default=False):  # noqa: ANN001
        mapping = {
            run_policy._POLICY_WORK_TRACKING_MASTER_SWITCH_REQUIRE_READY_ENV: False,  # noqa: SLF001
            run_policy._POLICY_WORK_TRACKING_MASTER_SWITCH_ALLOW_DRIFT_ENV: True,  # noqa: SLF001
            run_policy._POLICY_WORK_TRACKING_MASTER_SWITCH_CONTINUE_ON_FAILURE_ENV: False,  # noqa: SLF001
            run_policy._POLICY_WORK_TRACKING_MASTER_SWITCH_RUN_CUTOVER_DRY_RUN_ENV: True,  # noqa: SLF001
            run_policy._POLICY_WORK_TRACKING_MASTER_SWITCH_NO_ENV_FILE_ENV: True,  # noqa: SLF001
            run_policy._POLICY_WORK_TRACKING_MASTER_SWITCH_USE_MCP_AUTH_FALLBACK_ENV: False,  # noqa: SLF001
        }
        if name in mapping:
            return mapping[name]
        return bool(default)

    monkeypatch.setattr(run_policy, 'get_env', _fake_get_env)
    monkeypatch.setattr(run_policy, 'get_env_bool', _fake_get_env_bool)

    steps = run_policy._policy_steps(  # noqa: SLF001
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
        False,
        False,
        False,
        True,
    )
    by_label = {step['label']: step for step in steps}
    drill_step = by_label['Run work-tracking master-switch drill']
    assert drill_step['command'] == [
        run_policy.sys.executable,
        '-m',
        'scripts.run.run_work_tracking_master_switch_drill',
        '--primary-provider',
        'youtrack',
        '--secondary-provider',
        'gitlab',
        '--env-file',
        '.config/env/tools/.env.switch.local',
        '--output-json',
        'var/artifacts/work_tracking/master_switch_drill/switch_youtrack.policy.json',
        '--allow-unready',
        '--allow-drift',
        '--fail-fast',
        '--run-cutover-dry-run',
        '--no-env-file',
        '--no-mcp-auth-token-fallback',
    ]


def test_policy_steps_enable_work_tracking_master_switch_snapshot_step(tmp_path, monkeypatch):
    changed_files = ['scripts/run/run_policy.py']
    flags = run_policy._build_change_flags(changed_files)  # noqa: SLF001
    flags.update(run_policy._resolve_cli_change_flags(tmp_path, changed_files))  # noqa: SLF001

    def _fake_get_env(name, default=None):  # noqa: ANN001
        mapping = {
            run_policy._POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_PRIMARY_ENV: (  # noqa: SLF001
                'youtrack'
            ),
            run_policy._POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_SECONDARY_ENV: (  # noqa: SLF001
                'gitlab'
            ),
            run_policy._POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_ENV_FILE_ENV: (  # noqa: SLF001
                '.config/env/tools/.env.snapshot.local'
            ),
            run_policy._POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_RUN_ID_ENV: (  # noqa: SLF001
                'policy_20260319'
            ),
            run_policy._POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_ARTIFACT_ROOT_ENV: (  # noqa: SLF001
                'var/artifacts/work_tracking/master_switch_drill/runs/policy'
            ),
            run_policy._POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_ARCHIVE_DIR_ENV: (  # noqa: SLF001
                'var/artifacts/work_tracking/master_switch_drill/archive/policy'
            ),
            run_policy._POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_LATEST_OUTPUT_JSON_ENV: (  # noqa: SLF001
                'var/artifacts/work_tracking/master_switch_drill/latest.policy.snapshot.json'
            ),
            run_policy._POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_INDEX_FILE_ENV: (  # noqa: SLF001
                'var/artifacts/work_tracking/master_switch_drill/index.policy.snapshot.ndjson'
            ),
        }
        if name in mapping:
            return mapping[name]
        return default

    def _fake_get_env_bool(name, default=False):  # noqa: ANN001
        mapping = {
            run_policy._POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_REQUIRE_READY_ENV: False,  # noqa: SLF001
            run_policy._POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_ALLOW_DRIFT_ENV: True,  # noqa: SLF001
            run_policy._POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_CONTINUE_ON_FAILURE_ENV: False,  # noqa: SLF001
            run_policy._POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_RUN_CUTOVER_DRY_RUN_ENV: True,  # noqa: SLF001
            run_policy._POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_NO_ENV_FILE_ENV: True,  # noqa: SLF001
            run_policy._POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_USE_MCP_AUTH_FALLBACK_ENV: False,  # noqa: SLF001
        }
        if name in mapping:
            return mapping[name]
        return bool(default)

    monkeypatch.setattr(run_policy, 'get_env', _fake_get_env)
    monkeypatch.setattr(run_policy, 'get_env_bool', _fake_get_env_bool)

    steps = run_policy._policy_steps(  # noqa: SLF001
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
        False,
        False,
        False,
        False,
        True,
    )
    by_label = {step['label']: step for step in steps}
    snapshot_step = by_label['Run work-tracking master-switch snapshot']
    assert snapshot_step['command'] == [
        run_policy.sys.executable,
        '-m',
        'scripts.run.run_work_tracking_master_switch_snapshot',
        '--primary-provider',
        'youtrack',
        '--secondary-provider',
        'gitlab',
        '--env-file',
        '.config/env/tools/.env.snapshot.local',
        '--artifact-root',
        'var/artifacts/work_tracking/master_switch_drill/runs/policy',
        '--archive-dir',
        'var/artifacts/work_tracking/master_switch_drill/archive/policy',
        '--latest-output-json',
        'var/artifacts/work_tracking/master_switch_drill/latest.policy.snapshot.json',
        '--index-file',
        'var/artifacts/work_tracking/master_switch_drill/index.policy.snapshot.ndjson',
        '--run-id',
        'policy_20260319',
        '--allow-unready',
        '--allow-drift',
        '--fail-fast',
        '--run-cutover-dry-run',
        '--no-env-file',
        '--no-mcp-auth-token-fallback',
    ]


def test_policy_steps_enable_work_tracking_ops_cycle_step(tmp_path, monkeypatch):
    changed_files = ['scripts/run/run_policy.py']
    flags = run_policy._build_change_flags(changed_files)  # noqa: SLF001
    flags.update(run_policy._resolve_cli_change_flags(tmp_path, changed_files))  # noqa: SLF001

    def _fake_get_env(name, default=None):  # noqa: ANN001
        mapping = {
            run_policy._POLICY_WORK_TRACKING_OPS_CYCLE_SOURCE_ENV: 'youtrack',  # noqa: SLF001
            run_policy._POLICY_WORK_TRACKING_OPS_CYCLE_TARGET_ENV: 'gitlab',  # noqa: SLF001
            run_policy._POLICY_WORK_TRACKING_OPS_CYCLE_ENV_FILE_ENV: (  # noqa: SLF001
                '.config/env/tools/.env.ops.local'
            ),
            run_policy._POLICY_WORK_TRACKING_OPS_CYCLE_OUTPUT_JSON_ENV: (  # noqa: SLF001
                'var/artifacts/work_tracking/ops_cycle/latest.policy.json'
            ),
            run_policy._POLICY_WORK_TRACKING_OPS_CYCLE_ARCHIVE_DIR_ENV: (  # noqa: SLF001
                'var/artifacts/work_tracking/ops_cycle/archive/policy'
            ),
            run_policy._POLICY_WORK_TRACKING_OPS_CYCLE_INDEX_FILE_ENV: (  # noqa: SLF001
                'var/artifacts/work_tracking/ops_cycle/index.policy.ndjson'
            ),
            run_policy._POLICY_WORK_TRACKING_OPS_CYCLE_STABILITY_REQUIRED_RUNS_ENV: '7',  # noqa: SLF001
            run_policy._POLICY_WORK_TRACKING_OPS_CYCLE_STABILITY_MAX_ALLOWED_DRIFT_ENV: '1',  # noqa: SLF001
        }
        if name in mapping:
            return mapping[name]
        return default

    def _fake_get_env_bool(name, default=False):  # noqa: ANN001
        mapping = {
            run_policy._POLICY_WORK_TRACKING_OPS_CYCLE_RUN_DAILY_RECONCILE_ENV: False,  # noqa: SLF001
            run_policy._POLICY_WORK_TRACKING_OPS_CYCLE_RUN_STABILITY_WINDOW_ENV: True,  # noqa: SLF001
            run_policy._POLICY_WORK_TRACKING_OPS_CYCLE_RUN_MASTER_SWITCH_SNAPSHOT_ENV: True,  # noqa: SLF001
            run_policy._POLICY_WORK_TRACKING_OPS_CYCLE_DAILY_EXIT_ON_DRIFT_ENV: True,  # noqa: SLF001
            run_policy._POLICY_WORK_TRACKING_OPS_CYCLE_STABILITY_REQUIRE_OK_STATUS_ENV: False,  # noqa: SLF001
            run_policy._POLICY_WORK_TRACKING_OPS_CYCLE_SNAPSHOT_REQUIRE_READY_ENV: False,  # noqa: SLF001
            run_policy._POLICY_WORK_TRACKING_OPS_CYCLE_SNAPSHOT_ALLOW_DRIFT_ENV: False,  # noqa: SLF001
            run_policy._POLICY_WORK_TRACKING_OPS_CYCLE_SNAPSHOT_CONTINUE_ON_FAILURE_ENV: False,  # noqa: SLF001
            run_policy._POLICY_WORK_TRACKING_OPS_CYCLE_SNAPSHOT_RUN_CUTOVER_DRY_RUN_ENV: True,  # noqa: SLF001
            run_policy._POLICY_WORK_TRACKING_OPS_CYCLE_CONTINUE_ON_FAILURE_ENV: False,  # noqa: SLF001
            run_policy._POLICY_WORK_TRACKING_OPS_CYCLE_NO_ENV_FILE_ENV: True,  # noqa: SLF001
            run_policy._POLICY_WORK_TRACKING_OPS_CYCLE_USE_MCP_AUTH_FALLBACK_ENV: False,  # noqa: SLF001
        }
        if name in mapping:
            return mapping[name]
        return bool(default)

    monkeypatch.setattr(run_policy, 'get_env', _fake_get_env)
    monkeypatch.setattr(run_policy, 'get_env_bool', _fake_get_env_bool)

    steps = run_policy._policy_steps(  # noqa: SLF001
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
        False,
        False,
        False,
        False,
        False,
        True,
    )
    by_label = {step['label']: step for step in steps}
    ops_step = by_label['Run work-tracking ops cycle']
    assert ops_step['command'] == [
        run_policy.sys.executable,
        '-m',
        'scripts.run.run_work_tracking_ops_cycle',
        '--source-provider',
        'youtrack',
        '--target-provider',
        'gitlab',
        '--stability-required-runs',
        '7',
        '--stability-max-allowed-drift',
        '1',
        '--env-file',
        '.config/env/tools/.env.ops.local',
        '--output-json',
        'var/artifacts/work_tracking/ops_cycle/latest.policy.json',
        '--archive-dir',
        'var/artifacts/work_tracking/ops_cycle/archive/policy',
        '--index-file',
        'var/artifacts/work_tracking/ops_cycle/index.policy.ndjson',
        '--skip-daily-reconcile',
        '--run-stability-window',
        '--run-master-switch-snapshot',
        '--daily-exit-on-drift',
        '--stability-allow-non-ok-status',
        '--snapshot-allow-unready',
        '--snapshot-exit-on-drift',
        '--snapshot-fail-fast',
        '--snapshot-run-cutover-dry-run',
        '--fail-fast',
        '--no-env-file',
        '--no-mcp-auth-token-fallback',
    ]


def test_policy_steps_enable_non_semantic_naming_gate(tmp_path):
    changed_files = ['scripts/run/run_policy.py']
    flags = run_policy._build_change_flags(changed_files)  # noqa: SLF001
    flags.update(run_policy._resolve_cli_change_flags(tmp_path, changed_files))  # noqa: SLF001
    steps = run_policy._policy_steps(  # noqa: SLF001
        True,
        'origin/main',
        'HEAD',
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
        False,
        False,
        False,
        False,
        False,
        False,
        False,
        False,
        True,
    )
    by_label = {step['label']: step for step in steps}
    non_semantic_step = by_label['Check non-semantic naming']
    assert non_semantic_step['command'] == [
        run_policy.sys.executable,
        '-m',
        'scripts.checks.check_non_semantic_naming',
        '--changed-only',
        '--base',
        'origin/main',
        '--head',
        'HEAD',
    ]
    assert non_semantic_step['requires'] == ['text']


def test_policy_steps_enable_active_scope_legacy_terms_gate(tmp_path):
    changed_files = ['scripts/run/run_policy.py']
    flags = run_policy._build_change_flags(changed_files)  # noqa: SLF001
    flags.update(run_policy._resolve_cli_change_flags(tmp_path, changed_files))  # noqa: SLF001
    steps = run_policy._policy_steps(  # noqa: SLF001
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
        False,
        False,
        False,
        False,
        False,
        False,
        True,
    )
    by_label = {step['label']: step for step in steps}
    legacy_terms_step = by_label['Check active-scope legacy terms']
    assert legacy_terms_step['command'] == [
        run_policy.sys.executable,
        '-m',
        'scripts.checks.check_active_legacy_terms',
    ]


def test_policy_steps_enable_planning_archive_candidate_queue_dry_run_gate(tmp_path):
    changed_files = ['scripts/run/run_policy.py']
    flags = run_policy._build_change_flags(changed_files)  # noqa: SLF001
    flags.update(run_policy._resolve_cli_change_flags(tmp_path, changed_files))  # noqa: SLF001
    steps = run_policy._policy_steps(  # noqa: SLF001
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
        False,
        False,
        False,
        False,
        False,
        False,
        False,
        True,
    )
    by_label = {step['label']: step for step in steps}
    dry_run_step = by_label['Run planning/02 archive queue dry-run']
    assert dry_run_step['command'] == [
        run_policy.sys.executable,
        '-m',
        'scripts.run.run_planning_archive_candidate_queue_dry_run',
        '--no-run-gates',
        '--report-json',
        'var/artifacts/docs/planning_archive_candidate_queue_dry_run.policy.json',
    ]


def test_resolve_active_scope_legacy_terms_enabled_defaults_true_for_scheduled(monkeypatch):
    captured = {}

    def _fake_get_env_bool(name, default=False):  # noqa: ANN001
        captured['name'] = name
        captured['default'] = default
        return bool(default)

    monkeypatch.setattr(run_policy, 'get_env_bool', _fake_get_env_bool)
    assert run_policy._resolve_active_scope_legacy_terms_enabled('scheduled') is True  # noqa: SLF001
    assert captured['name'] == run_policy._POLICY_ACTIVE_SCOPE_LEGACY_TERMS_ENV  # noqa: SLF001
    assert captured['default'] is True


def test_resolve_active_scope_legacy_terms_enabled_defaults_false_for_local(monkeypatch):
    captured = {}

    def _fake_get_env_bool(name, default=False):  # noqa: ANN001
        captured['name'] = name
        captured['default'] = default
        return bool(default)

    monkeypatch.setattr(run_policy, 'get_env_bool', _fake_get_env_bool)
    assert run_policy._resolve_active_scope_legacy_terms_enabled('local') is False  # noqa: SLF001
    assert captured['name'] == run_policy._POLICY_ACTIVE_SCOPE_LEGACY_TERMS_ENV  # noqa: SLF001
    assert captured['default'] is False


def test_resolve_non_semantic_naming_enabled_defaults_true(monkeypatch):
    captured = {}

    def _fake_get_env_bool(name, default=False):  # noqa: ANN001
        captured['name'] = name
        captured['default'] = default
        return bool(default)

    monkeypatch.setattr(run_policy, 'get_env_bool', _fake_get_env_bool)
    assert run_policy._resolve_non_semantic_naming_enabled('local') is True  # noqa: SLF001
    assert captured['name'] == run_policy._POLICY_NON_SEMANTIC_NAMING_ENV  # noqa: SLF001
    assert captured['default'] is True
