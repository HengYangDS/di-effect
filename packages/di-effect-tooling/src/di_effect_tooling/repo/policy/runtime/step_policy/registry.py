"""Repo-policy runtime step policy registry.

Responsibility: declare and resolve runtime semantics for known repo-policy step identities.
Usage: import from policy execution, preflight dispatcher, and Result construction.
Boundary: registry data and resolution only; model classes live in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Mapping
from typing import Optional
from typing import Tuple

import di_effect_tooling.repo.policy.model.step_identity.contracts.imports as policy_step_identity_contracts
import di_effect_tooling.repo.policy.model.step_identity.repo.artifacts as policy_step_identity_artifacts
import di_effect_tooling.repo.policy.model.step_identity.repo.governance as policy_step_identity_governance
import di_effect_tooling.repo.policy.model.step_identity.repo.layout as policy_step_identity_layout
import di_effect_tooling.repo.policy.model.step_identity.repo.openspec as policy_step_identity_openspec
import di_effect_tooling.repo.policy.model.step_identity.repo.resources as policy_step_identity_resources
import di_effect_tooling.repo.policy.model.step_identity.repo.text as policy_step_identity_text
import di_effect_tooling.repo.policy.model.step_identity.workflow.cli as policy_step_identity_cli
import di_effect_tooling.repo.policy.model.step_identity.workflow.docs as policy_step_identity_docs
import di_effect_tooling.repo.policy.model.step_identity.workflow.python as policy_step_identity_python
import di_effect_tooling.repo.policy.model.step_identity.workflow.quality as policy_step_identity_quality
from di_effect_tooling.repo.policy.model.step_identity.resolution import resolve_policy_step_id
from di_effect_tooling.repo.policy.runtime.preflight.cache_hits.checks import (
    GENERIC_PRIVATE_SLABS_PREFLIGHT_CACHE_HIT,
)
from di_effect_tooling.repo.policy.runtime.preflight.cache_hits.checks import (
    IMPORT_STYLE_PREFLIGHT_CACHE_HIT,
)
from di_effect_tooling.repo.policy.runtime.preflight.cache_hits.checks import (
    PRIVATE_SYMBOL_ACCESS_PREFLIGHT_CACHE_HIT,
)
from di_effect_tooling.repo.policy.runtime.preflight.cache_hits.checks import (
    PUBLIC_IMPORT_CONTRACTS_PREFLIGHT_CACHE_HIT,
)
from di_effect_tooling.repo.policy.runtime.preflight.cache_hits.checks import (
    PYTHON_PORTABILITY_AUTHORITY_PREFLIGHT_CACHE_HIT,
)
from di_effect_tooling.repo.policy.runtime.preflight.cache_hits.checks import (
    import_boundary_contracts_preflight_cache_hit,
)
from di_effect_tooling.repo.policy.runtime.preflight.cache_hits.checks import (
    module_dependency_contracts_preflight_cache_hit,
)
from di_effect_tooling.repo.policy.runtime.preflight.cache_hits.checks import (
    package_import_contracts_preflight_cache_hit,
)
from di_effect_tooling.repo.policy.runtime.preflight.cache_hits.checks import (
    portability_imports_preflight_cache_hit,
)
from di_effect_tooling.repo.policy.runtime.preflight.cli import cli_smoke_preflight_cache_hit
from di_effect_tooling.repo.policy.runtime.preflight.docs import markdown_format_preflight_cache_hit
from di_effect_tooling.repo.policy.runtime.preflight.docs import (
    markdown_line_breaks_preflight_cache_hit,
)
from di_effect_tooling.repo.policy.runtime.preflight.docs import markdown_lint_preflight_cache_hit
from di_effect_tooling.repo.policy.runtime.preflight.docs import (
    markdown_math_formulas_preflight_cache_hit,
)
from di_effect_tooling.repo.policy.runtime.preflight.docs import (
    markdown_mdformat_preflight_cache_hit,
)
from di_effect_tooling.repo.policy.runtime.preflight.docs import (
    markdown_structure_preflight_cache_hit,
)
from di_effect_tooling.repo.policy.runtime.preflight.docs import mermaid_render_preflight_cache_hit
from di_effect_tooling.repo.policy.runtime.preflight.docs import ssot_metadata_preflight_cache_hit
from di_effect_tooling.repo.policy.runtime.preflight.docs import version_history_preflight_cache_hit
from di_effect_tooling.repo.policy.runtime.preflight.governance import (
    AGENT_DIRECTIVES_PREFLIGHT_CACHE_HIT,
)
from di_effect_tooling.repo.policy.runtime.preflight.governance import (
    COMMAND_LITERALS_PREFLIGHT_CACHE_HIT,
)
from di_effect_tooling.repo.policy.runtime.preflight.governance import (
    OPENSPEC_ARTIFACT_PATHS_PREFLIGHT_CACHE_HIT,
)
from di_effect_tooling.repo.policy.runtime.preflight.governance import (
    SEMANTIC_IDENTIFIER_REVIEW_PREFLIGHT_CACHE_HIT,
)
from di_effect_tooling.repo.policy.runtime.preflight.governance import (
    compliance_report_preflight_cache_hit,
)
from di_effect_tooling.repo.policy.runtime.preflight.governance import (
    convergence_shape_preflight_cache_hit,
)
from di_effect_tooling.repo.policy.runtime.preflight.governance import (
    doc_registry_sync_preflight_cache_hit,
)
from di_effect_tooling.repo.policy.runtime.preflight.governance import (
    text_boundary_preflight_cache_hit,
)
from di_effect_tooling.repo.policy.runtime.preflight.governance_surface_checks import (
    AI_SIGNATURE_RESIDUE_PREFLIGHT_CACHE_HIT,
)
from di_effect_tooling.repo.policy.runtime.preflight.governance_surface_checks import (
    PUBLIC_PRIVATE_ALIAS_PREFLIGHT_CACHE_HIT,
)
from di_effect_tooling.repo.policy.runtime.preflight.layout import module_layout_preflight_cache_hit
from di_effect_tooling.repo.policy.runtime.preflight.python import (
    docstring_coverage_preflight_cache_hit,
)
from di_effect_tooling.repo.policy.runtime.preflight.python import mypy_preflight_cache_hit
from di_effect_tooling.repo.policy.runtime.preflight.python import py36_compat_preflight_cache_hit
from di_effect_tooling.repo.policy.runtime.preflight.python import pydoclint_preflight_cache_hit
from di_effect_tooling.repo.policy.runtime.preflight.quality.checks import (
    deptry_preflight_cache_hit,
)
from di_effect_tooling.repo.policy.runtime.preflight.quality.checks import (
    json_rendering_preflight_cache_hit,
)
from di_effect_tooling.repo.policy.runtime.preflight.quality.checks import (
    strict_audits_preflight_cache_hit,
)
from di_effect_tooling.repo.policy.runtime.preflight.quality.inventory import (
    quality_tool_inventory_preflight_cache_hit,
)
from di_effect_tooling.repo.policy.runtime.preflight.reports import (
    format_migration_report_preflight_cache_hit,
)
from di_effect_tooling.repo.policy.runtime.step_policy.preflight import PolicyRuntimePreflightPolicy
from di_effect_tooling.repo.policy.runtime.step_policy.result import PolicyRuntimeResultContract
from di_effect_tooling.repo.policy.runtime.step_policy.step import PolicyRuntimeStepPolicy

# ============================================================================
# Public API
# ============================================================================


def iter_policy_runtime_step_policies() -> Tuple[PolicyRuntimeStepPolicy, ...]:
    """Return the declared repo-policy runtime step policies."""
    return _POLICY_RUNTIME_STEP_POLICIES


def resolve_policy_runtime_step_policy(
    step: Optional[Mapping[str, object]] = None,
    *,
    step_id: Optional[str] = None,
) -> Optional[PolicyRuntimeStepPolicy]:
    """Return the declared runtime policy for one step identity when present."""
    token = str(step_id or resolve_policy_step_id(step)).strip()
    if not token:
        return None
    return _POLICY_RUNTIME_STEP_POLICIES_BY_ID.get(token)


def resolve_policy_runtime_preflight_policy(
    step: Optional[Mapping[str, object]] = None,
    *,
    step_id: Optional[str] = None,
) -> Optional[PolicyRuntimePreflightPolicy]:
    """Return the declared preflight cache semantics for one step identity."""
    runtime_policy = resolve_policy_runtime_step_policy(step, step_id=step_id)
    if runtime_policy is None:
        return None
    return runtime_policy.preflight


def resolve_policy_runtime_result_contract(
    step: Optional[Mapping[str, object]] = None,
    *,
    step_id: Optional[str] = None,
) -> PolicyRuntimeResultContract:
    """Return the declared result contract for one step identity."""
    runtime_policy = resolve_policy_runtime_step_policy(step, step_id=step_id)
    if runtime_policy is None or runtime_policy.result is None:
        return PolicyRuntimeResultContract()
    return runtime_policy.result


# ============================================================================
# Module State
# ============================================================================

_POLICY_RUNTIME_STEP_POLICIES: Tuple[PolicyRuntimeStepPolicy, ...] = (
    PolicyRuntimeStepPolicy(
        policy_step_identity_governance.STEP_ID_COMPLIANCE_REPORT,
        fast_env=(('DI_EFFECT_COMPLIANCE_REPORT_CACHE', '1'),),
        preflight=PolicyRuntimePreflightPolicy(
            checker=compliance_report_preflight_cache_hit,
            messages=('Compliance report skipped: cache hit.',),
        ),
    ),
    PolicyRuntimeStepPolicy(
        policy_step_identity_governance.STEP_ID_FORMAT_MIGRATION_REPORT,
        fast_env=(('DI_EFFECT_FORMAT_MIGRATION_REPORT_CACHE', '1'),),
        preflight=PolicyRuntimePreflightPolicy(
            checker=format_migration_report_preflight_cache_hit,
            messages=('Format migration audit skipped: cache hit.',),
        ),
    ),
    PolicyRuntimeStepPolicy(
        policy_step_identity_cli.STEP_ID_CLI_SMOKE,
        fast_env=(
            ('DI_EFFECT_CLI_SMOKE_VERSION', '0'),
            ('DI_EFFECT_CLI_SMOKE_CACHE', '1'),
            ('DI_EFFECT_CLI_COMMAND_CACHE', '1'),
        ),
        preflight=PolicyRuntimePreflightPolicy(
            checker=cli_smoke_preflight_cache_hit,
            messages=('CLI smoke skipped: cache hit.',),
        ),
    ),
    PolicyRuntimeStepPolicy(
        policy_step_identity_cli.STEP_ID_CLI_CONFIG_WIRING,
        fast_env=(
            ('DI_EFFECT_CLI_CONFIG_CACHE', '1'),
            ('DI_EFFECT_CLI_COMMAND_CACHE', '1'),
        ),
    ),
    PolicyRuntimeStepPolicy(
        policy_step_identity_cli.STEP_ID_CLI_FRAMEWORK,
        fast_env=(('DI_EFFECT_CLI_FRAMEWORK_CACHE', '1'),),
    ),
    PolicyRuntimeStepPolicy(
        policy_step_identity_cli.STEP_ID_CLI_COMPLETIONS,
        fast_env=(
            ('DI_EFFECT_CLI_COMPLETIONS_CACHE', '1'),
            ('DI_EFFECT_CLI_COMMAND_CACHE', '1'),
        ),
    ),
    PolicyRuntimeStepPolicy(
        policy_step_identity_contracts.STEP_ID_IMPORTS_PORTABILITY,
        fast_env=(('DI_EFFECT_PORTABILITY_IMPORTS_CACHE', '1'),),
        preflight=PolicyRuntimePreflightPolicy(
            checker=portability_imports_preflight_cache_hit,
            messages=('Portability import check skipped: cache hit.',),
        ),
    ),
    PolicyRuntimeStepPolicy(
        policy_step_identity_contracts.STEP_ID_IMPORT_STYLE,
        fast_env=(('DI_EFFECT_IMPORT_STYLE_CACHE', '1'),),
        preflight=PolicyRuntimePreflightPolicy(
            checker=IMPORT_STYLE_PREFLIGHT_CACHE_HIT,
            messages=('Import style skipped: cache hit.',),
        ),
    ),
    PolicyRuntimeStepPolicy(
        policy_step_identity_contracts.STEP_ID_PUBLIC_IMPORT_CONTRACTS,
        fast_env=(('DI_EFFECT_PUBLIC_IMPORT_CONTRACTS_CACHE', '1'),),
        preflight=PolicyRuntimePreflightPolicy(
            checker=PUBLIC_IMPORT_CONTRACTS_PREFLIGHT_CACHE_HIT,
            messages=('Public import contract skipped: cache hit.',),
        ),
    ),
    PolicyRuntimeStepPolicy(
        policy_step_identity_governance.STEP_ID_COMMAND_LITERALS,
        fast_env=(('DI_EFFECT_COMMAND_LITERALS_CACHE', '1'),),
        preflight=PolicyRuntimePreflightPolicy(
            checker=COMMAND_LITERALS_PREFLIGHT_CACHE_HIT,
            messages=('Command literals skipped: cache hit.',),
        ),
    ),
    PolicyRuntimeStepPolicy(
        policy_step_identity_governance.STEP_ID_SEMANTIC_IDENTIFIER_REVIEW,
        fast_env=(('DI_EFFECT_SEMANTIC_IDENTIFIER_REVIEW_CACHE', '1'),),
        preflight=PolicyRuntimePreflightPolicy(
            checker=SEMANTIC_IDENTIFIER_REVIEW_PREFLIGHT_CACHE_HIT,
            messages=('Semantic identifier review skipped: cache hit.',),
        ),
    ),
    PolicyRuntimeStepPolicy(
        policy_step_identity_governance.STEP_ID_AI_SIGNATURE_RESIDUE,
        fast_env=(('DI_EFFECT_AI_SIGNATURE_RESIDUE_CACHE', '1'),),
        preflight=PolicyRuntimePreflightPolicy(
            checker=AI_SIGNATURE_RESIDUE_PREFLIGHT_CACHE_HIT,
            messages=('AI signature residue skipped: cache hit.',),
        ),
    ),
    PolicyRuntimeStepPolicy(
        policy_step_identity_governance.STEP_ID_CONVERGENCE_SHAPE,
        fast_env=(('DI_EFFECT_CONVERGENCE_SHAPE_CACHE', '1'),),
        preflight=PolicyRuntimePreflightPolicy(
            checker=convergence_shape_preflight_cache_hit,
            messages=('Convergence shape skipped: cache hit.',),
        ),
    ),
    PolicyRuntimeStepPolicy(
        policy_step_identity_governance.STEP_ID_AGENT_DIRECTIVES,
        fast_env=(('DI_EFFECT_AGENT_DIRECTIVES_CACHE', '1'),),
        preflight=PolicyRuntimePreflightPolicy(
            checker=AGENT_DIRECTIVES_PREFLIGHT_CACHE_HIT,
            messages=('Agent directives skipped: cache hit.',),
        ),
    ),
    PolicyRuntimeStepPolicy(
        policy_step_identity_cli.STEP_ID_CLI_INVENTORY,
        fast_env=(
            ('DI_EFFECT_CLI_INVENTORY_CACHE', '1'),
            ('DI_EFFECT_CLI_COMMAND_CACHE', '1'),
            ('DI_EFFECT_CLI_DOCSTRING_CACHE', '1'),
            ('DI_EFFECT_CLI_INVENTORY_SKIP_FORMAT_IF_UNCHANGED', '1'),
        ),
    ),
    PolicyRuntimeStepPolicy(
        policy_step_identity_quality.STEP_ID_QUALITY_TOOL_INVENTORY,
        fast_env=(('DI_EFFECT_QUALITY_TOOL_INVENTORY_CACHE', '1'),),
        preflight=PolicyRuntimePreflightPolicy(
            checker=quality_tool_inventory_preflight_cache_hit,
            messages=('Quality tooling inventory skipped: cache hit.',),
        ),
    ),
    PolicyRuntimeStepPolicy(
        policy_step_identity_quality.STEP_ID_QUALITY_JSON_RENDERING,
        fast_env=(('DI_EFFECT_JSON_RENDERING_CACHE', '1'),),
        parallel_resource='heavy',
        preflight=PolicyRuntimePreflightPolicy(
            checker=json_rendering_preflight_cache_hit,
            messages=('JSON rendering skipped: cache hit.',),
        ),
    ),
    PolicyRuntimeStepPolicy(
        policy_step_identity_quality.STEP_ID_QUALITY_DEPTRY,
        fast_env=(('DI_EFFECT_DEPTRY_CACHE', '1'),),
        parallel_resource='heavy',
        preflight=PolicyRuntimePreflightPolicy(
            checker=deptry_preflight_cache_hit,
            messages=('deptry dependency hygiene skipped: cache hit.',),
        ),
    ),
    PolicyRuntimeStepPolicy(
        policy_step_identity_cli.STEP_ID_CLI_PLUGINS,
        fast_env=(('DI_EFFECT_CLI_PLUGINS_CACHE', '1'),),
    ),
    PolicyRuntimeStepPolicy(
        policy_step_identity_docs.STEP_ID_DOCS_MARKDOWN_LINT,
        fast_env=(('DI_EFFECT_MARKDOWN_LINT_CACHE', '1'),),
        preflight=PolicyRuntimePreflightPolicy(
            checker=markdown_lint_preflight_cache_hit,
            messages=('Markdown lint skipped: cache hit.',),
        ),
    ),
    PolicyRuntimeStepPolicy(
        policy_step_identity_docs.STEP_ID_DOCS_MARKDOWN_FORMAT,
        fast_env=(('DI_EFFECT_MARKDOWN_FORMAT_CACHE', '1'),),
        preflight=PolicyRuntimePreflightPolicy(
            checker=markdown_format_preflight_cache_hit,
            messages=('Markdown conventions skipped: cache hit.',),
        ),
    ),
    PolicyRuntimeStepPolicy(
        policy_step_identity_docs.STEP_ID_DOCS_REGISTRY_SYNC,
        fast_env=(('DI_EFFECT_DOC_REGISTRY_SYNC_CACHE', '1'),),
        preflight=PolicyRuntimePreflightPolicy(
            checker=doc_registry_sync_preflight_cache_hit,
            messages=('DocOS registry sync skipped: cache hit.',),
        ),
    ),
    PolicyRuntimeStepPolicy(
        policy_step_identity_docs.STEP_ID_DOCS_MARKDOWN_MDFORMAT,
        fast_env=(('DI_EFFECT_MDFORMAT_CACHE', '1'),),
        preflight=PolicyRuntimePreflightPolicy(
            checker=markdown_mdformat_preflight_cache_hit,
            messages=('Markdown conventions skipped: cache hit.',),
        ),
    ),
    PolicyRuntimeStepPolicy(
        policy_step_identity_docs.STEP_ID_DOCS_MARKDOWN_LINE_BREAKS,
        fast_env=(('DI_EFFECT_MARKDOWN_LINE_BREAKS_CACHE', '1'),),
        preflight=PolicyRuntimePreflightPolicy(
            checker=markdown_line_breaks_preflight_cache_hit,
            messages=('Markdown line-break validation skipped: cache hit.',),
        ),
    ),
    PolicyRuntimeStepPolicy(
        policy_step_identity_docs.STEP_ID_DOCS_MARKDOWN_MATH_FORMULAS,
        fast_env=(('DI_EFFECT_MARKDOWN_MATH_FORMULAS_CACHE', '1'),),
        preflight=PolicyRuntimePreflightPolicy(
            checker=markdown_math_formulas_preflight_cache_hit,
            messages=('Markdown math-formula validation skipped: cache hit.',),
        ),
    ),
    PolicyRuntimeStepPolicy(
        policy_step_identity_docs.STEP_ID_DOCS_MARKDOWN_STRUCTURE,
        fast_env=(('DI_EFFECT_MARKDOWN_STRUCTURE_CACHE', '1'),),
        preflight=PolicyRuntimePreflightPolicy(
            checker=markdown_structure_preflight_cache_hit,
            messages=('Markdown structure validation skipped: cache hit.',),
        ),
    ),
    PolicyRuntimeStepPolicy(
        policy_step_identity_docs.STEP_ID_DOCS_MERMAID_RENDER,
        fast_env=(('DI_EFFECT_MERMAID_RENDER_CACHE', '1'),),
        parallel_resource='heavy',
        preflight=PolicyRuntimePreflightPolicy(
            checker=mermaid_render_preflight_cache_hit,
            messages=('Mermaid render skipped: cache hit.',),
        ),
    ),
    PolicyRuntimeStepPolicy(
        policy_step_identity_docs.STEP_ID_DOCS_SSOT_METADATA,
        fast_env=(('DI_EFFECT_SSOT_METADATA_CACHE', '1'),),
        preflight=PolicyRuntimePreflightPolicy(
            checker=ssot_metadata_preflight_cache_hit,
            messages=('SSOT metadata skipped: cache hit.',),
        ),
    ),
    PolicyRuntimeStepPolicy(
        policy_step_identity_docs.STEP_ID_DOCS_VERSION_HISTORY,
        fast_env=(('DI_EFFECT_VERSION_HISTORY_CACHE', '1'),),
        preflight=PolicyRuntimePreflightPolicy(
            checker=version_history_preflight_cache_hit,
            messages=('Version history skipped: cache hit.',),
        ),
    ),
    PolicyRuntimeStepPolicy(
        policy_step_identity_contracts.STEP_ID_MODULE_DEPENDENCY_CONTRACTS,
        fast_env=(('DI_EFFECT_MODULE_DEPENDENCY_CONTRACTS_CACHE', '1'),),
        preflight=PolicyRuntimePreflightPolicy(
            checker=module_dependency_contracts_preflight_cache_hit,
            messages=('Module dependency contracts skipped: cache hit.',),
        ),
    ),
    PolicyRuntimeStepPolicy(
        policy_step_identity_contracts.STEP_ID_IMPORT_BOUNDARY_CONTRACTS,
        fast_env=(('DI_EFFECT_IMPORT_BOUNDARY_CONTRACTS_CACHE', '1'),),
        preflight=PolicyRuntimePreflightPolicy(
            checker=import_boundary_contracts_preflight_cache_hit,
            messages=('Import boundary contracts skipped: cache hit.',),
        ),
    ),
    PolicyRuntimeStepPolicy(
        policy_step_identity_contracts.STEP_ID_PRIVATE_SYMBOL_ACCESS,
        fast_env=(('DI_EFFECT_PRIVATE_SYMBOL_ACCESS_CACHE', '1'),),
        preflight=PolicyRuntimePreflightPolicy(
            checker=PRIVATE_SYMBOL_ACCESS_PREFLIGHT_CACHE_HIT,
            messages=('Private symbol access skipped: cache hit.',),
        ),
    ),
    PolicyRuntimeStepPolicy(
        policy_step_identity_governance.STEP_ID_GENERIC_PRIVATE_SLABS,
        fast_env=(('DI_EFFECT_GENERIC_PRIVATE_SLABS_CACHE', '1'),),
        preflight=PolicyRuntimePreflightPolicy(
            checker=GENERIC_PRIVATE_SLABS_PREFLIGHT_CACHE_HIT,
            messages=('Generic private slabs skipped: cache hit.',),
        ),
    ),
    PolicyRuntimeStepPolicy(
        policy_step_identity_contracts.STEP_ID_PRIVATE_IMPORT_BOUNDARY,
        fast_env=(('DI_EFFECT_PRIVATE_IMPORT_BOUNDARY_CACHE', '1'),),
    ),
    PolicyRuntimeStepPolicy(
        policy_step_identity_openspec.STEP_ID_OPENSPEC_ARTIFACT_PATHS,
        fast_env=(('DI_EFFECT_OPENSPEC_ARTIFACT_PATHS_CACHE', '1'),),
        preflight=PolicyRuntimePreflightPolicy(
            checker=OPENSPEC_ARTIFACT_PATHS_PREFLIGHT_CACHE_HIT,
            messages=('OpenSpec artifact path contract skipped: cache hit.',),
        ),
    ),
    PolicyRuntimeStepPolicy(
        policy_step_identity_layout.STEP_ID_MODULE_LAYOUT,
        fast_env=(('DI_EFFECT_MODULE_LAYOUT_CACHE', '1'),),
        parallel_resource='heavy',
        preflight=PolicyRuntimePreflightPolicy(
            checker=module_layout_preflight_cache_hit,
            messages=('Module layout skipped: cache hit.',),
        ),
    ),
    PolicyRuntimeStepPolicy(
        policy_step_identity_text.STEP_ID_BOM_MARKERS,
        fast_env=(('DI_EFFECT_BOM_CACHE', '1'),),
    ),
    PolicyRuntimeStepPolicy(
        policy_step_identity_text.STEP_ID_TEXT_BOUNDARY_USAGE,
        fast_env=(('DI_EFFECT_TEXT_BOUNDARY_CACHE', '1'),),
        preflight=PolicyRuntimePreflightPolicy(
            checker=text_boundary_preflight_cache_hit,
            messages=('Text boundary usage skipped: cache hit.',),
        ),
    ),
    PolicyRuntimeStepPolicy(
        policy_step_identity_governance.STEP_ID_RESIDUE_BOUNDARY,
        fast_env=(('DI_EFFECT_RESIDUE_BOUNDARY_CACHE', '1'),),
    ),
    PolicyRuntimeStepPolicy(
        policy_step_identity_governance.STEP_ID_PUBLIC_PRIVATE_ALIAS_BOUNDARY,
        fast_env=(('DI_EFFECT_PUBLIC_PRIVATE_ALIAS_CACHE', '1'),),
        preflight=PolicyRuntimePreflightPolicy(
            checker=PUBLIC_PRIVATE_ALIAS_PREFLIGHT_CACHE_HIT,
            messages=('Public/private alias boundary skipped: cache hit.',),
        ),
    ),
    PolicyRuntimeStepPolicy(
        policy_step_identity_python.STEP_ID_PYTHON_DOCSTRING_COVERAGE,
        fast_env=(('DI_EFFECT_DOCSTR_COVERAGE_CACHE', '1'),),
        parallel_resource='heavy',
        preflight=PolicyRuntimePreflightPolicy(
            checker=docstring_coverage_preflight_cache_hit,
            messages=(
                'Docstring coverage skipped: cache hit.',
                'Output: var/reports/quality/docstr-coverage.txt',
            ),
        ),
    ),
    PolicyRuntimeStepPolicy(
        policy_step_identity_python.STEP_ID_PY36_COMPAT,
        fast_env=(('DI_EFFECT_PY36_COMPAT_CACHE', '1'),),
        preflight=PolicyRuntimePreflightPolicy(
            checker=py36_compat_preflight_cache_hit,
            messages=('Python 3.6 compatibility skipped: cache hit.',),
        ),
    ),
    PolicyRuntimeStepPolicy(
        policy_step_identity_python.STEP_ID_PYTHON_PORTABILITY_AUTHORITY,
        fast_env=(('DI_EFFECT_PYTHON_PORTABILITY_AUTHORITY_CACHE', '1'),),
        preflight=PolicyRuntimePreflightPolicy(
            checker=PYTHON_PORTABILITY_AUTHORITY_PREFLIGHT_CACHE_HIT,
            messages=('Python portability authority skipped: cache hit.',),
        ),
    ),
    PolicyRuntimeStepPolicy(
        policy_step_identity_artifacts.STEP_ID_ARTIFACT_PATHS_NONCANONICAL,
        fast_env=(('DI_EFFECT_ARTIFACT_PATHS_CACHE', '1'),),
    ),
    PolicyRuntimeStepPolicy(
        policy_step_identity_resources.STEP_ID_PLUGIN_MANIFEST_SCHEMA,
        fast_env=(('DI_EFFECT_PLUGIN_MANIFEST_CACHE', '1'),),
    ),
    PolicyRuntimeStepPolicy(
        policy_step_identity_contracts.STEP_ID_PACKAGE_IMPORT_CONTRACTS,
        fast_env=(('DI_EFFECT_PACKAGE_IMPORT_CONTRACTS_CACHE', '1'),),
        preflight=PolicyRuntimePreflightPolicy(
            checker=package_import_contracts_preflight_cache_hit,
            messages=('Package import contract skipped: cache hit.',),
        ),
    ),
    PolicyRuntimeStepPolicy(
        policy_step_identity_python.STEP_ID_PYDOCLINT,
        fast_env=(('DI_EFFECT_PYDOCLINT_CACHE', '1'),),
        parallel_resource='heavy',
        preflight=PolicyRuntimePreflightPolicy(
            checker=pydoclint_preflight_cache_hit,
            messages=('Pydoclint skipped: cache hit.',),
        ),
    ),
    PolicyRuntimeStepPolicy(
        policy_step_identity_python.STEP_ID_MYPY,
        fast_env=(('DI_EFFECT_MYPY_CACHE', '1'),),
        parallel_resource='heavy',
        preflight=PolicyRuntimePreflightPolicy(
            checker=mypy_preflight_cache_hit,
            messages=('Mypy skipped: cache hit.',),
        ),
    ),
    PolicyRuntimeStepPolicy(
        policy_step_identity_python.STEP_ID_TY,
        parallel_resource='heavy',
    ),
    PolicyRuntimeStepPolicy(
        policy_step_identity_quality.STEP_ID_QUALITY_STRICT_AUDITS,
        fast_env=(('DI_EFFECT_STRICT_AUDITS_CACHE', '1'),),
        preflight=PolicyRuntimePreflightPolicy(
            checker=strict_audits_preflight_cache_hit,
            messages=('Strict quality audits skipped: cache hit.',),
        ),
    ),
    PolicyRuntimeStepPolicy(
        policy_step_identity_docs.STEP_ID_DOCS_PIPELINE_SPECS,
        clear_pythonpath=True,
    ),
)
_POLICY_RUNTIME_STEP_POLICIES_BY_ID = {spec.step_id: spec for spec in _POLICY_RUNTIME_STEP_POLICIES}
