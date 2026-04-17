"""Policy step builder helpers for run_policy.

Responsibility: Assemble policy step commands and diff-scoped execution inputs.
Usage: Imported by run_policy to materialize the current policy plan.
Boundary: Command shaping and target scoping only; no direct subprocess execution.
"""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from typing import List
from typing import Optional

import di_effect_tooling.repo.policy.change_flags as policy_change_flags
import di_effect_tooling.repo.policy.constants as policy_constants
import di_effect_tooling.repo.policy.modes as policy_modes
import di_effect_tooling.repo.policy.python_steps as policy_python_steps
import di_effect_tooling.repo.policy.shared as policy_shared
import di_effect_tooling.repo.policy.step_catalog as policy_step_catalog
import di_effect_tooling.repo.policy.targets as policy_targets
import di_effect_tooling.repo.policy.work_tracking_commands as policy_work_tracking_commands
from di_effect_stdlib.config.env import get_env_bool
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.docs.paths import is_ssot_doc_path
from di_effect_tooling.docs.paths import resolve_docs_root
from di_effect_tooling.docs.paths import resolve_ssot_roots
from di_effect_tooling.repo.doc_naming_policy import DOC_NAMING_GOVERNED_ROOT
from di_effect_tooling.repo.docs_artifact_defaults import (
    DOCS_PLANNING_ARCHIVE_CANDIDATE_QUEUE_DRY_RUN_POLICY_JSON,
)
from di_effect_tooling.repo.layout import DOCS_DIRNAME

# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_active_scope_legacy_terms_enabled(policy_mode: str) -> bool:
    """Return whether active-scope legacy term gate should run."""
    scheduled_default = policy_mode == policy_constants.POLICY_MODE_SCHEDULED
    return get_env_bool(
        policy_constants.POLICY_ACTIVE_SCOPE_LEGACY_TERMS_ENV,
        default=scheduled_default,
    )


def _resolve_non_semantic_naming_enabled(policy_mode: str) -> bool:
    """Return whether non-semantic naming gate should run."""
    _ = policy_mode
    return get_env_bool(
        policy_constants.POLICY_NON_SEMANTIC_NAMING_ENV,
        default=True,
    )


def _append_diff_window(command: List[str], *, base: Optional[str], head: Optional[str]) -> None:
    """Append optional diff window flags in stable argument order."""
    if base:
        command.extend(['--base', base])
    if head:
        command.extend(['--head', head])


def _append_changed_scope(command: List[str], *, base: Optional[str], head: Optional[str]) -> None:
    """Append changed-only scope flags with optional diff window."""
    command.append('--changed-only')
    _append_diff_window(command, base=base, head=head)


def _is_github_hosted_ci_path(path: str) -> bool:
    """Return whether one changed path targets GitHub-hosted CI surfaces."""
    normalized = str(path or '').strip().replace('\\', '/')
    return normalized.startswith('.github/workflows/') or normalized == (
        '.config/ci/github-actions.yml.template'
    )


def _is_gitlab_hosted_ci_path(path: str) -> bool:
    """Return whether one changed path targets GitLab-hosted CI surfaces."""
    normalized = str(path or '').strip().replace('\\', '/')
    return normalized.startswith('.gitlab/') or normalized in {
        '.config/ci/gitlab-ci.yml.template',
        '.gitlab-ci.yml',
    }


def _resolve_hosted_ci_validation_target(changed_files: Optional[List[str]]) -> str:
    """Resolve the hosted-CI provider slice required by the current diff."""
    if not changed_files:
        return 'all'
    github_changed = False
    gitlab_changed = False
    for raw_path in changed_files:
        normalized = str(raw_path or '').strip().replace('\\', '/')
        if not normalized:
            continue
        if normalized in {
            'scripts/maintenance/hosted_ci_validation.py',
            'scripts/maintenance/external_quality_tools.py',
        }:
            github_changed = True
            gitlab_changed = True
            continue
        if normalized in {
            'scripts/maintenance/gitlab_ci_validation.py',
            'packages/di-effect-tooling/src/di_effect_tooling/repo/gitlab_ci_validation_runtime.py',
        }:
            gitlab_changed = True
        github_changed = github_changed or _is_github_hosted_ci_path(normalized)
        gitlab_changed = gitlab_changed or _is_gitlab_hosted_ci_path(normalized)
    if github_changed and gitlab_changed:
        return 'all'
    if github_changed:
        return 'github'
    if gitlab_changed:
        return 'gitlab'
    return 'all'


