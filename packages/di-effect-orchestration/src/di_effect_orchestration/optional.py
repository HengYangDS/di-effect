"""Optional dependency helpers for orchestration adapters.

Responsibility: Adapt optional dependency helpers for orchestration adapters.
Usage: Use to bridge external systems into di-effect.
Boundary: No orchestration or lifecycle management beyond the adapter surface.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional

from di_effect_core.optional.core import optional
from di_effect_core.optional.core import optional_available

# ============================================================================
# Dependency Guard
# ============================================================================

_AIRFLOW = optional('apache-airflow', import_path='airflow')
_DAGSTER = optional('dagster')
_PREFECT = optional('prefect')
_DOLPHINSCHEDULER = optional('apache-dolphinscheduler', import_path='pydolphinscheduler')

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
# Public API
# ============================================================================


def airflow_available(override: Optional[bool] = None) -> bool:
    """Return whether apache-airflow is available.

    Args:
        override (Optional[bool]): Optional availability override.

    Returns:
        bool: Whether apache-airflow is available.
    """
    return optional_available(_AIRFLOW, override)


def dagster_available(override: Optional[bool] = None) -> bool:
    """Return whether dagster is available.

    Args:
        override (Optional[bool]): Optional availability override.

    Returns:
        bool: Whether dagster is available.
    """
    return optional_available(_DAGSTER, override)


def prefect_available(override: Optional[bool] = None) -> bool:
    """Return whether prefect is available.

    Args:
        override (Optional[bool]): Optional availability override.

    Returns:
        bool: Whether prefect is available.
    """
    return optional_available(_PREFECT, override)


def dolphinscheduler_available(override: Optional[bool] = None) -> bool:
    """Return whether apache-dolphinscheduler is available.

    Args:
        override (Optional[bool]): Optional availability override.

    Returns:
        bool: Whether apache-dolphinscheduler is available.
    """
    return optional_available(_DOLPHINSCHEDULER, override)
