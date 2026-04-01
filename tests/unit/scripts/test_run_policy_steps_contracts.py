"""Tests for run_policy step contracts and optional gates."""

# ============================================================================
# Imports
# ============================================================================

import sys

from scripts.run import run_policy
from scripts.run.policy import change_flags as policy_change_flags
from scripts.run.policy import shared as policy_shared

# ============================================================================
# Tests
# ============================================================================


def test_policy_steps_scope_doc_checks_to_changed_ssot_paths(tmp_path):
    guide = tmp_path / 'docs' / 'guides' / 'reference' / 'spec-workflow.md'
    dec = tmp_path / 'docs' / 'dec' / 'accepted' / 'dec-001-open-spec-governance.md'
    guide.parent.mkdir(parents=True, exist_ok=True)
    dec.parent.mkdir(parents=True, exist_ok=True)
    guide.write_text('# guide\n', encoding='utf-8')
    dec.write_text('# dec\n', encoding='utf-8')
    changed_files = [
        'docs/guides/reference/spec-workflow.md',
        'docs/dec/accepted/dec-001-open-spec-governance.md',
    ]
    flags = policy_change_flags._build_change_flags(changed_files)  # noqa: SLF001
    flags.update(policy_change_flags._resolve_cli_change_flags(tmp_path, changed_files))  # noqa: SLF001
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
    repo_ontology_step = by_label['Check Repo ontology compiled view']
    doc_registry_sync_step = by_label['Check doc registry sync']
    docos_artifacts_step = by_label['Check DocOS artifacts']
    doc_naming_step = by_label['Check doc naming']
    doc_filename_step = by_label['Check doc filename casing']
    doc_path_guidance_step = by_label['Check doc path guidance']
    doc_registry_step = by_label['Check doc registry']

    assert repo_ontology_step['command'] == [
        sys.executable,
        'scripts/generate/generate_repo_ontology_view.py',
        '--check',
    ]
    assert doc_registry_sync_step['command'] == [
        sys.executable,
        '-m',
        'scripts.docs.generate_ssot_views',
        '--check',
    ]
    assert docos_artifacts_step['command'] == [
        sys.executable,
        '-m',
        'scripts.docs.generate_docos_artifacts',
        '--check',
    ]
    assert doc_naming_step['command'][:4] == [
        sys.executable,
        'scripts/checks/check_doc_naming.py',
        '--root',
        'docs',
    ]
    assert doc_naming_step['command'][4:] == changed_files
    assert doc_filename_step['command'] == [
        sys.executable,
        'scripts/checks/check_doc_filename_casing.py',
        *changed_files,
    ]
    assert doc_path_guidance_step['command'] == [
        sys.executable,
        'scripts/checks/check_doc_path_guidance.py',
    ]
    assert doc_registry_step['command'] == [
        sys.executable,
        'scripts/checks/check_doc_registry.py',
        *changed_files,
    ]


