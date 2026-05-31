"""Baseline step slice for the policy catalog.

Responsibility: Define validation, dependency, CLI, and contract baseline steps.
Usage: Imported by the policy catalog composition layer during step assembly.
Boundary: Contains static step definitions only; no runtime execution logic.
"""

# ============================================================================
# Imports
# ============================================================================

import di_effect_tooling.repo.policy.contracts.quality_advisory as quality_advisory_policy
import di_effect_tooling.repo.policy.model.step_identity.contracts.imports as policy_step_identity_contracts
import di_effect_tooling.repo.policy.model.step_identity.repo.governance as policy_step_identity_governance
import di_effect_tooling.repo.policy.model.step_identity.repo.resources as policy_step_identity_resources
import di_effect_tooling.repo.policy.model.step_identity.repo.text as policy_step_identity_text
import di_effect_tooling.repo.policy.model.step_identity.workflow.cli as policy_step_identity_cli
import di_effect_tooling.repo.policy.model.step_identity.workflow.python as policy_step_identity_python
import di_effect_tooling.repo.policy.model.step_identity.workflow.quality as policy_step_identity_quality
from di_effect_tooling.lint.gate_policy import POLICY_GATE_DEPTRY_MODES
from di_effect_tooling.lint.gate_policy import POLICY_GATE_IMPORT_LINTER_MODES
from di_effect_tooling.lint.gate_policy import QUALITY_INVENTORY_COVERAGE_MODES
from di_effect_tooling.lint.gate_policy import QUALITY_INVENTORY_POLICY_MODES
from di_effect_tooling.lint.gate_policy import QUALITY_STRICT_MODES
from di_effect_tooling.repo.layout.packages import CORE_PACKAGE
from di_effect_tooling.repo.paths.packages import package_module_path
from di_effect_tooling.repo.policy.catalog.model.context import PolicyStep
from di_effect_tooling.repo.policy.catalog.model.context import PolicyStepContext
from di_effect_tooling.repo.policy.catalog.registry.steps import build_policy_module_step
from di_effect_tooling.repo.policy.catalog.registry.steps import build_policy_step
from di_effect_tooling.repo.policy.catalog.registry.steps import build_policy_tool_step
from di_effect_tooling.repo.runtime.commands.assets.resources import build_resources_command
from di_effect_tooling.repo.runtime.commands.checks.control_plane.public import (
    build_control_plane_check_command,
)
from di_effect_tooling.repo.runtime.commands.checks.docs.commands import (
    build_docs_content_check_command,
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

# ============================================================================
# Public API
# ============================================================================


def build_baseline_steps(context: PolicyStepContext) -> list[PolicyStep]:
    """Build the baseline policy step slice from prepared context."""
    package_metadata_policy_command = context['package_metadata_policy_command']
    root = context['root']
    include_cli_checks = context['include_cli_checks']
    cli_smoke_command = context['cli_smoke_command']
    cli_completions_command = context['cli_completions_command']
    portability_imports_command = context['portability_imports_command']
    package_import_contracts_command = context['package_import_contracts_command']
    module_dependency_contracts_command = context['module_dependency_contracts_command']
    residue_boundary_command = context['residue_boundary_command']
    deptry_command = context['deptry_command']
    return [
        build_policy_step(
            'Validate policy registry',
            build_repo_governance_check_command('policy-registry'),
            requires=['policy'],
        ),
        build_policy_step(
            'Check surface migration closure',
            build_repo_governance_check_command('surface-migration-closure'),
            requires=['packages', 'policy'],
        ),
        build_policy_step(
            'Check shared allowlist runtime adoption',
            build_repo_governance_check_command('allowlist-runtime-adoption'),
            requires=['packages'],
        ),
        build_policy_step(
            'Check tooling core authority',
            build_repo_governance_check_command('tooling-core-authority'),
            requires=['packages', 'policy'],
        ),
        build_policy_tool_step(
            'Check entrypoint bootstrap',
            'repo.check.policy.entrypoint-bootstrap',
            requires=['packages'],
        ),
        build_policy_tool_step(
            'Check tool shell surfaces',
            'repo.check.policy.tool-shells',
            requires=['tools', 'policy'],
        ),
        build_policy_step(
            'Check skill activation contracts',
            build_control_plane_check_command('skill-activation'),
        ),
        build_policy_step(
            'Check control-plane transport access',
            build_repo_governance_check_command('control-plane-transport-access'),
            requires=['text'],
        ),
        build_policy_step(
            'Check changed-scope reader access',
            build_repo_governance_check_command('changed-scope-access'),
            requires=['packages', 'policy'],
        ),
        build_policy_tool_step(
            'Check optional requirement groups',
            'repo.requirements.optional-groups',
            '--check',
            requires=['packages', 'pyproject', 'requirements'],
        ),
        build_policy_step(
            'Check package metadata policy tables',
            package_metadata_policy_command,
            requires=['packages', 'docs_ssot'],
        ),
        build_policy_tool_step(
            'Check format selection guide allowlist',
            'docs.sync.format-selection-guide',
            '--check',
            requires=['docs_ssot'],
        ),
        build_policy_tool_step(
            'Check MCP example overlay sync',
            'workspace.mcp.sync-examples',
            '--check',
            requires=['packages', 'cli'],
        ),
        build_policy_tool_step(
            'Check dev requirements',
            'repo.requirements.dev',
            '--check',
            requires=['packages', 'requirements'],
        ),
        build_policy_tool_step(
            'Check tooling lists',
            'repo.tool-stack.sync-lists',
            '--check',
            requires=['packages', 'pyproject'],
        ),
        build_policy_step(
            'Check optional dependency usage',
            build_repo_dependency_check_command('optional-usage'),
            requires=['packages'],
        ),
        build_policy_step(
            'Check optional extras',
            build_repo_dependency_check_command('optional-extras'),
            requires=['packages'],
        ),
        build_policy_tool_step(
            'Check config layout',
            'repo.check.config.layout',
            requires=['config'],
        ),
        build_policy_tool_step(
            'Check CI runtime policy',
            'repo.check.config.ci-runtime-policy',
            requires=['ci_templates', 'config', 'pyproject', 'requirements', 'cli_apps'],
        ),
        build_policy_step(
            'Check pyproject layout',
            build_repo_layout_check_command('package-pyproject'),
            requires=['packages', 'pyproject'],
        ),
        build_policy_step(
            'Check dependency consistency',
            build_repo_dependency_check_command('consistency'),
            requires=['packages', 'pyproject'],
        ),
        build_policy_step(
            'Check dependency floors',
            build_repo_dependency_check_command('floor'),
            requires=['requirements'],
        ),
        build_policy_step(
            'Check lock platform markers',
            build_repo_dependency_check_command('lock-markers'),
            requires=['requirements'],
        ),
        build_policy_tool_step(
            'Check package metadata',
            'repo.package.metadata.sync',
            '--check',
            requires=['packages', 'pyproject'],
        ),
        build_policy_tool_step(
            'Check package root layout',
            'repo.package.layout.root',
            requires=['packages'],
        ),
        build_policy_tool_step(
            'Check package build targets',
            'repo.package.build-targets',
            '--check',
            requires=['packages', 'pyproject'],
        ),
        build_policy_tool_step(
            'Check package deployment contract',
            'repo.package.deployment-contract',
            requires=['packages', 'pyproject', 'docs_ssot'],
        ),
        build_policy_tool_step(
            'Check package metadata access',
            'repo.package.metadata.access',
            requires=['packages'],
        ),
        build_policy_step(
            'Check docs TOML helper usage',
            build_docs_content_check_command('toml-helper-usage'),
            requires=['packages'],
        ),
        build_policy_tool_step(
            'Check text boundary usage',
            'repo.check.boundaries.text',
            requires=['packages', 'tests', 'tools', 'examples'],
            step_id=policy_step_identity_text.STEP_ID_TEXT_BOUNDARY_USAGE,
        ),
        build_policy_tool_step(
            'Check CLI framework',
            'repo.check.cli.framework',
            requires=['cli_apps'],
            step_id=policy_step_identity_cli.STEP_ID_CLI_FRAMEWORK,
        ),
        build_policy_tool_step(
            'Check CLI config wiring',
            'repo.check.cli.config',
            requires=['cli_apps'],
            step_id=policy_step_identity_cli.STEP_ID_CLI_CONFIG_WIRING,
        ),
        *(
            [
                build_policy_step(
                    'Check CLI smoke',
                    cli_smoke_command,
                    requires=['cli_smoke'],
                    step_id=policy_step_identity_cli.STEP_ID_CLI_SMOKE,
                )
            ]
            if include_cli_checks
            else []
        ),
        build_policy_tool_step(
            'Check CLI help contract',
            'repo.check.cli.help-contract',
            requires=['cli_apps'],
            step_id=policy_step_identity_cli.STEP_ID_CLI_HELP_CONTRACT,
        ),
        build_policy_module_step(
            'Check CLI inventory',
            'di_effect_tooling.repo.docs.governance.cli.runbook_inventory_check',
            requires=['cli_inventory', 'docs_ssot'],
            step_id=policy_step_identity_cli.STEP_ID_CLI_INVENTORY,
        ),
        build_policy_module_step(
            'Check quality tooling inventory',
            'di_effect_tooling.repo.quality_tool_inventory.cli.generate',
            '--check',
            requires=['quality_inventory'],
            modes=list(QUALITY_INVENTORY_POLICY_MODES),
            step_id=policy_step_identity_quality.STEP_ID_QUALITY_TOOL_INVENTORY,
        ),
        build_policy_module_step(
            'Check quality tooling inventory coverage',
            'di_effect_tooling.repo.quality_tool_inventory.cli.coverage',
            requires=['quality_inventory'],
            modes=list(QUALITY_INVENTORY_COVERAGE_MODES),
        ),
        build_policy_step(
            'Check governance principle registry',
            build_repo_governance_check_command('principle-registry'),
            requires=['config'],
        ),
        build_policy_step(
            'Check governance principle coverage',
            build_repo_governance_check_command('principle-coverage'),
            requires=['config'],
        ),
        build_policy_tool_step(
            'Audit strict quality profiles',
            'repo.check.quality.strict-audits',
            '--cache',
            requires=['lint_config', 'text'],
            modes=list(QUALITY_STRICT_MODES),
            step_id=policy_step_identity_quality.STEP_ID_QUALITY_STRICT_AUDITS,
        ),
        build_policy_tool_step(
            'Audit advisory quality checks',
            'repo.check.quality.advisory',
            requires=['text'],
            modes=list(quality_advisory_policy.QUALITY_ADVISORY_MODES),
        ),
        build_policy_tool_step(
            'Check IDE settings',
            'workspace.ide.sync',
            '--check',
            '--ide-dir',
            '.config/ide/pycharm',
            requires=[],
        ),
        build_policy_tool_step(
            'Check CLI plugins',
            'doctor.plugins',
            '--check',
            requires=['cli_apps'],
            step_id=policy_step_identity_cli.STEP_ID_CLI_PLUGINS,
        ),
        build_policy_step(
            'Check plugin manifest schema',
            build_resources_command('plugin-manifest-schema'),
            requires=['core'],
            step_id=policy_step_identity_resources.STEP_ID_PLUGIN_MANIFEST_SCHEMA,
        ),
        *(
            [
                build_policy_step(
                    'Check CLI completions',
                    cli_completions_command,
                    requires=['cli_completions'],
                    step_id=policy_step_identity_cli.STEP_ID_CLI_COMPLETIONS,
                )
            ]
            if include_cli_checks
            else []
        ),
        build_policy_step(
            'Check TypeVar imports',
            build_repo_boundary_check_command(
                'typevars',
                str(package_module_path(CORE_PACKAGE, root)),
            ),
            requires=['core'],
        ),
        build_policy_step(
            'Check portability imports',
            portability_imports_command,
            requires=['packages'],
            step_id=policy_step_identity_contracts.STEP_ID_IMPORTS_PORTABILITY,
        ),
        build_policy_step(
            'Check residue boundary',
            residue_boundary_command,
            requires=['text'],
            step_id=policy_step_identity_governance.STEP_ID_RESIDUE_BOUNDARY,
        ),
        build_policy_step(
            'Check work-tracking convergence residue',
            build_repo_governance_check_command('work-tracking-convergence'),
            requires=[],
        ),
        build_policy_step(
            'Check require_callable usage',
            build_repo_boundary_check_command('require-callable'),
            requires=['packages'],
        ),
        build_policy_step(
            'Check python portability public exports',
            build_repo_portability_check_command('public-api'),
            requires=['packages'],
        ),
        build_policy_step(
            'Check python portability module boundary',
            build_repo_portability_check_command('module-boundary'),
            requires=['packages', 'config'],
        ),
        build_policy_step(
            'Check python portability authority',
            build_repo_portability_check_command('capability-authority'),
            requires=['packages', 'tools', 'examples'],
            step_id=policy_step_identity_python.STEP_ID_PYTHON_PORTABILITY_AUTHORITY,
        ),
        build_policy_step(
            'Check assembly dependency contracts',
            build_repo_dependency_check_command('assembly-contracts'),
            requires=['packages'],
        ),
        *(
            [
                build_policy_step(
                    'Check package import contracts',
                    package_import_contracts_command,
                    requires=['packages', 'config'],
                    step_id=policy_step_identity_contracts.STEP_ID_PACKAGE_IMPORT_CONTRACTS,
                )
            ]
            if package_import_contracts_command
            else []
        ),
        build_policy_step(
            'Check module dependency contracts',
            module_dependency_contracts_command,
            requires=['packages', 'config'],
            step_id=policy_step_identity_contracts.STEP_ID_MODULE_DEPENDENCY_CONTRACTS,
        ),
        build_policy_step(
            'Check import boundary contracts',
            build_repo_boundary_check_command('import-contracts'),
            requires=['packages', 'tests', 'examples', 'tools', 'config'],
            step_id=policy_step_identity_contracts.STEP_ID_IMPORT_BOUNDARY_CONTRACTS,
        ),
        build_policy_tool_step(
            'Check import linter',
            'repo.check.quality.import-linter',
            requires=['packages'],
            modes=list(POLICY_GATE_IMPORT_LINTER_MODES),
        ),
        build_policy_step(
            'Check deptry dependency hygiene',
            deptry_command,
            requires=['packages', 'pyproject', 'config'],
            modes=list(POLICY_GATE_DEPTRY_MODES),
            step_id=policy_step_identity_quality.STEP_ID_QUALITY_DEPTRY,
        ),
    ]
