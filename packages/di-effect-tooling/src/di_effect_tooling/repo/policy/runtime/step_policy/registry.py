"""Repo-policy runtime step policy registry.

Responsibility: declare and resolve runtime semantics for known repo-policy step identities.
Usage: import from policy execution, preflight dispatcher, and Result construction.
Boundary: registry data and resolution only; model classes live in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Callable
from collections.abc import Mapping
from pathlib import Path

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
    markdown_reference_labels_preflight_cache_hit,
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
# Types and Constants
# ============================================================================

_PreflightCacheChecker = Callable[[Path, dict, dict[str, str]], bool]

# ============================================================================
# Public API
# ============================================================================


def iter_policy_runtime_step_policies() -> tuple[PolicyRuntimeStepPolicy, ...]:
    """Return the declared repo-policy runtime step policies."""
    return _POLICY_RUNTIME_STEP_POLICIES


def resolve_policy_runtime_step_policy(
    step: Mapping[str, object] | None = None,
    *,
    step_id: str | None = None,
) -> PolicyRuntimeStepPolicy | None:
    """Return the declared runtime policy for one step identity when present."""
    token = str(step_id or resolve_policy_step_id(step)).strip()
    if not token:
        return None
    return _POLICY_RUNTIME_STEP_POLICIES_BY_ID.get(token)


def resolve_policy_runtime_preflight_policy(
    step: Mapping[str, object] | None = None,
    *,
    step_id: str | None = None,
) -> PolicyRuntimePreflightPolicy | None:
    """Return the declared preflight cache semantics for one step identity."""
    runtime_policy = resolve_policy_runtime_step_policy(step, step_id=step_id)
    if runtime_policy is None:
        return None
    return runtime_policy.preflight


def resolve_policy_runtime_result_contract(
    step: Mapping[str, object] | None = None,
    *,
    step_id: str | None = None,
) -> PolicyRuntimeResultContract:
    """Return the declared result contract for one step identity."""
    runtime_policy = resolve_policy_runtime_step_policy(step, step_id=step_id)
    if runtime_policy is None or runtime_policy.result is None:
        return PolicyRuntimeResultContract()
    return runtime_policy.result


# ============================================================================
# Private Helpers
# ============================================================================


def _enabled_env(name: str) -> tuple[tuple[str, str], ...]:
    return ((name, '1'),)


def _cache_hit_preflight(
    checker: _PreflightCacheChecker,
    *messages: str,
) -> PolicyRuntimePreflightPolicy:
    return PolicyRuntimePreflightPolicy(checker=checker, messages=messages)


def _step_policy(
    step_id: str,
    *,
    cache_env: str | None = None,
    fast_env: tuple[tuple[str, str], ...] = (),
    checker: _PreflightCacheChecker | None = None,
    message: str | None = None,
    extra_messages: tuple[str, ...] = (),
    parallel_resource: str = 'standard',
    clear_pythonpath: bool = False,
) -> PolicyRuntimeStepPolicy:
    messages = (() if message is None else (message,)) + extra_messages
    return PolicyRuntimeStepPolicy(
        step_id,
        fast_env=_enabled_env(cache_env) if cache_env is not None else fast_env,
        clear_pythonpath=clear_pythonpath,
        parallel_resource=parallel_resource,
        preflight=_cache_hit_preflight(checker, *messages) if checker is not None else None,
    )


# ============================================================================
# Module State
# ============================================================================

_POLICY_RUNTIME_STEP_POLICIES: tuple[PolicyRuntimeStepPolicy, ...] = (
    _step_policy(
        policy_step_identity_governance.STEP_ID_COMPLIANCE_REPORT,
        cache_env='DI_EFFECT_COMPLIANCE_REPORT_CACHE',
        checker=compliance_report_preflight_cache_hit,
        message='Compliance report skipped: cache hit.',
    ),
    _step_policy(
        policy_step_identity_governance.STEP_ID_FORMAT_MIGRATION_REPORT,
        cache_env='DI_EFFECT_FORMAT_MIGRATION_REPORT_CACHE',
        checker=format_migration_report_preflight_cache_hit,
        message='Format migration audit skipped: cache hit.',
    ),
    _step_policy(
        policy_step_identity_cli.STEP_ID_CLI_SMOKE,
        fast_env=(
            ('DI_EFFECT_CLI_SMOKE_VERSION', '0'),
            ('DI_EFFECT_CLI_SMOKE_CACHE', '1'),
            ('DI_EFFECT_CLI_COMMAND_CACHE', '1'),
        ),
        checker=cli_smoke_preflight_cache_hit,
        message='CLI smoke skipped: cache hit.',
    ),
    _step_policy(
        policy_step_identity_cli.STEP_ID_CLI_CONFIG_WIRING,
        fast_env=(
            ('DI_EFFECT_CLI_CONFIG_CACHE', '1'),
            ('DI_EFFECT_CLI_COMMAND_CACHE', '1'),
        ),
    ),
    _step_policy(
        policy_step_identity_cli.STEP_ID_CLI_FRAMEWORK,
        cache_env='DI_EFFECT_CLI_FRAMEWORK_CACHE',
    ),
    _step_policy(
        policy_step_identity_cli.STEP_ID_CLI_HELP_CONTRACT,
        fast_env=(('DI_EFFECT_CLI_COMMAND_CACHE', '1'),),
        parallel_resource='cli',
    ),
    _step_policy(
        policy_step_identity_cli.STEP_ID_CLI_COMPLETIONS,
        fast_env=(
            ('DI_EFFECT_CLI_COMPLETIONS_CACHE', '1'),
            ('DI_EFFECT_CLI_COMMAND_CACHE', '1'),
        ),
    ),
    _step_policy(
        policy_step_identity_contracts.STEP_ID_IMPORTS_PORTABILITY,
        cache_env='DI_EFFECT_PORTABILITY_IMPORTS_CACHE',
        checker=portability_imports_preflight_cache_hit,
        message='Portability import check skipped: cache hit.',
    ),
    _step_policy(
        policy_step_identity_contracts.STEP_ID_IMPORT_STYLE,
        cache_env='DI_EFFECT_IMPORT_STYLE_CACHE',
        checker=IMPORT_STYLE_PREFLIGHT_CACHE_HIT,
        message='Import style skipped: cache hit.',
    ),
    _step_policy(
        policy_step_identity_contracts.STEP_ID_PUBLIC_IMPORT_CONTRACTS,
        cache_env='DI_EFFECT_PUBLIC_IMPORT_CONTRACTS_CACHE',
        checker=PUBLIC_IMPORT_CONTRACTS_PREFLIGHT_CACHE_HIT,
        message='Public import contract skipped: cache hit.',
    ),
    _step_policy(
        policy_step_identity_governance.STEP_ID_COMMAND_LITERALS,
        cache_env='DI_EFFECT_COMMAND_LITERALS_CACHE',
        checker=COMMAND_LITERALS_PREFLIGHT_CACHE_HIT,
        message='Command literals skipped: cache hit.',
    ),
    _step_policy(
        policy_step_identity_governance.STEP_ID_SEMANTIC_IDENTIFIER_REVIEW,
        cache_env='DI_EFFECT_SEMANTIC_IDENTIFIER_REVIEW_CACHE',
        checker=SEMANTIC_IDENTIFIER_REVIEW_PREFLIGHT_CACHE_HIT,
        message='Semantic identifier review skipped: cache hit.',
    ),
    _step_policy(
        policy_step_identity_governance.STEP_ID_AI_SIGNATURE_RESIDUE,
        cache_env='DI_EFFECT_AI_SIGNATURE_RESIDUE_CACHE',
        checker=AI_SIGNATURE_RESIDUE_PREFLIGHT_CACHE_HIT,
        message='AI signature residue skipped: cache hit.',
    ),
    _step_policy(
        policy_step_identity_governance.STEP_ID_CONVERGENCE_SHAPE,
        cache_env='DI_EFFECT_CONVERGENCE_SHAPE_CACHE',
        checker=convergence_shape_preflight_cache_hit,
        message='Convergence shape skipped: cache hit.',
    ),
    _step_policy(
        policy_step_identity_governance.STEP_ID_AGENT_DIRECTIVES,
        cache_env='DI_EFFECT_AGENT_DIRECTIVES_CACHE',
        checker=AGENT_DIRECTIVES_PREFLIGHT_CACHE_HIT,
        message='Agent directives skipped: cache hit.',
    ),
    _step_policy(
        policy_step_identity_cli.STEP_ID_CLI_INVENTORY,
        fast_env=(
            ('DI_EFFECT_CLI_INVENTORY_CACHE', '1'),
            ('DI_EFFECT_CLI_COMMAND_CACHE', '1'),
            ('DI_EFFECT_CLI_DOCSTRING_CACHE', '1'),
            ('DI_EFFECT_CLI_INVENTORY_SKIP_FORMAT_IF_UNCHANGED', '1'),
        ),
    ),
    _step_policy(
        policy_step_identity_quality.STEP_ID_QUALITY_TOOL_INVENTORY,
        cache_env='DI_EFFECT_QUALITY_TOOL_INVENTORY_CACHE',
        checker=quality_tool_inventory_preflight_cache_hit,
        message='Quality tooling inventory skipped: cache hit.',
    ),
    _step_policy(
        policy_step_identity_quality.STEP_ID_QUALITY_JSON_RENDERING,
        cache_env='DI_EFFECT_JSON_RENDERING_CACHE',
        parallel_resource='heavy',
        checker=json_rendering_preflight_cache_hit,
        message='JSON rendering skipped: cache hit.',
    ),
    _step_policy(
        policy_step_identity_quality.STEP_ID_QUALITY_DEPTRY,
        cache_env='DI_EFFECT_DEPTRY_CACHE',
        parallel_resource='heavy',
        checker=deptry_preflight_cache_hit,
        message='deptry dependency hygiene skipped: cache hit.',
    ),
    _step_policy(
        policy_step_identity_cli.STEP_ID_CLI_PLUGINS,
        cache_env='DI_EFFECT_CLI_PLUGINS_CACHE',
    ),
    _step_policy(
        policy_step_identity_docs.STEP_ID_DOCS_MARKDOWN_LINT,
        cache_env='DI_EFFECT_MARKDOWN_LINT_CACHE',
        checker=markdown_lint_preflight_cache_hit,
        message='Markdown lint skipped: cache hit.',
    ),
    _step_policy(
        policy_step_identity_docs.STEP_ID_DOCS_MARKDOWN_FORMAT,
        cache_env='DI_EFFECT_MARKDOWN_FORMAT_CACHE',
        checker=markdown_format_preflight_cache_hit,
        message='Markdown conventions skipped: cache hit.',
    ),
    _step_policy(
        policy_step_identity_docs.STEP_ID_DOCS_REGISTRY_SYNC,
        cache_env='DI_EFFECT_DOC_REGISTRY_SYNC_CACHE',
        checker=doc_registry_sync_preflight_cache_hit,
        message='DocOS registry sync skipped: cache hit.',
    ),
    _step_policy(
        policy_step_identity_docs.STEP_ID_DOCS_MARKDOWN_MDFORMAT,
        cache_env='DI_EFFECT_MDFORMAT_CACHE',
        checker=markdown_mdformat_preflight_cache_hit,
        message='Markdown conventions skipped: cache hit.',
    ),
    _step_policy(
        policy_step_identity_docs.STEP_ID_DOCS_MARKDOWN_LINE_BREAKS,
        cache_env='DI_EFFECT_MARKDOWN_LINE_BREAKS_CACHE',
        checker=markdown_line_breaks_preflight_cache_hit,
        message='Markdown line-break validation skipped: cache hit.',
    ),
    _step_policy(
        policy_step_identity_docs.STEP_ID_DOCS_MARKDOWN_MATH_FORMULAS,
        cache_env='DI_EFFECT_MARKDOWN_MATH_FORMULAS_CACHE',
        checker=markdown_math_formulas_preflight_cache_hit,
        message='Markdown math-formula validation skipped: cache hit.',
    ),
    _step_policy(
        policy_step_identity_docs.STEP_ID_DOCS_MARKDOWN_REFERENCE_LABELS,
        cache_env='DI_EFFECT_MARKDOWN_REFERENCE_LABELS_CACHE',
        checker=markdown_reference_labels_preflight_cache_hit,
        message='Markdown reference-label validation skipped: cache hit.',
    ),
    _step_policy(
        policy_step_identity_docs.STEP_ID_DOCS_MARKDOWN_STRUCTURE,
        cache_env='DI_EFFECT_MARKDOWN_STRUCTURE_CACHE',
        checker=markdown_structure_preflight_cache_hit,
        message='Markdown structure validation skipped: cache hit.',
    ),
    _step_policy(
        policy_step_identity_docs.STEP_ID_DOCS_MERMAID_RENDER,
        cache_env='DI_EFFECT_MERMAID_RENDER_CACHE',
        parallel_resource='heavy',
        checker=mermaid_render_preflight_cache_hit,
        message='Mermaid render skipped: cache hit.',
    ),
    _step_policy(
        policy_step_identity_docs.STEP_ID_DOCS_SSOT_METADATA,
        cache_env='DI_EFFECT_SSOT_METADATA_CACHE',
        checker=ssot_metadata_preflight_cache_hit,
        message='SSOT metadata skipped: cache hit.',
    ),
    _step_policy(
        policy_step_identity_docs.STEP_ID_DOCS_VERSION_HISTORY,
        cache_env='DI_EFFECT_VERSION_HISTORY_CACHE',
        checker=version_history_preflight_cache_hit,
        message='Version history skipped: cache hit.',
    ),
    _step_policy(
        policy_step_identity_contracts.STEP_ID_MODULE_DEPENDENCY_CONTRACTS,
        cache_env='DI_EFFECT_MODULE_DEPENDENCY_CONTRACTS_CACHE',
        checker=module_dependency_contracts_preflight_cache_hit,
        message='Module dependency contracts skipped: cache hit.',
    ),
    _step_policy(
        policy_step_identity_contracts.STEP_ID_IMPORT_BOUNDARY_CONTRACTS,
        cache_env='DI_EFFECT_IMPORT_BOUNDARY_CONTRACTS_CACHE',
        checker=import_boundary_contracts_preflight_cache_hit,
        message='Import boundary contracts skipped: cache hit.',
    ),
    _step_policy(
        policy_step_identity_contracts.STEP_ID_PRIVATE_SYMBOL_ACCESS,
        cache_env='DI_EFFECT_PRIVATE_SYMBOL_ACCESS_CACHE',
        checker=PRIVATE_SYMBOL_ACCESS_PREFLIGHT_CACHE_HIT,
        message='Private symbol access skipped: cache hit.',
    ),
    _step_policy(
        policy_step_identity_governance.STEP_ID_GENERIC_PRIVATE_SLABS,
        cache_env='DI_EFFECT_GENERIC_PRIVATE_SLABS_CACHE',
        checker=GENERIC_PRIVATE_SLABS_PREFLIGHT_CACHE_HIT,
        message='Generic private slabs skipped: cache hit.',
    ),
    _step_policy(
        policy_step_identity_contracts.STEP_ID_PRIVATE_IMPORT_BOUNDARY,
        cache_env='DI_EFFECT_PRIVATE_IMPORT_BOUNDARY_CACHE',
    ),
    _step_policy(
        policy_step_identity_openspec.STEP_ID_OPENSPEC_ARTIFACT_PATHS,
        cache_env='DI_EFFECT_OPENSPEC_ARTIFACT_PATHS_CACHE',
        checker=OPENSPEC_ARTIFACT_PATHS_PREFLIGHT_CACHE_HIT,
        message='OpenSpec artifact path contract skipped: cache hit.',
    ),
    _step_policy(
        policy_step_identity_layout.STEP_ID_MODULE_LAYOUT,
        cache_env='DI_EFFECT_MODULE_LAYOUT_CACHE',
        parallel_resource='heavy',
        checker=module_layout_preflight_cache_hit,
        message='Module layout skipped: cache hit.',
    ),
    _step_policy(
        policy_step_identity_text.STEP_ID_BOM_MARKERS,
        cache_env='DI_EFFECT_BOM_CACHE',
    ),
    _step_policy(
        policy_step_identity_text.STEP_ID_TEXT_BOUNDARY_USAGE,
        cache_env='DI_EFFECT_TEXT_BOUNDARY_CACHE',
        checker=text_boundary_preflight_cache_hit,
        message='Text boundary usage skipped: cache hit.',
    ),
    _step_policy(
        policy_step_identity_governance.STEP_ID_RESIDUE_BOUNDARY,
        cache_env='DI_EFFECT_RESIDUE_BOUNDARY_CACHE',
    ),
    _step_policy(
        policy_step_identity_governance.STEP_ID_PUBLIC_PRIVATE_ALIAS_BOUNDARY,
        cache_env='DI_EFFECT_PUBLIC_PRIVATE_ALIAS_CACHE',
        checker=PUBLIC_PRIVATE_ALIAS_PREFLIGHT_CACHE_HIT,
        message='Public/private alias boundary skipped: cache hit.',
    ),
    _step_policy(
        policy_step_identity_python.STEP_ID_PYTHON_DOCSTRING_COVERAGE,
        cache_env='DI_EFFECT_DOCSTR_COVERAGE_CACHE',
        parallel_resource='heavy',
        checker=docstring_coverage_preflight_cache_hit,
        message='Docstring coverage skipped: cache hit.',
        extra_messages=('Output: var/reports/quality/docstr-coverage.txt',),
    ),
    _step_policy(
        policy_step_identity_python.STEP_ID_PYTHON_PORTABILITY_AUTHORITY,
        cache_env='DI_EFFECT_PYTHON_PORTABILITY_AUTHORITY_CACHE',
        checker=PYTHON_PORTABILITY_AUTHORITY_PREFLIGHT_CACHE_HIT,
        message='Python portability authority skipped: cache hit.',
    ),
    _step_policy(
        policy_step_identity_artifacts.STEP_ID_ARTIFACT_PATHS_NONCANONICAL,
        cache_env='DI_EFFECT_ARTIFACT_PATHS_CACHE',
    ),
    _step_policy(
        policy_step_identity_resources.STEP_ID_PLUGIN_MANIFEST_SCHEMA,
        cache_env='DI_EFFECT_PLUGIN_MANIFEST_CACHE',
    ),
    _step_policy(
        policy_step_identity_contracts.STEP_ID_PACKAGE_IMPORT_CONTRACTS,
        cache_env='DI_EFFECT_PACKAGE_IMPORT_CONTRACTS_CACHE',
        checker=package_import_contracts_preflight_cache_hit,
        message='Package import contract skipped: cache hit.',
    ),
    _step_policy(
        policy_step_identity_python.STEP_ID_PYDOCLINT,
        cache_env='DI_EFFECT_PYDOCLINT_CACHE',
        parallel_resource='heavy',
        checker=pydoclint_preflight_cache_hit,
        message='Pydoclint skipped: cache hit.',
    ),
    _step_policy(
        policy_step_identity_python.STEP_ID_MYPY,
        cache_env='DI_EFFECT_MYPY_CACHE',
        parallel_resource='heavy',
        checker=mypy_preflight_cache_hit,
        message='Mypy skipped: cache hit.',
    ),
    _step_policy(
        policy_step_identity_python.STEP_ID_TY,
        parallel_resource='heavy',
    ),
    _step_policy(
        policy_step_identity_quality.STEP_ID_QUALITY_STRICT_AUDITS,
        cache_env='DI_EFFECT_STRICT_AUDITS_CACHE',
        checker=strict_audits_preflight_cache_hit,
        message='Strict quality audits skipped: cache hit.',
    ),
    _step_policy(
        policy_step_identity_docs.STEP_ID_DOCS_PIPELINE_SPECS,
        clear_pythonpath=True,
    ),
)
_POLICY_RUNTIME_STEP_POLICIES_BY_ID = {spec.step_id: spec for spec in _POLICY_RUNTIME_STEP_POLICIES}
