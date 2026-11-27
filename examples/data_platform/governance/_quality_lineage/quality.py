"""Quality builders for the quality lineage example."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_data.quality.builtin import resolve_quality_checks
from di_effect_data.quality.definitions import run_quality_checks
from di_effect_data.quality.engines import run_great_expectations_checks
from examples.data_platform.governance._quality_lineage.constants import GE_EXPECTATIONS
from examples.data_platform.governance._quality_lineage.constants import QUALITY_CHECKS
from examples.data_platform.governance._quality_lineage.constants import QUALITY_PARAMS
from examples.data_platform.governance._quality_lineage.types import Row

# ============================================================================
# Public API
# ============================================================================


def builtin_quality(rows: list[Row]) -> dict[str, object]:
    """Return builtin quality."""
    checks = resolve_quality_checks(
        QUALITY_CHECKS,
        params=QUALITY_PARAMS,
    )
    return run_quality_checks(rows, checks).to_dict()


def great_expectations_quality(rows: list[Row]) -> dict[str, object]:
    """Return great expectations quality."""
    report = run_great_expectations_checks(rows, GE_EXPECTATIONS)
    return report.to_dict()
