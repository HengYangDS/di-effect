"""Package-import cache inputs.

Responsibility: Define stable cache knobs and fingerprint inputs for package-import contracts.
Usage: Import from preflight, policy, and CLI entrypoints that persist package-import fingerprints.
Boundary: Constants and input-path declarations only; no repo scanning or CLI behavior.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

# ============================================================================
# Types and Constants
# ============================================================================

CACHE_ENV = 'DI_EFFECT_PACKAGE_IMPORT_CONTRACTS_CACHE'
CACHE_PATH_ENV = 'DI_EFFECT_PACKAGE_IMPORT_CONTRACTS_CACHE_PATH'
CACHE_VERSION = 1
DEFAULT_CACHE_PATH = Path('var/cache/repo/package_import_contracts.json')
PACKAGE_IMPORT_CONTRACTS_CACHE_INPUT_PATHS = (
    Path('.config/tooling/repo/assembly_dependency_contracts.toml'),
    Path('packages/di-effect-stdlib/src/di_effect_stdlib/io/path_scan.py'),
    Path('packages/di-effect-stdlib/src/di_effect_stdlib/io/text.py'),
    Path('packages/di-effect-stdlib/src/di_effect_stdlib/packaging/requirements.py'),
    Path('packages/di-effect-tooling/src/di_effect_tooling/packaging/project_dependencies.py'),
    Path('packages/di-effect-tooling/src/di_effect_tooling/packaging/pyproject_io.py'),
    Path(
        'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/contracts/dependencies/assembly.py'
    ),
    Path(
        'packages/di-effect-tooling/src/di_effect_tooling/repo/package/boundaries/imports/discovery.py'
    ),
    Path(
        'packages/di-effect-tooling/src/di_effect_tooling/repo/package/boundaries/imports/evaluation.py'
    ),
    Path(
        'packages/di-effect-tooling/src/di_effect_tooling/repo/package/boundaries/imports/model.py'
    ),
    Path(
        'packages/di-effect-tooling/src/di_effect_tooling/repo/package/boundaries/imports/rendering.py'
    ),
    Path('packages/di-effect-tooling/src/di_effect_tooling/repo/package/inventory/records.py'),
    Path('packages/di-effect-tooling/src/di_effect_tooling/repo/package/inventory/dependencies.py'),
    Path('packages/di-effect-tooling/src/di_effect_tooling/repo/package/inventory/selection.py'),
    Path('packages/di-effect-tooling/src/di_effect_tooling/repo/paths/packages.py'),
    Path('packages/di-effect-tooling/src/di_effect_tooling/repo/python_ast/scan.py'),
)
