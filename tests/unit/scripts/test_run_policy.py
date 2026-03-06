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
        ]
    )
    assert flags['ci_templates'] is True
    assert flags['mcp'] is True
    assert flags['scripts'] is True
    assert flags['tools'] is True
    assert flags['tests'] is True
    assert flags['markdown'] is True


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
    assert by_label['Check ty baseline policy']['requires'] == ['ty_baseline']
    assert by_label['Generate ty baseline report']['requires'] == ['ty_baseline']
    assert by_label['Generate ty baseline debt wave plan']['requires'] == ['ty_baseline']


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
