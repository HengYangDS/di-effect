"""Constants for the catalog governance example."""

# ============================================================================
# Types and Constants
# ============================================================================

PIPELINE_NAME = "a_share_catalog_governance"
DEFAULT_TRADE_DATE = "2026-01-03"
RAW_DATASET = "ds://raw/a_share/daily_bars"
CURATED_DATASET = "ds://curated/a_share/daily_bars"
MART_DATASET = "ds://mart/a_share/factors"
CATALOG_NAME = "a_share_factor_mart"
CATALOG_OWNER = "data-platform"
CATALOG_TIER = "gold"
BI_MODEL = "a_share_factor_mart"
BI_METRICS = ("ret", "zscore")
BI_WORKSPACE = "quant-research"
GOV_CLASSIFICATION = "internal"
GOV_REGION = "cn-hk"
QUALITY_PROFILE = "bi"
OWNERSHIP_TEAM = "data-platform"
OWNERSHIP_CONTACT = "#oncall-data"
WORKLOAD_CLASS = "batch"
SLA_MAX_DURATION_S = 2
FRESHNESS_SLA_S = 300
RELEASE_VERSION = "2026.1"
LINEAGE_EMIT = True
SNAPSHOT_TIME = "2026-01-03T00:00:00"
RUN_ID = "run-2026-01-03"
OPENMETADATA_SCHEMA_FQN = "dolphindb.warehouse.a_share"
# The typed fields of each dataset, the columns of its OpenMetadata table.
DATASET_FIELDS = {
    "ds://raw/a_share/daily_bars": (
        {"name": "symbol", "type": "string"},
        {"name": "trade_date", "type": "date"},
        {"name": "close", "type": "double"},
    ),
    "ds://curated/a_share/daily_bars": (
        {"name": "symbol", "type": "string"},
        {"name": "trade_date", "type": "date"},
        {"name": "close", "type": "double"},
        {"name": "ret", "type": "double"},
    ),
    "ds://mart/a_share/factors": (
        {"name": "symbol", "type": "string"},
        {"name": "trade_date", "type": "date"},
        {"name": "zscore", "type": "double"},
    ),
}
# Where the tables live, in OpenLineage's naming: the namespace `dolphindb://host:port`, and names
# `database.schema.table`.
LINEAGE_NAMESPACE = "dolphindb://dolphindb:8848"
LINEAGE_SCHEMA = "warehouse.a_share"
LINEAGE_INPUTS = ("ds://raw/a_share/daily_bars",)
LINEAGE_OUTPUTS = ("ds://mart/a_share/factors",)
SCHEMA_DAILY_BARS = "a_share_daily_bars"
SCHEMA_FACTOR_MART = "a_share_factor_mart"
SCHEMA_DAILY_VERSION = "2"
SCHEMA_MART_VERSION = "1"
