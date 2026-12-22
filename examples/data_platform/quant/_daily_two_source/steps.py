"""Steps of the daily two-source compare example.

Responsibility: Build the vendor claims and the correction of the daily two-source example.
Usage: Import from the example runner.
Boundary: Example data only; no vendor service or storage.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_data.cdc.events.normalize import payload_hash
from di_effect_data.contract.claims import build_claim
from di_effect_data.contract.claims import build_correction
from examples.data_platform.quant._daily_two_source.constants import DATASET
from examples.data_platform.quant._daily_two_source.constants import DAY_END
from examples.data_platform.quant._daily_two_source.constants import DAY_START
from examples.data_platform.quant._daily_two_source.constants import K1
from examples.data_platform.quant._daily_two_source.constants import K2
from examples.data_platform.quant._daily_two_source.constants import LEFT
from examples.data_platform.quant._daily_two_source.constants import RIGHT

# ============================================================================
# Public API
# ============================================================================

LEFT_ROWS = {
    "AAPL|2026-01-02": {"close": "10.00", "volume": "100"},
    "MSFT|2026-01-02": {"close": "20.00", "volume": "200"},
}
RIGHT_ROWS = {
    "AAPL|2026-01-02": {"close": "10.05", "volume": "100"},
    "MSFT|2026-01-02": {"close": "20.00", "volume": "200"},
}


def build_vendor_claims() -> list[dict[str, object]]:
    """Build both vendors' claims as known at the first cutoff."""
    claims: list[dict[str, object]] = []
    for source, rows in ((LEFT, LEFT_ROWS), (RIGHT, RIGHT_ROWS)):
        prefix = "left" if source == LEFT else "right"
        for pk, payload in rows.items():
            claims.append(
                build_claim(
                    {
                        "claim_id": f"{prefix}-{pk}",
                        "dataset": DATASET,
                        "pk": pk,
                        "source": source,
                        "source_kind": "vendor",
                        "payload": payload,
                        "valid_from": DAY_START,
                        "valid_to": DAY_END,
                        "ingested_at": K1,
                        "known_from": K1,
                        "rule_version": "arb-1",
                    }
                )
            )
    return claims


def build_close_correction() -> dict[str, object]:
    """Build the correction of the backup vendor's AAPL close, published at the second cutoff."""
    return build_correction(
        {
            "claim_id": "corr-AAPL-close",
            "dataset": DATASET,
            "pk": "AAPL|2026-01-02",
            "source": RIGHT,
            "target": "right-AAPL|2026-01-02",
            "binding": "claim",
            "content_type": "overwrite",
            "payload": {"close": "10.00", "volume": "100"},
            "valid_from": DAY_START,
            "ingested_at": K2,
            "submitter": "analyst",
            "approver": "reviewer",
            "reason": "backup close restated to the exchange file",
            "evidence_ref": "evidence://restatement/2026-01-05/AAPL",
            "before_digest": payload_hash({"close": "10.05", "volume": "100"}),
            "after_digest": payload_hash({"close": "10.00", "volume": "100"}),
            "idempotency_key": "idem-1",
            "rule_version": "arb-1",
        },
        published_at=K2,
    )
