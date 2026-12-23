"""Arbitration rules on the knowledge axis.

Responsibility: Read when an arbitration rule became known, choose the rule in force at a rules
cutoff and pick the winning source by that rule.
Usage: Called by the dataset contract validation and the two-source compare.
Boundary: Contract rules only; no claims, gate, storage or approval.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from datetime import datetime

from di_effect_data.cdc.events.normalize import parse_ts

# ============================================================================
# Public API
# ============================================================================


def rule_known_from(rule: Mapping[str, object]) -> datetime | None:
    """Return when a rule became known, or None for a rule known from the start."""
    if "known_from" not in rule:
        return None
    value = rule["known_from"]
    try:
        return parse_ts(str(value))
    except ValueError as exc:
        raise ValueError(f"arbitration known_from is not a timestamp: {value!r}") from exc


def rule_in_force(
    contract: Mapping[str, object], *, rules_as_of: str
) -> Mapping[str, object] | None:
    """Return the rule with the latest known_from at the cutoff, or None when none is known."""
    rules = contract.get("arbitration")
    if not isinstance(rules, (list, tuple)) or not rules:
        raise TypeError("dataset contract needs an arbitration rule")
    known: dict[datetime | None, Mapping[str, object]] = {}
    for rule in rules:
        if not isinstance(rule, Mapping):
            raise TypeError("dataset contract arbitration rule must be a mapping")
        stamp = rule_known_from(rule)
        if stamp in known:
            raise ValueError("two arbitration rules share a known_from and have no order")
        known[stamp] = rule
    cutoff = parse_ts(rules_as_of)
    dated = [stamp for stamp in known if stamp is not None and stamp <= cutoff]
    return known[max(dated)] if dated else known.get(None)


def winning_source(rule: Mapping[str, object], sources: tuple[str, ...]) -> str | None:
    """Return the rule's first candidate that is one of the compared sources."""
    candidates = rule.get("candidates")
    if not isinstance(candidates, (list, tuple)):
        return None
    for candidate in candidates:
        if str(candidate) in sources:
            return str(candidate)
    return None
