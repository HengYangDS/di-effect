"""Import-boundary contract settings and fingerprint inputs."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

# ============================================================================
# Types and Constants
# ============================================================================

CACHE_ENV = 'DI_EFFECT_IMPORT_BOUNDARY_CONTRACTS_CACHE'
CACHE_PATH_ENV = 'DI_EFFECT_IMPORT_BOUNDARY_CONTRACTS_CACHE_PATH'
CACHE_VERSION = 1
DEFAULT_CACHE_PATH = Path('var/cache/repo/import_boundary_contracts.json')
IMPORT_BOUNDARY_CONTRACTS_POLICY_ENV = 'DI_EFFECT_IMPORT_BOUNDARY_CONTRACTS_PATH'
IMPORT_BOUNDARY_CONTRACTS_POLICY_DEFAULT_PATH = Path(
    '.config/tooling/repo/import_boundary_contracts.toml'
)
IMPORT_BOUNDARY_CONTRACTS_POLICY_PATH = IMPORT_BOUNDARY_CONTRACTS_POLICY_DEFAULT_PATH.as_posix()
IMPORT_BOUNDARY_CACHE_INPUT_PATHS = (
    Path('.config/tooling/repo/import_boundary_contracts.toml'),
    Path('.config/tooling/repo/package_metadata.toml'),
    Path('packages/di-effect-stdlib/src/di_effect_stdlib/io/path_scan.py'),
    Path('packages/di-effect-stdlib/src/di_effect_stdlib/io/text.py'),
    Path('packages/di-effect-tooling/src/di_effect_tooling/git/commands/changes.py'),
    Path('packages/di-effect-tooling/src/di_effect_tooling/git/commands/files.py'),
    Path('packages/di-effect-tooling/src/di_effect_tooling/git/commands/refs.py'),
    Path('packages/di-effect-tooling/src/di_effect_tooling/repo/package/policy/topology.py'),
    Path(
        'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/contracts/imports/boundary/policy.py'
    ),
    Path(
        'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/contracts/imports/boundary/rows.py'
    ),
    Path(
        'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/contracts/imports/boundary/scope.py'
    ),
    Path(
        'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/contracts/imports/boundary/fingerprint.py'
    ),
    Path('packages/di-effect-tooling/src/di_effect_tooling/repo/python_ast/scan.py'),
)
IMPORT_BOUNDARY_LAZY_POLICY_ATTRIBUTE_NAMES = (
    'IMPORT_BOUNDARY_SCAN_ROOTS',
    'IMPORT_BOUNDARY_INTERNAL_MODULE_EXEMPT_PATH_PREFIXES',
    'IMPORT_BOUNDARY_FORBIDDEN_INTERNAL_MODULE_PREFIXES',
    'IMPORT_BOUNDARY_FORBIDDEN_CORE_PRIMITIVE_CLASS_NAMES',
    'IMPORT_BOUNDARY_FORBIDDEN_MODULE_IMPORT_ROWS',
    'IMPORT_BOUNDARY_CONTRACTS_TARGET_ASSET_KIND',
    'IMPORT_BOUNDARY_CONTRACTS_TARGET_SURFACE_ROLE',
    'IMPORT_BOUNDARY_SOURCE_SCOPE_ROWS',
    'IMPORT_BOUNDARY_ALLOWED_TARGET_IDS_BY_PATH_PREFIX',
    'IMPORT_BOUNDARY_ALLOWED_TARGET_PACKAGES_BY_PATH_PREFIX',
)
