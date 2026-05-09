"""Pipeline steps for the stage 5 feature store example."""

# ============================================================================
# Imports
# ============================================================================

from typing import List

from di_effect_data.pipeline.dsl.steps import step
from di_effect_data.transforms.execution.runner import run_transforms
from di_effect_data.transforms.step import TransformStep
from examples.advanced_production._feature_store.model.constants import FEATURE_DATASET
from examples.advanced_production._feature_store.model.constants import FEATURE_RET
from examples.advanced_production._feature_store.model.constants import FEATURE_TURNOVER
from examples.advanced_production._feature_store.model.constants import ONLINE_DATASET
from examples.advanced_production._feature_store.model.constants import RAW_DATASET
from examples.advanced_production._feature_store.model.constants import SCHEMA_FEATURES
from examples.advanced_production._feature_store.model.constants import SCHEMA_ONLINE
from examples.advanced_production._feature_store.model.constants import SCHEMA_TRAINING
from examples.advanced_production._feature_store.model.constants import SCHEMA_TRAINING_SET
from examples.advanced_production._feature_store.model.constants import SCHEMA_VERSION
from examples.advanced_production._feature_store.model.constants import TRAINING_DATASET
from examples.advanced_production._feature_store.model.constants import TRAINING_SET_DATASET
from examples.advanced_production._feature_store.model.types import Row

# ============================================================================
# Public API
# ============================================================================


@step(
    name='build_training_snapshot',
    inputs=(RAW_DATASET,),
    outputs=(TRAINING_DATASET,),
    metadata={'schema.name': SCHEMA_TRAINING, 'schema.version': SCHEMA_VERSION},
)
def build_training_snapshot(rows: List[Row]) -> List[Row]:
    """Build the feature store training snapshot."""
    return rows


@step(
    name='build_factor_features',
    inputs=(TRAINING_DATASET,),
    outputs=(FEATURE_DATASET,),
    metadata={'schema.name': SCHEMA_FEATURES, 'schema.version': SCHEMA_VERSION},
)
def build_factor_features(rows: List[Row]) -> List[Row]:
    """Build factor feature rows for the feature store."""
    return _build_features(rows)


@step(
    name='publish_online_features',
    inputs=(FEATURE_DATASET,),
    outputs=(ONLINE_DATASET,),
    metadata={'schema.name': SCHEMA_ONLINE, 'schema.version': SCHEMA_VERSION},
)
def publish_online_features(rows: List[Row]) -> List[Row]:
    """Publish the latest feature values for online serving."""
    latest = {}
    for row in rows:
        latest[row['symbol']] = row
    return list(latest.values())


@step(
    name='build_training_dataset',
    inputs=(FEATURE_DATASET,),
    outputs=(TRAINING_SET_DATASET,),
    metadata={'schema.name': SCHEMA_TRAINING_SET, 'schema.version': SCHEMA_VERSION},
)
def build_training_dataset(rows: List[Row]) -> List[Row]:
    """Build the training dataset for model training."""
    training = []
    for row in rows:
        training.append(
            {
                'trade_date': row['trade_date'],
                'symbol': row['symbol'],
                'ret': row['ret'],
                'turnover': row['turnover'],
                'label': row.get('next_ret') or 0.0,
            }
        )
    return training


# ============================================================================
# Private Helpers
# ============================================================================


def _build_features(rows: List[Row]) -> List[Row]:
    """Build features."""

    def _add_return(items: List[Row]) -> List[Row]:
        enriched = []
        for row in items:
            ret = float(row['close']) / float(row['open']) - 1.0
            enriched.append({**row, 'ret': round(ret, 6)})
        return enriched

    def _add_turnover(items: List[Row]) -> List[Row]:
        enriched = []
        for row in items:
            turnover = float(row['close']) * float(row['volume'])
            enriched.append({**row, 'turnover': round(turnover, 2)})
        return enriched

    report = run_transforms(
        list(rows),
        (
            TransformStep('return', _add_return, metadata={'feature': FEATURE_RET}),
            TransformStep('turnover', _add_turnover, metadata={'feature': FEATURE_TURNOVER}),
        ),
    )
    return report.output
