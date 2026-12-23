"""Arbitration rules on the knowledge axis.

Responsibility: Read when an arbitration rule became known, choose the rule in force at a rules
cutoff and pick the winning source by that rule.
Usage: Called by the dataset contract validation and the two-source compare.
Boundary: Contract rules only; no claims, gate, storage or approval.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Iterable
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


def rule_order_errors(rules: Iterable[object]) -> list[tuple[int, str]]:
    """Return the index and reason of each rule whose version or time cannot order the rules."""
    errors: list[tuple[int, str]] = []
    versions: set[str] = set()
    stamps: set[datetime | None] = set()
    for index, rule in enumerate(rules):
        if not isinstance(rule, Mapping):
            continue
        version = rule.get("rule_version")
        if not isinstance(version, str) or not version.strip():
            errors.append((index, "arbitration rule_version must be non-empty text"))
        elif version in versions:
            errors.append((index, f"arbitration rule_version is repeated: {version!r}"))
        else:
            versions.add(version)
        try:
            stamp = rule_known_from(rule)
        except ValueError as exc:
            errors.append((index, str(exc)))
            continue
        if stamp in stamps:
            errors.append((index, "arbitration rule shares its known_from with an earlier rule"))
        stamps.add(stamp)
    return errors


def rule_in_force(
    contract: Mapping[str, object], *, rules_as_of: str
) -> Mapping[str, object] | None:
    """Return the rule with the latest known_from at the cutoff, or None when none is known."""
    rules = contract.get("arbitration")
    if not isinstance(rules, (list, tuple)) or not rules:
        raise TypeError("dataset contract needs an arbitration rule")
    if any(not isinstance(rule, Mapping) for rule in rules):
        raise TypeError("dataset contract arbitration rule must be a mapping")
    errors = rule_order_errors(rules)
    if errors:
        raise ValueError(errors[0][1])
    known = {rule_known_from(rule): rule for rule in rules}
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
