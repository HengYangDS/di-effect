"""Private context builders for the policy step-builder API.

Responsibility: assemble the context mapping consumed by policy catalog slices.
Usage: import from ``step_builder`` when orchestrating policy step construction.
Boundary: context assembly only; no direct step execution or post-processing.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Callable
from pathlib import Path
from typing import TYPE_CHECKING

import di_effect_tooling.repo.policy.model.constants as policy_constants
import di_effect_tooling.repo.policy.scope.change_flags as policy_change_flags
import di_effect_tooling.repo.policy.scope.targets as policy_targets
import di_effect_tooling.repo.policy.scope.text_targets as policy_text_targets
from di_effect_stdlib.config.env import get_env_bool
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.repo.artifact_defaults import DOCS_ARTIFACTS
from di_effect_tooling.repo.docs.governance.naming.defaults import DEFAULTS as DOC_NAMING_DEFAULTS
from di_effect_tooling.repo.layout.workspace import DOCS_DIRNAME
from di_effect_tooling.repo.paths.docs_scope import is_ssot_doc_path
from di_effect_tooling.repo.paths.docs_scope import resolve_docs_root
from di_effect_tooling.repo.paths.docs_scope import resolve_ssot_roots
from di_effect_tooling.repo.policy.catalog.model.context import PolicyStepContext
from di_effect_tooling.repo.policy.catalog.registry.steps import build_policy_module_command
from di_effect_tooling.repo.policy.catalog.registry.steps import build_policy_tool_command
from di_effect_tooling.repo.python.target_files import write_scoped_targets_file
from di_effect_tooling.repo.runtime.commands.assets.resources import build_resources_command
from di_effect_tooling.repo.runtime.commands.checks.docs.commands import (
    build_docs_content_check_command,
)
from di_effect_tooling.repo.runtime.commands.checks.docs.commands import (
    build_docs_governance_check_command,
)
from di_effect_tooling.repo.runtime.commands.checks.docs.commands import (
    build_docs_quality_check_command,
)
from di_effect_tooling.repo.runtime.commands.checks.governance.repo import (
    build_repo_governance_check_command,
)
from di_effect_tooling.repo.runtime.commands.checks.repo.boundaries import (
    build_repo_boundary_check_command,
)
from di_effect_tooling.repo.runtime.commands.checks.repo.dependencies import (
    build_repo_dependency_check_command,
)
from di_effect_tooling.repo.runtime.commands.checks.repo.layout import (
    build_repo_layout_check_command,
)
from di_effect_tooling.repo.runtime.commands.checks.repo.portability import (
    build_repo_portability_check_command,
)
from di_effect_tooling.repo.runtime.commands.checks.repo.runtime import (
    build_repo_runtime_check_command,
)

from .commands import _append_changed_scope
from .scope import _apply_changed_file_target_scopes
from .scope import _apply_changed_governance_scope_commands
from .scope import _apply_section_governance_stage
from .work_tracking.context import _build_work_tracking_command_context

# ============================================================================
# Type Checking
# ============================================================================

if TYPE_CHECKING:
    from .request import _PolicyStepBuildRequest

# ============================================================================
# Private Helpers
# ============================================================================


def _build_policy_step_context(request: '_PolicyStepBuildRequest') -> PolicyStepContext:
    env_get_bool = request.env_get_bool_fn or get_env_bool
    context: PolicyStepContext = {'root': request.root}
    context.update(_build_layout_context(request, env_get_bool=env_get_bool))
    context.update(_build_docs_context(request))
    context.update(_build_foundation_command_context(request))
    _apply_changed_file_target_scopes(context, request)
    context.update(_build_operational_command_context(request))
    context['include_cli_checks'] = not (
        request.cli_changed_only
        and request.changed_files is not None
        and not context['cli_targets']
    )
    context['doc_checks_enabled'] = not (
        request.docs_changed_only
        and request.docs_scoped_files is not None
        and not context['markdown_targets_for_checks']
        and not context.get('markdown_targets_file')
    )
    return context


def _build_layout_context(
    request: '_PolicyStepBuildRequest',
    *,
    env_get_bool: Callable[[str, bool], bool],
) -> PolicyStepContext:
    module_layout_command = build_repo_layout_check_command('module-layout')
    governed_python_command = build_repo_layout_check_command('governed-python')
    python_blank_lines_command = build_repo_layout_check_command('python-blank-lines')
    githook_layout_command = build_repo_layout_check_command('githooks')
    package_init_boundaries_command = build_policy_tool_command(
        'repo.check.boundaries.package-init'
    )
    visibility_command = build_repo_boundary_check_command('private-imports')
    private_symbol_access_command = build_repo_boundary_check_command('private-symbol-access')
    full_module_layout = (
        _env_bool(env_get_bool, 'DI_EFFECT_MODULE_LAYOUT_FULL', default=False)
        or (
            request.policy_mode
            in (policy_constants.POLICY_MODE_FULL, policy_constants.POLICY_MODE_SCHEDULED)
        )
        or policy_targets._requires_full_module_layout_scan(
            request.changed_files,
        )
    )
    if not full_module_layout:
        _append_changed_scope(module_layout_command, base=request.base, head=request.head)
        module_layout_command.append('--no-cache')
        _append_changed_scope(governed_python_command, base=request.base, head=request.head)
        _append_changed_scope(python_blank_lines_command, base=request.base, head=request.head)
    if request.changed_only:
        _append_changed_scope(githook_layout_command, base=request.base, head=request.head)
        _append_changed_scope(
            package_init_boundaries_command,
            base=request.base,
            head=request.head,
        )
    full_visibility = _env_bool(env_get_bool, 'DI_EFFECT_VISIBILITY_FULL', default=False) or (
        request.policy_mode
        in (policy_constants.POLICY_MODE_FULL, policy_constants.POLICY_MODE_SCHEDULED)
    )
    if request.changed_only or not full_visibility:
        _append_changed_scope(visibility_command, base=request.base, head=request.head)
        _append_changed_scope(private_symbol_access_command, base=request.base, head=request.head)
    return {
        'governed_python_command': governed_python_command,
        'python_blank_lines_command': python_blank_lines_command,
        'module_layout_command': module_layout_command,
        'githook_layout_command': githook_layout_command,
        'package_init_boundaries_command': package_init_boundaries_command,
        'visibility_command': visibility_command,
        'private_symbol_access_command': private_symbol_access_command,
        'module_layout_env': (
            {'DI_EFFECT_MODULE_LAYOUT_FULL': '1'} if full_module_layout else None
        ),
    }


def _env_bool(
    env_get_bool: Callable[[str, bool], bool],
    key: str,
    *,
    default: bool,
) -> bool:
    return env_get_bool(key, default)


def _build_docs_context(request: '_PolicyStepBuildRequest') -> PolicyStepContext:
    mermaid_command = _build_mermaid_command(request)
    target_files = (
        request.docs_scoped_files
        if request.docs_scoped_files is not None
        else request.changed_files
    )
    markdown_targets = policy_text_targets.collect_markdown_targets(request.root, target_files)
    raw_markdown_targets_for_checks = policy_text_targets.filter_markdown_targets(
        markdown_targets,
        include_changes=policy_text_targets.include_changes_markdown(request.policy_mode),
    )
    markdown_targets_for_checks = _inline_targets(raw_markdown_targets_for_checks)
    markdown_targets_file = _target_file_for_too_large_targets(
        request.root,
        raw_markdown_targets_for_checks,
        label='markdown-checks',
    )
    docs_targets = [
        path for path in raw_markdown_targets_for_checks if path.startswith(f'{DOCS_DIRNAME}/')
    ]
    doc_naming_targets = _inline_targets(docs_targets)
    docs_targets_file = _target_file_for_too_large_targets(
        request.root,
        docs_targets,
        label='docs-markdown',
    )
    _extend_inline_or_target_file(mermaid_command, doc_naming_targets, docs_targets_file)
    _emit_target_file_notice('Markdown', markdown_targets_file)
    if markdown_targets_file is None:
        _emit_target_file_notice('Docs markdown', docs_targets_file)

    docs_root_value = DOC_NAMING_DEFAULTS.governed_root
    docs_root_path = resolve_docs_root(docs_root_value, repo_root=request.root)
    doc_path_guidance_command = build_docs_governance_check_command('path-guidance')
    if markdown_targets_for_checks:
        doc_path_guidance_command.extend(markdown_targets_for_checks)
    elif markdown_targets_file:
        doc_path_guidance_command.extend(['--targets-file', markdown_targets_file])

    ssot_targets = [
        path
        for path in raw_markdown_targets_for_checks
        if is_ssot_doc_path(path, docs_dirname=DOCS_DIRNAME)
    ]
    ssot_targets_file = _target_file_for_too_large_targets(
        request.root,
        ssot_targets,
        label='ssot-docs',
    )
    ssot_scan_targets = _inline_targets(ssot_targets)
    if not ssot_scan_targets and not ssot_targets_file:
        ssot_roots = resolve_ssot_roots(repo_root=request.root, docs_root=docs_root_path)
        ssot_scan_targets = [path.relative_to(request.root).as_posix() for path in ssot_roots]
    _emit_target_file_notice('SSOT', ssot_targets_file)
    raw_adr_targets = [
        path for path in ssot_targets if path.startswith(f'{DOCS_DIRNAME}/decisions/adr/')
    ]
    adr_targets_file = _target_file_for_too_large_targets(
        request.root,
        raw_adr_targets,
        label='adr-docs',
    )
    raw_dec_targets = [
        path for path in ssot_targets if path.startswith(f'{DOCS_DIRNAME}/decisions/dec/')
    ]
    dec_targets_file = _target_file_for_too_large_targets(
        request.root,
        raw_dec_targets,
        label='dec-docs',
    )

    return {
        'mermaid_command': mermaid_command,
        'target_files': target_files,
        'markdown_targets_for_checks': markdown_targets_for_checks,
        'markdown_targets_file': markdown_targets_file,
        'docs_targets_file': docs_targets_file,
        'docs_root_value': docs_root_value,
        'doc_naming_targets': list(doc_naming_targets),
        'doc_path_guidance_command': doc_path_guidance_command,
        'command_module_surfaces_command': build_docs_content_check_command('doc-modules'),
        'doc_registry_sync_command': build_policy_tool_command(
            'docs.sync.registry',
            '--check',
        ),
        'ssot_scan_targets': ssot_scan_targets,
        'ssot_scan_targets_file': ssot_targets_file,
        'adr_targets': _inline_targets(raw_adr_targets),
        'adr_targets_file': adr_targets_file,
        'dec_targets': _inline_targets(raw_dec_targets),
        'dec_targets_file': dec_targets_file,
    }


def _build_mermaid_command(request: '_PolicyStepBuildRequest') -> list[str]:
    command = build_docs_quality_check_command('mermaid-render', '--root', 'docs')
    if request.mermaid_jobs is not None:
        command.extend(['--jobs', str(request.mermaid_jobs)])
    if request.mermaid_cache is not None:
        command.append('--cache' if request.mermaid_cache else '--no-cache')
    if request.mermaid_config is not None:
        command.extend(['--mermaid-config', request.mermaid_config])
    return command


def _extend_inline_or_target_file(
    command: list[str],
    targets: list[str],
    target_file: str | None,
) -> None:
    if targets:
        command.extend(targets)
    elif target_file:
        command.extend(['--targets-file', target_file])


def _emit_target_file_notice(label: str, target_file: str | None) -> None:
    if target_file is None:
        return
    emit_line(f'{label} targets too long for inline args; wrote scoped target file {target_file}.')


def _build_foundation_command_context(
    request: '_PolicyStepBuildRequest',
) -> PolicyStepContext:
    cli_targets = policy_change_flags._collect_cli_smoke_targets(
        request.root,
        request.docs_scoped_files
        if request.docs_scoped_files is not None
        else request.changed_files,
    )
    residue_boundary_command = build_repo_governance_check_command('residue-boundary')
    _append_changed_scope(residue_boundary_command, base=request.base, head=request.head)
    format_selection_changed_command = build_policy_tool_command(
        'repo.check.quality.format-selection'
    )
    _append_changed_scope(format_selection_changed_command, base=request.base, head=request.head)
    return {
        'cli_targets': cli_targets,
        'cli_smoke_command': build_policy_tool_command(
            'repo.check.cli.smoke',
            '--cache',
            *cli_targets,
        ),
        'cli_completions_command': build_policy_tool_command(
            'repo.check.cli.completions',
            *cli_targets,
        ),
        'portability_imports_command': build_policy_tool_command('repo.check.portability.imports'),
        'package_import_contracts_command': build_policy_tool_command(
            'repo.check.boundaries.package-imports'
        ),
        'module_dependency_contracts_command': build_repo_dependency_check_command(
            'module-contracts'
        ),
        'execution_surface_private_access_command': build_policy_tool_command(
            'repo.check.boundaries.execution-surface-private-access'
        ),
        'resource_uris_command': build_resources_command('uris'),
        'bom_command': build_policy_tool_command('repo.check.quality.bom'),
        'audit_process_lifecycle_command': build_policy_tool_command(
            'repo.autonomy.lifecycle-audit',
            '--strict',
        ),
        'audit_process_lifecycle_enabled': True,
        'guidelines_links_command': build_docs_governance_check_command('guidelines-links'),
        'guidelines_links_enabled': True,
        'residue_boundary_command': residue_boundary_command,
        'format_selection_changed_command': format_selection_changed_command,
        'format_selection_full_command': build_policy_tool_command(
            'repo.check.quality.format-selection'
        ),
    }


def _inline_targets(targets: list[str]) -> list[str]:
    if not targets:
        return []
    if policy_text_targets.should_inline_targets(targets):
        return list(targets)
    return []


def _target_file_for_too_large_targets(
    root: Path,
    targets: list[str],
    *,
    label: str,
) -> str | None:
    if not targets or policy_text_targets.should_inline_targets(targets):
        return None
    target_file = write_scoped_targets_file(root, label=label, targets=targets)
    return target_file.as_posix()


def _build_operational_command_context(
    request: '_PolicyStepBuildRequest',
) -> PolicyStepContext:
    package_metadata_policy_command = build_policy_module_command(
        'di_effect_tooling.repo.package.metadata.consistency.sync_policy',
        '--check',
    )
    deptry_command = build_policy_tool_command('repo.check.quality.deptry')
    json_rendering_command = build_policy_tool_command('repo.check.quality.json-rendering')
    changed_scope_guidance_command = build_repo_governance_check_command('changed-scope-guidance')
    agent_harness_trigger_applicability_command = build_repo_governance_check_command(
        'agent-harness-trigger-applicability'
    )
    command_literals_command = build_policy_module_command(
        'di_effect_tooling.repo.policy.checks.cli.command_surfaces.literals',
    )
    tool_stack_drift_command = build_repo_runtime_check_command('tool-stack-drift')
    cross_platform_portability_command = build_repo_portability_check_command(
        'cross-platform',
        '--report-path',
        'var/reports/compliance/cross-platform-portability.json',
    )
    section_governance_command = build_repo_governance_check_command(
        'sections',
        '--atlas-out',
        'var/reports/compliance/section-governance.json',
    )
    context: PolicyStepContext = {
        'package_metadata_policy_command': package_metadata_policy_command,
        'deptry_command': deptry_command,
        'json_rendering_command': json_rendering_command,
        'changed_scope_guidance_command': changed_scope_guidance_command,
        'agent_harness_trigger_applicability_command': (
            agent_harness_trigger_applicability_command
        ),
        'command_literals_command': command_literals_command,
        'tool_stack_drift_command': tool_stack_drift_command,
        'cross_platform_portability_command': cross_platform_portability_command,
        'section_governance_command': section_governance_command,
        'planning_archive_candidate_queue_dry_run_command': (
            build_policy_tool_command(
                'docs.sync.archive-candidate-queue',
                '--no-run-gates',
                '--report-json',
                DOCS_ARTIFACTS.planning_archive_candidate_queue_dry_run_policy_json,
            )
        ),
        'planning_archive_candidate_queue_dry_run_enabled': (
            request.planning_archive_candidate_queue_dry_run_enabled
        ),
        'non_semantic_naming_command': build_repo_governance_check_command('semantic-naming'),
        'semantic_identifier_review_command': build_repo_governance_check_command(
            'identifier-review'
        ),
        'doc_redirect_mapping_duplication_command': build_docs_governance_check_command(
            'redirect-mapping-duplication'
        ),
        'non_semantic_naming_enabled': request.non_semantic_naming_enabled,
        'active_scope_retired_terms_enabled': request.active_scope_retired_terms_enabled,
    }
    context.update(_build_work_tracking_command_context(request))
    _apply_changed_governance_scope_commands(context, request)
    _apply_section_governance_stage(context, request)
    return context
