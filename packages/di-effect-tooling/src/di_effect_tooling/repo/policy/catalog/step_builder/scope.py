"""Private scope-application helpers for the policy step-builder API.

Responsibility: narrow policy commands to changed files and apply governed execution stages.
Usage: import from the private policy step-builder context module.
Boundary: scope mutation only; no command construction or step assembly.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import TYPE_CHECKING

import di_effect_tooling.repo.policy.model.constants as policy_constants
import di_effect_tooling.repo.policy.model.modes as policy_modes
import di_effect_tooling.repo.policy.scope.targets as policy_targets
import di_effect_tooling.repo.policy.scope.text_targets as policy_text_targets
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.repo.policy.catalog.model.context import PolicyStepContext
from di_effect_tooling.repo.python.target_files import write_scoped_targets_file

from .commands import _append_changed_scope
from .commands import _extend_inline_targets
from .commands import _extend_scoped_targets

# ============================================================================
# Type Checking
# ============================================================================

if TYPE_CHECKING:
    from .request import _PolicyStepBuildRequest

# ============================================================================
# Private Helpers
# ============================================================================


def _apply_changed_file_target_scopes(
    context: PolicyStepContext,
    request: '_PolicyStepBuildRequest',
) -> None:
    if not request.changed_only or request.changed_files is None:
        return

    changed_files = request.changed_files
    root = request.root
    _extend_inline_targets(
        context['command_module_surfaces_command'],
        changed_files,
        too_long_message=(
            'Command module surface targets too long for inline args; '
            'scanning default governed surfaces.'
        ),
        label='doc-modules',
        root=root,
    )
    _extend_scoped_targets(
        context['doc_registry_sync_command'],
        policy_targets._collect_doc_registry_sync_targets(changed_files),
        full_scan_required=policy_targets._requires_full_doc_registry_sync_scan(changed_files),
        too_long_message='Doc registry sync targets too long for inline args; scanning full tree.',
        label='doc-registry-sync',
        root=root,
    )
    _extend_scoped_targets(
        context['portability_imports_command'],
        policy_targets._collect_portability_import_targets(root, changed_files),
        full_scan_required=policy_targets._requires_full_portability_import_scan(changed_files),
        too_long_message='Portability import targets too long for inline args; scanning full tree.',
        label='portability-imports',
        root=root,
    )
    _extend_scoped_targets(
        context['package_import_contracts_command'],
        policy_targets._collect_package_import_contract_targets(root, changed_files),
        full_scan_required=policy_targets._requires_full_package_import_contracts_scan(
            changed_files
        ),
        too_long_message=(
            'Package import contract targets too long for inline args; scanning full tree.'
        ),
        label='package-import-contracts',
        root=root,
    )
    _extend_scoped_targets(
        context['module_dependency_contracts_command'],
        policy_targets.collect_module_dependency_contract_targets(root, changed_files),
        full_scan_required=policy_targets._requires_full_module_dependency_contracts_scan(
            changed_files
        ),
        too_long_message=(
            'Module dependency contract targets too long for inline args; scanning full tree.'
        ),
        label='module-dependency-contracts',
        root=root,
    )
    _extend_scoped_targets(
        context['execution_surface_private_access_command'],
        policy_targets._collect_execution_surface_private_access_targets(root, changed_files),
        full_scan_required=policy_targets._requires_full_execution_surface_private_access_scan(
            changed_files
        ),
        too_long_message='Script private-access targets too long for inline args; scanning full tree.',
        label='execution-surface-private-access',
        root=root,
    )
    _extend_scoped_targets(
        context['resource_uris_command'],
        policy_targets._collect_resource_uri_targets(root, changed_files),
        full_scan_required=policy_targets._requires_full_resource_uri_scan(changed_files),
        too_long_message='Resource URI targets too long for inline args; scanning full tree.',
        label='resource-uris',
        root=root,
    )
    _extend_inline_targets(
        context['bom_command'],
        policy_text_targets.collect_bom_targets(root, changed_files),
        too_long_message='BOM targets too long for inline args; scanning full tree.',
        label='bom',
        root=root,
    )
    _extend_inline_targets(
        context['audit_process_lifecycle_command'],
        policy_targets._collect_process_lifecycle_targets(root, changed_files),
        too_long_message='Process lifecycle targets too long for inline args; scanning full tree.',
        label='process-lifecycle',
        root=root,
    )
    guidelines_link_targets = policy_text_targets.collect_guidelines_link_targets(
        root,
        context['target_files'],
    )
    context['guidelines_links_enabled'] = bool(guidelines_link_targets)
    _extend_inline_targets(
        context['guidelines_links_command'],
        guidelines_link_targets,
        too_long_message='Guidelines link targets too long for inline args; scanning full tree.',
        label='guidelines-links',
        root=root,
    )


def _append_changed_scope_many(
    commands: list[list[str]],
    *,
    base: str | None,
    head: str | None,
) -> None:
    for command in commands:
        _append_changed_scope(command, base=base, head=head)


def _apply_changed_governance_scope_commands(
    context: PolicyStepContext,
    request: '_PolicyStepBuildRequest',
) -> None:
    if not request.changed_only:
        return

    _append_changed_scope_many(
        [
            context['deptry_command'],
            context['package_metadata_policy_command'],
            context['json_rendering_command'],
            context['changed_scope_guidance_command'],
            context['agent_harness_trigger_applicability_command'],
            context['command_literals_command'],
            context['tool_stack_drift_command'],
            context['cross_platform_portability_command'],
        ],
        base=request.base,
        head=request.head,
    )
    if request.changed_files:
        inline_targets = list(dict.fromkeys(request.changed_files))
        explicit_target_commands = [
            context['non_semantic_naming_command'],
            context['semantic_identifier_review_command'],
            context['doc_redirect_mapping_duplication_command'],
            context['package_metadata_policy_command'],
            context['json_rendering_command'],
            context['changed_scope_guidance_command'],
            context['agent_harness_trigger_applicability_command'],
            context['tool_stack_drift_command'],
            context['cross_platform_portability_command'],
        ]
        if policy_text_targets.should_inline_targets(inline_targets):
            for command in explicit_target_commands:
                command.extend(inline_targets)
            return

        target_file = write_scoped_targets_file(
            request.root,
            label='changed-governance',
            targets=inline_targets,
        )
        for command in explicit_target_commands:
            command.extend(['--targets-file', target_file.as_posix()])
        emit_line(
            'Changed target list too long for inline scope args; '
            f'wrote scoped target file {target_file.as_posix()}.'
        )
        return

    _append_changed_scope_many(
        [
            context['non_semantic_naming_command'],
            context['semantic_identifier_review_command'],
            context['doc_redirect_mapping_duplication_command'],
        ],
        base=request.base,
        head=request.head,
    )


def _apply_section_governance_stage(
    context: PolicyStepContext,
    request: '_PolicyStepBuildRequest',
) -> None:
    section_governance_stage = policy_modes._resolve_section_governance_stage(request.policy_mode)
    section_governance_command = context['section_governance_command']
    if section_governance_stage == policy_constants.SECTION_GOVERNANCE_STAGE_WARN:
        section_governance_command.append('--warn-only')
        return
    if section_governance_stage == policy_constants.SECTION_GOVERNANCE_STAGE_CHANGED:
        _append_changed_scope(section_governance_command, base=request.base, head=request.head)
        return
    if (
        section_governance_stage == policy_constants.SECTION_GOVERNANCE_STAGE_FULL
        and policy_constants.SECTION_GOVERNANCE_TREND_BASELINE
    ):
        trend_baseline = str(policy_constants.SECTION_GOVERNANCE_TREND_BASELINE)
        section_governance_command.extend(
            [
                '--trend-baseline',
                trend_baseline,
                '--fail-on-regression',
            ]
        )
