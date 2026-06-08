"""Governance step slice for the policy catalog.

Responsibility: Define repo, security, spec, work-tracking, and resource steps.
Usage: Imported by the policy catalog composition layer during step assembly.
Boundary: Contains static step definitions only; no runtime execution logic.
"""

# ============================================================================
# Imports
# ============================================================================

import di_effect_tooling.repo.policy.model.constants as policy_constants
import di_effect_tooling.repo.policy.model.step_identity.contracts.imports as policy_step_identity_contracts
import di_effect_tooling.repo.policy.model.step_identity.repo.artifacts as policy_step_identity_artifacts
import di_effect_tooling.repo.policy.model.step_identity.repo.governance as policy_step_identity_governance
import di_effect_tooling.repo.policy.model.step_identity.repo.layout as policy_step_identity_layout
import di_effect_tooling.repo.policy.model.step_identity.repo.openspec as policy_step_identity_openspec
import di_effect_tooling.repo.policy.model.step_identity.repo.text as policy_step_identity_text
import di_effect_tooling.repo.policy.model.step_identity.workflow.docs as policy_step_identity_docs
import di_effect_tooling.repo.policy.model.step_identity.workflow.quality as policy_step_identity_quality
from di_effect_tooling.lint.gate_policy import POLICY_GATE_BANDIT_MODES
from di_effect_tooling.lint.gate_policy import POLICY_GATE_PIP_AUDIT_MODES
from di_effect_tooling.repo.policy.catalog.model.context import PolicyStep
from di_effect_tooling.repo.policy.catalog.model.context import PolicyStepContext
from di_effect_tooling.repo.policy.catalog.registry.steps import build_policy_module_step
from di_effect_tooling.repo.policy.catalog.registry.steps import build_policy_step
from di_effect_tooling.repo.policy.catalog.registry.steps import build_policy_tool_step
from di_effect_tooling.repo.runtime.commands.checks.control_plane.public import (
    build_control_plane_check_command,
)
from di_effect_tooling.repo.runtime.commands.checks.docs.commands import (
    build_docs_governance_check_command,
)
from di_effect_tooling.repo.runtime.commands.checks.docs.commands import build_docs_tool_command
from di_effect_tooling.repo.runtime.commands.checks.governance.repo import (
    build_repo_governance_check_command,
)
from di_effect_tooling.repo.runtime.commands.checks.repo.layout import (
    build_repo_layout_check_command,
)
from di_effect_tooling.repo.runtime.commands.checks.repo.runtime import (
    build_repo_runtime_check_command,
)

from .governance_operations import _build_governance_operations_steps

# ============================================================================
# Types and Constants
# ============================================================================

_CONVERGENCE_VOLUME_BUDGET_ARGS = (
    '--max-net-lines',
    '222237',
    '--max-changed-files',
    '9801',
    '--max-owner-net-lines',
    '219572',
)
_CONVERGENCE_SHAPE_BUDGET_ARGS = ('--strict',)

# ============================================================================
# Public API
# ============================================================================


