"""Portability-import cache inputs.

Responsibility: Define stable cache knobs and fingerprint inputs for portability-import checks.
Usage: Import from policy, runtime, and preflight entrypoints that persist portability-import fingerprints.
Boundary: Constants and input-path declarations only; no repo scanning or CLI behavior.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_tooling.repo.python_portability.capability_authority_policy import (
    PYTHON_PORTABILITY_AUTHORITY_POLICY_PATH,
)
from di_effect_tooling.repo.python_portability.py36 import PY36_COMPAT_POLICY_PATH

# ============================================================================
# Types and Constants
# ============================================================================

CACHE_ENV = 'DI_EFFECT_PORTABILITY_IMPORTS_CACHE'
CACHE_PATH_ENV = 'DI_EFFECT_PORTABILITY_IMPORTS_CACHE_PATH'
CACHE_VERSION = 1
DEFAULT_CACHE_PATH = Path('var/cache/repo/portability_imports.json')
PORTABILITY_IMPORT_CACHE_INPUT_PATHS = (
    Path(PYTHON_PORTABILITY_AUTHORITY_POLICY_PATH),
    Path(PY36_COMPAT_POLICY_PATH),
    Path('packages/di-effect-stdlib/src/di_effect_stdlib/io/path_scan.py'),
    Path('packages/di-effect-stdlib/src/di_effect_stdlib/io/text.py'),
    Path('packages/di-effect-tooling/src/di_effect_tooling/packaging/project_dependencies.py'),
    Path('packages/di-effect-tooling/src/di_effect_tooling/packaging/pyproject_io.py'),
    Path(
        'packages/di-effect-tooling/src/di_effect_tooling/repo/python_portability/capability_authority_policy.py'
    ),
    Path('packages/di-effect-tooling/src/di_effect_tooling/repo/python_portability/py36.py'),
    Path('packages/di-effect-tooling/src/di_effect_tooling/repo/paths/packages.py'),
    Path('packages/di-effect-tooling/src/di_effect_tooling/repo/python_ast/scan.py'),
)
