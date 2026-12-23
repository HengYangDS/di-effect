"""Claims, corrections and the corrected source view.

Responsibility: Build the homogeneous claims table, corrections and the corrected source view at a
knowledge cutoff, with verdict and evidence rows.
Usage: Use when a dataset source view must answer what was known at a knowledge cutoff, with
corrections applied inside the corrected source.
Boundary: In-memory claims and derivations only; no storage, catalog or table writing.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Iterable
from collections.abc import Mapping
from datetime import datetime

from attrs import frozen

from di_effect_data.cdc.events.normalize import Row
from di_effect_data.cdc.events.normalize import parse_ts
from di_effect_data.cdc.events.normalize import payload_hash
from di_effect_data.cdc.events.normalize import payload_text
from di_effect_data.cdc.state.claims import normalize_finality

# ============================================================================
# Types and Constants
# ============================================================================

CORRECTION_CONTENT_TYPES = ("append", "overwrite", "delete", "ignore")
BINDINGS = ("claim", "key")
BASE_SOURCE_KINDS = ("vendor", "derived")
EVIDENCE_KINDS = ("correction", "expiry", "compare")

# ============================================================================
# Public API
# ============================================================================


@frozen
class SourceView:
    """Corrected rows of one source at a knowledge cutoff."""

    rows: tuple[Row, ...]
    conflicts: tuple[Row, ...]
    evidence: tuple[Row, ...]
    issues: tuple[Row, ...]


def build_claim(record: Mapping[str, object]) -> Row:
    """Build one vendor or derived claim row."""
    source_kind = str(record.get("source_kind") or "vendor")
    if source_kind not in BASE_SOURCE_KINDS:
        raise ValueError(f"claim source_kind must be vendor or derived, not {source_kind!r}")
    ingested_at = _require_text(record, "ingested_at")
    known_from = str(record.get("known_from") or ingested_at)
    valid_from = _require_text(record, "valid_from")
    valid_to = _optional_text(record, "valid_to")
    _check_times(valid_from, valid_to, ingested_at, known_from)
    payload_raw = record.get("payload")
    return {
        "claim_id": _require_text(record, "claim_id"),
        "dataset": _require_text(record, "dataset"),
        "pk": _require_text(record, "pk"),
        "source": _require_text(record, "source"),
        "source_kind": source_kind,
        "content_type": "original",
        "target": None,
        "binding": None,
        "payload": None if payload_raw is None else payload_text(payload_raw),
        "digest": str(record.get("digest") or payload_hash(payload_raw)),
        "valid_from": valid_from,
        "valid_to": valid_to,
        "ingested_at": ingested_at,
        "known_from": known_from,
        "rule_version": _optional_text(record, "rule_version"),
        "finality": normalize_finality(record.get("finality")),
        "submitter": None,
        "approver": None,
        "reason": None,
        "evidence_ref": None,
        "before_digest": None,
        "after_digest": None,
        "idempotency_key": None,
        "revokes": None,
    }


def build_correction(record: Mapping[str, object], *, published_at: str) -> Row:
    """Build one correction claim of the source it corrects; known_from is assigned here."""
    if "known_from" in record:
        raise ValueError("a correction cannot set known_from; it is assigned at publication")
    content_type = str(record.get("content_type") or "")
    if content_type not in CORRECTION_CONTENT_TYPES:
        raise ValueError(f"unsupported correction content_type: {content_type!r}")
    binding = str(record.get("binding") or "")
    if binding not in BINDINGS:
        raise ValueError(f"unsupported correction binding: {binding!r}")
    submitter = _require_text(record, "submitter")
    approver = _require_text(record, "approver")
    if approver == submitter:
        raise ValueError("a correction approver must differ from the submitter")
    ingested_at = _require_text(record, "ingested_at")
    if parse_ts(published_at) < parse_ts(ingested_at):
        raise ValueError("correction known_from cannot precede its ingestion")
    payload, digest = _correction_payload(record, content_type)
    if digest is not None and record.get("after_digest") != digest:
        raise ValueError("a correction after_digest must be the digest of its payload")
    valid_from = _optional_text(record, "valid_from")
    if content_type == "append" and valid_from is None:
        raise ValueError("an append correction requires the target valid_from")
    valid_to = _optional_text(record, "valid_to")
    _check_times(valid_from, valid_to, ingested_at, published_at)
    revokes = _optional_text(record, "revokes")
    if revokes is not None and content_type != "ignore":
        raise ValueError("a revocation must be an ignore correction")
    return {
        "claim_id": _require_text(record, "claim_id"),
        "dataset": _require_text(record, "dataset"),
        "pk": _require_text(record, "pk"),
        "source": _require_text(record, "source"),
        "source_kind": "correction",
        "content_type": content_type,
        "target": _require_text(record, "target"),
        "binding": binding,
        "payload": payload,
        "digest": digest,
        "valid_from": valid_from,
        "valid_to": valid_to,
        "ingested_at": ingested_at,
        "known_from": published_at,
        "rule_version": _optional_text(record, "rule_version"),
        "finality": "final",
        "submitter": submitter,
        "approver": approver,
        "reason": _require_text(record, "reason"),
        "evidence_ref": _require_text(record, "evidence_ref"),
        "before_digest": _require_text(record, "before_digest"),
        "after_digest": _require_text(record, "after_digest"),
        "idempotency_key": _require_text(record, "idempotency_key"),
        "revokes": revokes,
    }


def corrected_source_view(
    claims: Iterable[Mapping[str, object]],
    *,
    source: str,
    as_of: str,
) -> SourceView:
    """Derive one source's corrected rows at a knowledge cutoff."""
    cutoff = parse_ts(as_of)
    known = [claim for claim in claims if parse_ts(str(claim["known_from"])) <= cutoff]
    base = [
        claim
        for claim in known
        if claim.get("source") == source and claim.get("source_kind") in BASE_SOURCE_KINDS
    ]
    corrections = [
        claim
        for claim in known
        if claim.get("source") == source and claim.get("source_kind") == "correction"
    ]
    revoked = {str(claim["revokes"]) for claim in corrections if claim.get("revokes")}
    effective = [
        claim
        for claim in corrections
        if claim.get("claim_id") not in revoked and claim.get("content_type") != "ignore"
    ]
    issues: list[Row] = []
    evidence: list[Row] = []
    effective = _dedupe_idempotency(effective, issues)
    latest = _latest_versions(base)
    by_claim = {str(claim["claim_id"]): claim for claim in base}
    rows = {pk: _base_row(source, claim) for pk, claim in latest.items()}
    applicable: dict[str, list[Mapping[str, object]]] = {}
    for correction in effective:
        row_key = _resolve_target(correction, latest, by_claim, issues, evidence)
        if row_key is not None:
            applicable.setdefault(row_key, []).append(correction)
    conflicts: list[Row] = []
    for pk in sorted(applicable):
        group = applicable[pk]
        if len(group) > 1:
            conflicts.append(
                {"pk": pk, "claims": tuple(sorted(str(claim["claim_id"]) for claim in group))}
            )
            continue
        correction = group[0]
        _apply_correction(correction, pk, rows, issues)
        evidence.append(correction_evidence(correction))
    return SourceView(
        rows=tuple(rows[pk] for pk in sorted(rows)),
        conflicts=tuple(conflicts),
        evidence=tuple(evidence),
        issues=tuple(issues),
    )


