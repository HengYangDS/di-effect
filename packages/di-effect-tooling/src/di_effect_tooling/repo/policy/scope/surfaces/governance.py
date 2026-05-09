"""Governance-related policy scope surfaces.

Responsibility: declare repo-relative surface paths for documentation, governance, and workspace configuration scope.
Usage: import from scope change-flag and target-selection helpers.
Boundary: path contracts only; no filesystem inspection or command execution.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.repo.runtime.surface_registry.catalog import COMMAND_PLANE_SOURCE_PATHS
from di_effect_tooling.repo.runtime.surface_registry.projection import surface_module_source_path

# ============================================================================
# Types and Constants
# ============================================================================

OPENSPEC_TAXONOMY_SCOPE_PATHS = frozenset(
    {
        '.config/tooling/repo/openspec_dynamic_facets.toml',
        'openspec/specs/README.md',
        'openspec/specs/families.toml',
        'packages/di-effect-tooling/src/di_effect_tooling/docs/runtime/mdformat.py',
        'packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_spec/sources/capability_profiles',
        'packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_spec/sources/dynamic_facets',
        'packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_spec/sources/taxonomy',
        'packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_spec/validation/checks',
        surface_module_source_path('di_effect_tooling.repo.openspec_spec.cli.taxonomy.check'),
        surface_module_source_path('di_effect_tooling.repo.openspec_spec.cli.taxonomy.sync'),
    }
)
QUALITY_INVENTORY_EXACT_PATHS = frozenset(
    {
        '.pre-commit-config.yaml',
        'justfile',
        '.config/tooling/repo/lint_gates.toml',
        '.config/tooling/repo/tool_stack_registry.toml',
        '.config/tooling/repo/tool_stack_registry.toml.meta.toml',
        'packages/di-effect-tooling/src/di_effect_tooling/repo/tool_stack/catalog.py',
        surface_module_source_path('di_effect_tooling.repo.runtime.checks.cli.tool_stack_drift'),
        *COMMAND_PLANE_SOURCE_PATHS,
    }
)
GOVERNANCE_REPORTING_SCOPE_TARGETS = frozenset(
    {
        '.config/tooling/repo/config_layout.toml',
        '.config/tooling/repo/governance_reporting.toml',
        'packages/di-effect-tooling/src/di_effect_tooling/repo/config/layout_policy.py',
        'packages/di-effect-tooling/src/di_effect_tooling/repo/docs/governance/cli/runbook_inventory.py',
        'packages/di-effect-tooling/src/di_effect_tooling/repo/docs/governance/cli/runbook_inventory_check.py',
        'packages/di-effect-tooling/src/di_effect_tooling/repo/quality_tool_inventory/cli/coverage.py',
        'packages/di-effect-tooling/src/di_effect_tooling/repo/quality_tool_inventory/cli/generate.py',
        'packages/di-effect-tooling/src/di_effect_tooling/repo/section_governance',
        'packages/di-effect-tooling/src/di_effect_tooling/repo/tool_stack/catalog.py',
        surface_module_source_path('di_effect_tooling.repo.section_governance.cli.sections'),
        surface_module_source_path('di_effect_tooling.repo.runtime.checks.cli.tool_stack_drift'),
    }
)
DOC_NAMING_POLICY_SCOPE_TARGETS = frozenset(
    {
        '.config/tooling/repo/doc_naming.toml',
        'packages/di-effect-tooling/src/di_effect_tooling/docs/checks',
        'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/cli/run.py',
        'packages/di-effect-tooling/src/di_effect_tooling/repo/docs/governance/naming',
        surface_module_source_path('di_effect_tooling.docs.checks.commands.governance'),
        'packages/di-effect-tooling/src/di_effect_tooling/docs/governance/naming',
    }
)
IDE_CONFIG_SCOPE_PATHS = frozenset(
    {surface_module_source_path('di_effect_tooling.repo.workspace.ide.control')}
)
CONFIG_SCOPE_PATHS = frozenset(
    {
        surface_module_source_path('di_effect_tooling.repo.config.layout_policy'),
        surface_module_source_path('di_effect_tooling.repo.config.layout_runtime.scope'),
    }
)
HOSTED_CI_SCOPE_PATHS = frozenset(
    {
        surface_module_source_path('di_effect_tooling.repo.ci.gitlab_validation'),
        surface_module_source_path('di_effect_tooling.repo.ci.pipeline.control'),
        surface_module_source_path('di_effect_tooling.repo.ci.quality.cli.advisory'),
        surface_module_source_path('di_effect_tooling.repo.ci.template_policy'),
    }
)
HANDOFF_SCOPE_PATHS = frozenset(
    {
        surface_module_source_path(
            'di_effect_tooling.repo.control_plane.checks.runtime.handoff_recovery'
        ),
    }
)
DOC_REGISTRY_SYNC_FULL_SCAN_PATHS = frozenset(
    {
        'docs/_meta/registry.toml',
        'docs/_meta/taxonomy.toml',
        'docs/_meta/redirects.toml',
        'packages/di-effect-tooling/src/di_effect_tooling/docs/docos/control_plane.py',
        'packages/di-effect-tooling/src/di_effect_tooling/docs/runtime/mdformat.py',
        'packages/di-effect-tooling/src/di_effect_tooling/docs/runtime/paths.py',
        surface_module_source_path('di_effect_tooling.docs.docos.registry.cli.sync'),
    }
)
