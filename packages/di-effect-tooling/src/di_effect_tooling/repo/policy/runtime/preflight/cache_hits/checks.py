"""Policy preflight cache-hit checks.

Responsibility: bind concrete policy checks to shared preflight cache-hit mechanics.
Usage: import from runtime step policy declarations.
Boundary: concrete check bindings only; cache mechanics live in core, entrypoints, and model.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.repo.package.boundaries.imports.cache_inputs as package_import_contracts_cache_inputs
import di_effect_tooling.repo.policy.checks.surfaces.boundaries.generic_private_slabs as generic_private_slabs
import di_effect_tooling.repo.policy.checks.surfaces.boundaries.private_symbol_access as private_symbol_access
import di_effect_tooling.repo.policy.checks.surfaces.imports.public as public_import_contracts
import di_effect_tooling.repo.policy.checks.surfaces.imports.style as import_style
import di_effect_tooling.repo.policy.contracts.imports.boundary.policy.settings as import_boundary_settings
import di_effect_tooling.repo.policy.contracts.imports.boundary.scope.files as import_boundary_scope
import di_effect_tooling.repo.policy.contracts.imports.packages as package_import_contracts_policy
import di_effect_tooling.repo.policy.contracts.imports.portability as portability_imports_policy
import di_effect_tooling.repo.python_portability.capability_authority_cache as capability_authority_cache
import di_effect_tooling.repo.python_portability.imports.policy as portability_imports_state
from di_effect_tooling.cli.metadata.package import collect_package_records_or_raise
from di_effect_tooling.cli.runtime_support.cache import load_cache_entries
from di_effect_tooling.repo.module.import_surface import resolve_module_file
from di_effect_tooling.repo.paths.packages import package_src_paths
from di_effect_tooling.repo.policy.contracts.imports.boundary.scope.fingerprint import (
    cache_key as import_boundary_cache_key,
)
from di_effect_tooling.repo.policy.contracts.imports.boundary.scope.fingerprint import (
    compute_fingerprint as compute_import_boundary_fingerprint,
)
from di_effect_tooling.repo.policy.runtime.preflight.cache_hits.bindings import (
    EntrypointCacheHitCheck,
)
from di_effect_tooling.repo.policy.runtime.preflight.cache_hits.bindings import (
    PathEntrypointCacheHitCheck,
)
from di_effect_tooling.repo.policy.runtime.preflight.cache_hits.core import (
    bound_cache_entry_matches,
)
from di_effect_tooling.repo.policy.runtime.preflight.cache_hits.core import cache_entry_matches
from di_effect_tooling.repo.policy.runtime.preflight.cache_hits.core import repo_state_entry_matches
from di_effect_tooling.repo.policy.runtime.preflight.cache_hits.core import (
    resolve_bound_cache_entries,
)
from di_effect_tooling.repo.policy.runtime.preflight.cache_hits.entrypoints import (
    resolve_probe_payload,
)
from di_effect_tooling.repo.policy.runtime.preflight.cache_hits.model import (
    PythonEntryPointProbeSpec,
)
from di_effect_tooling.repo.runtime.arguments.namespace import require_runtime_namespace

# ============================================================================
# Types and Constants
# ============================================================================

_IMPORT_BOUNDARY_CONTRACTS_MODULE = (
    'di_effect_tooling.repo.policy.checks.cli.boundaries.imports.contracts'
)
_PRIVATE_SYMBOL_ACCESS_MODULE = (
    'di_effect_tooling.repo.policy.checks.cli.boundaries.privacy.symbol_access'
)
_GENERIC_PRIVATE_SLABS_MODULE = (
    'di_effect_tooling.repo.policy.checks.cli.boundaries.privacy.generic_slabs'
)
_PYTHON_PORTABILITY_AUTHORITY_MODULE = (
    'di_effect_tooling.repo.policy.checks.cli.portability.capability_authority'
)
_MODULE_DEPENDENCY_CONTRACTS_MODULE = (
    'di_effect_tooling.repo.policy.checks.cli.dependencies.module_contracts'
)
_MODULE_DEPENDENCY_CONTRACTS_SCRIPT_REL = Path(
    'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/dependencies/module_contracts.py'
)
_PACKAGE_IMPORT_CONTRACTS_MODULE = 'di_effect_tooling.repo.package.cli.boundaries.imports'
_PACKAGE_IMPORT_CONTRACTS_ENTRYPOINT_REL = Path(
    'packages/di-effect-tooling/src/di_effect_tooling/repo/package/cli/boundaries/imports.py'
)
_PORTABILITY_IMPORTS_MODULE = 'di_effect_tooling.repo.policy.checks.cli.imports.portability'
_PORTABILITY_IMPORTS_SCRIPT_REL = Path(
    'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/imports/portability.py'
)
_IMPORT_STYLE_MODULE = 'di_effect_tooling.repo.policy.checks.cli.imports.style'
_PUBLIC_IMPORT_CONTRACTS_MODULE = 'di_effect_tooling.repo.policy.checks.cli.imports.public'
PORTABILITY_IMPORT_DEFAULTS = require_runtime_namespace(portability_imports_state.DEFAULTS)
_IMPORT_BOUNDARY_PROBE = PythonEntryPointProbeSpec.from_authority(
    import_boundary_settings,
    module=_IMPORT_BOUNDARY_CONTRACTS_MODULE,
)
_PRIVATE_SYMBOL_ACCESS_PROBE = PythonEntryPointProbeSpec.from_authority(
    private_symbol_access,
    module=_PRIVATE_SYMBOL_ACCESS_MODULE,
)
_GENERIC_PRIVATE_SLABS_PROBE = PythonEntryPointProbeSpec.from_authority(
    generic_private_slabs,
    module=_GENERIC_PRIVATE_SLABS_MODULE,
)
_PYTHON_PORTABILITY_AUTHORITY_PROBE = PythonEntryPointProbeSpec.from_authority(
    capability_authority_cache,
    module=_PYTHON_PORTABILITY_AUTHORITY_MODULE,
)
_PACKAGE_IMPORT_PROBE = PythonEntryPointProbeSpec.from_authority(
    package_import_contracts_cache_inputs,
    module=_PACKAGE_IMPORT_CONTRACTS_MODULE,
)
_PORTABILITY_IMPORTS_PROBE = PythonEntryPointProbeSpec.from_authority(
    PORTABILITY_IMPORT_DEFAULTS,
    module=_PORTABILITY_IMPORTS_MODULE,
    cache_env_attr='cache_env',
    cache_path_env_attr='cache_path_env',
    default_cache_path_attr='default_cache_path',
    cache_version_attr='cache_version',
)
_IMPORT_STYLE_PROBE = PythonEntryPointProbeSpec.from_authority(
    import_style,
    module=_IMPORT_STYLE_MODULE,
)
_PUBLIC_IMPORT_CONTRACTS_PROBE = PythonEntryPointProbeSpec.from_authority(
    public_import_contracts,
    module=_PUBLIC_IMPORT_CONTRACTS_MODULE,
)

# ============================================================================
# Public API
# ============================================================================


def import_boundary_contracts_preflight_cache_hit(
    root: Path,
    step: dict,
    step_env: dict[str, str],
) -> bool:
    """Return whether import-boundary cache can skip this step before spawn."""
    payload = resolve_probe_payload(
        step,
        step_env,
        spec=_IMPORT_BOUNDARY_PROBE,
    )
    if payload is None:
        return False
    boundary_files = import_boundary_scope.resolve_boundary_files(root)
    entrypoint_path = resolve_module_file(root, _IMPORT_BOUNDARY_CONTRACTS_MODULE)
    if entrypoint_path is None:
        return False
    fingerprint = compute_import_boundary_fingerprint(
        root,
        boundary_files,
        script_path=entrypoint_path.resolve(),
    )
    return bound_cache_entry_matches(
        root,
        step_env,
        binding=_IMPORT_BOUNDARY_PROBE.binding,
        load_entries=load_cache_entries,
        key=import_boundary_cache_key(boundary_files, root=root),
        fingerprint=fingerprint,
    )


def module_dependency_contracts_preflight_cache_hit(
    root: Path,
    step: dict,
    step_env: dict[str, str],
) -> bool:
    """Return whether module-dependency cache can skip this step before spawning a process."""
    import di_effect_tooling.repo.module.cache_inputs as module_dependency_cache_inputs
    import di_effect_tooling.repo.policy.contracts.dependencies.modules as module_dependency_contracts_logic

    probe_spec = PythonEntryPointProbeSpec.from_authority(
        module_dependency_cache_inputs,
        module=_MODULE_DEPENDENCY_CONTRACTS_MODULE,
    )
    payload = resolve_probe_payload(
        step,
        step_env,
        spec=probe_spec,
    )
    if payload is None:
        return False
    requested_paths = [Path(item) for item in payload]
    governed_files = list(
        module_dependency_contracts_logic.iter_governed_python_files(
            root,
            requested_paths or None,
        )
    )
    fingerprint = module_dependency_contracts_logic.compute_fingerprint(
        root,
        governed_files,
        input_paths=module_dependency_cache_inputs.MODULE_DEPENDENCY_CONTRACTS_CACHE_INPUT_PATHS,
        script_path=root / _MODULE_DEPENDENCY_CONTRACTS_SCRIPT_REL,
    )
    return bound_cache_entry_matches(
        root,
        step_env,
        binding=probe_spec.binding,
        load_entries=load_cache_entries,
        key=module_dependency_contracts_logic.cache_key(governed_files, root=root),
        fingerprint=fingerprint,
    )


def package_import_contracts_preflight_cache_hit(
    root: Path,
    step: dict,
    step_env: dict[str, str],
) -> bool:
    """Return whether package-import-contract cache can skip this step before spawn."""
    payload = resolve_probe_payload(
        step,
        step_env,
        spec=_PACKAGE_IMPORT_PROBE,
    )
    if payload is None:
        return False
    requested_paths = [Path(item) for item in payload]

    try:
        package_records = package_import_contracts_policy.resolve_selected_package_records(
            root,
            collect_package_records_or_raise(root=root),
            requested_paths,
        )
        package_dirs = [package.directory for package in package_records]
    except (SystemExit, OSError, TypeError, ValueError, RuntimeError):
        return False

    fingerprint = package_import_contracts_policy.compute_fingerprint(
        root,
        package_dirs,
        script_path=root / _PACKAGE_IMPORT_CONTRACTS_ENTRYPOINT_REL,
    )
    return bound_cache_entry_matches(
        root,
        step_env,
        binding=_PACKAGE_IMPORT_PROBE.binding,
        load_entries=load_cache_entries,
        key=package_import_contracts_policy.cache_key(package_dirs, root=root),
        fingerprint=fingerprint,
    )


def portability_imports_preflight_cache_hit(
    root: Path,
    step: dict,
    step_env: dict[str, str],
) -> bool:
    """Return whether portability-import cache can skip this step before spawning a process."""
    payload = resolve_probe_payload(
        step,
        step_env,
        spec=_PORTABILITY_IMPORTS_PROBE,
    )
    if payload is None:
        return False
    requested_paths = [Path(item) for item in payload]
    package_targets = [(src.resolve(), src.parent.resolve()) for src in package_src_paths(root)]
    targets = portability_imports_policy.resolve_scan_targets(
        root,
        requested_paths or None,
        package_roots=[src for src, _package_dir in package_targets],
        extra_paths=PORTABILITY_IMPORT_DEFAULTS.extra_paths,
    )
    cache_entries = resolve_bound_cache_entries(
        root,
        step_env,
        binding=_PORTABILITY_IMPORTS_PROBE.binding,
        load_entries=load_cache_entries,
    )
    cache_key = portability_imports_policy.cache_key(targets, root=root)
    repo_state = portability_imports_policy.compute_portability_repo_state(
        root,
        targets,
        package_targets,
        script_path=root / _PORTABILITY_IMPORTS_SCRIPT_REL,
        env=step_env,
    )
    if repo_state_entry_matches(
        root,
        cache_entries,
        key=cache_key,
        scope=portability_imports_policy.portability_repo_state_scope(
            root,
            targets,
            package_targets,
            root / _PORTABILITY_IMPORTS_SCRIPT_REL,
        ),
        current_state=repo_state,
    ):
        return True
    fingerprint = portability_imports_policy.compute_fingerprint(
        root,
        targets,
        package_targets,
        script_path=root / _PORTABILITY_IMPORTS_SCRIPT_REL,
    )
    if not fingerprint:
        return False
    return cache_entry_matches(
        cache_entries,
        cache_key,
        fingerprint,
    )


def python_portability_authority_preflight_cache_hit(
    root: Path,
    step: dict,
    step_env: dict[str, str],
) -> bool:
    """Return whether portability-authority cache can skip without a full scan."""
    payload = resolve_probe_payload(step, step_env, spec=_PYTHON_PORTABILITY_AUTHORITY_PROBE)
    if payload is None or payload:
        return False
    cache_entries = resolve_bound_cache_entries(
        root,
        step_env,
        binding=_PYTHON_PORTABILITY_AUTHORITY_PROBE.binding,
        load_entries=load_cache_entries,
    )
    repo_state = capability_authority_cache.compute_python_portability_authority_repo_state(
        root,
        env=step_env,
    )
    if repo_state_entry_matches(
        root,
        cache_entries,
        key=capability_authority_cache.CACHE_KEY,
        scope=capability_authority_cache.repo_state_scope(root),
        current_state=repo_state,
    ):
        return True

    fingerprint = capability_authority_cache.compute_python_portability_authority_fingerprint(root)
    if not fingerprint:
        return False
    return cache_entry_matches(
        cache_entries,
        capability_authority_cache.CACHE_KEY,
        fingerprint,
    )


# ============================================================================
# Module State
# ============================================================================

PRIVATE_SYMBOL_ACCESS_PREFLIGHT_CACHE_HIT = EntrypointCacheHitCheck(
    _PRIVATE_SYMBOL_ACCESS_PROBE,
    private_symbol_access.CACHE_KEY,
    private_symbol_access,
    'compute_private_symbol_access_fingerprint',
)
GENERIC_PRIVATE_SLABS_PREFLIGHT_CACHE_HIT = EntrypointCacheHitCheck(
    _GENERIC_PRIVATE_SLABS_PROBE,
    generic_private_slabs.CACHE_KEY,
    generic_private_slabs,
    'compute_generic_private_slab_fingerprint',
)
PYTHON_PORTABILITY_AUTHORITY_PREFLIGHT_CACHE_HIT = python_portability_authority_preflight_cache_hit
IMPORT_STYLE_PREFLIGHT_CACHE_HIT = PathEntrypointCacheHitCheck(
    _IMPORT_STYLE_PROBE,
    import_style.CACHE_KEY,
    import_style,
    'compute_import_style_fingerprint',
)
PUBLIC_IMPORT_CONTRACTS_PREFLIGHT_CACHE_HIT = PathEntrypointCacheHitCheck(
    _PUBLIC_IMPORT_CONTRACTS_PROBE,
    public_import_contracts.CACHE_KEY,
    public_import_contracts,
    'compute_public_import_contract_fingerprint',
)