def test_policy_steps_run_doc_registry_sync_for_docs_meta_and_generator_changes(tmp_path):
    registry_path = tmp_path / 'docs' / '_meta' / 'registry.toml'
    generator_path = tmp_path / 'scripts' / 'docs' / 'generate_ssot_views.py'
    registry_path.parent.mkdir(parents=True, exist_ok=True)
    generator_path.parent.mkdir(parents=True, exist_ok=True)
    registry_path.write_text('version = 1\n', encoding='utf-8')
    generator_path.write_text('print("ok")\n', encoding='utf-8')

    docs_changed_files = ['docs/_meta/registry.toml']
    docs_flags = policy_change_flags._build_change_flags(docs_changed_files)  # noqa: SLF001
    docs_flags.update(policy_change_flags._resolve_cli_change_flags(tmp_path, docs_changed_files))  # noqa: SLF001
    docs_steps = run_policy._policy_steps(  # noqa: SLF001
        True,
        None,
        None,
        tmp_path,
        docs_changed_files,
        docs_changed_files,
        True,
        True,
        True,
        docs_flags,
        'local',
        None,
        None,
        None,
    )
    docs_step = {step['label']: step for step in docs_steps}['Check doc registry sync']
    docs_docos_step = {step['label']: step for step in docs_steps}['Check DocOS artifacts']

    assert (
        policy_shared._should_run_step(  # noqa: SLF001
            docs_step,
            changed_only=True,
            flags=docs_flags,
            changed_files=docs_changed_files,
            policy_mode='local',
        )
        is True
    )
    assert (
        policy_shared._should_run_step(  # noqa: SLF001
            docs_docos_step,
            changed_only=True,
            flags=docs_flags,
            changed_files=docs_changed_files,
            policy_mode='local',
        )
        is True
    )

    generator_changed_files = ['scripts/docs/generate_ssot_views.py']
    generator_flags = policy_change_flags._build_change_flags(generator_changed_files)  # noqa: SLF001
    generator_flags.update(  # noqa: SLF001
        policy_change_flags._resolve_cli_change_flags(tmp_path, generator_changed_files)
    )
    generator_steps = run_policy._policy_steps(  # noqa: SLF001
        True,
        None,
        None,
        tmp_path,
        generator_changed_files,
        generator_changed_files,
        True,
        True,
        True,
        generator_flags,
        'local',
        None,
        None,
        None,
    )
    generator_step = {step['label']: step for step in generator_steps}['Check doc registry sync']
    generator_docos_step = {step['label']: step for step in generator_steps}[
        'Check DocOS artifacts'
    ]

    assert (
        policy_shared._should_run_step(  # noqa: SLF001
            generator_step,
            changed_only=True,
            flags=generator_flags,
            changed_files=generator_changed_files,
            policy_mode='local',
        )
        is True
    )
    assert (
        policy_shared._should_run_step(  # noqa: SLF001
            generator_docos_step,
            changed_only=True,
            flags=generator_flags,
            changed_files=generator_changed_files,
            policy_mode='local',
        )
        is True
    )


def test_policy_steps_run_repo_ontology_view_check_for_repo_meta_changes(tmp_path):
    meta_path = tmp_path / '.config' / 'tooling' / 'repo' / 'meta' / 'asset_kinds.toml'
    meta_path.parent.mkdir(parents=True, exist_ok=True)
    meta_path.write_text('[meta]\nversion = 1\n', encoding='utf-8')
    changed_files = ['.config/tooling/repo/meta/asset_kinds.toml']
    flags = policy_change_flags._build_change_flags(changed_files)  # noqa: SLF001
    flags.update(policy_change_flags._resolve_cli_change_flags(tmp_path, changed_files))  # noqa: SLF001
    steps = run_policy._policy_steps(  # noqa: SLF001
        True,
        None,
        None,
        tmp_path,
        changed_files,
        [],
        True,
        True,
        True,
        flags,
        'local',
        None,
        None,
        None,
    )
    repo_ontology_step = {step['label']: step for step in steps}[
        'Check Repo ontology compiled view'
    ]

    assert (
        policy_shared._should_run_step(  # noqa: SLF001
            repo_ontology_step,
            changed_only=True,
            flags=flags,
            changed_files=changed_files,
            policy_mode='local',
        )
        is True
    )


def test_policy_steps_run_docos_artifact_check_for_package_generator_changes(tmp_path):
    module_path = (
        tmp_path
        / 'packages'
        / 'di-effect-tooling'
        / 'src'
        / 'di_effect_tooling'
        / 'docs'
        / 'catalog.py'
    )
    module_path.parent.mkdir(parents=True, exist_ok=True)
    module_path.write_text('def render() -> None:\n    return None\n', encoding='utf-8')
    changed_files = ['packages/di-effect-tooling/src/di_effect_tooling/docs/catalog.py']
    flags = policy_change_flags._build_change_flags(changed_files)  # noqa: SLF001
    flags.update(policy_change_flags._resolve_cli_change_flags(tmp_path, changed_files))  # noqa: SLF001
    steps = run_policy._policy_steps(  # noqa: SLF001
        True,
        None,
        None,
        tmp_path,
        changed_files,
        [],
        True,
        True,
        True,
        flags,
        'local',
        None,
        None,
        None,
    )
    docos_step = {step['label']: step for step in steps}['Check DocOS artifacts']

    assert (
        policy_shared._should_run_step(  # noqa: SLF001
            docos_step,
            changed_only=True,
            flags=flags,
            changed_files=changed_files,
            policy_mode='local',
        )
        is True
    )


