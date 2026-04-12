"""Module-dependency policy state.

Responsibility: Export shared constants and derived data for module-dependency contracts.
Usage: Import policy-stage state from repo policy and check modules.
Boundary: Pure policy/state derivation only; no repo scanning or CLI.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

# ============================================================================
# Module State
# ============================================================================

CACHE_ENV = 'DI_EFFECT_MODULE_DEPENDENCY_CONTRACTS_CACHE'
CACHE_PATH_ENV = 'DI_EFFECT_MODULE_DEPENDENCY_CONTRACTS_CACHE_PATH'
CACHE_VERSION = 1
DEFAULT_CACHE_PATH = Path('var/cache/repo/module_dependency_contracts.json')
MODULE_DEPENDENCY_CONTRACTS_CACHE_INPUT_PATHS = (
    Path('packages/di-effect-tooling/src/di_effect_tooling/repo/import_surface_analysis.py'),
    Path(
        'packages/di-effect-tooling/src/di_effect_tooling/repo/module_dependency_contracts_policy.py'
    ),
    Path('packages/di-effect-tooling/src/di_effect_tooling/repo/module_scope_analysis.py'),
    Path('packages/di-effect-tooling/src/di_effect_tooling/repo/python_ast_scan.py'),
)
