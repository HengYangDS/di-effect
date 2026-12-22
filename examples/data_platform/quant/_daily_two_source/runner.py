"""Runner of the daily two-source compare example.

Responsibility: Block on a two-source conflict, apply a correction, rerun the compare and read the
earlier cutoff.
Usage: Run from ``examples.data_platform.quant.daily_two_source``.
Boundary: In-memory example payload only; no storage, vendor service or publication.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_data.contract.claims import corrected_source_view
from di_effect_data.contract.compare import compare_sources
from di_effect_data.contract.dataset import validate_dataset_contract
from examples.data_platform.quant._daily_two_source.constants import CONTRACT
from examples.data_platform.quant._daily_two_source.constants import DATASET
from examples.data_platform.quant._daily_two_source.constants import K1
from examples.data_platform.quant._daily_two_source.constants import K2
from examples.data_platform.quant._daily_two_source.constants import LEFT
from examples.data_platform.quant._daily_two_source.constants import RIGHT
from examples.data_platform.quant._daily_two_source.steps import build_close_correction
from examples.data_platform.quant._daily_two_source.steps import build_vendor_claims

# ============================================================================
# Public API
# ============================================================================


def build_daily_two_source_payload() -> dict[str, object]:
    """Run the daily two-source compare, correction, rerun and earlier cutoff."""
    claims = build_vendor_claims()
    first = compare_sources(CONTRACT, claims, left=LEFT, right=RIGHT, as_of=K1)
    correction = build_close_correction()
    rerun = compare_sources(
        CONTRACT,
        [*claims, correction],
        left=LEFT,
        right=RIGHT,
        as_of=K2,
        previous_verdicts=first.verdicts,
    )
    earlier = compare_sources(CONTRACT, [*claims, correction], left=LEFT, right=RIGHT, as_of=K1)
    corrected = corrected_source_view([*claims, correction], source=RIGHT, as_of=K2)
    return {
        "dataset": DATASET,
        "contract_valid": validate_dataset_contract(CONTRACT).ok,
        "first_gate": first.gate,
        "first_differences": [dict(row) for row in first.differences],
        "correction": correction["claim_id"],
        "rerun_gate": rerun.gate,
        "rerun_verdicts": [dict(row) for row in rerun.verdicts],
        "earlier_gate": earlier.gate,
        "earlier_differences": [dict(row) for row in earlier.differences],
        "corrected_rows": [dict(row) for row in corrected.rows],
    }
