"""Runtime policy-surface registry.

Responsibility: declare canonical check and module surfaces for tracked repo governance policies in the runtime surface-registry layer.
Usage: import from runtime or governance layers that need stable policy surface lookups.
Boundary: static module/path registry plus pure lookup helpers only; no filesystem scanning or governance reporting behavior.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import List
from typing import Tuple

from di_effect_tooling.repo.runtime.surface_registry.module_paths import surface_module_source_path

# ============================================================================
# Public API
# ============================================================================


def policy_check_paths(policy_file: str) -> Tuple[str, ...]:
    """Return canonical check surfaces for one policy file."""
    return _policy_surface_paths(policy_file, 'checks')


def policy_module_paths(policy_file: str) -> Tuple[str, ...]:
    """Return canonical package/module surfaces for one policy file."""
    return _policy_surface_paths(policy_file, 'modules')


def policy_check_surface_paths() -> Tuple[str, ...]:
    """Return all canonical policy check surfaces declared by the governance registry."""
    return tuple(sorted(_ALL_POLICY_CHECK_SURFACES))


def policy_module_surface_paths() -> Tuple[str, ...]:
    """Return all canonical policy module surfaces declared by the governance registry."""
    return tuple(sorted(_ALL_POLICY_MODULE_SURFACES))


def is_policy_check_surface(path: str) -> bool:
    """Return whether one path is a canonical policy check surface."""
    return _normalize_path(path) in _ALL_POLICY_CHECK_SURFACES


def is_policy_module_surface(path: str) -> bool:
    """Return whether one path is a canonical policy module surface."""
    return _normalize_path(path) in _ALL_POLICY_MODULE_SURFACES


# ============================================================================
# Private Helpers
# ============================================================================


def _normalize_path(path: str) -> str:
    return str(path or '').strip().replace('\\', '/')


def _prefixed_tokens(prefix: str, suffixes: Tuple[str, ...]) -> Tuple[str, ...]:
    return tuple(
        token if token.startswith(prefix) else prefix + token
        for token in tuple(str(item or '').strip() for item in suffixes)
        if token
    )


def _tooling(*suffixes: str) -> Tuple[str, ...]:
    return _prefixed_tokens('di_effect_tooling.', suffixes)


def _surface_path(token_or_path: str) -> str:
    token = _normalize_path(token_or_path)
    if not token:
        return ''
    if '/' in token:
        return token
    path = surface_module_source_path(token)
    if path:
        return path
    message = f'Unresolvable policy surface token: {token}'
    raise ValueError(message)


def _unique_paths(paths: Tuple[str, ...]) -> Tuple[str, ...]:
    unique: List[str] = []
    seen = set()
    for path in paths:
        normalized = _normalize_path(path)
        if not normalized or normalized in seen:
            continue
        seen.add(normalized)
        unique.append(normalized)
    return tuple(unique)


def _surface_paths(*tokens_or_paths: str) -> Tuple[str, ...]:
    return _unique_paths(tuple(_surface_path(item) for item in tokens_or_paths))


def _surface_entry(
    *,
    checks: Tuple[str, ...] = (),
    modules: Tuple[str, ...] = (),
) -> Dict[str, Tuple[str, ...]]:
    return {
        'checks': _surface_paths(*checks),
        'modules': _surface_paths(*modules),
    }


def _policy_surface_paths(policy_file: str, kind: str) -> Tuple[str, ...]:
    entry = _POLICY_SURFACE_REGISTRY.get(_normalize_path(policy_file), {})
    return _unique_paths(tuple(entry.get(kind, ())))


# ============================================================================
# Module State
# ============================================================================

_POLICY_SURFACE_REGISTRY: Dict[str, Dict[str, Tuple[str, ...]]] = {
    'action_profile_contracts.toml': _surface_entry(
        checks=_tooling('repo.policy.checks.cli.governance.policy.authority.action_profiles'),
        modules=_tooling('repo.policy.contracts.action_profiles'),
    ),
    'agent_guide_contract.toml': _surface_entry(
        checks=_tooling('repo.control_plane.checks.guidance.guide'),
        modules=_tooling('repo.policy.checks.governance.agent_guide'),
    ),
    'artifacts.toml': _surface_entry(
        checks=_tooling('repo.policy.checks.cli.layout.filesystem.var'),
        modules=_tooling('artifacts.policy'),
    ),
    'assembly_dependency_contracts.toml': _surface_entry(
        checks=_tooling('repo.policy.checks.cli.dependencies.assembly_contracts'),
        modules=_tooling('repo.policy.contracts.dependencies.assembly'),
    ),
    'bom.toml': _surface_entry(
        checks=_tooling('repo.policy.checks.cli.quality.bom'),
        modules=_tooling('repo.policy.checks.quality.bom'),
    ),
    'ci_template_consistency.toml': _surface_entry(
        modules=_tooling('repo.ci.template_policy'),
    ),
    'cli_config.toml': _surface_entry(
        checks=_tooling('repo.policy.checks.cli.interface.config'),
        modules=_tooling(
            'repo.policy.checks.surfaces.cli.config',
            'repo.policy.checks.surfaces.cli._config.policy',
        ),
    ),
    'cli_framework.toml': _surface_entry(
        checks=_tooling('repo.policy.checks.cli.interface.framework'),
        modules=_tooling(
            'repo.policy.checks.surfaces.cli.framework',
            'repo.policy.checks.surfaces.cli._framework.policy',
        ),
    ),
    'commit_message.toml': _surface_entry(
        modules=_tooling('repo.policy.checks.governance.commit_messages'),
    ),
    'python_portability_authority.toml': _surface_entry(
        checks=_tooling(
            'repo.policy.checks.cli.portability.capability_authority',
            'repo.policy.checks.cli.portability.public_api',
        ),
        modules=_tooling('repo.python_portability.capability_authority_policy'),
    ),
    'config_layout.toml': _surface_entry(
        modules=_tooling('repo.config.layout_policy'),
    ),
    'deptry.toml': _surface_entry(
        modules=_tooling('repo.policy.checks.quality.deptry'),
    ),
    'diff_coverage.toml': _surface_entry(
        checks=_tooling('repo.policy.checks.cli.quality.diff_coverage'),
        modules=_tooling('repo.policy.checks.quality.diff_coverage'),
    ),
    'doc_anchors.toml': _surface_entry(
        modules=_tooling('repo.docs.content.anchors'),
    ),
    'doc_format.toml': _surface_entry(
        modules=_tooling('repo.docs.content.format'),
    ),
    'doc_freshness.toml': _surface_entry(
        modules=_tooling('repo.docs.quality.freshness'),
    ),
    'doc_metrics.toml': _surface_entry(
        modules=_tooling('repo.docs.quality.metrics'),
    ),
    'doc_naming.toml': _surface_entry(
        checks=_tooling('docs.checks.commands.governance'),
        modules=_tooling(
            'repo.docs.governance.naming.defaults',
            'repo.docs.governance.naming.exceptions',
            'repo.docs.governance.naming.model',
            'repo.docs.governance.naming.normalization',
        ),
    ),
    'doc_native_markdown.toml': _surface_entry(
        modules=_tooling('repo.docs.content.native_markdown'),
    ),
    'doc_registry.toml': _surface_entry(
        modules=_tooling('repo.docs.governance.policy'),
    ),
    'doc_size.toml': _surface_entry(
        modules=_tooling('repo.docs.quality.size'),
    ),
    'doc_uniqueness.toml': _surface_entry(
        modules=_tooling('repo.docs.quality.uniqueness'),
    ),
    'execution_boundary.toml': _surface_entry(
        checks=_tooling('repo.policy.checks.cli.boundaries.execution.boundary'),
        modules=_tooling(
            'repo.policy.checks.surfaces.execution.boundary',
            'repo.policy.checks.surfaces.execution._boundary.policy.loading',
        ),
    ),
    'format_exceptions.toml': _surface_entry(
        modules=_tooling('format.policy.exceptions'),
    ),
    'format_selection.toml': _surface_entry(
        checks=_tooling('repo.policy.checks.cli.format.selection'),
        modules=_tooling('format.policy.state'),
    ),
    'governance_reporting.toml': _surface_entry(
        modules=_tooling(
            'repo.section_governance.runtime.reporting',
            'repo.quality_tool_inventory.policy.backends',
        ),
    ),
    'governance_fact_access.toml': _surface_entry(
        checks=_tooling('repo.policy.checks.cli.governance.access.facts'),
        modules=_tooling(
            'repo.policy.checks.surfaces.governance.access.facts',
            'repo.policy.checks.surfaces.governance.access._facts.policy',
        ),
    ),
    'tooling_core_authority.toml': _surface_entry(
        checks=_tooling('repo.policy.checks.cli.governance.authority.tooling_core'),
        modules=_tooling(
            'repo.policy.checks.surfaces.governance.authority.tooling_core',
            'repo.policy.checks.surfaces.governance.authority._tooling_core.policy.constants',
            'repo.policy.checks.surfaces.governance.authority._tooling_core.policy.loading',
            'repo.policy.checks.surfaces.governance.authority._tooling_core.policy.model.authority',
            'repo.policy.checks.surfaces.governance.authority._tooling_core.policy.model.core',
            'repo.policy.checks.surfaces.governance.authority._tooling_core.policy.model.policy',
            'repo.policy.checks.surfaces.governance.authority._tooling_core.policy.parsing',
            'repo.policy.checks.surfaces.governance.authority._tooling_core.policy.validation',
        ),
    ),
    'changed_scope_access.toml': _surface_entry(
        checks=_tooling('repo.policy.checks.cli.governance.scope.access'),
        modules=_tooling(
            'repo.policy.checks.surfaces.governance.scope.access',
            'repo.policy.checks.surfaces.governance.scope._access.policy',
        ),
    ),
    'changed_scope_guidance.toml': _surface_entry(
        checks=_tooling('repo.policy.checks.cli.governance.scope.guidance'),
        modules=_tooling(
            'repo.policy.checks.surfaces.governance.scope.guidance',
            'repo.policy.checks.surfaces.governance.scope._guidance.policy',
        ),
    ),
    'import_boundary_contracts.toml': _surface_entry(
        checks=_tooling('repo.policy.checks.cli.boundaries.imports.contracts'),
        modules=_tooling(
            'repo.policy.contracts.imports.boundary.policy.state',
            'repo.policy.contracts.imports.boundary.scope.files',
            'repo.policy.contracts.imports.boundary.scope.fingerprint',
            'repo.policy.contracts.imports.boundary.ontology.rows',
            'repo.policy.contracts.imports.boundary.model',
        ),
    ),
    'json_rendering.toml': _surface_entry(
        checks=_tooling('repo.policy.checks.cli.rendering.json'),
        modules=_tooling(
            'repo.policy.checks.surfaces.rendering.json',
            'repo.policy.checks.surfaces.rendering._json.policy',
        ),
    ),
    'layout.toml': _surface_entry(
        checks=_tooling(
            'repo.policy.checks.cli.layout.python.governed_python',
            'repo.policy.checks.cli.layout.filesystem.repo_root',
        ),
        modules=_tooling('repo.config.layout_policy', 'repo.package.layout.policy'),
    ),
    'lint_gates.toml': _surface_entry(
        modules=_tooling('lint.gate_policy', 'repo.policy.contracts.quality_advisory'),
    ),
    'text_boundary_usage.toml': _surface_entry(
        checks=_tooling('repo.policy.checks.cli.boundaries.content.text'),
        modules=_tooling(
            'repo.policy.checks.surfaces.text_boundary',
            'repo.policy.checks.surfaces._text_boundary.policy',
        ),
    ),
    'markdown_lint.toml': _surface_entry(
        modules=_tooling('repo.policy.checks.quality.markdown_lint'),
    ),
    'meta/principles.toml': _surface_entry(
        checks=_tooling('repo.policy.checks.cli.governance.policy.authority.principles'),
        modules=_tooling('repo.policy.metadata'),
    ),
    'module_dependency_contracts.toml': _surface_entry(
        checks=_tooling('repo.policy.checks.cli.dependencies.module_contracts'),
        modules=_tooling(
            'repo.module.dependency_policy',
            'repo.policy.contracts.dependencies.modules',
        ),
    ),
    'noncanonical_artifact_paths.toml': _surface_entry(
        checks=_tooling('repo.policy.checks.cli.artifacts.noncanonical'),
        modules=_tooling('repo.policy.checks.artifacts.noncanonical_artifact_paths'),
    ),
    'optional_dependencies.toml': _surface_entry(
        checks=_tooling('repo.policy.checks.cli.dependencies.optional.usage'),
        modules=_tooling('repo.policy.checks.quality.optional_dependencies'),
    ),
    'owners.toml': _surface_entry(
        modules=_tooling('repo.runtime.ownership.mapping'),
    ),
    'package_build_targets.toml': _surface_entry(
        modules=_tooling('repo.package.metadata.build.policy'),
    ),
    'package_data_layout.toml': _surface_entry(
        modules=_tooling('repo.package.layout.policy'),
    ),
    'package_metadata.toml': _surface_entry(
        modules=_tooling(
            'repo.package.policy.topology.loading',
            'repo.paths.packages',
        ),
    ),
    'path_resolution_wrappers.toml': _surface_entry(
        checks=_tooling('repo.policy.checks.cli.paths.resolution_wrappers'),
        modules=_tooling(
            'repo.policy.checks.surfaces.paths.resolution_wrappers',
            'repo.policy.checks.surfaces.paths._resolution_wrappers.policy',
        ),
    ),
    'pipeline_specs.toml': _surface_entry(
        modules=_tooling('repo.policy.checks.command_surfaces.pipeline_specs'),
    ),
    'py36_compat.toml': _surface_entry(
        checks=_tooling('repo.policy.checks.cli.portability.py36'),
        modules=_tooling('repo.python_portability.py36'),
    ),
    'repo_root_layout.toml': _surface_entry(
        checks=_tooling('repo.policy.checks.cli.layout.filesystem.repo_root'),
        modules=_tooling('repo.policy.checks.artifacts.root.layout'),
    ),
    'resource_rules.toml': _surface_entry(
        modules=_tooling('repo.resource.governance'),
    ),
    'root_artifacts.toml': _surface_entry(
        checks=_tooling('repo.policy.checks.cli.artifacts.root'),
        modules=_tooling('repo.policy.checks.artifacts.root.artifacts'),
    ),
    'command_literals.toml': _surface_entry(
        checks=_tooling('repo.policy.checks.cli.command_surfaces.literals'),
        modules=_tooling('repo.policy.checks.command_surfaces.command_literals'),
    ),
    'execution_surface_private_access.toml': _surface_entry(
        checks=_tooling('repo.policy.checks.cli.boundaries.execution.surface_private_access'),
        modules=_tooling(
            'repo.policy.checks.command_surfaces.execution_surface_private_access',
            'repo.policy.checks.surfaces.boundaries.execution_surface_private_access',
        ),
    ),
    'section_governance.toml': _surface_entry(
        checks=_tooling('repo.section_governance.cli.sections'),
        modules=(
            'packages/di-effect-tooling/src/di_effect_tooling/repo/section_governance/policy/__init__.py',
        ),
    ),
    'skill_activation_contracts.toml': _surface_entry(
        checks=_tooling('repo.control_plane.checks.guidance.skill_activation'),
        modules=_tooling('repo.runtime.skill_activation.model.contracts'),
    ),
    'spec_deltas.toml': _surface_entry(
        checks=_tooling('repo.openspec_spec.cli.checks.spec_deltas'),
        modules=_tooling('repo.openspec_spec.delta.policy'),
    ),
}
_ALL_POLICY_CHECK_SURFACES = frozenset(
    path for policy_file in _POLICY_SURFACE_REGISTRY for path in policy_check_paths(policy_file)
)
_ALL_POLICY_MODULE_SURFACES = frozenset(
    path for policy_file in _POLICY_SURFACE_REGISTRY for path in policy_module_paths(policy_file)
)
