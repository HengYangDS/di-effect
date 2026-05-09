"""Quality checks for the stage 5 feature store example."""

# ============================================================================
# Imports
# ============================================================================

from typing import List

from di_effect_data.quality.definitions import DataQualityCheck
from di_effect_data.quality.definitions import run_quality_checks
from examples.advanced_production._feature_store.model.constants import QUALITY_FEATURES_NON_EMPTY
from examples.advanced_production._feature_store.model.constants import QUALITY_FEATURES_RET_PRESENT
from examples.advanced_production._feature_store.model.constants import (
    QUALITY_TRAINING_LABEL_PRESENT,
)
from examples.advanced_production._feature_store.model.constants import QUALITY_TRAINING_NON_EMPTY
from examples.advanced_production._feature_store.model.types import Row

# ============================================================================
# Public API
# ============================================================================


def build_quality_report(feature_rows: List[Row], training_rows: List[Row]) -> dict:
    """Build quality report."""
    feature_checks = (
        DataQualityCheck(
            QUALITY_FEATURES_NON_EMPTY,
            lambda rows: len(rows) > 0,
            'features empty',
        ),
        DataQualityCheck(
            QUALITY_FEATURES_RET_PRESENT,
            lambda rows: all(row.get('ret') is not None for row in rows),
            'feature return missing',
        ),
    )
    training_checks = (
        DataQualityCheck(
            QUALITY_TRAINING_NON_EMPTY,
            lambda rows: len(rows) > 0,
            'training empty',
        ),
        DataQualityCheck(
            QUALITY_TRAINING_LABEL_PRESENT,
            lambda rows: all(row.get('label') is not None for row in rows),
            'training label missing',
        ),
    )
    report = run_quality_checks(feature_rows, feature_checks)
    report = report.merge(run_quality_checks(training_rows, training_checks))
    return report.to_dict()
