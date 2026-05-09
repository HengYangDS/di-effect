"""Tracked section ordering for repository env files.

Responsibility: Define canonical section order for tools env files and pointer-key placement.
Usage: Import from env checks that validate section grouping and ordering.
Boundary: Constant declarations only; endpoint definitions live elsewhere.
"""

# ============================================================================
# Types and Constants
# ============================================================================

_TOOLS_ENV_RUNTIME_FOUNDATION_SECTION_ORDER = (
    'Global Defaults (Optional)',
    'Autonomy Runtime (Docker-first)',
    'Agentic Toolchain Runtime (OpenSpec)',
    'MCP Shared Runtime (Optional)',
    'Temporal Runtime',
)
_TOOLS_ENV_SHARED_INTEGRATION_SECTION_ORDER = ('Shared Integration Connections',)
TOOLS_ENV_DAG_SECTION_ORDER = (
    'Airflow',
    'Dagster',
    'Prefect',
    'DolphinScheduler',
)
_TOOLS_ENV_DATA_METADATA_SECTION_ORDER = (
    'DBT',
    'DataHub',
    'Data Map',
    'Lineage (Marquez)',
)
_TOOLS_ENV_ANALYTICS_SECTION_ORDER = (
    'Metabase',
    'Superset',
    'Monitoring (Grafana)',
)
_TOOLS_ENV_WORK_TRACKING_SECTION_ORDER = (
    'GitLab (Authority Projection)',
    'Work-Tracking Stability Gates (Optional)',
    'Cutover Stage Stability Gate (Optional)',
    'Cutover Stage Master-Switch Gate (Optional)',
)
TOOLS_ENV_SECTION_ORDER = (
    *_TOOLS_ENV_RUNTIME_FOUNDATION_SECTION_ORDER,
    *_TOOLS_ENV_SHARED_INTEGRATION_SECTION_ORDER,
    *TOOLS_ENV_DAG_SECTION_ORDER,
    *_TOOLS_ENV_DATA_METADATA_SECTION_ORDER,
    *_TOOLS_ENV_ANALYTICS_SECTION_ORDER,
    *_TOOLS_ENV_WORK_TRACKING_SECTION_ORDER,
)
TOOLS_ENV_LOCAL_POINTER_KEYS = (
    'DI_EFFECT_POLICY_WORK_TRACKING_MASTER_SWITCH_ENV_FILE',
    'DI_EFFECT_POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_ENV_FILE',
    'DI_EFFECT_POLICY_WORK_TRACKING_OPS_ENV_FILE',
    'DI_EFFECT_CUTOVER_STAGE_MASTER_SWITCH_ENV_FILE',
    'DI_EFFECT_CUTOVER_STAGE_MASTER_SWITCH_SNAPSHOT_ENV_FILE',
)
