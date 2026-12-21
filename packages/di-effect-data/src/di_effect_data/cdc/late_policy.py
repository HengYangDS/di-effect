"""Late-event policy reader and router.

Responsibility: Read backfill.late_policy and route CDC events behind a watermark.
Usage: Use when a CDC batch must apply the declared late-data policy before building claims.
Boundary: Does not normalize events, build claims or read metadata storage.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Iterable
from collections.abc import Mapping

from di_effect_data.cdc.events.normalize import parse_ts
from di_effect_data.cdc.events.timestamps import require_source_ts

# ============================================================================
# Types and Constants
# ============================================================================

LATE_POLICY_KEY = "backfill.late_policy"
LATE_POLICIES = ("drop", "reprocess", "quarantine")
DEFAULT_LATE_POLICY = "reprocess"

# ============================================================================
# Public API
# ============================================================================


def read_late_policy(metadata: Mapping[str, object]) -> str:
    """Read the late-data policy from pipeline metadata; an absent policy reprocesses."""
    value = metadata.get(LATE_POLICY_KEY)
    policy = DEFAULT_LATE_POLICY if value is None else str(value).strip().lower()
    if policy not in LATE_POLICIES:
        raise ValueError(
            f"unsupported late policy: {value!r}; expected one of " + ", ".join(LATE_POLICIES)
        )
    return policy


def apply_late_policy(
    events: Iterable[Mapping[str, object]],
    *,
    watermark: str,
    policy: str = DEFAULT_LATE_POLICY,
) -> dict[str, list[Mapping[str, object]]]:
    """Route events before the watermark to accepted, dropped or quarantined by the policy."""
    if policy not in LATE_POLICIES:
        raise ValueError(
            f"unsupported late policy: {policy!r}; expected one of " + ", ".join(LATE_POLICIES)
        )
    cutoff = parse_ts(watermark)
    accepted: list[Mapping[str, object]] = []
    dropped: list[Mapping[str, object]] = []
    quarantined: list[Mapping[str, object]] = []
    for event in events:
        late = parse_ts(require_source_ts(event)) < cutoff
        if not late or policy == "reprocess":
            accepted.append(event)
        elif policy == "drop":
            dropped.append(event)
        else:
            quarantined.append(event)
    return {"accepted": accepted, "dropped": dropped, "quarantined": quarantined}