def test_policy_steps_include_deptry_changed_scope_and_diff_window(tmp_path):
    package_file = tmp_path / 'packages' / 'demo' / 'src' / 'di_effect_demo' / 'api.py'
    package_file.parent.mkdir(parents=True, exist_ok=True)
    package_file.write_text('VALUE = 1\n', encoding='utf-8')
    changed_files = ['packages/demo/src/di_effect_demo/api.py']
    flags = policy_change_flags._build_change_flags(changed_files)  # noqa: SLF001
    flags.update(policy_change_flags._resolve_cli_change_flags(tmp_path, changed_files))  # noqa: SLF001
    steps = run_policy._policy_steps(  # noqa: SLF001
        True,
        'origin/dev',
        'HEAD',
        tmp_path,
        changed_files,
        [],
        True,
        True,
        True,
        flags,
        'local',
        None,
        None,
        None,
    )
    deptry_step = {step['label']: step for step in steps}['Check deptry dependency hygiene']

    assert deptry_step['command'] == [
        sys.executable,
        '-m',
        'scripts.run.run_deptry',
        '--changed-only',
        '--base',
        'origin/dev',
        '--head',
        'HEAD',
    ]
    assert (
        policy_shared._should_run_step(  # noqa: SLF001
            deptry_step,
            changed_only=True,
            flags=flags,
            changed_files=changed_files,
            policy_mode='local',
        )
        is True
    )


def test_policy_steps_run_doc_filename_casing_for_root_markdown_changes(tmp_path):
    agents = tmp_path / 'AGENTS.md'
    agents.write_text('# Agent Entry Points\n', encoding='utf-8')
    changed_files = ['AGENTS.md']
    flags = policy_change_flags._build_change_flags(changed_files)  # noqa: SLF001
    flags.update(policy_change_flags._resolve_cli_change_flags(tmp_path, changed_files))  # noqa: SLF001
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
    casing_step = by_label['Check doc filename casing']

    assert flags['markdown'] is True
    assert casing_step['command'] == [
        sys.executable,
        'scripts/checks/check_doc_filename_casing.py',
        'AGENTS.md',
    ]
    assert (
        policy_shared._should_run_step(  # noqa: SLF001
            casing_step,
            changed_only=True,
            flags=flags,
            changed_files=changed_files,
            policy_mode='local',
        )
        is True
    )


def test_policy_steps_run_doc_naming_for_non_ssot_docs_changes(tmp_path):
    changelog = tmp_path / 'docs' / 'operations' / 'release' / 'CHANGELOG.md'
    changelog.parent.mkdir(parents=True, exist_ok=True)
    changelog.write_text('# Changelog\n', encoding='utf-8')
    changed_files = ['docs/operations/release/CHANGELOG.md']
    flags = policy_change_flags._build_change_flags(changed_files)  # noqa: SLF001
    flags.update(policy_change_flags._resolve_cli_change_flags(tmp_path, changed_files))  # noqa: SLF001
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
    naming_step = by_label['Check doc naming']

    assert flags['docs_md'] is True
    assert naming_step['command'] == [
        sys.executable,
        'scripts/checks/check_doc_naming.py',
        '--root',
        'docs',
        'docs/operations/release/CHANGELOG.md',
    ]
    assert (
        policy_shared._should_run_step(  # noqa: SLF001
            naming_step,
            changed_only=True,
            flags=flags,
            changed_files=changed_files,
            policy_mode='local',
        )
        is True
    )