def build_governance_steps(context: PolicyStepContext) -> list[PolicyStep]:
    """Build the governance policy step slice from prepared context."""
    docs_root_value = context['docs_root_value']
    doc_naming_targets = context['doc_naming_targets']
    ssot_scan_targets = context['ssot_scan_targets']
    markdown_targets_for_checks = context['markdown_targets_for_checks']
    doc_naming_targets_file = context.get('docs_targets_file')
    markdown_targets_file = context.get('markdown_targets_file')
    ssot_scan_targets_file = context.get('ssot_scan_targets_file')
    command_module_surfaces_command = context['command_module_surfaces_command']
    bom_command = context['bom_command']
    doc_registry_sync_command = context['doc_registry_sync_command']
    audit_process_lifecycle_command = context['audit_process_lifecycle_command']
    audit_process_lifecycle_enabled = context['audit_process_lifecycle_enabled']
    format_selection_changed_command = context['format_selection_changed_command']
    format_selection_full_command = context['format_selection_full_command']
    governed_python_command = context['governed_python_command']
    python_blank_lines_command = context['python_blank_lines_command']
    githook_layout_command = context['githook_layout_command']
    module_layout_command = context['module_layout_command']
    module_layout_env = context['module_layout_env']
    package_init_boundaries_command = context['package_init_boundaries_command']
    visibility_command = context['visibility_command']
    private_symbol_access_command = context['private_symbol_access_command']
    section_governance_command = context['section_governance_command']
    tool_stack_drift_command = context['tool_stack_drift_command']
    json_rendering_command = context['json_rendering_command']
    changed_scope_guidance_command = context['changed_scope_guidance_command']
    agent_harness_trigger_applicability_command = context[
        'agent_harness_trigger_applicability_command'
    ]
    command_literals_command = context['command_literals_command']
    execution_surface_private_access_command = context['execution_surface_private_access_command']
    return [
        build_policy_step(
            'Check BOM markers and line endings',
            bom_command,
            requires=['text'],
            step_id=policy_step_identity_text.STEP_ID_BOM_MARKERS,
        ),
        build_policy_module_step(
            'Check Repo ontology compiled view',
            'di_effect_tooling.repo.repo_ontology.cli.generate',
            '--check',
            requires=['docs', 'config', 'packages'],
        ),
        build_policy_step(
            'Check doc registry sync',
            doc_registry_sync_command,
            requires=['docs'],
            step_id=policy_step_identity_docs.STEP_ID_DOCS_REGISTRY_SYNC,
        ),
        build_policy_tool_step(
            'Check DocOS artifacts',
            'docs.artifacts.control',
            '--check',
            requires=['docs', 'config', 'packages'],
        ),
        build_policy_step(
            'Check doc naming',
            _with_targets_file(
                build_docs_governance_check_command(
                    'naming',
                    '--root',
                    docs_root_value,
                    *doc_naming_targets,
                ),
                doc_naming_targets_file,
            ),
            requires=['docs_md', 'doc_naming_policy'],
        ),
        build_policy_step(
            'Check doc filename casing',
            _with_targets_file(
                build_docs_governance_check_command(
                    'filename-casing',
                    *markdown_targets_for_checks,
                ),
                markdown_targets_file,
            ),
            requires=['markdown', 'doc_naming_policy'],
        ),
        build_policy_step(
            'Check doc path guidance',
            context['doc_path_guidance_command'],
            requires=['markdown'],
        ),
        build_policy_step(
            'Check doc module commands',
            command_module_surfaces_command,
        ),
        build_policy_step(
            'Check doc placeholders',
            _with_targets_file(
                build_docs_tool_command(
                    'placeholders',
                    '--root',
                    docs_root_value,
                    *ssot_scan_targets,
                ),
                ssot_scan_targets_file,
            ),
            requires=['docs_ssot_md'],
        ),
        build_policy_tool_step(
            'Check root artifacts',
            'repo.check.artifacts.root',
        ),
        build_policy_step(
            'Check repo root layout',
            build_repo_layout_check_command('repo-root'),
        ),
        build_policy_step(
            'Check githook layout',
            githook_layout_command,
        ),
        build_policy_step(
            'Check root pyproject contract',
            build_repo_layout_check_command('root-pyproject'),
            requires=['pyproject'],
        ),
        build_policy_module_step(
            'Check OpenSpec artifact path contract',
            'di_effect_tooling.repo.openspec_spec.cli.checks.artifact_paths',
            requires=['markdown', 'ci_templates'],
            step_id=policy_step_identity_openspec.STEP_ID_OPENSPEC_ARTIFACT_PATHS,
        ),
        build_policy_step(
            'Check agent backend contract',
            build_control_plane_check_command('backend'),
            requires=['markdown'],
        ),
        build_policy_step(
            'Check agent guide contract',
            build_control_plane_check_command('guide'),
            requires=['markdown', 'config'],
        ),
        build_policy_step(
            'Check AI signature residue',
            build_repo_governance_check_command('ai-signature-residue'),
            requires=['text'],
            step_id=policy_step_identity_governance.STEP_ID_AI_SIGNATURE_RESIDUE,
        ),
        build_policy_tool_step(
            'Check MCP render contract',
            'repo.check.mcp.render',
            requires=['mcp', 'config'],
        ),
        build_policy_tool_step(
            'Check MCP/service invocation evidence',
            'repo.check.mcp.service-evidence',
            '--refresh',
        ),
        build_policy_step(
            'Check policy SSOT guard',
            build_repo_governance_check_command('policy-ssot'),
            requires=['packages', 'config'],
        ),
        build_policy_step(
            'Check action profile contracts',
            build_repo_governance_check_command('action-profile-contracts'),
            requires=['config'],
        ),
        build_policy_step('Check tool-stack drift', tool_stack_drift_command, requires=['text']),
        build_policy_step('Check section governance', section_governance_command),
        build_policy_tool_step(
            'Check branch promotion policy',
            'repo.branch.promotion-policy',
        ),
        build_policy_tool_step(
            'Check GitLab branch governance contract',
            'repo.branch.gitlab-governance',
        ),
        build_policy_step(
            'Check format selection (changed, blocking)',
            format_selection_changed_command,
            requires=['text'],
            modes=[policy_constants.POLICY_MODE_FAST, policy_constants.POLICY_MODE_LOCAL],
        ),
        build_policy_step(
            'Check format selection (full, blocking)',
            format_selection_full_command,
            requires=['text'],
            modes=[policy_constants.POLICY_MODE_FULL, policy_constants.POLICY_MODE_SCHEDULED],
        ),
        build_policy_tool_step(
            'Check format template schema',
            'repo.check.quality.format-template-schema',
            requires=['text'],
        ),
        build_policy_step(
            'Check var layout',
            build_repo_layout_check_command('var'),
        ),
        build_policy_step(
            'Check tools state',
            build_repo_runtime_check_command('tools-state'),
            requires=['tools', 'config'],
        ),
        build_policy_step(
            'Check test layout',
            build_repo_layout_check_command('tests'),
            requires=['tests'],
        ),
        build_policy_step(
            'Check governed Python coverage',
            governed_python_command,
            requires=['python'],
        ),
        build_policy_step(
            'Check Python blank-line layout',
            python_blank_lines_command,
            requires=['python'],
        ),
        build_policy_step(
            'Check module layout',
            module_layout_command,
            requires=['python'],
            env=module_layout_env,
            step_id=policy_step_identity_layout.STEP_ID_MODULE_LAYOUT,
        ),
        build_policy_step(
            'Check package init boundaries',
            package_init_boundaries_command,
            requires=['packages', 'tests', 'tools'],
        ),
        build_policy_tool_step(
            'Check package data layout',
            'repo.package.layout.pkgdata',
            requires=['packages'],
        ),
        build_policy_step(
            'Check private import boundaries',
            visibility_command,
            requires=['packages'],
            step_id=policy_step_identity_contracts.STEP_ID_PRIVATE_IMPORT_BOUNDARY,
        ),
        build_policy_step(
            'Check private symbol access',
            private_symbol_access_command,
            requires=['packages'],
            step_id=policy_step_identity_contracts.STEP_ID_PRIVATE_SYMBOL_ACCESS,
        ),
        build_policy_tool_step(
            'Check non-canonical artifact paths',
            'repo.check.artifacts.noncanonical',
            requires=['markdown'],
            step_id=policy_step_identity_artifacts.STEP_ID_ARTIFACT_PATHS_NONCANONICAL,
        ),
        build_policy_step(
            'Check JSON rendering',
            json_rendering_command,
            requires=['python'],
            step_id=policy_step_identity_quality.STEP_ID_QUALITY_JSON_RENDERING,
        ),
        build_policy_step(
            'Check agent directives',
            build_repo_governance_check_command('agent-directives'),
            requires=['docs', 'text', 'packages'],
            step_id=policy_step_identity_governance.STEP_ID_AGENT_DIRECTIVES,
        ),
        build_policy_step(
            'Check public API registry',
            build_repo_governance_check_command('public-api-registry'),
            requires=['packages', 'config'],
        ),
        build_policy_step(
            'Check exception budget',
            build_repo_governance_check_command('exception-budget'),
            requires=['config'],
        ),
        build_policy_step(
            'Check changed-scope guidance',
            changed_scope_guidance_command,
            requires=['text'],
        ),
        build_policy_step(
            'Check agent harness trigger applicability',
            agent_harness_trigger_applicability_command,
            requires=['text'],
        ),
        build_policy_step(
            'Check command literals',
            command_literals_command,
            requires=['text'],
            step_id=policy_step_identity_governance.STEP_ID_COMMAND_LITERALS,
        ),
        build_policy_tool_step(
            'Check path-glob selector policy',
            'repo.check.paths.glob-selectors',
            requires=['packages'],
        ),
        build_policy_tool_step(
            'Check path-resolution wrappers',
            'repo.check.paths.resolution-wrappers',
            requires=['packages'],
        ),
        build_policy_tool_step(
            'Check generic private slabs',
            'repo.check.boundaries.generic-private-slabs',
            requires=['python'],
            step_id=policy_step_identity_governance.STEP_ID_GENERIC_PRIVATE_SLABS,
        ),
        build_policy_tool_step(
            'Check convergence volume',
            'repo.check.governance.convergence-volume',
            *_CONVERGENCE_VOLUME_BUDGET_ARGS,
            requires=['python'],
        ),
        build_policy_tool_step(
            'Check convergence shape',
            'repo.check.governance.convergence-shape',
            *_CONVERGENCE_SHAPE_BUDGET_ARGS,
            requires=['python'],
            step_id=policy_step_identity_governance.STEP_ID_CONVERGENCE_SHAPE,
        ),
        build_policy_tool_step(
            'Check artifact path defaults',
            'repo.check.artifacts.defaults',
            requires=['packages'],
        ),
        build_policy_step(
            'Check execution-surface private-access',
            execution_surface_private_access_command,
            requires=['packages'],
        ),
        build_policy_step(
            'Check public/private alias boundary',
            build_repo_governance_check_command('public-private-alias-boundary'),
            requires=['python'],
            step_id=policy_step_identity_governance.STEP_ID_PUBLIC_PRIVATE_ALIAS_BOUNDARY,
        ),
        build_policy_tool_step(
            'Check tracked backup/residual artifacts',
            'repo.check.artifacts.backup-residue',
            requires=['text'],
        ),
        build_policy_tool_step(
            'Check Bandit security',
            'repo.check.quality.bandit',
            requires=['packages'],
            modes=list(POLICY_GATE_BANDIT_MODES),
        ),
        build_policy_tool_step(
            'Check pip-audit security',
            'repo.check.quality.pip-audit',
            requires=['requirements', 'pyproject'],
            modes=list(POLICY_GATE_PIP_AUDIT_MODES),
        ),
        build_policy_step(
            'Check Temporal runtime governance',
            build_repo_runtime_check_command('temporal.governance'),
            requires=['text'],
        ),
        build_policy_step(
            'Check Temporal domain boundaries',
            build_repo_runtime_check_command('temporal.domain-boundaries'),
            requires=['text'],
        ),
        *(
            [
                build_policy_step(
                    'Audit process lifecycle governance',
                    audit_process_lifecycle_command,
                    requires=['text'],
                )
            ]
            if audit_process_lifecycle_enabled
            else []
        ),
        build_policy_module_step(
            'Check spec deltas',
            'di_effect_tooling.repo.openspec_spec.cli.checks.spec_deltas',
        ),
        build_policy_module_step(
            'Check OpenSpec live spec diff',
            'di_effect_tooling.repo.openspec_spec.cli.checks.live_spec_diff',
        ),
        build_policy_module_step(
            'Check OpenSpec spec topology',
            'di_effect_tooling.repo.openspec_spec.cli.checks.spec_topology',
        ),
        build_policy_module_step(
            'Check OpenSpec taxonomy overview',
            'di_effect_tooling.repo.openspec_spec.cli.taxonomy.check',
            requires=['openspec_taxonomy'],
        ),
        build_policy_module_step(
            'Generate OpenSpec routing signals',
            'di_effect_tooling.repo.openspec_spec.cli.routing.signals',
        ),
        build_policy_module_step(
            'Check OpenSpec change completeness',
            'di_effect_tooling.repo.openspec_spec.cli.checks.change_completeness',
        ),
        *_build_governance_operations_steps(context),
    ]


# ============================================================================
# Private Helpers
# ============================================================================


def _with_targets_file(command: list[str], targets_file: object | None) -> list[str]:
    if not targets_file:
        return command
    return [*command, '--targets-file', str(targets_file)]
