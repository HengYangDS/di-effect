"""Constants of the daily two-source compare example.

Responsibility: Hold the dataset contract, the sources, the knowledge cutoffs and the day.
Usage: Import from the example steps and runner.
Boundary: Example data only; no vendor service or storage.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_data.contract.dataset import DATASET_CONTRACT_SCHEMA

# ============================================================================
# Types and Constants
# ============================================================================

DATASET = "quant.daily_bars"
LEFT = "vendor_primary"
RIGHT = "vendor_backup"
K1 = "2026-01-05T09:00:00"
K2 = "2026-01-05T15:00:00"
DAY_START = "2026-01-02T00:00:00"
DAY_END = "2026-01-03T00:00:00"
CONTRACT: dict[str, object] = {
    "schema": DATASET_CONTRACT_SCHEMA,
    "id": DATASET,
    "version": "1.0.0",
    "fact_kind": "state",
    "temporal_shape": "point",
    "logical_key": ["instrument_id", "trading_day"],
    "sources": [
        {"id": LEFT, "kind": "vendor", "licence_version": "licence-1.0"},
        {"id": RIGHT, "kind": "vendor", "licence_version": "licence-1.0"},
    ],
    "read_modes": [
        {"mode": "final", "authorization": "reader", "audit": "read-event"},
        {"mode": "as_of", "row_level": True, "authorization": "reader", "audit": "read-event"},
    ],
    "arbitration": [
        {
            "rule_version": "arb-1",
            "tie_break": "declared-priority",
            "evidence_level": "digest",
            "candidates": [LEFT, RIGHT],
        }
    ],
    "comparison": {
        "fields": [
            {
                "name": "close",
                "comparator": "decimal",
                "threshold": "0.01",
                "precision": 2,
                "null_semantics": "equal",
            },
            {"name": "volume", "comparator": "exact", "null_semantics": "equal"},
        ]
    },
    "coverage": {"rules": ["both-sources"], "version": "cov-1"},
    "completeness": {"fill": "no_fill"},
    "revision": {
        "allowed_content_types": ["append", "overwrite", "delete", "ignore"],
        "approval_roles": ["submitter", "approver"],
        "binding_scopes": ["version", "key"],
        "expiry_rules": ["version-bound-expires-on-newer-version"],
    },
    "window": {"lag_window": "1d", "late_policy": "reprocess"},
    "gate": {"blocking_scope": "partition", "fail_closed": True},
    "quality": {"checks": ["row_count"]},
    "retention": {"days": 3650},
    "evidence": {"retention_days": 3650},
}
