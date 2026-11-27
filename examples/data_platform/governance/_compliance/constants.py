"""Constants for the compliance guardrail example."""

# ============================================================================
# Types and Constants
# ============================================================================

CATALOG_TIER = "gold"
GOV_CLASSIFICATION = "pii"
GOV_REGION = "cn-hk"
REDACT_KEYS = ["id_card", "account_id"]
WORKLOAD_CLASS = "interactive"
ASSET_NAME = "ds://mart/a_share/portfolio_pnl"
ASSET_OWNER = "risk"
ASSET_TAGS = ("pii",)
ASSET_META_TIER = "gold"
ACCESS_ROLE_ANALYST = "analyst"
ACCESS_ROLE_PLATFORM = "platform"
ACCESS_ENV = "prod"
RUN_ID = "run-2026-01-04"
COST_CPU_PER_S = 0.01
COST_MEMORY_MB_PER_S = 0.001
COST_ROW_COST = 0.0001
COST_DURATION_S = 120.0
COST_CPU = 4.0
COST_MEMORY_MB = 512.0
COST_BUDGET = 10.0
