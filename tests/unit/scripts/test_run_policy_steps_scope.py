"""Tests for core run_policy step selection and scope rules."""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path

import di_effect_tooling.repo.policy.change_flags as policy_change_flags
import di_effect_tooling.repo.policy.shared as policy_shared
from scripts.run import run_policy
from tests._toml import write_toml_mapping_text_file

# ============================================================================
# Tests
# ============================================================================


def test_policy_steps_local_mode_skips_full_blocking_format_selection(tmp_path):
    docs_file = tmp_path / 'docs' / 'guide.md'
    docs_file.parent.mkdir(parents=True, exist_ok=True)
    docs_file.write_text('# guide\n', encoding='utf-8')
    changed_files = ['docs/guide.md']
    flags = policy_change_flags._build_change_flags(changed_files)  # noqa: SLF001
    flags.update(policy_change_flags._resolve_cli_change_flags(tmp_path, changed_files))  # noqa: SLF001
    steps = run_policy.policy_step_builder._policy_steps(  # noqa: SLF001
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
    full_blocking = by_label['Check format selection (full, blocking)']
    changed_blocking = by_label['Check format selection (changed, blocking)']

    assert (
        policy_shared._should_run_step(  # noqa: SLF001
            full_blocking,
            changed_only=True,
            flags=flags,
            changed_files=changed_files,
            policy_mode='local',
        )
        is False
    )
    assert (
        policy_shared._should_run_step(  # noqa: SLF001
            changed_blocking,
            changed_only=True,
            flags=flags,
            changed_files=changed_files,
            policy_mode='local',
        )
        is True
    )


def test_policy_steps_define_refined_requires_for_fast_mode(monkeypatch, tmp_path):
    monkeypatch.delenv(run_policy.policy_constants.POLICY_SKIP_HOSTED_CI_ENV, raising=False)
    docs_file = tmp_path / 'docs' / 'guide.md'
    docs_file.parent.mkdir(parents=True, exist_ok=True)
    docs_file.write_text('# guide\n', encoding='utf-8')
    changed_files = ['docs/guide.md']
    flags = policy_change_flags._build_change_flags(changed_files)  # noqa: SLF001
    flags.update(policy_change_flags._resolve_cli_change_flags(tmp_path, changed_files))  # noqa: SLF001
    steps = run_policy.policy_step_builder._policy_steps(  # noqa: SLF001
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
    assert by_label['Check OpenSpec artifact path contract']['requires'] == [
        'markdown',
        'ci_templates',
    ]
    assert by_label['Check agent backend contract']['requires'] == ['markdown']
    assert by_label['Check Repo ontology compiled view']['requires'] == [
        'docs',
        'scripts',
        'config',
        'packages',
    ]
    assert by_label['Check doc registry sync']['requires'] == ['docs', 'scripts']
    assert by_label['Check DocOS artifacts']['requires'] == [
        'docs',
        'scripts',
        'config',
        'packages',
    ]
    assert by_label['Check doc naming']['requires'] == ['docs_md', 'doc_naming_policy']
    assert by_label['Check doc filename casing']['requires'] == ['markdown', 'doc_naming_policy']
    assert by_label['Check doc path guidance']['requires'] == ['markdown']
    assert by_label['Check OpenSpec archive layout']['requires'] == []
    assert by_label['Check action profile contracts']['requires'] == ['scripts', 'config']
    assert by_label['Check MCP render contract']['requires'] == ['mcp', 'config']
    assert by_label['Check tools state']['requires'] == ['tools', 'config']
    assert by_label['Check test layout']['requires'] == ['tests']
    assert by_label['Check mapping helper usage']['requires'] == [
        'packages',
        'scripts',
        'tests',
        'tools',
    ]
    assert by_label['Check non-canonical artifact paths']['requires'] == ['markdown']
    assert by_label['Check JSON rendering']['requires'] == ['python']
    assert by_label['Check script literals']['requires'] == ['text']
    assert by_label['Check tool-stack drift']['requires'] == ['text']
    assert by_label['Check Temporal runtime governance']['requires'] == ['text']
    assert by_label['Check Temporal domain boundaries']['requires'] == ['text']
    assert by_label['Check opportunity discovery scope']['requires'] == [
        'packages',
        'scripts',
        'tests',
        'examples',
        'tools',
    ]
    assert by_label['Check design doc counts']['modes'] == ['full', 'scheduled']
    assert by_label['Check quality tooling inventory']['requires'] == ['quality_inventory']
    assert by_label['Check quality tooling inventory coverage']['requires'] == ['quality_inventory']
    assert by_label['Check governance mapping']['requires'] == ['governance_reporting']
    assert by_label['Generate governance scorecard']['requires'] == ['governance_reporting']
    assert by_label['Check hosted CI definitions']['requires'] == ['hosted_ci']
    assert by_label['Check compat capability authority']['requires'] == [
        'packages',
        'scripts',
        'tools',
        'examples',
    ]
    assert by_label['Check package import contracts']['requires'] == [
        'packages',
        'config',
    ]
    assert by_label['Check module dependency contracts']['requires'] == [
        'packages',
        'config',
    ]
    assert by_label['Check deptry dependency hygiene']['requires'] == [
        'packages',
        'pyproject',
        'config',
    ]
    assert by_label['Check deptry dependency hygiene']['modes'] == [
        'local',
        'full',
        'scheduled',
    ]
    assert by_label['Check import boundary contracts']['requires'] == [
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
    flags = policy_change_flags._build_change_flags(changed_files)  # noqa: SLF001
    flags.update(policy_change_flags._resolve_cli_change_flags(tmp_path, changed_files))  # noqa: SLF001
    steps = run_policy.policy_step_builder._policy_steps(  # noqa: SLF001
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
    public_import_step = by_label['Check public import contracts']
    docstr_step = by_label['Check docstring coverage']

    assert pydoclint_step['requires'] == ['python']
    assert docstr_step['requires'] == ['python']
    assert 'scripts/run/demo.py' in pydoclint_step['command']
    assert 'scripts/run/demo.py' in public_import_step['command']
    assert 'scripts/run/demo.py' in docstr_step['command']
    assert (
        policy_shared._should_run_step(  # noqa: SLF001
            pydoclint_step,
            changed_only=True,
            flags=flags,
            changed_files=changed_files,
            policy_mode='local',
        )
        is True
    )
    assert (
        policy_shared._should_run_step(  # noqa: SLF001
            public_import_step,
            changed_only=True,
            flags=flags,
            changed_files=changed_files,
            policy_mode='local',
        )
        is True
    )
    assert (
        policy_shared._should_run_step(  # noqa: SLF001
            docstr_step,
            changed_only=True,
            flags=flags,
            changed_files=changed_files,
            policy_mode='local',
        )
        is True
    )


def test_policy_steps_skip_pydoclint_in_full_mode_when_diff_has_no_python_targets(
    tmp_path: Path,
) -> None:
    doc_path = tmp_path / 'docs' / 'guide.md'
    doc_path.parent.mkdir(parents=True, exist_ok=True)
    doc_path.write_text('# Guide\n', encoding='utf-8')
    changed_files = ['docs/guide.md']
    flags = policy_change_flags._build_change_flags(changed_files)  # noqa: SLF001
    flags.update(policy_change_flags._resolve_cli_change_flags(tmp_path, changed_files))  # noqa: SLF001

    steps = run_policy.policy_step_builder._policy_steps(  # noqa: SLF001
        False,
        None,
        None,
        tmp_path,
        changed_files,
        None,
        False,
        True,
        True,
        flags,
        'full',
        None,
        None,
        None,
    )

    assert 'Check pydoclint' not in {step['label'] for step in steps}


def test_policy_steps_run_public_import_contracts_for_doc_changes(tmp_path):
    doc_path = tmp_path / 'docs' / 'guide.md'
    doc_path.parent.mkdir(parents=True, exist_ok=True)
    doc_path.write_text('# Guide\n', encoding='utf-8')
    changed_files = ['docs/guide.md']
    flags = policy_change_flags._build_change_flags(changed_files)  # noqa: SLF001
    flags.update(policy_change_flags._resolve_cli_change_flags(tmp_path, changed_files))  # noqa: SLF001
    steps = run_policy.policy_step_builder._policy_steps(  # noqa: SLF001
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
    public_import_step = by_label['Check public import contracts']

    assert public_import_step['command'] == [
        sys.executable,
        'scripts/checks/check_public_import_contracts.py',
        'docs/guide.md',
    ]


def test_build_change_flags_omit_retired_ty_baseline_flag():
    flags = policy_change_flags._build_change_flags(  # noqa: SLF001
        ['rules/lint/baselines/ty-baseline.json']
    )

    assert 'ty_baseline' not in flags


def test_policy_steps_skip_quality_inventory_and_governance_without_relevant_changes(tmp_path):
    script_path = tmp_path / 'scripts' / 'run' / 'demo.py'
    script_path.parent.mkdir(parents=True, exist_ok=True)
    script_path.write_text('def demo() -> None:\n    return None\n', encoding='utf-8')
    changed_files = ['scripts/run/demo.py']
    flags = policy_change_flags._build_change_flags(changed_files)  # noqa: SLF001
    flags.update(policy_change_flags._resolve_cli_change_flags(tmp_path, changed_files))  # noqa: SLF001
    steps = run_policy.policy_step_builder._policy_steps(  # noqa: SLF001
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
        policy_shared._should_run_step(  # noqa: SLF001
            quality_inventory_step,
            changed_only=True,
            flags=flags,
            changed_files=changed_files,
            policy_mode='local',
        )
        is False
    )
    assert (
        policy_shared._should_run_step(  # noqa: SLF001
            quality_inventory_coverage_step,
            changed_only=True,
            flags=flags,
            changed_files=changed_files,
            policy_mode='local',
        )
        is False
    )
    assert (
        policy_shared._should_run_step(  # noqa: SLF001
            governance_mapping_step,
            changed_only=True,
            flags=flags,
            changed_files=changed_files,
            policy_mode='local',
        )
        is False
    )
    assert (
        policy_shared._should_run_step(  # noqa: SLF001
            governance_scorecard_step,
            changed_only=True,
            flags=flags,
            changed_files=changed_files,
            policy_mode='local',
        )
        is False
    )


def test_policy_steps_run_hosted_ci_validation_when_relevant_inputs_change(monkeypatch, tmp_path):
    monkeypatch.delenv(run_policy.policy_constants.POLICY_SKIP_HOSTED_CI_ENV, raising=False)
    workflow_path = tmp_path / '.github' / 'workflows' / 'ci.yml'
    workflow_path.parent.mkdir(parents=True, exist_ok=True)
    workflow_path.write_text('name: ci\n', encoding='utf-8')
    changed_files = ['.github/workflows/ci.yml']
    flags = policy_change_flags._build_change_flags(changed_files)  # noqa: SLF001
    flags.update(policy_change_flags._resolve_cli_change_flags(tmp_path, changed_files))  # noqa: SLF001
    steps = run_policy.policy_step_builder._policy_steps(  # noqa: SLF001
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
    hosted_ci_step = {step['label']: step for step in steps}['Check hosted CI definitions']

    assert flags['hosted_ci'] is True
    assert hosted_ci_step['command'] == [
        sys.executable,
        '-m',
        'scripts.maintenance.hosted_ci_validation',
        '--target',
        'github',
        '--gitlab-dry-run',
        '--gitlab-include-jobs',
    ]
    assert (
        policy_shared._should_run_step(  # noqa: SLF001
            hosted_ci_step,
            changed_only=True,
            flags=flags,
            changed_files=changed_files,
            policy_mode='local',
        )
        is True
    )


def test_policy_steps_scope_hosted_ci_validation_to_gitlab_changes(monkeypatch, tmp_path):
    monkeypatch.delenv(run_policy.policy_constants.POLICY_SKIP_HOSTED_CI_ENV, raising=False)
    gitlab_path = tmp_path / '.gitlab-ci.yml'
    gitlab_path.write_text('stages:\n- policy\n', encoding='utf-8')
    changed_files = ['.gitlab-ci.yml']
    flags = policy_change_flags._build_change_flags(changed_files)  # noqa: SLF001
    flags.update(policy_change_flags._resolve_cli_change_flags(tmp_path, changed_files))  # noqa: SLF001
    steps = run_policy.policy_step_builder._policy_steps(  # noqa: SLF001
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

    hosted_ci_step = {step['label']: step for step in steps}['Check hosted CI definitions']

    assert hosted_ci_step['command'] == [
        sys.executable,
        '-m',
        'scripts.maintenance.hosted_ci_validation',
        '--target',
        'gitlab',
        '--gitlab-dry-run',
        '--gitlab-include-jobs',
    ]


def test_policy_steps_scope_hosted_ci_validation_to_all_for_shared_changes(monkeypatch, tmp_path):
    monkeypatch.delenv(run_policy.policy_constants.POLICY_SKIP_HOSTED_CI_ENV, raising=False)
    workflow_path = tmp_path / '.github' / 'workflows' / 'ci.yml'
    workflow_path.parent.mkdir(parents=True, exist_ok=True)
    workflow_path.write_text('name: ci\n', encoding='utf-8')
    changed_files = [
        '.github/workflows/ci.yml',
        'scripts/maintenance/hosted_ci_validation.py',
    ]
    flags = policy_change_flags._build_change_flags(changed_files)  # noqa: SLF001
    flags.update(policy_change_flags._resolve_cli_change_flags(tmp_path, changed_files))  # noqa: SLF001
    steps = run_policy.policy_step_builder._policy_steps(  # noqa: SLF001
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

    hosted_ci_step = {step['label']: step for step in steps}['Check hosted CI definitions']

    assert hosted_ci_step['command'] == [
        sys.executable,
        '-m',
        'scripts.maintenance.hosted_ci_validation',
        '--target',
        'all',
        '--gitlab-dry-run',
        '--gitlab-include-jobs',
    ]


def test_policy_steps_can_disable_hosted_ci_validation_via_env(monkeypatch, tmp_path):
    changed_files = ['.github/workflows/ci.yml']
    flags = policy_change_flags._build_change_flags(changed_files)  # noqa: SLF001
    flags.update(policy_change_flags._resolve_cli_change_flags(tmp_path, changed_files))  # noqa: SLF001
    monkeypatch.setenv(run_policy.policy_constants.POLICY_SKIP_HOSTED_CI_ENV, '1')

    steps = run_policy.policy_step_builder._policy_steps(  # noqa: SLF001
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

    assert 'Check hosted CI definitions' not in {step['label']: step for step in steps}


def test_policy_steps_run_quality_inventory_and_governance_when_relevant_inputs_change(tmp_path):
    lint_gate_path = tmp_path / '.config' / 'tooling' / 'repo' / 'lint_gates.toml'
    lint_gate_path.parent.mkdir(parents=True, exist_ok=True)
    write_toml_mapping_text_file(lint_gate_path, '[meta]\nversion = 1\n')
    changed_files = ['.config/tooling/repo/lint_gates.toml']
    flags = policy_change_flags._build_change_flags(changed_files)  # noqa: SLF001
    flags.update(policy_change_flags._resolve_cli_change_flags(tmp_path, changed_files))  # noqa: SLF001
    steps = run_policy.policy_step_builder._policy_steps(  # noqa: SLF001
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
    repo_ontology_step = by_label['Check Repo ontology compiled view']
    docos_artifacts_step = by_label['Check DocOS artifacts']

    assert flags['quality_inventory'] is True
    assert flags['governance_reporting'] is True
    assert (
        policy_shared._should_run_step(  # noqa: SLF001
            repo_ontology_step,
            changed_only=True,
            flags=flags,
            changed_files=changed_files,
            policy_mode='full',
        )
        is True
    )
    assert (
        policy_shared._should_run_step(  # noqa: SLF001
            docos_artifacts_step,
            changed_only=True,
            flags=flags,
            changed_files=changed_files,
            policy_mode='full',
        )
        is True
    )
    assert (
        policy_shared._should_run_step(  # noqa: SLF001
            quality_inventory_step,
            changed_only=True,
            flags=flags,
            changed_files=changed_files,
            policy_mode='full',
        )
        is True
    )
    assert (
        policy_shared._should_run_step(  # noqa: SLF001
            quality_inventory_coverage_step,
            changed_only=True,
            flags=flags,
            changed_files=changed_files,
            policy_mode='full',
        )
        is False
    )
    assert (
        policy_shared._should_run_step(  # noqa: SLF001
            governance_mapping_step,
            changed_only=True,
            flags=flags,
            changed_files=changed_files,
            policy_mode='full',
        )
        is True
    )
    assert (
        policy_shared._should_run_step(  # noqa: SLF001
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
    changed_files = ['docs/guides/guide.md']
    flags = policy_change_flags._build_change_flags(changed_files)  # noqa: SLF001
    flags.update(policy_change_flags._resolve_cli_change_flags(tmp_path, changed_files))  # noqa: SLF001
    steps = run_policy.policy_step_builder._policy_steps(  # noqa: SLF001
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
        policy_shared._should_run_step(  # noqa: SLF001
            governance_mapping_step,
            changed_only=True,
            flags=flags,
            changed_files=changed_files,
            policy_mode='local',
        )
        is True
    )
    assert (
        policy_shared._should_run_step(  # noqa: SLF001
            governance_scorecard_step,
            changed_only=True,
            flags=flags,
            changed_files=changed_files,
            policy_mode='local',
        )
        is False
    )
    assert (
        policy_shared._should_run_step(  # noqa: SLF001
            compliance_report_step,
            changed_only=True,
            flags=flags,
            changed_files=changed_files,
            policy_mode='local',
        )
        is False
    )
    assert (
        policy_shared._should_run_step(  # noqa: SLF001
            format_migration_audit_step,
            changed_only=True,
            flags=flags,
            changed_files=changed_files,
            policy_mode='local',
        )
        is False
    )
