"""Repository runtime directory names.

Responsibility: Define canonical directory names for repo-managed runtime, cache, artifact, and evidence roots.
Usage: Import directory-name constants from di_effect_tooling.repo.layout.dirnames.
Boundary: Constants only; no filesystem access.
"""

# ============================================================================
# Types and Constants
# ============================================================================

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