def test_policy_steps_run_doc_path_guidance_for_root_markdown_changes(tmp_path):
    agents = tmp_path / 'AGENTS.md'
    agents.write_text('# Agent Entry Points\n', encoding='utf-8')
    changed_files = ['AGENTS.md']
    flags = policy_change_flags._build_change_flags(changed_files)  # noqa: SLF001
    flags.update(policy_change_flags._resolve_cli_change_flags(tmp_path, changed_files))  # noqa: SLF001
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
    guidance_step = by_label['Check doc path guidance']

    assert flags['markdown'] is True
    assert (
        policy_shared._should_run_step(  # noqa: SLF001
            guidance_step,
            changed_only=True,
            flags=flags,
            changed_files=changed_files,
            policy_mode='local',
        )
        is True
    )


def test_policy_steps_do_not_include_retired_ty_baseline_steps(tmp_path):
    changed_files = ['scripts/run/run_policy.py']
    flags = policy_change_flags._build_change_flags(changed_files)  # noqa: SLF001
    flags.update(policy_change_flags._resolve_cli_change_flags(tmp_path, changed_files))  # noqa: SLF001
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
    assert 'Check ty baseline policy' not in by_label
    assert 'Generate ty baseline report' not in by_label
    assert 'Generate ty baseline debt wave plan' not in by_label


def test_policy_steps_include_work_tracking_and_summary_contract_checks(tmp_path):
    changed_files = ['scripts/run/run_policy.py']
    flags = policy_change_flags._build_change_flags(changed_files)  # noqa: SLF001
    flags.update(policy_change_flags._resolve_cli_change_flags(tmp_path, changed_files))  # noqa: SLF001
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
    section_step = by_label['Check section governance']
    lock_step = by_label['Check work-tracking control-plane lock']
    assert section_step['command'] == [
        sys.executable,
        '-m',
        'scripts.checks.check_section_governance',
        '--check',
        '--atlas-out',
        'var/reports/compliance/section-governance.json',
        '--changed-only',
    ]
    assert lock_step['command'] == [
        sys.executable,
        'scripts/checks/check_work_tracking_control_plane_lock.py',
    ]
    summary_step = by_label['Check agentic workflow summary contract']
    assert summary_step['command'] == [
        sys.executable,
        'scripts/checks/check_agentic_workflow_summary_contract.py',
    ]
    handoff_generate_step = by_label['Generate handoff recovery contract']
    assert handoff_generate_step['command'] == [
        sys.executable,
        '-m',
        'scripts.maintenance.generate_handoff_recovery_contract',
    ]
    assert handoff_generate_step['requires'] == ['handoff', 'scripts']
    handoff_check_step = by_label['Check handoff recovery contract']
    assert handoff_check_step['command'] == [
        sys.executable,
        'scripts/checks/check_handoff_recovery_contract.py',
    ]
    assert handoff_check_step['requires'] == ['handoff', 'scripts']
    backup_step = by_label['Check tracked backup/residual artifacts']
    assert backup_step['command'] == [
        sys.executable,
        'scripts/checks/check_no_backup_artifacts.py',
    ]
    openspec_artifact_step = by_label['Check OpenSpec artifact path contract']
    assert openspec_artifact_step['command'] == [
        sys.executable,
        'scripts/checks/check_openspec_artifact_paths.py',
    ]
    openspec_taxonomy_step = by_label['Check OpenSpec taxonomy overview']
    assert openspec_taxonomy_step['command'] == [
        sys.executable,
        'scripts/checks/check_openspec_taxonomy_overview.py',
    ]
    openspec_routing_step = by_label['Generate OpenSpec routing signals']
    assert openspec_routing_step['command'] == [
        sys.executable,
        '-m',
        'scripts.maintenance.generate_openspec_routing_signals',
    ]
    agent_backend_step = by_label['Check agent backend contract']
    assert agent_backend_step['command'] == [
        sys.executable,
        'scripts/checks/check_agent_backend_contract.py',
    ]
    signature_step = by_label['Check AI signature residue']
    assert signature_step['command'] == [
        sys.executable,
        'scripts/checks/check_no_ai_signature_residue.py',
    ]
    openspec_archive_step = by_label['Check OpenSpec archive layout']
    assert openspec_archive_step['command'] == [
        sys.executable,
        '-m',
        'scripts.maintenance.normalize_openspec_archive_layout',
        '--check',
    ]


