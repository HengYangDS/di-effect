"""Coverage registration and lag-window checks for the two-source compare.

Responsibility: Classify a partition against the registered coverage and compare the two sides'
knowledge cutoffs against the contract's lag window.
Usage: Called by the two-source compare; returns bounded rows and gate reasons.
Boundary: In-memory only; no storage, publication or orchestration.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Iterable
from collections.abc import Mapping
from datetime import datetime

from di_effect_data.cdc.events.normalize import Row
from di_effect_data.cdc.events.normalize import parse_ts
from di_effect_data.contract.dataset import parse_lag_window

# ============================================================================
# Public API
# ============================================================================


def coverage_findings(coverage: Mapping[str, object] | None, observed: list[str]) -> list[Row]:
    """Classify the partition against the registered coverage and report the three findings."""
    if coverage is None:
        return []
    if not isinstance(coverage, Mapping):
        raise TypeError("coverage must be a mapping of registered and no_event keys")
    unknown = sorted(set(coverage) - {"registered", "no_event"})
    if unknown:
        raise ValueError(f"coverage has an unknown key: {unknown[0]!r}")
    if "registered" not in coverage:
        raise ValueError("coverage must name its registered keys")
    registered = _keys(coverage["registered"], "registered")
    no_event = _keys(coverage.get("no_event", ()), "no_event")
    outside = sorted(no_event - registered)
    if outside:
        raise ValueError(f"coverage no_event keys must be registered, not {outside[0]!r}")
    seen = set(observed)
    findings: list[Row] = []
    for pk in sorted(registered | seen):
        if pk in seen:
            state = "covered" if pk in registered else "no_coverage"
        else:
            state = "no_event" if pk in no_event else "abnormal_missing"
        if state != "covered":
            findings.append({"pk": pk, "state": state})
    return findings


def check_reasons(coverage_rows: list[Row], lag_report: Row | None) -> list[str]:
    """Return the gate reasons the coverage findings and the lag window raise."""
    states = {str(row["state"]) for row in coverage_rows}
    reasons = [
        state for state in ("abnormal_missing", "no_coverage", "no_event") if state in states
    ]
    if lag_report is not None and not lag_report["within"]:
        reasons.append("lag_window")
    return reasons


def lag_window_report(
    contract: Mapping[str, object],
    claims: list[Mapping[str, object]],
    left: str,
    right: str,
    as_of: str,
    has_rows: bool,
) -> Row | None:
    """Compare each side's latest known_from against the contract's lag window."""
    window = contract.get("window")
    if not isinstance(window, Mapping) or "lag_window" not in window:
        return None
    allowed = parse_lag_window(window.get("lag_window"))
    if allowed is None:
        raise ValueError(f"window lag_window is not a duration: {window.get('lag_window')!r}")
    if not has_rows:
        return None
    left_cutoff = _side_cutoff(claims, left, as_of)
    right_cutoff = _side_cutoff(claims, right, as_of)
    if left_cutoff is None or right_cutoff is None:
        return None
    difference = abs(parse_ts(left_cutoff) - parse_ts(right_cutoff))
    return {
        "left_cutoff": left_cutoff,
        "right_cutoff": right_cutoff,
        "allowed": str(window["lag_window"]),
        "within": difference <= allowed,
    }


# ============================================================================
# Private Helpers
# ============================================================================


def _keys(values: object, name: str) -> set[str]:
    if isinstance(values, (str, bytes)) or not isinstance(values, Iterable):
        raise TypeError(f"coverage {name} must be an iterable of keys")
    keys = list(values)
    if any(not isinstance(key, str) or not key.strip() for key in keys):
        raise ValueError(f"coverage {name} keys must be non-empty text")
    return set(keys)


def _side_cutoff(claims: list[Mapping[str, object]], source: str, as_of: str) -> str | None:
    cutoff = parse_ts(as_of)
    latest: str | None = None
    latest_ts: datetime | None = None
    for claim in claims:
        if claim.get("source") != source:
            continue
        stamp = str(claim["known_from"])
        stamp_ts = parse_ts(stamp)
        if stamp_ts > cutoff:
            continue
        if latest_ts is None or stamp_ts > latest_ts:
            latest, latest_ts = stamp, stamp_ts
    return latest
