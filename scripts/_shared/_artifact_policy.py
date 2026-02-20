"""Shared artifact policy patterns for checks and maintenance."""

# ============================================================================
# Config
# ============================================================================

VAR_CANONICAL_DIRS = (
    'artifacts',
    'benchmarks',
    'cache',
    'data',
    'evidence',
    'reports',
    'tools',
    'tmp',
    'venvs',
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