def test_policy_steps_enable_non_semantic_naming_gate(tmp_path):
    changed_files = ['scripts/run/run_policy.py']
    flags = policy_change_flags._build_change_flags(changed_files)  # noqa: SLF001
    flags.update(policy_change_flags._resolve_cli_change_flags(tmp_path, changed_files))  # noqa: SLF001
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
    identifier_review_step = by_label['Check semantic identifier review']
    doc_redirect_mapping_step = by_label['Check doc redirect mapping duplication']
    package_metadata_step = by_label['Check package metadata policy tables']
    json_rendering_step = by_label['Check JSON rendering']
    script_literals_step = by_label['Check script literals']
    tool_stack_step = by_label['Check tool-stack drift']
    cross_platform_step = by_label['Check cross-platform compatibility']
    assert non_semantic_step['command'] == [
        sys.executable,
        '-m',
        'scripts.checks.check_non_semantic_naming',
        '--changed-only',
        '--base',
        'origin/main',
        '--head',
        'HEAD',
    ]
    assert identifier_review_step['command'] == [
        sys.executable,
        '-m',
        'scripts.checks.check_semantic_identifier_review',
        '--changed-only',
        '--base',
        'origin/main',
        '--head',
        'HEAD',
    ]
    assert doc_redirect_mapping_step['command'] == [
        sys.executable,
        '-m',
        'scripts.checks.check_doc_redirect_mapping_duplication',
        '--changed-only',
        '--base',
        'origin/main',
        '--head',
        'HEAD',
    ]
    assert package_metadata_step['command'] == [
        sys.executable,
        'scripts/sync/sync_package_metadata_policy.py',
        '--check',
        '--changed-only',
        '--base',
        'origin/main',
        '--head',
        'HEAD',
        'scripts/run/run_policy.py',
    ]
    assert json_rendering_step['command'] == [
        sys.executable,
        'scripts/checks/check_json_rendering.py',
        '--changed-only',
        '--base',
        'origin/main',
        '--head',
        'HEAD',
        'scripts/run/run_policy.py',
    ]
    assert script_literals_step['command'] == [
        sys.executable,
        'scripts/checks/check_script_literals.py',
        '--changed-only',
        '--base',
        'origin/main',
        '--head',
        'HEAD',
        'scripts/run/run_policy.py',
    ]
    assert tool_stack_step['command'] == [
        sys.executable,
        'scripts/checks/check_tool_stack_drift.py',
        '--changed-only',
        '--base',
        'origin/main',
        '--head',
        'HEAD',
        'scripts/run/run_policy.py',
    ]
    assert cross_platform_step['command'] == [
        sys.executable,
        'scripts/checks/check_cross_platform_compat.py',
        '--report-path',
        'var/reports/compliance/cross-platform-compat.json',
        '--changed-only',
        '--base',
        'origin/main',
        '--head',
        'HEAD',
        'scripts/run/run_policy.py',
    ]
    assert json_rendering_step['requires'] == ['python']
    assert non_semantic_step['requires'] == ['text']
    assert doc_redirect_mapping_step['requires'] == ['text']


def test_policy_steps_enable_active_scope_legacy_terms_gate(tmp_path):
    changed_files = ['scripts/run/run_policy.py']
    flags = policy_change_flags._build_change_flags(changed_files)  # noqa: SLF001
    flags.update(policy_change_flags._resolve_cli_change_flags(tmp_path, changed_files))  # noqa: SLF001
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
        sys.executable,
        '-m',
        'scripts.checks.check_active_legacy_terms',
    ]


def test_policy_steps_enable_planning_archive_candidate_queue_dry_run_gate(tmp_path):
    changed_files = ['scripts/run/run_policy.py']
    flags = policy_change_flags._build_change_flags(changed_files)  # noqa: SLF001
    flags.update(policy_change_flags._resolve_cli_change_flags(tmp_path, changed_files))  # noqa: SLF001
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
        sys.executable,
        '-m',
        'scripts.run.run_planning_archive_candidate_queue_dry_run',
        '--no-run-gates',
        '--report-json',
        'var/artifacts/docs/planning_archive_candidate_queue_dry_run.policy.json',
    ]
