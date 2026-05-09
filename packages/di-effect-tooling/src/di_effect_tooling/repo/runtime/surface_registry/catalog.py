"""Repository surface-registry catalog.

Responsibility: define canonical surface module catalogs and source-path mappings.
Usage: import from policy, inventory, and runtime path helpers that need tracked surface registry
data.
Boundary: registry data assembly only; no filesystem inspection, package loading, or command
execution.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import FrozenSet
from typing import Iterable
from typing import Tuple

from di_effect_tooling.repo.runtime.command_plane_registry.catalog import (
    iter_command_plane_command_specs,
)
from di_effect_tooling.repo.runtime.surface_registry.module_paths import surface_module_source_path
from di_effect_tooling.repo.runtime.surface_registry.module_paths import surface_source_module_token
from di_effect_tooling.repo.runtime.surface_registry.policy_surfaces import (
    policy_check_surface_paths,
)

# ============================================================================
# Private Helpers
# ============================================================================


def _prefixed_modules(module_prefix: str, suffixes: Tuple[str, ...]) -> Tuple[str, ...]:
    return tuple(f'{module_prefix}{suffix}' for suffix in suffixes)


def _build_source_paths_by_surface_id() -> Dict[str, str]:
    mapping: Dict[str, str] = {}
    for spec in iter_command_plane_command_specs():
        surface_id = str(spec.surface_id or '').strip()
        source_path = surface_module_source_path(spec.module)
        if not surface_id or not source_path:
            continue
        mapping[surface_id] = source_path
    return mapping


def _surface_module_source_paths(modules: Iterable[str]) -> FrozenSet[str]:
    return frozenset(
        source_path
        for module in modules
        for source_path in (surface_module_source_path(module),)
        if source_path
    )


def _build_tracked_canonical_surface_source_paths() -> FrozenSet[str]:
    paths = set(COMMAND_PLANE_SOURCE_PATHS)
    paths.update(_surface_module_source_paths(TRACKED_PACKAGE_CLI_SURFACE_MODULES))
    return frozenset(paths)


def _unique_tokens(tokens: Tuple[str, ...]) -> Tuple[str, ...]:
    unique = []
    seen = set()
    for token in tokens:
        normalized = str(token or '').strip()
        if not normalized or normalized in seen:
            continue
        seen.add(normalized)
        unique.append(normalized)
    return tuple(unique)


def _iter_policy_check_cli_surface_paths() -> Tuple[str, ...]:
    return tuple(
        path
        for path in policy_check_surface_paths()
        if path.startswith(_POLICY_CHECK_CLI_SOURCE_ROOT)
    )


def _tracked_policy_backed_check_cli_modules() -> Tuple[str, ...]:
    return _unique_tokens(
        tuple(surface_source_module_token(path) for path in _iter_policy_check_cli_surface_paths())
    )


# ============================================================================
# Module State
# ============================================================================

_POLICY_CHECK_CLI_SOURCE_ROOT = (
    'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/'
)
_TRACKED_NON_POLICY_CHECK_CLI_MODULES = (
    *_prefixed_modules(
        'di_effect_tooling.repo.policy.checks.cli.boundaries.privacy.',
        ('generic_slabs',),
    ),
    *_prefixed_modules(
        'di_effect_tooling.repo.policy.checks.cli.format.',
        ('template_schema',),
    ),
    *_prefixed_modules(
        'di_effect_tooling.repo.policy.checks.cli.governance.',
        (
            'migration.allowlist',
            'migration.closure',
            'naming.semantic',
        ),
    ),
    *_prefixed_modules(
        'di_effect_tooling.repo.policy.checks.cli.imports.',
        (
            'portability',
            'public',
            'style',
        ),
    ),
    *_prefixed_modules(
        'di_effect_tooling.repo.policy.checks.cli.paths.',
        ('glob_selectors',),
    ),
    *_prefixed_modules(
        'di_effect_tooling.repo.policy.checks.cli.command_surfaces.',
        ('entrypoint_bootstrap',),
    ),
)
_TRACKED_POLICY_CHECK_CLI_MODULES = (
    *_tracked_policy_backed_check_cli_modules(),
    *_TRACKED_NON_POLICY_CHECK_CLI_MODULES,
)
_TRACKED_CI_EMULATION_SURFACES = _prefixed_modules(
    'di_effect_tooling.repo.ci.emulation.',
    (
        'act',
        'control',
        'gitlab_local',
    ),
)
_TRACKED_WORKFLOW_EXECUTION_SURFACES = _prefixed_modules(
    'di_effect_tooling.workflow.execution.',
    (
        'agentic_workflow',
        'delivery.control',
        'examples',
        'snapshots.daily.control',
    ),
)
_TRACKED_DOCS_CHECK_COMMAND_SURFACES = (
    'di_effect_tooling.docs.checks.commands.content',
    'di_effect_tooling.docs.checks.commands.governance',
    'di_effect_tooling.docs.checks.commands.quality',
)
_EXPLICIT_TRACKED_CANONICAL_SURFACE_MODULES = (
    'di_effect_tooling.repo.autonomy.runtime.single_agent.__main__',
    *_TRACKED_DOCS_CHECK_COMMAND_SURFACES,
    'di_effect_tooling.repo.host_env.control',
    *_TRACKED_POLICY_CHECK_CLI_MODULES,
    'di_effect_tooling.repo.requirements.control',
    'di_effect_tooling.work_tracking.runtime.cli.provider',
)
_ADDITIONAL_TRACKED_CANONICAL_SURFACE_MODULES = (
    'di_effect_tooling.repo.autonomy.acceptance.problem_triggered.control',
    *_TRACKED_CI_EMULATION_SURFACES,
    'di_effect_tooling.repo.compliance.reporting.control',
    'di_effect_tooling.repo.compliance.reporting.diff',
    'di_effect_tooling.repo.compliance.reporting.format_migration',
    'di_effect_tooling.repo.package.build.control',
    'di_effect_tooling.tests.matrix.tox',
    *_TRACKED_WORKFLOW_EXECUTION_SURFACES,
)
TRACKED_CANONICAL_SURFACE_MODULES = frozenset(
    _EXPLICIT_TRACKED_CANONICAL_SURFACE_MODULES + _ADDITIONAL_TRACKED_CANONICAL_SURFACE_MODULES
)
TRACKED_PACKAGE_CLI_SURFACE_MODULES = TRACKED_CANONICAL_SURFACE_MODULES
COMMAND_PLANE_SOURCE_PATHS_BY_SURFACE_ID = _build_source_paths_by_surface_id()
COMMAND_PLANE_SOURCE_PATHS = frozenset(COMMAND_PLANE_SOURCE_PATHS_BY_SURFACE_ID.values())
TRACKED_CANONICAL_SURFACE_SOURCE_PATHS = _build_tracked_canonical_surface_source_paths()
