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


def test_attach_step_groups_assigns_metadata_and_sorts_by_group_order():
    steps = [
        {'label': 'Check spec deltas', 'command': ['python', 'scripts/checks/check_spec_deltas.py']},
        {
            'label': 'Check dependency consistency',
            'command': ['python', 'scripts/checks/check_dependency_consistency.py'],
        },
        {'label': 'Check ruff lint', 'command': ['python', '-m', 'ruff', 'check']},
    ]

    grouped = run_policy._attach_step_groups(steps)  # noqa: SLF001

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
    grouped = run_policy._attach_step_groups(steps)  # noqa: SLF001
    group_orders = [int(step['group_order']) for step in grouped]
    assert group_orders == sorted(group_orders)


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
