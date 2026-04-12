"""Package-import policy state.

Responsibility: Export shared constants and derived data for package-import contracts.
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

CACHE_ENV = 'DI_EFFECT_PACKAGE_IMPORT_CONTRACTS_CACHE'
CACHE_PATH_ENV = 'DI_EFFECT_PACKAGE_IMPORT_CONTRACTS_CACHE_PATH'
CACHE_VERSION = 1
DEFAULT_CACHE_PATH = Path('var/cache/repo/package_import_contracts.json')
PACKAGE_IMPORT_CONTRACTS_CACHE_INPUT_PATHS = (
    Path('packages/di-effect-stdlib/src/di_effect_stdlib/io/path_scan.py'),
    Path('packages/di-effect-stdlib/src/di_effect_stdlib/io/text.py'),
    Path('packages/di-effect-stdlib/src/di_effect_stdlib/packaging/requirements.py'),
    Path('packages/di-effect-tooling/src/di_effect_tooling/packaging/project_dependencies.py'),
    Path('packages/di-effect-tooling/src/di_effect_tooling/packaging/pyproject_io.py'),
    Path(
        'packages/di-effect-tooling/src/di_effect_tooling/repo/assembly_dependency_contracts_policy.py'
    ),
    Path('packages/di-effect-tooling/src/di_effect_tooling/repo/package_catalog.py'),
    Path('packages/di-effect-tooling/src/di_effect_tooling/repo/packages.py'),
    Path('packages/di-effect-tooling/src/di_effect_tooling/repo/python_ast_scan.py'),
)