def verdict_row(
    contract: Mapping[str, object],
    *,
    pk: str,
    winner: str | None,
    rule_version: str,
    input_digest: str,
    evidence_ref: str,
    known_from: str,
    supersedes: str | None = None,
    gate: str = "pass",
) -> Row:
    """Build one verdict row for a published value."""
    return {
        "verdict_id": f"{contract['id']}:{pk}:{rule_version}:{known_from}",
        "dataset": str(contract["id"]),
        "contract_version": str(contract["version"]),
        "pk": pk,
        "winner": winner,
        "rule_version": rule_version,
        "input_digest": input_digest,
        "evidence_ref": evidence_ref,
        "known_from": known_from,
        "supersedes": supersedes,
        "gate": gate,
    }


def evidence_row(
    *,
    kind: str,
    dataset: str,
    pk: str | None,
    known_from: str,
    reference: str,
    detail: Mapping[str, object] | None = None,
) -> Row:
    """Build one immutable evidence row."""
    if kind not in EVIDENCE_KINDS:
        raise ValueError(f"unsupported evidence kind: {kind!r}")
    return {
        "kind": kind,
        "dataset": dataset,
        "pk": pk,
        "known_from": known_from,
        "reference": reference,
        "detail": dict(detail or {}),
    }


def correction_evidence(correction: Mapping[str, object]) -> Row:
    """Build the evidence row of one correction claim."""
    return evidence_row(
        kind="correction",
        dataset=str(correction["dataset"]),
        pk=str(correction["pk"]),
        known_from=str(correction["known_from"]),
        reference=str(correction["evidence_ref"]),
        detail={
            "correction": str(correction["claim_id"]),
            "submitter": str(correction["submitter"]),
            "approver": str(correction["approver"]),
            "reason": str(correction["reason"]),
            "before_digest": str(correction["before_digest"]),
            "after_digest": str(correction["after_digest"]),
            "idempotency_key": str(correction["idempotency_key"]),
        },
    )