def _build_hosted_ci_validation_command(changed_files: Optional[List[str]]) -> List[str]:
    """Build the hosted-CI validation command for the current diff slice."""
    target = _resolve_hosted_ci_validation_target(changed_files)
    return [
        sys.executable,
        '-m',
        'scripts.maintenance.hosted_ci_validation',
        '--target',
        target,
        '--gitlab-dry-run',
        '--gitlab-include-jobs',
    ]


def _append_section_governance_trend_baseline(command: List[str], stage: str) -> None:
    """Append section-governance trend baseline flags for full-mode proof."""
    if (
        stage == policy_constants.SECTION_GOVERNANCE_STAGE_FULL
        and policy_constants.SECTION_GOVERNANCE_TREND_BASELINE
    ):
        command.extend(  # type: ignore[unreachable]
            [
                '--trend-baseline',
                policy_constants.SECTION_GOVERNANCE_TREND_BASELINE,
                '--fail-on-regression',
            ]
        )


def _policy_steps(  # noqa: PLR0913, PLR0912, PLR0915, C901 - policy step builder
    changed_only: bool,
    base: Optional[str],
    head: Optional[str],
    root: Path,
    changed_files: Optional[List[str]],
    docs_scoped_files: Optional[List[str]],
    docs_changed_only: bool,
    mypy_changed_only: bool,
    cli_changed_only: bool,
    flags: dict,
    policy_mode: str,
    mermaid_jobs: Optional[int],
    mermaid_cache: Optional[bool],
    mermaid_config: Optional[str],
    work_tracking_lock_strict_readiness: bool = False,
    work_tracking_reconcile_enabled: bool = False,
    work_tracking_stability_window_enabled: bool = False,
    work_tracking_master_switch_enabled: bool = False,
    work_tracking_master_switch_snapshot_enabled: bool = False,
    work_tracking_ops_cycle_enabled: bool = False,
    active_scope_legacy_terms_enabled: bool = False,
    planning_archive_candidate_queue_dry_run_enabled: bool = False,
    non_semantic_naming_enabled: bool = False,
    env_get=None,
    env_get_bool_fn=None,
) -> List[dict]:
    """Return policy steps."""
    env_get_bool = env_get_bool_fn or get_env_bool
    appendix_command = [sys.executable, 'scripts/generate/generate_policy_appendix.py']
    module_layout_command = [sys.executable, 'scripts/checks/check_module_layout.py']
    package_init_boundaries_command = [
        sys.executable,
        'scripts/checks/check_package_init_boundaries.py',
    ]
    visibility_command = [sys.executable, 'scripts/checks/check_visibility_paths.py']
    full_module_layout = get_env_bool('DI_EFFECT_MODULE_LAYOUT_FULL', default=False) or (
        policy_mode in (policy_constants.POLICY_MODE_FULL, policy_constants.POLICY_MODE_SCHEDULED)
    )
    module_layout_env = {'DI_EFFECT_MODULE_LAYOUT_FULL': '1'} if full_module_layout else None
    if changed_only or not full_module_layout:
        _append_changed_scope(module_layout_command, base=base, head=head)
    if changed_only:
        _append_changed_scope(package_init_boundaries_command, base=base, head=head)
    full_visibility = get_env_bool('DI_EFFECT_VISIBILITY_FULL', default=False) or (
        policy_mode in (policy_constants.POLICY_MODE_FULL, policy_constants.POLICY_MODE_SCHEDULED)
    )
    if changed_only or not full_visibility:
        _append_changed_scope(visibility_command, base=base, head=head)
    mermaid_command = [
        sys.executable,
        'scripts/checks/check_mermaid_render.py',
        '--root',
        'docs',
    ]
    if mermaid_jobs is not None:
        mermaid_command.extend(['--jobs', str(mermaid_jobs)])
    if mermaid_cache is not None:
        mermaid_command.append('--cache' if mermaid_cache else '--no-cache')
    if mermaid_config is not None:
        mermaid_command.extend(['--mermaid-config', mermaid_config])
    target_files = docs_scoped_files if docs_scoped_files is not None else changed_files
    markdown_targets = policy_targets._collect_markdown_targets(root, target_files)
    markdown_targets_for_checks = policy_targets._filter_markdown_targets(
        markdown_targets,
        include_changes=policy_targets._include_changes_md(policy_mode),
    )
    if markdown_targets_for_checks and not policy_targets._should_inline_targets(
        markdown_targets_for_checks
    ):
        emit_line('Markdown targets too long for inline args; scanning full tree.')
        markdown_targets_for_checks = []
    docs_targets = [
        path for path in markdown_targets_for_checks if path.startswith(f'{DOCS_DIRNAME}/')
    ]
    if docs_targets:
        mermaid_command.extend(docs_targets)
    docs_root_value = DOC_NAMING_GOVERNED_ROOT
    docs_root_path = resolve_docs_root(docs_root_value, repo_root=root)
    doc_naming_targets = list(docs_targets)
    doc_path_guidance_command = [sys.executable, 'scripts/checks/check_doc_path_guidance.py']
    if markdown_targets_for_checks:
        doc_path_guidance_command.extend(markdown_targets_for_checks)
    doc_registry_sync_command = [
        sys.executable,
        '-m',
        'scripts.docs.generate_ssot_views',
        '--check',
    ]
    ssot_targets = [
        path
        for path in markdown_targets_for_checks
        if is_ssot_doc_path(path, docs_dirname=DOCS_DIRNAME)
    ]
    if ssot_targets and not policy_targets._should_inline_targets(ssot_targets):
        emit_line('SSOT targets too long for inline args; scanning full tree.')
        ssot_targets = []
    ssot_scan_targets = list(ssot_targets)
    if not ssot_scan_targets:
        ssot_roots = resolve_ssot_roots(repo_root=root, docs_root=docs_root_path)
        ssot_scan_targets = [path.relative_to(root).as_posix() for path in ssot_roots]
    adr_targets = [path for path in ssot_scan_targets if path.startswith(f'{DOCS_DIRNAME}/adr/')]
    cli_targets = policy_change_flags._collect_cli_smoke_targets(root, target_files)
    cli_smoke_command = (
        [sys.executable, 'scripts/checks/check_cli_smoke.py', *cli_targets]
        if cli_targets
        else [sys.executable, 'scripts/checks/check_cli_smoke.py']
    )
    cli_completions_command = (
        [sys.executable, 'scripts/checks/check_cli_completions.py', *cli_targets]
        if cli_targets
        else [sys.executable, 'scripts/checks/check_cli_completions.py']
    )
    compat_imports_command = [sys.executable, 'scripts/checks/check_compat_imports.py']
    package_import_contracts_command: List[str] = [
        sys.executable,
        'scripts/checks/check_package_import_contracts.py',
    ]
    module_dependency_contracts_command = [
        sys.executable,
        'scripts/checks/check_module_dependency_contracts.py',
    ]
    script_private_access_command = [
        sys.executable,
        'scripts/checks/check_script_private_access.py',
    ]
    resource_uris_command = [sys.executable, 'scripts/checks/check_resource_uris.py']
    bom_command = [sys.executable, 'scripts/checks/check_bom.py']
    audit_process_lifecycle_command = [
        sys.executable,
        'scripts/maintenance/audit_process_lifecycle.py',
        '--strict',
    ]
    guidelines_links_command = [sys.executable, 'scripts/checks/check_guidelines_links.py']
    audit_process_lifecycle_enabled = True
    guidelines_links_enabled = True
    if changed_only and changed_files is not None:
        doc_registry_sync_targets = policy_targets._collect_doc_registry_sync_targets(changed_files)
        if doc_registry_sync_targets and not policy_targets._requires_full_doc_registry_sync_scan(
            changed_files
        ):
            if policy_targets._should_inline_targets(doc_registry_sync_targets):
                doc_registry_sync_command.extend(doc_registry_sync_targets)
            else:
                emit_line('Doc registry sync targets too long for inline args; scanning full tree.')
        compat_import_targets = policy_targets._collect_compat_import_targets(root, changed_files)
        if compat_import_targets and not policy_targets._requires_full_compat_import_scan(
            changed_files
        ):
            if policy_targets._should_inline_targets(compat_import_targets):
                compat_imports_command.extend(compat_import_targets)
            else:
                emit_line('Compat import targets too long for inline args; scanning full tree.')
        package_import_contract_targets = policy_targets._collect_package_import_contract_targets(
            root,
            changed_files,
        )
        package_import_contracts_full_scan = (
            policy_targets._requires_full_package_import_contracts_scan(changed_files)
        )
        if package_import_contract_targets and not package_import_contracts_full_scan:
            if policy_targets._should_inline_targets(package_import_contract_targets):
                package_import_contracts_command.extend(package_import_contract_targets)
            else:
                emit_line(
                    'Package import contract targets too long for inline args; scanning full tree.'
                )
        module_dependency_contract_targets = (
            policy_targets._collect_module_dependency_contract_targets(root, changed_files)
        )
        if (
            module_dependency_contract_targets
            and not policy_targets._requires_full_module_dependency_contracts_scan(changed_files)
        ):
            if policy_targets._should_inline_targets(module_dependency_contract_targets):
                module_dependency_contracts_command.extend(module_dependency_contract_targets)
            else:
                emit_line(
                    'Module dependency contract targets too long for inline args; scanning full tree.'
                )
        script_private_access_targets = policy_targets._collect_script_private_access_targets(
            root,
            changed_files,
        )
        if (
            script_private_access_targets
            and not policy_targets._requires_full_script_private_access_scan(changed_files)
        ):
            if policy_targets._should_inline_targets(script_private_access_targets):
                script_private_access_command.extend(script_private_access_targets)
            else:
                emit_line(
                    'Script private-access targets too long for inline args; scanning full tree.'
                )
        resource_uri_targets = policy_targets._collect_resource_uri_targets(root, changed_files)
        if resource_uri_targets and not policy_targets._requires_full_resource_uri_scan(
            changed_files
        ):
            if policy_targets._should_inline_targets(resource_uri_targets):
                resource_uris_command.extend(resource_uri_targets)
            else:
                emit_line('Resource URI targets too long for inline args; scanning full tree.')
        bom_targets = policy_targets._collect_bom_targets(root, changed_files)
        if bom_targets:
            if policy_targets._should_inline_targets(bom_targets):
                bom_command.extend(bom_targets)
            else:
                emit_line('BOM targets too long for inline args; scanning full tree.')
        process_lifecycle_targets = policy_targets._collect_process_lifecycle_targets(
            root,
            changed_files,
        )
        if process_lifecycle_targets:
            if policy_targets._should_inline_targets(process_lifecycle_targets):
                audit_process_lifecycle_command.extend(process_lifecycle_targets)
            else:
                emit_line('Process lifecycle targets too long for inline args; scanning full tree.')
        guidelines_link_targets = policy_targets._collect_guidelines_link_targets(
            root,
            target_files,
        )
        guidelines_links_enabled = bool(guidelines_link_targets)
        if guidelines_link_targets:
            if policy_targets._should_inline_targets(guidelines_link_targets):
                guidelines_links_command.extend(guidelines_link_targets)
            else:
                emit_line('Guidelines link targets too long for inline args; scanning full tree.')
    section_governance_stage = policy_modes._resolve_section_governance_stage(policy_mode)
    section_governance_command = [
        sys.executable,
        '-m',
        'scripts.checks.check_section_governance',
        '--check',
        '--atlas-out',
        'var/reports/compliance/section-governance.json',
    ]
    work_tracking_commands = policy_work_tracking_commands._build_work_tracking_commands(
        work_tracking_lock_strict_readiness=work_tracking_lock_strict_readiness,
        env_get=env_get,
        env_get_bool_fn=env_get_bool_fn,
    )
    work_tracking_control_plane_lock_command = work_tracking_commands[
        'work_tracking_control_plane_lock_command'
    ]
    work_tracking_provider_contract_command = work_tracking_commands[
        'work_tracking_provider_contract_command'
    ]
    work_tracking_reconcile_command = work_tracking_commands['work_tracking_reconcile_command']
    work_tracking_stability_command = work_tracking_commands['work_tracking_stability_command']
    work_tracking_master_switch_command = work_tracking_commands[
        'work_tracking_master_switch_command'
    ]
    work_tracking_master_switch_snapshot_command = work_tracking_commands[
        'work_tracking_master_switch_snapshot_command'
    ]
    work_tracking_ops_cycle_command = work_tracking_commands['work_tracking_ops_cycle_command']
    planning_archive_candidate_queue_dry_run_command = [
        sys.executable,
        '-m',
        'scripts.run.run_planning_archive_candidate_queue_dry_run',
        '--no-run-gates',
        '--report-json',
        DOCS_PLANNING_ARCHIVE_CANDIDATE_QUEUE_DRY_RUN_POLICY_JSON,
    ]
    non_semantic_naming_command = [
        sys.executable,
        '-m',
        'scripts.checks.check_non_semantic_naming',
    ]
    semantic_identifier_review_command = [
        sys.executable,
        '-m',
        'scripts.checks.check_semantic_identifier_review',
    ]
    doc_redirect_mapping_duplication_command = [
        sys.executable,
        '-m',
        'scripts.checks.check_doc_redirect_mapping_duplication',
    ]
    package_metadata_policy_command = [
        sys.executable,
        'scripts/sync/sync_package_metadata_policy.py',
        '--check',
    ]
    deptry_command = [sys.executable, '-m', 'scripts.run.run_deptry']
    json_rendering_command = [sys.executable, 'scripts/checks/check_json_rendering.py']
    script_literals_command = [sys.executable, 'scripts/checks/check_script_literals.py']
    tool_stack_drift_command = [sys.executable, 'scripts/checks/check_tool_stack_drift.py']
    cross_platform_compat_command = [
        sys.executable,
        'scripts/checks/check_cross_platform_compat.py',
        '--report-path',
        'var/reports/compliance/cross-platform-compat.json',
    ]
    if changed_only:
        _append_changed_scope(deptry_command, base=base, head=head)
        _append_changed_scope(package_metadata_policy_command, base=base, head=head)
        _append_changed_scope(json_rendering_command, base=base, head=head)
        _append_changed_scope(script_literals_command, base=base, head=head)
        _append_changed_scope(tool_stack_drift_command, base=base, head=head)
        _append_changed_scope(cross_platform_compat_command, base=base, head=head)
        if changed_files:
            inline_targets = list(dict.fromkeys(changed_files))
            if policy_targets._should_inline_targets(inline_targets):
                non_semantic_naming_command.extend(inline_targets)
                semantic_identifier_review_command.extend(inline_targets)
                doc_redirect_mapping_duplication_command.extend(inline_targets)
                package_metadata_policy_command.extend(inline_targets)
                json_rendering_command.extend(inline_targets)
                script_literals_command.extend(inline_targets)
                tool_stack_drift_command.extend(inline_targets)
                cross_platform_compat_command.extend(inline_targets)
            else:
                _append_changed_scope(non_semantic_naming_command, base=base, head=head)
                _append_changed_scope(semantic_identifier_review_command, base=base, head=head)
                _append_changed_scope(
                    doc_redirect_mapping_duplication_command,
                    base=base,
                    head=head,
                )
                emit_line(
                    'Changed target list too long for inline scope args; '
                    'non-semantic naming/semantic identifier/doc-redirect checks '
                    'will resolve git scope; package-metadata/json-rendering/script literals/'
                    'tool-stack drift/cross-platform checks will keep diff-window scope only.'
                )
        else:
            _append_changed_scope(non_semantic_naming_command, base=base, head=head)
            _append_changed_scope(semantic_identifier_review_command, base=base, head=head)
            _append_changed_scope(doc_redirect_mapping_duplication_command, base=base, head=head)
    if section_governance_stage == policy_constants.SECTION_GOVERNANCE_STAGE_WARN:
        section_governance_command.append('--warn-only')
    elif section_governance_stage == policy_constants.SECTION_GOVERNANCE_STAGE_CHANGED:
        _append_changed_scope(section_governance_command, base=base, head=head)
    _append_section_governance_trend_baseline(
        section_governance_command,
        section_governance_stage,
    )
    no_shims_command = [
        sys.executable,
        'scripts/checks/check_no_shims_or_deprecated.py',
    ]
    _append_changed_scope(no_shims_command, base=base, head=head)
    format_selection_changed_command = [
        sys.executable,
        'scripts/checks/check_format_selection.py',
    ]
    _append_changed_scope(format_selection_changed_command, base=base, head=head)
    format_selection_full_command = [
        sys.executable,
        'scripts/checks/check_format_selection.py',
    ]
    include_cli_checks = not (cli_changed_only and changed_files is not None and not cli_targets)
    hosted_ci_validation_enabled = not env_get_bool(
        policy_constants.POLICY_SKIP_HOSTED_CI_ENV, default=False
    )
    hosted_ci_validation_command = _build_hosted_ci_validation_command(changed_files)
    py36_step = policy_python_steps._build_py36_step(
        root,
        changed_only=changed_only,
        changed_files=changed_files,
        base=base,
        head=head,
    )
    doc_checks_enabled = not (
        docs_changed_only and docs_scoped_files is not None and not markdown_targets_for_checks
    )
    steps = policy_step_catalog._build_base_steps(locals())
    if not doc_checks_enabled:
        doc_labels = {
            'Check doc naming',
            'Check doc filename casing',
            'Check doc path guidance',
            'Check doc placeholders',
            'Check Mermaid label length',
            'Check doc anchors',
            'Check doc registry',
            'Check docs toctree',
            'Check ADR metadata',
            'Check ADR code links',
            'Check superseded ADR references',
            'Check markdown line breaks',
            'Check compact metric lines',
            'Check markdown format (mdformat)',
            'Check markdown math formulas',
            'Check markdown format',
            'Check markdown structure',
            'Check markdown lint',
            'Check Mermaid render',
            'Run full doc checks',
            'Check SSOT metadata',
            'Check version history',
            'Check CJK in SSOT docs',
            'Check design doc counts',
        }
        for step in steps:
            if step['label'] in doc_labels:
                step['disabled'] = True
    ruff_targets = policy_targets._collect_ruff_targets(root, changed_files, flags)
    if sys.version_info >= (3, 7) and ruff_targets:
        if not policy_targets._should_inline_targets(ruff_targets):
            emit_line('Ruff targets too long for inline args; using default Ruff scope.')
            ruff_targets = policy_targets._ruff_default_paths()
        steps.extend(
            [
                policy_shared._make_step(
                    'Check ruff format',
                    [sys.executable, '-m', 'ruff', 'format', '--check', *ruff_targets],
                    requires=['python', 'pyproject'],
                ),
                policy_shared._make_step(
                    'Check ruff lint',
                    [sys.executable, '-m', 'ruff', 'check', *ruff_targets],
                    requires=['python', 'pyproject'],
                ),
            ]
        )
    policy_python_steps._append_pydoclint_step(
        steps,
        root=root,
        changed_only=changed_only,
        changed_files=changed_files,
    )
    policy_python_steps._append_public_import_contracts_step(
        steps,
        root=root,
        changed_only=changed_only,
        changed_files=changed_files,
    )
    policy_python_steps._append_docstr_coverage_step(
        steps,
        root=root,
        changed_only=changed_only,
        changed_files=changed_files,
    )
    policy_python_steps._append_mypy_step(
        steps,
        root=root,
        changed_files=changed_files,
        mypy_changed_only=mypy_changed_only,
    )
    policy_python_steps._append_ty_step(
        steps,
        root=root,
        changed_files=changed_files,
        ty_changed_only=True,
    )
    if (
        policy_mode == policy_constants.POLICY_MODE_LOCAL
        and changed_only
        and changed_files is not None
    ):
        _apply_local_overrides(steps)
    return steps


def _apply_local_overrides(steps: List[dict]) -> None:
    """Apply local overrides to step requirements."""
    overrides = {
        'Check IDE settings': ['idea', 'ide_config'],
        'Check config layout': ['config'],
    }
    for step in steps:
        label = step.get('label')
        if not isinstance(label, str):
            continue
        requires = overrides.get(label)
        if not requires:
            continue
        step['requires'] = requires
