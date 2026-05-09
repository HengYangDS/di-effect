"""Quality helpers for the fundamental PIT example."""

# ============================================================================
# Imports
# ============================================================================

from typing import Iterable
from typing import Mapping
from typing import Tuple

from di_effect_data.quality.builtin import check_row_count
from di_effect_data.quality.definitions import DataQualityCheck
from di_effect_data.quality.definitions import run_quality_checks
from examples.quant_scenarios._fundamental_pit.types import Row

# ============================================================================
# Private Helpers
# ============================================================================


def _check_columns(expected: Tuple[str, ...]) -> DataQualityCheck:
    """Return check columns."""
    expected_set = set(expected)

    def predicate(rows: Iterable[Row]) -> bool:
        rows_list = list(rows)
        if not rows_list:
            raise ValueError('schema check requires non-empty rows')
        first = rows_list[0]
        if not isinstance(first, Mapping):
            raise TypeError('schema check requires mapping rows')
        columns = set(first.keys())
        missing = sorted(expected_set - columns)
        if missing:
            raise ValueError('schema mismatch: missing=' + ','.join(missing))
        return True

    return DataQualityCheck(
        name='schema',
        predicate=predicate,
        message='schema mismatch',
        code='schema',
    )


def _quality_report(rows: Iterable[Row], expected: Tuple[str, ...]) -> Mapping[str, object]:
    """Build quality report."""
    rows_list = list(rows)
    checks = [
        check_row_count(min_rows=1),
        _check_columns(expected),
    ]
    report = run_quality_checks(rows_list, checks)
    return report.to_dict()