def verdicts_at(verdicts: Iterable[Mapping[str, object]], *, as_of: str) -> list[Row]:
    """Return the verdict rows known at a knowledge cutoff."""
    cutoff = parse_ts(as_of)
    rows = [dict(row) for row in verdicts if parse_ts(str(row["known_from"])) <= cutoff]
    return sorted(
        rows, key=lambda row: (str(row["pk"]), str(row["known_from"]), str(row["verdict_id"]))
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _apply_correction(
    correction: Mapping[str, object],
    pk: str,
    rows: dict[str, Row],
    issues: list[Row],
) -> None:
    content_type = str(correction["content_type"])
    if content_type == "append":
        _apply_append(correction, pk, rows, issues)
        return
    row = rows.get(pk)
    if row is None:
        if content_type != "delete":
            issues.append(_issue(correction, "target missing"))
        return
    if content_type == "overwrite":
        row["payload"] = correction["payload"]
        row["digest"] = correction["after_digest"]
        row["correction"] = correction["claim_id"]
    elif content_type == "delete":
        row["payload"] = None
        row["digest"] = None
        row["masked"] = True
        row["correction"] = correction["claim_id"]


def _resolve_target(
    correction: Mapping[str, object],
    latest: dict[str, Mapping[str, object]],
    by_claim: dict[str, Mapping[str, object]],
    issues: list[Row],
    evidence: list[Row],
) -> str | None:
    """Return the row key a correction applies to, or None when it does not apply."""
    if str(correction["binding"]) == "claim":
        return _resolve_claim_target(correction, latest, by_claim, issues, evidence)
    return _resolve_key_target(correction, latest, issues)


def _resolve_claim_target(
    correction: Mapping[str, object],
    latest: dict[str, Mapping[str, object]],
    by_claim: dict[str, Mapping[str, object]],
    issues: list[Row],
    evidence: list[Row],
) -> str | None:
    pk = str(correction["pk"])
    target = str(correction["target"])
    target_claim = by_claim.get(target)
    if target_claim is None:
        issues.append(_issue(correction, "target missing"))
        return None
    if str(target_claim["pk"]) != pk:
        issues.append(_issue(correction, "target key mismatch"))
        return None
    current = latest.get(pk)
    if current is None or str(current["claim_id"]) != target:
        evidence.append(_expiry_evidence(correction, pk, target, current))
        return None
    return pk


def _resolve_key_target(
    correction: Mapping[str, object],
    latest: dict[str, Mapping[str, object]],
    issues: list[Row],
) -> str | None:
    pk = str(correction["pk"])
    content_type = str(correction["content_type"])
    if str(correction["target"]) != pk:
        issues.append(_issue(correction, "target key mismatch"))
        return None
    if content_type == "append":
        return pk
    current = latest.get(pk)
    if current is None:
        if content_type != "delete":
            issues.append(_issue(correction, "target missing"))
        return None
    if parse_ts(str(current["known_from"])) > parse_ts(str(correction["known_from"])):
        return None
    return pk


def _apply_append(
    correction: Mapping[str, object],
    pk: str,
    rows: dict[str, Row],
    issues: list[Row],
) -> None:
    row = rows.get(pk)
    if row is None:
        rows[pk] = {
            "pk": pk,
            "source": str(correction["source"]),
            "source_kind": "correction",
            "payload": correction["payload"],
            "digest": correction["after_digest"],
            "valid_from": correction["valid_from"],
            "valid_to": correction["valid_to"],
            "known_from": correction["known_from"],
            "version_claim": correction["claim_id"],
            "correction": correction["claim_id"],
            "masked": False,
        }
        return
    if row["payload"] == correction["payload"] and row["valid_from"] == correction["valid_from"]:
        return
    issues.append(_issue(correction, "append conflict"))


def _base_row(source: str, claim: Mapping[str, object]) -> Row:
    return {
        "pk": str(claim["pk"]),
        "source": source,
        "source_kind": str(claim["source_kind"]),
        "payload": claim["payload"],
        "digest": claim["digest"],
        "valid_from": claim["valid_from"],
        "valid_to": claim["valid_to"],
        "known_from": claim["known_from"],
        "version_claim": claim["claim_id"],
        "correction": None,
        "masked": False,
    }


def _check_times(
    valid_from: str | None,
    valid_to: str | None,
    ingested_at: str,
    known_from: str,
) -> None:
    if (
        valid_from is not None
        and valid_to is not None
        and parse_ts(valid_to) <= parse_ts(valid_from)
    ):
        raise ValueError("claim valid_to must be after valid_from")
    if parse_ts(known_from) < parse_ts(ingested_at):
        raise ValueError("claim known_from must not precede ingested_at")


def _correction_payload(
    record: Mapping[str, object], content_type: str
) -> tuple[str | None, str | None]:
    if content_type in ("delete", "ignore"):
        if record.get("payload") is not None:
            raise ValueError(f"a {content_type} correction carries no payload")
        return None, None
    if content_type == "overwrite" and "payload" not in record:
        raise ValueError("an overwrite correction requires a payload, which may be null")
    payload_raw = record.get("payload")
    if content_type == "append" and payload_raw is None:
        raise ValueError("an append correction requires a payload")
    return (None if payload_raw is None else payload_text(payload_raw)), payload_hash(payload_raw)


def _dedupe_idempotency(
    effective: list[Mapping[str, object]],
    issues: list[Row],
) -> list[Mapping[str, object]]:
    by_key: dict[str, list[Mapping[str, object]]] = {}
    kept: list[Mapping[str, object]] = []
    for claim in effective:
        key = str(claim.get("idempotency_key") or "")
        if key:
            by_key.setdefault(key, []).append(claim)
        else:
            kept.append(claim)
    for key in sorted(by_key):
        group = by_key[key]
        if len({_signature(claim) for claim in group}) > 1:
            issues.append(
                {"claim_id": key, "pk": str(group[0]["pk"]), "reason": "idempotency key reused"}
            )
            continue
        kept.append(min(group, key=lambda claim: str(claim["claim_id"])))
    return kept


def _expiry_evidence(
    correction: Mapping[str, object],
    pk: str,
    target: str,
    current: Mapping[str, object] | None,
) -> Row:
    known_from = (
        str(current["known_from"]) if current is not None else str(correction["known_from"])
    )
    return evidence_row(
        kind="expiry",
        dataset=str(correction["dataset"]),
        pk=pk,
        known_from=known_from,
        reference=str(correction["evidence_ref"]),
        detail={
            "correction": str(correction["claim_id"]),
            "target": target,
            "newer_claim": None if current is None else str(current["claim_id"]),
        },
    )


def _issue(correction: Mapping[str, object], reason: str) -> Row:
    return {"claim_id": str(correction["claim_id"]), "pk": str(correction["pk"]), "reason": reason}


def _latest_versions(base: list[Mapping[str, object]]) -> dict[str, Mapping[str, object]]:
    latest: dict[str, Mapping[str, object]] = {}
    for claim in base:
        pk = str(claim["pk"])
        if pk not in latest or _version_rank(claim) > _version_rank(latest[pk]):
            latest[pk] = claim
    return latest


def _optional_text(record: Mapping[str, object], name: str) -> str | None:
    value = record.get(name)
    if value is None:
        return None
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"claim {name} must be non-empty text when given")
    return value


def _require_text(record: Mapping[str, object], name: str) -> str:
    value = record.get(name)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"claim {name} must be non-empty text")
    return value


def _signature(claim: Mapping[str, object]) -> tuple[object, ...]:
    return (
        claim["content_type"],
        claim["binding"],
        claim["target"],
        claim["pk"],
        claim["payload"],
        claim["digest"],
        claim["valid_from"],
    )


def _version_rank(claim: Mapping[str, object]) -> tuple[datetime, datetime, str]:
    return (
        parse_ts(str(claim["known_from"])),
        parse_ts(str(claim["ingested_at"])),
        str(claim["claim_id"]),
    )
