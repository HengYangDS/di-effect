"""Constants for the feature-store reference example."""

# ============================================================================
# Types and Constants
# ============================================================================

PIPELINE_NAME = "a_share_feature_store_reference"
DEFAULT_TRADE_DATE = "2026-01-02"
CATALOG_NAME = "a_share_factor_features"
CATALOG_OWNER = "data-platform"
CATALOG_TIER = "gold"
DATASET_ID = "ds://feature_store/a_share/factor_features"
QUALITY_PROFILE = "ml_standard"
OWNERSHIP_TEAM = "quant-research"
FRESHNESS_SLA_S = 300
LINEAGE_EMIT = True
RELEASE_VERSION = "2026.1"
SNAPSHOT_TIME = "2026-01-05T00:00:00"
RAW_DATASET = "ds://pit/a_share/daily_bars_zipper"
TRAINING_DATASET = "ds://feature_store/a_share/training_snapshot"
FEATURE_DATASET = "ds://feature_store/a_share/factor_features"
ONLINE_DATASET = "ds://feature_store/a_share/online_features"
TRAINING_SET_DATASET = "ds://feature_store/a_share/training_dataset"
SCHEMA_TRAINING = "a_share_training_snapshot"
SCHEMA_FEATURES = "a_share_factor_features"
SCHEMA_ONLINE = "a_share_online_features"
SCHEMA_TRAINING_SET = "a_share_training_dataset"
SCHEMA_VERSION = "1"
FEATURE_RET = "ret"
FEATURE_TURNOVER = "turnover"
QUALITY_FEATURES_NON_EMPTY = "features.non_empty"
QUALITY_FEATURES_RET_PRESENT = "features.ret_present"
QUALITY_TRAINING_NON_EMPTY = "training.non_empty"
QUALITY_TRAINING_LABEL_PRESENT = "training.label_present"
