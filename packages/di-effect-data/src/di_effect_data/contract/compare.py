"""Two-source comparison and the gate.

Responsibility: Compare two sources' corrected views at one knowledge cutoff by a contract's field
comparators, write difference rows with digests and magnitudes only and return the gate.
Usage: Use when a dataset partition must pass or be blocked before it is published.
Boundary: In-memory comparison only; no storage, publication or orchestration.
"""

# ============================================================================
# Imports
# ============================================================================

import json
from collections.abc import Iterable
from collections.abc import Mapping
from decimal import ROUND_HALF_UP
from decimal import Decimal
from decimal import InvalidOperation
from decimal import localcontext

from attrs import frozen

from di_effect_data.cdc.events.normalize import Row
from di_effect_data.cdc.events.normalize import parse_ts
from di_effect_data.cdc.events.normalize import payload_hash
from di_effect_data.contract.arbitration import rule_in_force
from di_effect_data.contract.arbitration import winning_source
from di_effect_data.contract.claims import corrected_source_view
from di_effect_data.contract.claims import evidence_row
from di_effect_data.contract.claims import verdict_row
from di_effect_data.contract.compare_checks import check_reasons
from di_effect_data.contract.compare_checks import coverage_findings
from di_effect_data.contract.compare_checks import lag_window_report

# ============================================================================
# Types and Constants
# ============================================================================

GATE_VERDICTS = ("pass", "block", "unknown")

# ============================================================================
# Public API
# ============================================================================


@frozen
class CompareResult:
    """Outcome of one two-source compare at a knowledge cutoff."""

    gate: str
    differences: tuple[Row, ...]
    verdicts: tuple[Row, ...]
    evidence: tuple[Row, ...]
    conflicts: tuple[Row, ...]
    issues: tuple[Row, ...]
    reasons: tuple[str, ...]
    checked_keys: int
    falsifications: tuple[Row, ...]
    flips: tuple[Row, ...]
    release: Row | None
    coverage: tuple[Row, ...]
    lag_window: Row | None


