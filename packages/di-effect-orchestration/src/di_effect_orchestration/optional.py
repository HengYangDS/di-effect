"""Optional dependency helpers for orchestration adapters."""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional

from di_effect_core.optional import optional
from di_effect_core.optional import optional_available

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'airflow_available',
    'dagster_available',
    'prefect_available',
    'dolphinscheduler_available',
]

# ============================================================================
# Types and Constants
# ============================================================================

_AIRFLOW = optional('apache-airflow', import_path='airflow')
_DAGSTER = optional('dagster')
_PREFECT = optional('prefect')
_DOLPHINSCHEDULER = optional('apache-dolphinscheduler', import_path='pydolphinscheduler')

# ============================================================================
# Public API
# ============================================================================


def airflow_available(override: Optional[bool] = None) -> bool:
    """Return whether apache-airflow is available."""
    return optional_available(_AIRFLOW, override)


def dagster_available(override: Optional[bool] = None) -> bool:
    """Return whether dagster is available."""
    return optional_available(_DAGSTER, override)


def prefect_available(override: Optional[bool] = None) -> bool:
    """Return whether prefect is available."""
    return optional_available(_PREFECT, override)


def dolphinscheduler_available(override: Optional[bool] = None) -> bool:
    """Return whether apache-dolphinscheduler is available."""
    return optional_available(_DOLPHINSCHEDULER, override)
