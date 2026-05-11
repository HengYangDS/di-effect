"""Module-dependency cache inputs.

Responsibility: Define stable cache knobs and fingerprint inputs for module-dependency contracts.
Usage: Import from preflight and contract-check entrypoints that persist module-dependency fingerprints.
Boundary: Constants and input-path declarations only; no repo scanning or CLI behavior.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

# ============================================================================
# Types and Constants
# ============================================================================

CACHE_ENV = 'DI_EFFECT_MODULE_DEPENDENCY_CONTRACTS_CACHE'
CACHE_PATH_ENV = 'DI_EFFECT_MODULE_DEPENDENCY_CONTRACTS_CACHE_PATH'
CACHE_VERSION = 1
DEFAULT_CACHE_PATH = Path('var/cache/repo/module_dependency_contracts.json')
MODULE_DEPENDENCY_CONTRACTS_CACHE_INPUT_PATHS = (
    Path('.config/tooling/repo/module_dependency_contracts.toml'),
    Path('packages/di-effect-tooling/src/di_effect_tooling/repo/module/import_surface.py'),
    Path('packages/di-effect-tooling/src/di_effect_tooling/repo/module/dependency_policy.py'),
    Path('packages/di-effect-tooling/src/di_effect_tooling/repo/module/ownership.py'),
    Path('packages/di-effect-tooling/src/di_effect_tooling/repo/python_ast/scan.py'),
)
