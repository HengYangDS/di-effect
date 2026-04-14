"""Quality builders for the quality lineage example."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import List

from di_effect_data.dataeng.checks import resolve_quality_checks
from di_effect_data.dataeng.quality.core import run_quality_checks
from di_effect_data.dataeng.quality.engines import run_great_expectations_checks
from di_effect_data.dataeng.quality.engines import run_soda_checks
from examples.governance_and_quality._quality_lineage.constants import GE_EXPECTATIONS
from examples.governance_and_quality._quality_lineage.constants import QUALITY_CHECKS
from examples.governance_and_quality._quality_lineage.constants import QUALITY_PARAMS
from examples.governance_and_quality._quality_lineage.constants import SODA_CHECKS
from examples.governance_and_quality._quality_lineage.types import Row

# ============================================================================
# Public API
# ============================================================================


def builtin_quality(rows: List[Row]) -> Dict[str, object]:
    """Return builtin quality."""
    checks = resolve_quality_checks(
        QUALITY_CHECKS,
        params=QUALITY_PARAMS,
    )
    return run_quality_checks(rows, checks).to_dict()


def great_expectations_quality(rows: List[Row]) -> Dict[str, object]:
    """Return great expectations quality."""
    report = run_great_expectations_checks(rows, GE_EXPECTATIONS)
    return report.to_dict()


def soda_quality(rows: List[Row]) -> Dict[str, object]:
    """Return soda quality."""
    checks_yaml = '\n'.join(SODA_CHECKS)
    report = run_soda_checks(rows, checks_yaml)
    return report.to_dict()
