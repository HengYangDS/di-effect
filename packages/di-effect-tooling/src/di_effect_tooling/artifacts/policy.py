"""Artifact policy constants for repo hygiene.

Responsibility: Define canonical artifact directories and tool state patterns.
Usage: Import constants from di_effect_tooling.artifacts.policy.
Boundary: No filesystem mutation or policy enforcement.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.repo.layout import ARTIFACTS_DIRNAME
from di_effect_tooling.repo.layout import BENCHMARKS_DIRNAME
from di_effect_tooling.repo.layout import CACHE_DIRNAME
from di_effect_tooling.repo.layout import DATA_DIRNAME
from di_effect_tooling.repo.layout import EVIDENCE_DIRNAME
from di_effect_tooling.repo.layout import REPORTS_DIRNAME
from di_effect_tooling.repo.layout import TMP_DIRNAME
from di_effect_tooling.repo.layout import TOOLS_STATE_DIRNAME
from di_effect_tooling.repo.layout import VENV_DIRNAME

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'TOOLS_CACHE_PATTERNS',
    'TOOLS_STATE_PATTERNS',
    'VAR_ARTIFACT_SUBDIRS',
    'VAR_CANONICAL_DIRS',
]

# ============================================================================
# Types and Constants
# ============================================================================

VAR_CANONICAL_DIRS = (
    ARTIFACTS_DIRNAME,
    BENCHMARKS_DIRNAME,
    CACHE_DIRNAME,
    DATA_DIRNAME,
    EVIDENCE_DIRNAME,
    REPORTS_DIRNAME,
    TOOLS_STATE_DIRNAME,
    TMP_DIRNAME,
    VENV_DIRNAME,
)

VAR_ARTIFACT_SUBDIRS = (
    'docs',
    'e2e',
)

TOOLS_STATE_PATTERNS = (
    'tools/airflow/logs',
    'tools/airflow/airflow.db',
    'tools/bi/metabase-data',
    'tools/bi/superset_home',
    'tools/datahub/.datahub',
    'tools/dbt/target',
    'tools/dbt/.user.yml',
    'tools/dbt/var',
    'tools/dagster/dagster_home/.nux',
    'tools/dagster/dagster_home/.telemetry',
    'tools/dagster/dagster_home/artifacts',
    'tools/dagster/dagster_home/compute_logs',
    'tools/dagster/dagster_home/logs',
    'tools/dagster/dagster_home/storage',
)

TOOLS_CACHE_PATTERNS = ('tools/**/__pycache__',)
