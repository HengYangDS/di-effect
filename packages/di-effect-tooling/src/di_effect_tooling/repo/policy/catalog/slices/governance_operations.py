"""Operational governance step slice helpers.

Responsibility: build work-tracking, naming, recovery, compatibility, and resource governance steps.
Usage: imported from the governance catalog slice when assembling operational follow-up checks.
Boundary: static step definitions only; no runtime execution logic.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import List

import di_effect_tooling.repo.policy.model.constants as policy_constants
import di_effect_tooling.repo.policy.model.step_identity.repo.governance as policy_step_identity_governance
from di_effect_tooling.repo.policy.catalog.model.context import PolicyStep
from di_effect_tooling.repo.policy.catalog.model.context import PolicyStepContext
from di_effect_tooling.repo.policy.catalog.registry.steps import build_policy_step
from di_effect_tooling.repo.policy.catalog.registry.steps import build_policy_tool_step
from di_effect_tooling.repo.runtime.commands.assets.resources import build_resources_command
from di_effect_tooling.repo.runtime.commands.checks.control_plane.public import (
    build_control_plane_check_command,
)
from di_effect_tooling.repo.runtime.commands.checks.governance.repo import (
    build_repo_governance_check_command,
)
from di_effect_tooling.repo.runtime.commands.checks.repo.worktree import (
    build_repo_worktree_check_command,
)

# ============================================================================
# Private Helpers
# ============================================================================


def _build_governance_operations_steps(context: PolicyStepContext) -> List[PolicyStep]:
    work_tracking_control_plane_lock_command = context['work_tracking_control_plane_lock_command']
    work_tracking_provider_contract_command = context['work_tracking_provider_contract_command']
    work_tracking_task_closeout_audit_command = context['work_tracking_task_closeout_audit_command']
    non_semantic_naming_command = context['non_semantic_naming_command']
    semantic_identifier_review_command = context['semantic_identifier_review_command']
    doc_redirect_mapping_duplication_command = context['doc_redirect_mapping_duplication_command']
    non_semantic_naming_enabled = context['non_semantic_naming_enabled']
    active_scope_retired_terms_enabled = context['active_scope_retired_terms_enabled']
    cross_platform_portability_command = context['cross_platform_portability_command']
    guidelines_links_command = context['guidelines_links_command']
    guidelines_links_enabled = context['guidelines_links_enabled']
    resource_uris_command = context['resource_uris_command']
    return [
        build_policy_step(
            'Check work-tracking control-plane lock',
            work_tracking_control_plane_lock_command,
        ),
        build_policy_step(
            'Check work-tracking provider contract',
            work_tracking_provider_contract_command,
        ),
        build_policy_step(
            'Check primary worktree branch',
            build_repo_worktree_check_command('primary-branch'),
        ),
        build_policy_step(
            'Check worktree single-writer isolation',
            build_repo_worktree_check_command('single-writer'),
        ),
        build_policy_step(
            'Audit work-tracking task-closeout backlog',
            work_tracking_task_closeout_audit_command,
            modes=[policy_constants.POLICY_MODE_SCHEDULED],
        ),
        *(
            [
                build_policy_step(
                    'Check semantic naming',
                    non_semantic_naming_command,
                    requires=['text'],
                ),
                build_policy_step(
                    'Check semantic identifier review',
                    semantic_identifier_review_command,
                    requires=['text'],
                    step_id=policy_step_identity_governance.STEP_ID_SEMANTIC_IDENTIFIER_REVIEW,
                ),
                build_policy_step(
                    'Check doc redirect mapping duplication',
                    doc_redirect_mapping_duplication_command,
                    requires=['text'],
                ),
            ]
            if non_semantic_naming_enabled
            else []
        ),
        *(
            [
                build_policy_step(
                    'Check active-scope retired terms',
                    build_repo_governance_check_command('retired-terms'),
                )
            ]
            if active_scope_retired_terms_enabled
            else []
        ),
        *(
            [
                build_policy_step(
                    'Run planning/02 archive queue dry-run',
                    context['planning_archive_candidate_queue_dry_run_command'],
                )
            ]
            if context['planning_archive_candidate_queue_dry_run_enabled']
            else []
        ),
        build_policy_step(
            'Check agentic workflow summary contract',
            build_control_plane_check_command('workflow-summary'),
        ),
        build_policy_step(
            'Check handoff recovery contract',
            build_control_plane_check_command('handoff-recovery'),
            requires=['handoff'],
        ),
        build_policy_step(
            'Check cross-platform portability',
            cross_platform_portability_command,
            requires=['text'],
        ),
        *(
            [
                build_policy_step(
                    'Check guidelines links',
                    guidelines_links_command,
                    requires=['markdown'],
                )
            ]
            if guidelines_links_enabled
            else []
        ),
        build_policy_tool_step(
            'Check resource registry',
            'repo.check.resources.registry',
            '--check',
            requires=['resources'],
        ),
        build_policy_step(
            'Check resource schema',
            build_resources_command('schema'),
            requires=['resources'],
        ),
        build_policy_step(
            'Check resource URIs',
            resource_uris_command,
            requires=['resources', 'text'],
        ),
        build_policy_step(
            'Check resource locations',
            build_resources_command('locations'),
            requires=['resources', 'text'],
        ),
    ]
