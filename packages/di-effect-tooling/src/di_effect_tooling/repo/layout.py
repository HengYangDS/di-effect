"""Repository layout constants.

Responsibility: Define canonical repo directory names and core package identifiers.
Usage: Import constants from di_effect_tooling.repo.layout.
Boundary: Constants only; no filesystem access.
"""

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'ARTIFACTS_DIRNAME',
    'BENCHMARKS_DIRNAME',
    'CLI_PACKAGE',
    'COMPAT_PACKAGE',
    'CONFIG_DIRNAME',
    'CORE_PACKAGE',
    'CACHE_DIRNAME',
    'DATA_PACKAGE',
    'DATA_DIRNAME',
    'DOCS_DIRNAME',
    'EVIDENCE_DIRNAME',
    'EXAMPLES_DIRNAME',
    'HYPOTHESIS_DIRNAME',
    'PACKAGES_DIRNAME',
    'PLUGINS_DIRNAME',
    'PYCACHE_DIRNAME',
    'REPORTS_DIRNAME',
    'SCRIPTS_DIRNAME',
    'TESTS_DIRNAME',
    'TMP_DIRNAME',
    'TOOLS_DIRNAME',
    'TOOLS_STATE_DIRNAME',
    'VAR_DIRNAME',
    'VENV_DIRNAME',
]

# ============================================================================
# Types and Constants
# ============================================================================

PACKAGES_DIRNAME = 'packages'
DOCS_DIRNAME = 'docs'
SCRIPTS_DIRNAME = 'scripts'
TOOLS_DIRNAME = 'tools'
EXAMPLES_DIRNAME = 'examples'
TESTS_DIRNAME = 'tests'
VAR_DIRNAME = 'var'
CACHE_DIRNAME = 'cache'
VENV_DIRNAME = 'venvs'
PYCACHE_DIRNAME = 'pycache'
HYPOTHESIS_DIRNAME = 'hypothesis'
ARTIFACTS_DIRNAME = 'artifacts'
BENCHMARKS_DIRNAME = 'benchmarks'
DATA_DIRNAME = 'data'
EVIDENCE_DIRNAME = 'evidence'
REPORTS_DIRNAME = 'reports'
TMP_DIRNAME = 'tmp'
TOOLS_STATE_DIRNAME = 'tools'
CONFIG_DIRNAME = 'config'
PLUGINS_DIRNAME = 'plugins'

CORE_PACKAGE = 'di-effect-core'
COMPAT_PACKAGE = 'di-effect-compat'
CLI_PACKAGE = 'di-effect-cli'
DATA_PACKAGE = 'di-effect-data'
