"""Policy preflight cache-hit checks.

Responsibility: bind concrete policy checks to shared preflight cache-hit mechanics.
Usage: import from runtime step policy declarations.
Boundary: concrete check bindings only; cache mechanics live in core, entrypoints, and model.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional

import di_effect_tooling.repo.package.boundaries.imports.cache_inputs as package_import_contracts_cache_inputs
import di_effect_tooling.repo.policy.checks.surfaces.boundaries.private_symbol_access as private_symbol_access
import di_effect_tooling.repo.policy.checks.surfaces.imports.public as public_import_contracts
import di_effect_tooling.repo.policy.checks.surfaces.imports.style as import_style
import di_effect_tooling.repo.policy.contracts.imports.boundary.policy.settings as import_boundary_settings
import di_effect_tooling.repo.policy.contracts.imports.boundary.scope.files as import_boundary_scope
import di_effect_tooling.repo.policy.contracts.imports.packages as package_import_contracts_policy
import di_effect_tooling.repo.policy.contracts.imports.portability as portability_imports_policy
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
from di_effect_tooling.repo.policy.runtime.preflight.cache_hits.core import (
    bound_cache_entry_matches,
)
from di_effect_tooling.repo.policy.runtime.preflight.cache_hits.core import cache_entry_matches
from di_effect_tooling.repo.policy.runtime.preflight.cache_hits.core import (
    resolve_bound_cache_entries,
)
from di_effect_tooling.repo.policy.runtime.preflight.cache_hits.entrypoints import (
    entrypoint_cache_hit,
)
from di_effect_tooling.repo.policy.runtime.preflight.cache_hits.entrypoints import (
    resolve_probe_payload,
)
from di_effect_tooling.repo.policy.runtime.preflight.cache_hits.model import (
    PythonEntryPointProbeSpec,
)
from di_effect_tooling.repo.runtime.arguments.namespace import require_runtime_namespace
from di_effect_tooling.runtime.shape import mapping_or_empty

# ============================================================================
# Types and Constants
# ============================================================================

_IMPORT_BOUNDARY_CONTRACTS_MODULE = (
    'di_effect_tooling.repo.policy.checks.cli.boundaries.imports.contracts'
)
_PRIVATE_SYMBOL_ACCESS_MODULE = (
    'di_effect_tooling.repo.policy.checks.cli.boundaries.privacy.symbol_access'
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
    step_env: Dict[str, str],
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
        key=import_boundary_cache_key(boundary_files),
        fingerprint=fingerprint,
    )


def private_symbol_access_preflight_cache_hit(
    root: Path,
    step: dict,
    step_env: Dict[str, str],
) -> bool:
    """Return whether private-symbol access cache can skip this step before spawn."""
    return entrypoint_cache_hit(
        root,
        step,
        step_env,
        spec=_PRIVATE_SYMBOL_ACCESS_PROBE,
        load_entries=load_cache_entries,
        key=private_symbol_access.CACHE_KEY,
        fingerprint=private_symbol_access.compute_private_symbol_access_fingerprint,
    )


def module_dependency_contracts_preflight_cache_hit(
    root: Path,
    step: dict,
    step_env: Dict[str, str],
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
        key=module_dependency_contracts_logic.cache_key(governed_files),
        fingerprint=fingerprint,
    )


def package_import_contracts_preflight_cache_hit(
    root: Path,
    step: dict,
    step_env: Dict[str, str],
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
        key=package_import_contracts_policy.cache_key(package_dirs),
        fingerprint=fingerprint,
    )


def portability_imports_preflight_cache_hit(
    root: Path,
    step: dict,
    step_env: Dict[str, str],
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
    cached = mapping_or_empty(cache_entries.get(portability_imports_policy.cache_key(targets)))
    if cached:
        repo_state = portability_imports_policy.compute_portability_repo_state(
            root,
            targets,
            package_targets,
            script_path=root / _PORTABILITY_IMPORTS_SCRIPT_REL,
            env=step_env,
        )
        if repo_state is not None and cached.get('repo_state') == repo_state:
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
        portability_imports_policy.cache_key(targets),
        fingerprint,
    )


def import_style_preflight_cache_hit(
    root: Path,
    step: dict,
    step_env: Dict[str, str],
) -> bool:
    """Return whether import-style cache can skip this step before spawn."""
    paths = _resolve_probe_paths(step, step_env, spec=_IMPORT_STYLE_PROBE)
    if paths is None:
        return False
    return bound_cache_entry_matches(
        root,
        step_env,
        binding=_IMPORT_STYLE_PROBE.binding,
        load_entries=load_cache_entries,
        key=import_style.CACHE_KEY,
        fingerprint=import_style.compute_import_style_fingerprint(root, paths),
    )


def public_import_contracts_preflight_cache_hit(
    root: Path,
    step: dict,
    step_env: Dict[str, str],
) -> bool:
    """Return whether public-import-contract cache can skip this step before spawn."""
    paths = _resolve_probe_paths(step, step_env, spec=_PUBLIC_IMPORT_CONTRACTS_PROBE)
    if paths is None:
        return False
    return bound_cache_entry_matches(
        root,
        step_env,
        binding=_PUBLIC_IMPORT_CONTRACTS_PROBE.binding,
        load_entries=load_cache_entries,
        key=public_import_contracts.CACHE_KEY,
        fingerprint=public_import_contracts.compute_public_import_contract_fingerprint(
            root,
            paths,
        ),
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_probe_paths(
    step: dict,
    step_env: Dict[str, str],
    *,
    spec: PythonEntryPointProbeSpec,
) -> Optional[List[str]]:
    payload = resolve_probe_payload(step, step_env, spec=spec)
    if payload is None:
        return None
    if any(str(token).startswith('-') for token in payload):
        return None
    return [str(token) for token in payload if str(token).strip()]