def compare_sources(  # noqa: PLR0913
    contract: Mapping[str, object],
    claims: Iterable[Mapping[str, object]],
    *,
    left: str,
    right: str,
    as_of: str,
    pending: Iterable[Mapping[str, object]] = (),
    previous_verdicts: Iterable[Mapping[str, object]] = (),
    falsifications: Iterable[Mapping[str, object]] = (),
    release: Mapping[str, object] | None = None,
    coverage: Mapping[str, object] | None = None,
    rules_as_of: str | None = None,
) -> CompareResult:
    """Compare two sources' corrected views at one knowledge cutoff and return the gate."""
    rules_at = _rules_cutoff(rules_as_of, as_of)
    rule = rule_in_force(contract, rules_as_of=rules_at)
    claim_list = list(claims)
    previous_list = list(previous_verdicts)
    named = _release(release)
    left_view = corrected_source_view(claim_list, source=left, as_of=as_of)
    right_view = corrected_source_view(claim_list, source=right, as_of=as_of)
    left_rows = {str(row["pk"]): row for row in left_view.rows if not row["masked"]}
    right_rows = {str(row["pk"]): row for row in right_view.rows if not row["masked"]}
    fields = _comparison_fields(contract)
    both_present = bool(left_view.rows) and bool(right_view.rows)
    differences = _differences(left_rows, right_rows, fields) if both_present else []
    conflicts = left_view.conflicts + right_view.conflicts
    issues = left_view.issues + right_view.issues
    keys = sorted(set(left_rows) | set(right_rows))
    all_keys = sorted({str(row["pk"]) for row in (*left_view.rows, *right_view.rows)})
    matched_falsifications = _falsifications(falsifications, all_keys)
    coverage_rows = coverage_findings(coverage, all_keys)
    lag_report = lag_window_report(
        contract, claim_list, left, right, as_of, bool(left_view.rows and right_view.rows)
    )
    raised = {
        "difference": bool(differences),
        "correction_conflict": bool(conflicts),
        "correction_issue": bool(issues),
        "source_missing": not both_present,
        "pending_correction": any(_pending_touches(entry, all_keys) for entry in pending),
        "falsified": bool(matched_falsifications),
        "no_rule": rule is None,
    }
    reasons = [reason for reason, holds in raised.items() if holds]
    reasons.extend(check_reasons(coverage_rows, lag_report))
    gate = _gate(differences, conflicts, issues, reasons)
    reference = f"{contract['id']}:{left}:{right}:{as_of}"
    if rules_at != as_of:
        reference = f"{reference}:{rules_at}"
    digest = _input_digest(left_rows, right_rows)
    reference = f"{reference}:{digest}"
    flips: tuple[Row, ...] = ()
    verdicts: tuple[Row, ...] = ()
    used_release: Row | None = None
    if gate == "pass" and rule is not None:
        published = _previous_by_pk(previous_list, as_of)
        candidate = tuple(
            _verdicts(
                contract,
                rule,
                keys,
                left,
                right,
                as_of,
                reference,
                digest,
                published,
            )
        )
        flips = tuple(_flips(candidate, left_rows, right_rows, published))
        blocked = _threshold_reasons(contract, candidate, flips, published)
        if blocked and named is None:
            gate = "block"
            reasons.extend(blocked)
        else:
            verdicts = candidate
            if blocked:
                used_release = named
    evidence = evidence_row(
        kind="compare",
        dataset=str(contract["id"]),
        pk=None,
        known_from=as_of,
        reference=reference,
        detail={
            "left": left,
            "right": right,
            "differences": len(differences),
            "flips": len(flips),
            "release": None if used_release is None else used_release["id"],
            "rules_as_of": rules_at,
            "rule_version": None if rule is None else str(rule["rule_version"]),
            "gate": gate,
        },
    )
    return CompareResult(
        gate=gate,
        differences=tuple(differences),
        verdicts=verdicts,
        evidence=(evidence,),
        conflicts=tuple(conflicts),
        issues=tuple(issues),
        reasons=tuple(reasons),
        checked_keys=len(keys),
        falsifications=tuple(matched_falsifications),
        flips=flips,
        release=used_release,
        coverage=tuple(coverage_rows),
        lag_window=lag_report,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _comparison_fields(contract: Mapping[str, object]) -> list[Mapping[str, object]]:
    comparison = contract.get("comparison")
    if not isinstance(comparison, Mapping):
        raise TypeError("dataset contract comparison must be a mapping")
    fields = comparison.get("fields")
    if not isinstance(fields, (list, tuple)) or not fields:
        raise TypeError("dataset contract comparison needs fields")
    return [field for field in fields if isinstance(field, Mapping)]


def _decimal_difference(
    pk: str,
    name: str,
    field: Mapping[str, object],
    left_value: object,
    right_value: object,
) -> Row | None:
    precision = int(str(field["precision"]))
    quantum = Decimal(1).scaleb(-precision)
    threshold = Decimal(str(field["threshold"]))
    digits = max(len(str(left_value)), len(str(right_value)), 28) + precision + 4
    try:
        with localcontext() as context:
            context.prec = digits
            left = Decimal(str(left_value)).quantize(quantum, rounding=ROUND_HALF_UP)
            right = Decimal(str(right_value)).quantize(quantum, rounding=ROUND_HALF_UP)
            magnitude = abs(left - right)
    except InvalidOperation:
        return {"pk": pk, "field": name, "kind": "invalid", "magnitude": None}
    if magnitude <= threshold:
        return None
    return {"pk": pk, "field": name, "kind": "decimal", "magnitude": str(magnitude)}


def _differences(
    left_rows: Mapping[str, Row],
    right_rows: Mapping[str, Row],
    fields: list[Mapping[str, object]],
) -> list[Row]:
    differences: list[Row] = []
    for pk in sorted(set(left_rows) | set(right_rows)):
        left = left_rows.get(pk)
        right = right_rows.get(pk)
        if left is None or right is None:
            differences.append(
                {
                    "pk": pk,
                    "field": None,
                    "kind": "missing",
                    "magnitude": None,
                    "left_digest": None if left is None else left["digest"],
                    "right_digest": None if right is None else right["digest"],
                }
            )
            continue
        left_payload = _payload(left["payload"])
        right_payload = _payload(right["payload"])
        if left_payload is None or right_payload is None:
            differences.append(
                {
                    "pk": pk,
                    "field": None,
                    "kind": "payload",
                    "magnitude": None,
                    "left_digest": left["digest"],
                    "right_digest": right["digest"],
                }
            )
            continue
        for field in fields:
            name = str(field["name"])
            diff = _field_difference(pk, field, left_payload.get(name), right_payload.get(name))
            if diff is not None:
                diff["left_digest"] = left["digest"]
                diff["right_digest"] = right["digest"]
                differences.append(diff)
    return differences


def _field_difference(
    pk: str,
    field: Mapping[str, object],
    left_value: object,
    right_value: object,
) -> Row | None:
    name = str(field["name"])
    if left_value is None and right_value is None:
        if field.get("null_semantics") == "equal":
            return None
        return {"pk": pk, "field": name, "kind": "null", "magnitude": None}
    if left_value is None or right_value is None:
        return {"pk": pk, "field": name, "kind": "null", "magnitude": None}
    if field.get("comparator") == "decimal":
        return _decimal_difference(pk, name, field, left_value, right_value)
    if str(left_value) != str(right_value):
        return {"pk": pk, "field": name, "kind": "value", "magnitude": None}
    return None


def _falsifications(findings: Iterable[Mapping[str, object]], keys: list[str]) -> list[Row]:
    partition = set(keys)
    matched: list[Row] = []
    for finding in findings:
        pk = finding.get("pk")
        if not isinstance(pk, str) or not pk.strip():
            raise ValueError("a falsification finding must name a non-empty pk")
        if pk not in partition:
            continue
        matched.append(
            {
                "pk": pk,
                "table": str(finding.get("table") or ""),
                "reason": str(finding.get("reason") or ""),
            }
        )
    return matched


def _flips(
    verdicts: tuple[Row, ...],
    left_rows: Mapping[str, Row],
    right_rows: Mapping[str, Row],
    published: Mapping[str, Mapping[str, object]],
) -> list[Row]:
    flips: list[Row] = []
    for verdict in verdicts:
        pk = str(verdict["pk"])
        before = published.get(pk)
        if before is None or before.get("winner") in (None, verdict["winner"]):
            continue
        same_rule = before.get("rule_version") in (None, verdict["rule_version"])
        if same_rule and _later_observation(
            str(verdict["winner"]), before, pk, left_rows, right_rows
        ):
            continue
        flips.append(
            {
                "pk": pk,
                "previous_winner": before.get("winner"),
                "winner": verdict["winner"],
                "previous_verdict": before.get("verdict_id"),
            }
        )
    return flips


def _threshold_reasons(
    contract: Mapping[str, object],
    verdicts: tuple[Row, ...],
    flips: tuple[Row, ...],
    published: Mapping[str, Mapping[str, object]],
) -> list[str]:
    """Return the threshold reasons a passing compare exceeds."""
    flip_threshold, large_batch_threshold = _thresholds(contract)
    reasons: list[str] = []
    if len(flips) > flip_threshold:
        reasons.append("flip")
    if large_batch_threshold is not None:
        changed = sum(
            1
            for verdict in verdicts
            if verdict["pk"] not in published
            or published[str(verdict["pk"])].get("winner") != verdict["winner"]
        )
        if changed > large_batch_threshold:
            reasons.append("release_required")
    return reasons


def _thresholds(contract: Mapping[str, object]) -> tuple[int, int | None]:
    """Return the contract gate's flip threshold and large-batch threshold."""
    if "gate" not in contract:
        return 0, None
    gate = contract["gate"]
    if not isinstance(gate, Mapping):
        raise TypeError(f"dataset contract gate must be a mapping, not {gate!r}")
    flip = _non_negative(gate.get("flip_threshold", 0), "flip_threshold")
    if "large_batch_threshold" not in gate:
        return flip, None
    return flip, _non_negative(gate["large_batch_threshold"], "large_batch_threshold")


def _non_negative(value: object, name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(f"gate {name} must be a non-negative integer, not {value!r}")
    return value


def _release(release: Mapping[str, object] | None) -> Row | None:
    """Return the named release row, refusing one that does not name id, approver and time."""
    if release is None:
        return None
    row: Row = {}
    for key in ("id", "approver", "released_at"):
        value = release.get(key)
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"a named release must name a non-empty {key}")
        row[key] = value
    return row


def _later_observation(
    winner: str,
    before: Mapping[str, object],
    pk: str,
    left_rows: Mapping[str, Row],
    right_rows: Mapping[str, Row],
) -> bool:
    row = next(
        (
            candidate
            for candidate in (left_rows.get(pk), right_rows.get(pk))
            if candidate is not None and candidate.get("source") == winner
        ),
        None,
    )
    if row is None or row.get("source_kind") != "vendor":
        return False
    return parse_ts(str(row["known_from"])) > parse_ts(str(before["known_from"]))


def _gate(
    differences: list[Row],
    conflicts: tuple[Row, ...],
    issues: tuple[Row, ...],
    reasons: list[str],
) -> str:
    if (
        differences
        or conflicts
        or issues
        or "falsified" in reasons
        or "abnormal_missing" in reasons
        or "lag_window" in reasons
    ):
        return "block"
    unknown = {"source_missing", "pending_correction", "no_coverage", "no_event", "no_rule"}
    if unknown.intersection(reasons):
        return "unknown"
    return "pass"


def _input_digest(left_rows: Mapping[str, Row], right_rows: Mapping[str, Row]) -> str:
    digest_map = {
        "left": {pk: row["digest"] for pk, row in sorted(left_rows.items())},
        "right": {pk: row["digest"] for pk, row in sorted(right_rows.items())},
    }
    return payload_hash(digest_map)


def _payload(payload: object) -> dict[str, object] | None:
    """Return a payload mapping, or None when the payload is not a JSON object."""
    if payload is None or payload == "":
        return {}
    if not isinstance(payload, str):
        return None
    try:
        loaded = json.loads(payload)
    except ValueError:
        return None
    if not isinstance(loaded, dict):
        return None
    return {str(key): value for key, value in loaded.items()}


def _pending_touches(entry: Mapping[str, object], keys: list[str]) -> bool:
    pk = entry.get("pk") or entry.get("target")
    return isinstance(pk, str) and pk in keys


def _previous_by_pk(
    previous_verdicts: Iterable[Mapping[str, object]], as_of: str
) -> dict[str, Mapping[str, object]]:
    cutoff = parse_ts(as_of)
    previous: dict[str, Mapping[str, object]] = {}
    for row in previous_verdicts:
        if row.get("gate") not in (None, "pass"):
            continue
        if parse_ts(str(row["known_from"])) > cutoff:
            continue
        pk = str(row["pk"])
        if pk not in previous or str(row["known_from"]) >= str(previous[pk]["known_from"]):
            previous[pk] = row
    return previous


def _rules_cutoff(rules_as_of: str | None, as_of: str) -> str:
    """Return the rules cutoff, refusing rules that were not known at the compare's cutoff."""
    if rules_as_of is None:
        return as_of
    if parse_ts(rules_as_of) > parse_ts(as_of):
        raise ValueError(f"rules_as_of {rules_as_of!r} is later than as_of {as_of!r}")
    return rules_as_of


def _verdicts(
    contract: Mapping[str, object],
    rule: Mapping[str, object],
    keys: list[str],
    left: str,
    right: str,
    as_of: str,
    evidence_ref: str,
    input_digest: str,
    published: Mapping[str, Mapping[str, object]],
) -> list[Row]:
    winner = winning_source(rule, (left, right))
    rows: list[Row] = []
    for pk in keys:
        row = verdict_row(
            contract,
            pk=pk,
            winner=winner,
            rule_version=str(rule["rule_version"]),
            input_digest=input_digest,
            evidence_ref=evidence_ref,
            known_from=as_of,
            gate="pass",
        )
        before = published.get(pk)
        if before is not None:
            # A rerun finds its own published verdict and supersedes what that one did.
            own = before["verdict_id"] == row["verdict_id"]
            row["supersedes"] = before.get("supersedes") if own else str(before["verdict_id"])
        rows.append(row)
    return rows
