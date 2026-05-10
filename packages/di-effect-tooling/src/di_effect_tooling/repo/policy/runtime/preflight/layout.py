"""Layout policy preflight probes.

Responsibility: Short-circuit cached layout checks before process spawning.
Usage: Imported by the policy preflight dispatcher for layout step identities.
Boundary: Probe layout caches only; concrete checks own fingerprints and cache storage.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import List

import di_effect_tooling.repo.module_layout.cache as module_layout_cache
import di_effect_tooling.repo.module_layout.normalization.control as module_layout_normalization
import di_effect_tooling.repo.module_layout.runtime as module_layout_runtime
from di_effect_tooling.cli.runtime_support.cache import load_cache_entries
from di_effect_tooling.repo.module.import_surface import resolve_module_file
from di_effect_tooling.repo.module_layout.checker import check_file
from di_effect_tooling.repo.module_layout.checker import load_schema as load_module_layout_schema

from .cache_hits.core import cache_entry_matches
from .cache_hits.core import env_mapping_enabled
from .cache_hits.core import repo_state_entry_matches
from .cache_hits.core import resolve_bound_cache_entries
from .cache_hits.entrypoints import resolve_probe_payload
from .cache_hits.model import PythonEntryPointProbeSpec

# ============================================================================
# Types and Constants
# ============================================================================

_MODULE_LAYOUT_MODULE = 'di_effect_tooling.repo.policy.checks.cli.layout.module_layout'
_MODULE_LAYOUT_PROBE = PythonEntryPointProbeSpec.from_authority(
    module_layout_cache,
    module=_MODULE_LAYOUT_MODULE,
)
_SUPPORTED_FULL_SCOPE_FLAGS = frozenset({'--cache'})
_SCHEMA_REL_PATH = Path('rules/lint/module_layout.schema.json')
_MODULE_LAYOUT_PACKAGE_ROOT = Path(module_layout_runtime.__file__).resolve().parent

# ============================================================================
# Public API
# ============================================================================


def module_layout_preflight_cache_hit(
    root: Path,
    step: dict,
    step_env: Dict[str, str],
) -> bool:
    """Return whether full module-layout cache can skip this step before spawn."""
    payload = resolve_probe_payload(step, step_env, spec=_MODULE_LAYOUT_PROBE)
    if payload is None or not _full_scope_cache_payload_supported(payload):
        return False
    if not env_mapping_enabled(step_env, 'DI_EFFECT_MODULE_LAYOUT_FULL', default=False):
        return False
    try:
        schema_path = root / _SCHEMA_REL_PATH
        schema = load_module_layout_schema(schema_path, root=root)
    except (FileNotFoundError, OSError, TypeError, ValueError):
        return False
    entrypoint_path = resolve_module_file(root, _MODULE_LAYOUT_MODULE)
    if entrypoint_path is None:
        return False
    cache_entries = resolve_bound_cache_entries(
        root,
        step_env,
        binding=_MODULE_LAYOUT_PROBE.binding,
        load_entries=load_cache_entries,
    )
    policy_paths = _module_layout_policy_input_paths()
    repo_state = module_layout_cache.compute_repo_state(
        root,
        schema,
        command_path=entrypoint_path,
        schema_path=schema_path,
        policy_paths=policy_paths,
        env=step_env,
    )
    if repo_state_entry_matches(
        root,
        cache_entries,
        key=module_layout_cache.CACHE_KEY,
        scope=module_layout_cache.repo_state_scope(
            schema,
            command_path=entrypoint_path,
            schema_path=schema_path,
            policy_paths=policy_paths,
        ),
        current_state=repo_state,
    ):
        return True
    target_files = module_layout_runtime.resolve_targets(root, schema)
    fingerprint = module_layout_cache.compute_fingerprint(
        target_files,
        schema,
        command_path=entrypoint_path,
        schema_path=schema_path,
        policy_paths=policy_paths,
    )
    if not fingerprint:
        return False
    return cache_entry_matches(
        cache_entries,
        key=module_layout_cache.CACHE_KEY,
        fingerprint=fingerprint,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _full_scope_cache_payload_supported(payload: List[str]) -> bool:
    if not payload:
        return True
    return all(token in _SUPPORTED_FULL_SCOPE_FLAGS for token in payload)


def _module_layout_policy_input_paths() -> List[Path]:
    paths = {
        Path(check_file.__code__.co_filename).resolve(),
        Path(module_layout_normalization.__file__).resolve(),
        Path(module_layout_runtime.__file__).resolve(),
    }
    if _MODULE_LAYOUT_PACKAGE_ROOT.exists():
        paths.update(
            path.resolve() for path in _MODULE_LAYOUT_PACKAGE_ROOT.rglob('*.py') if path.is_file()
        )
    return sorted(paths, key=lambda path: path.as_posix())
