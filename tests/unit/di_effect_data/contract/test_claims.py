"""Tests for claims, corrections, the corrected source view, verdicts and evidence."""

# ============================================================================
# Imports
# ============================================================================

import json

import pytest

from di_effect_data.cdc.events.normalize import payload_hash
from di_effect_data.cdc.events.normalize import payload_text
from di_effect_data.contract.claims import build_claim
from di_effect_data.contract.claims import build_correction
from di_effect_data.contract.claims import corrected_source_view
from di_effect_data.contract.claims import evidence_row
from di_effect_data.contract.claims import verdict_row
from di_effect_data.contract.claims import verdicts_at

# ============================================================================
# Test Data
# ============================================================================

DATASET = "quant.daily_bars"
K1 = "2026-01-05T09:00:00"
K2 = "2026-01-05T15:00:00"
K3 = "2026-01-06T09:00:00"
DAY_START = "2026-01-02T00:00:00"
DAY_END = "2026-01-03T00:00:00"
OLD = {"close": "10.05", "volume": "100"}
NEW = {"close": "10.00", "volume": "100"}
CONTRACT = {"id": DATASET, "version": "1.0.0"}

# ============================================================================
# Private Helpers
# ============================================================================


def _claim(
    claim_id: str = "b-AAPL",
    *,
    source: str = "vendor_backup",
    pk: str = "AAPL|2026-01-02",
    payload: dict[str, str] | None = None,
    known_from: str = K1,
    ingested_at: str = K1,
) -> dict[str, object]:
    return build_claim(
        {
            "claim_id": claim_id,
            "dataset": DATASET,
            "pk": pk,
            "source": source,
            "source_kind": "vendor",
            "payload": OLD if payload is None else payload,
            "valid_from": DAY_START,
            "valid_to": DAY_END,
            "ingested_at": ingested_at,
            "known_from": known_from,
        }
    )


def _correction(**overrides: object) -> dict[str, object]:
    record: dict[str, object] = {
        "claim_id": "corr-1",
        "dataset": DATASET,
        "pk": "AAPL|2026-01-02",
        "source": "vendor_backup",
        "target": "b-AAPL",
        "binding": "claim",
        "content_type": "overwrite",
        "payload": NEW,
        "valid_from": DAY_START,
        "ingested_at": K2,
        "submitter": "analyst",
        "approver": "reviewer",
        "reason": "restatement",
        "evidence_ref": "evidence://restatement/1",
        "before_digest": payload_hash(OLD),
        "after_digest": payload_hash(NEW),
        "idempotency_key": "corr-key-1",
    }
    record.update(overrides)
    return record


def _rows(view: object) -> dict[str, dict[str, object]]:
    return {str(row["pk"]): dict(row) for row in view.rows}  # type: ignore[attr-defined]


# ============================================================================
# Tests
# ============================================================================


def test_a_correction_keeps_the_source_identity_and_carries_provenance() -> None:
    correction = build_correction(_correction(), published_at=K2)

    assert correction["source"] == "vendor_backup"
    assert correction["source_kind"] == "correction"
    assert correction["known_from"] == K2
    assert correction["submitter"] == "analyst"
    assert correction["approver"] == "reviewer"
    assert correction["reason"] == "restatement"
    assert correction["evidence_ref"] == "evidence://restatement/1"
    assert correction["before_digest"] == payload_hash(OLD)
    assert correction["after_digest"] == payload_hash(NEW)
    assert correction["idempotency_key"] == "corr-key-1"

    view = corrected_source_view([_claim(), correction], source="vendor_backup", as_of=K2)
    row = _rows(view)["AAPL|2026-01-02"]

    assert row["source"] == "vendor_backup"
    assert row["source_kind"] == "vendor"
    assert row["correction"] == "corr-1"
    assert json.loads(str(row["payload"])) == NEW
    assert row["digest"] == payload_hash(NEW)


def test_a_correction_cannot_set_known_from_or_backdate_it() -> None:
    with pytest.raises(ValueError, match="known_from"):
        build_correction(_correction(known_from=K1), published_at=K2)
    with pytest.raises(ValueError, match="precede"):
        build_correction(_correction(ingested_at=K3), published_at=K2)


def test_a_correction_refuses_a_self_approval() -> None:
    with pytest.raises(ValueError, match="differ"):
        build_correction(_correction(approver="analyst"), published_at=K2)


def test_append_adds_a_missing_version_and_is_idempotent() -> None:
    append = build_correction(
        _correction(
            claim_id="corr-append",
            target="AAPL|2026-01-02",
            binding="key",
            content_type="append",
            idempotency_key="append-key-1",
        ),
        published_at=K2,
    )

    view = corrected_source_view([append], source="vendor_backup", as_of=K2)
    row = _rows(view)["AAPL|2026-01-02"]
    assert row["source_kind"] == "correction"
    assert row["payload"] == payload_text(NEW)
    assert row["correction"] == "corr-append"

    again = corrected_source_view([append], source="vendor_backup", as_of=K2)
    assert _rows(again) == _rows(view)

    existing = _claim(payload=NEW)
    noop = corrected_source_view([existing, append], source="vendor_backup", as_of=K2)
    assert _rows(noop)["AAPL|2026-01-02"]["payload"] == payload_text(NEW)
    assert noop.conflicts == ()
    assert noop.issues == ()


def test_append_refuses_a_different_version() -> None:
    append = build_correction(
        _correction(
            claim_id="corr-append",
            target="AAPL|2026-01-02",
            binding="key",
            content_type="append",
            idempotency_key="append-key-1",
        ),
        published_at=K2,
    )

    view = corrected_source_view([_claim(), append], source="vendor_backup", as_of=K2)

    assert any(issue["reason"] == "append conflict" for issue in view.issues)
    assert _rows(view)["AAPL|2026-01-02"]["payload"] == payload_text(OLD)


def test_identical_content_corrections_on_one_target_conflict() -> None:
    first = build_correction(_correction(claim_id="corr-1"), published_at=K2)
    second = build_correction(
        _correction(claim_id="corr-2", idempotency_key="corr-key-2"), published_at=K2
    )

    view = corrected_source_view([_claim(), first, second], source="vendor_backup", as_of=K2)

    assert len(view.conflicts) == 1
    assert view.conflicts[0]["claims"] == ("corr-1", "corr-2")
    assert _rows(view)["AAPL|2026-01-02"]["payload"] == payload_text(OLD)


def test_a_claim_bound_and_a_key_bound_correction_on_one_row_conflict() -> None:
    claim_bound = build_correction(_correction(claim_id="c1"), published_at=K2)
    other = {"close": "9.99", "volume": "100"}
    key_bound = build_correction(
        _correction(
            claim_id="c2",
            target="AAPL|2026-01-02",
            binding="key",
            payload=other,
            after_digest=payload_hash(other),
            idempotency_key="key-key-2",
        ),
        published_at=K2,
    )

    view = corrected_source_view(
        [_claim(), claim_bound, key_bound], source="vendor_backup", as_of=K2
    )

    assert len(view.conflicts) == 1
    assert view.conflicts[0]["claims"] == ("c1", "c2")
    assert _rows(view)["AAPL|2026-01-02"]["payload"] == payload_text(OLD)
    assert view.issues == ()


def test_a_claim_bound_append_checks_its_target() -> None:
    missing = build_correction(
        _correction(
            claim_id="corr-append-missing",
            target="nope",
            pk="NEW|2026-01-02",
            content_type="append",
            idempotency_key="append-missing",
        ),
        published_at=K2,
    )
    missing_view = corrected_source_view([_claim(), missing], source="vendor_backup", as_of=K2)

    assert any(issue["reason"] == "target missing" for issue in missing_view.issues)
    assert "NEW|2026-01-02" not in _rows(missing_view)

    stale = build_correction(
        _correction(
            claim_id="corr-append-stale",
            target="b-AAPL",
            content_type="append",
            idempotency_key="append-stale",
        ),
        published_at=K2,
    )
    newer = _claim(
        "b-AAPL-v2", payload={"close": "10.07", "volume": "100"}, known_from=K3, ingested_at=K3
    )
    stale_view = corrected_source_view([_claim(), newer, stale], source="vendor_backup", as_of=K3)

    assert [row["kind"] for row in stale_view.evidence] == ["expiry"]
    assert stale_view.evidence[0]["detail"]["correction"] == "corr-append-stale"
    assert json.loads(str(_rows(stale_view)["AAPL|2026-01-02"]["payload"]))["close"] == "10.07"


def test_an_applied_correction_emits_its_evidence_row() -> None:
    correction = build_correction(_correction(), published_at=K2)

    view = corrected_source_view([_claim(), correction], source="vendor_backup", as_of=K2)

    assert len(view.evidence) == 1
    row = view.evidence[0]
    assert row["kind"] == "correction"
    assert row["reference"] == "evidence://restatement/1"
    assert row["detail"] == {
        "correction": "corr-1",
        "submitter": "analyst",
        "approver": "reviewer",
        "reason": "restatement",
        "before_digest": payload_hash(OLD),
        "after_digest": payload_hash(NEW),
        "idempotency_key": "corr-key-1",
    }


def test_evidence_row_refuses_an_unknown_kind() -> None:
    with pytest.raises(ValueError, match="unsupported evidence kind"):
        evidence_row(
            kind="unknown",
            dataset=DATASET,
            pk=None,
            known_from=K1,
            reference="evidence://x",
        )


def test_correction_and_claim_records_refuse_invalid_inputs() -> None:
    payload_on_delete = _correction(content_type="delete", idempotency_key="d1")
    with pytest.raises(ValueError, match="carries no payload"):
        build_correction(payload_on_delete, published_at=K2)

    payload_on_ignore = _correction(content_type="ignore", idempotency_key="i1")
    with pytest.raises(ValueError, match="carries no payload"):
        build_correction(payload_on_ignore, published_at=K2)

    append_without_valid_from = _correction(
        content_type="append", valid_from=None, idempotency_key="a1"
    )
    with pytest.raises(ValueError, match="valid_from"):
        build_correction(append_without_valid_from, published_at=K2)

    append_without_payload = _correction(content_type="append", idempotency_key="a2")
    append_without_payload["payload"] = None
    with pytest.raises(ValueError, match="payload"):
        build_correction(append_without_payload, published_at=K2)

    overwrite_without_payload = _correction(idempotency_key="o1")
    overwrite_without_payload.pop("payload")
    with pytest.raises(ValueError, match="payload"):
        build_correction(overwrite_without_payload, published_at=K2)

    with pytest.raises(ValueError, match="binding"):
        build_correction(_correction(binding="row", idempotency_key="b1"), published_at=K2)
    with pytest.raises(ValueError, match="content_type"):
        build_correction(_correction(content_type="replace", idempotency_key="c1"), published_at=K2)
    with pytest.raises(ValueError, match="revocation"):
        build_correction(_correction(revokes="corr-0", idempotency_key="r1"), published_at=K2)
    with pytest.raises(ValueError, match="source_kind"):
        build_claim(
            {
                "claim_id": "x",
                "dataset": DATASET,
                "pk": "AAPL|2026-01-02",
                "source": "vendor_backup",
                "source_kind": "correction",
                "payload": OLD,
                "valid_from": DAY_START,
                "ingested_at": K1,
            }
        )


def test_overwrite_replaces_the_target_and_may_write_null() -> None:
    overwrite = build_correction(_correction(), published_at=K2)
    null_correction = build_correction(
        _correction(
            claim_id="corr-null",
            payload=None,
            after_digest=payload_hash(None),
            idempotency_key="null-key-1",
        ),
        published_at=K2,
    )

    corrected = _rows(
        corrected_source_view([_claim(), overwrite], source="vendor_backup", as_of=K2)
    )
    assert corrected["AAPL|2026-01-02"]["payload"] == payload_text(NEW)

    nulled = _rows(
        corrected_source_view([_claim(), null_correction], source="vendor_backup", as_of=K2)
    )
    assert nulled["AAPL|2026-01-02"]["payload"] is None
    assert nulled["AAPL|2026-01-02"]["digest"] == payload_hash(None)


def test_overwrite_refuses_a_missing_target() -> None:
    missing_claim = build_correction(_correction(target="missing-claim"), published_at=K2)
    missing_key = build_correction(
        _correction(
            claim_id="corr-key",
            pk="MSFT|2026-01-02",
            target="MSFT|2026-01-02",
            binding="key",
            idempotency_key="key-missing",
        ),
        published_at=K2,
    )

    first = corrected_source_view([_claim(), missing_claim], source="vendor_backup", as_of=K2)
    second = corrected_source_view([_claim(), missing_key], source="vendor_backup", as_of=K2)

    assert any(issue["reason"] == "target missing" for issue in first.issues)
    assert any(issue["reason"] == "target missing" for issue in second.issues)


def test_delete_masks_the_target_without_rewriting_it() -> None:
    base = _claim()
    delete_record = _correction(content_type="delete", idempotency_key="delete-key-1")
    delete_record.pop("payload")
    delete = build_correction(delete_record, published_at=K2)

    view = corrected_source_view([base, delete], source="vendor_backup", as_of=K2)
    row = _rows(view)["AAPL|2026-01-02"]

    assert row["masked"] is True
    assert row["payload"] is None
    assert row["correction"] == "corr-1"
    assert base["payload"] == payload_text(OLD)
    assert base["content_type"] == "original"


def test_delete_on_a_missing_target_is_a_noop() -> None:
    delete_record = _correction(
        pk="MSFT|2026-01-02",
        target="MSFT|2026-01-02",
        binding="key",
        content_type="delete",
        idempotency_key="delete-key-2",
    )
    delete_record.pop("payload")
    delete = build_correction(delete_record, published_at=K2)

    view = corrected_source_view([_claim(), delete], source="vendor_backup", as_of=K2)

    assert set(_rows(view)) == {"AAPL|2026-01-02"}
    assert view.issues == ()
    assert view.conflicts == ()


def test_ignore_has_no_effect() -> None:
    ignore_one = _correction(claim_id="ign-1", content_type="ignore", idempotency_key="ign-key-1")
    ignore_one.pop("payload")
    ignore_two = _correction(claim_id="ign-2", content_type="ignore", idempotency_key="ign-key-2")
    ignore_two.pop("payload")

    view = corrected_source_view(
        [
            _claim(),
            build_correction(ignore_one, published_at=K2),
            build_correction(ignore_two, published_at=K2),
        ],
        source="vendor_backup",
        as_of=K2,
    )

    row = _rows(view)["AAPL|2026-01-02"]
    assert row["payload"] == payload_text(OLD)
    assert row["correction"] is None
    assert view.conflicts == ()


def test_two_effective_corrections_on_one_target_conflict() -> None:
    first = build_correction(_correction(claim_id="corr-1"), published_at=K2)
    other = {"close": "9.99", "volume": "100"}
    second = build_correction(
        _correction(
            claim_id="corr-2",
            payload=other,
            after_digest=payload_hash(other),
            idempotency_key="corr-key-2",
        ),
        published_at=K2,
    )

    view = corrected_source_view([_claim(), first, second], source="vendor_backup", as_of=K2)

    assert len(view.conflicts) == 1
    assert view.conflicts[0]["pk"] == "AAPL|2026-01-02"
    assert view.conflicts[0]["claims"] == ("corr-1", "corr-2")
    assert _rows(view)["AAPL|2026-01-02"]["payload"] == payload_text(OLD)


def test_a_version_bound_correction_expires_with_a_newer_version() -> None:
    correction = build_correction(_correction(), published_at=K2)
    newer = _claim(
        "b-AAPL-v2", payload={"close": "10.07", "volume": "100"}, known_from=K3, ingested_at=K3
    )

    at_k2 = corrected_source_view([_claim(), correction, newer], source="vendor_backup", as_of=K2)
    at_k3 = corrected_source_view([_claim(), correction, newer], source="vendor_backup", as_of=K3)

    assert _rows(at_k2)["AAPL|2026-01-02"]["payload"] == payload_text(NEW)
    assert [row["kind"] for row in at_k2.evidence] == ["correction"]

    row = _rows(at_k3)["AAPL|2026-01-02"]
    assert json.loads(str(row["payload"])) == {"close": "10.07", "volume": "100"}
    assert row["correction"] is None
    assert len(at_k3.evidence) == 1
    expiry = at_k3.evidence[0]
    assert expiry["kind"] == "expiry"
    assert expiry["detail"]["correction"] == "corr-1"
    assert expiry["detail"]["target"] == "b-AAPL"
    assert expiry["detail"]["newer_claim"] == "b-AAPL-v2"


def test_a_key_bound_correction_does_not_reach_a_newer_version() -> None:
    record = _correction(target="AAPL|2026-01-02", binding="key")
    record["idempotency_key"] = "idem-8"
    correction = build_correction(record, published_at=K2)
    newer = _claim(
        "b-AAPL-v2", payload={"close": "10.07", "volume": "100"}, known_from=K3, ingested_at=K3
    )

    at_k2 = corrected_source_view([_claim(), correction], source="vendor_backup", as_of=K2)
    at_k3 = corrected_source_view([_claim(), correction, newer], source="vendor_backup", as_of=K3)

    assert _rows(at_k2)["AAPL|2026-01-02"]["payload"] == payload_text(NEW)
    row = _rows(at_k3)["AAPL|2026-01-02"]
    assert json.loads(str(row["payload"])) == {"close": "10.07", "volume": "100"}
    assert row["correction"] is None
    assert at_k3.evidence == ()


def test_an_earlier_cutoff_reads_the_old_value() -> None:
    correction = build_correction(_correction(), published_at=K2)
    claims = [_claim(), correction]

    at_k1 = corrected_source_view(claims, source="vendor_backup", as_of=K1)
    at_k2 = corrected_source_view(claims, source="vendor_backup", as_of=K2)

    assert _rows(at_k1)["AAPL|2026-01-02"]["payload"] == payload_text(OLD)
    assert _rows(at_k1)["AAPL|2026-01-02"]["correction"] is None
    assert _rows(at_k2)["AAPL|2026-01-02"]["payload"] == payload_text(NEW)


def test_a_verdict_supersedes_the_earlier_verdict_and_old_k_still_reads_it() -> None:
    first = verdict_row(
        CONTRACT,
        pk="AAPL|2026-01-02",
        winner="vendor_primary",
        rule_version="arb-1",
        input_digest="sha256:one",
        evidence_ref="evidence://compare/1",
        known_from=K1,
    )
    second = verdict_row(
        CONTRACT,
        pk="AAPL|2026-01-02",
        winner="vendor_primary",
        rule_version="arb-2",
        input_digest="sha256:two",
        evidence_ref="evidence://compare/2",
        known_from=K2,
        supersedes=str(first["verdict_id"]),
    )
    verdicts = [first, second]

    at_k1 = verdicts_at(verdicts, as_of=K1)
    at_k2 = verdicts_at(verdicts, as_of=K2)

    assert [row["rule_version"] for row in at_k1] == ["arb-1"]
    assert at_k1[0]["verdict_id"] == first["verdict_id"]
    assert [row["rule_version"] for row in at_k2] == ["arb-1", "arb-2"]
    assert second["supersedes"] == first["verdict_id"]
    assert second["winner"] == "vendor_primary"
    assert second["rule_version"] == "arb-2"
    assert second["input_digest"] == "sha256:two"
    assert second["evidence_ref"] == "evidence://compare/2"


def test_a_revocation_cancels_a_correction_from_its_knowledge_time() -> None:
    correction = build_correction(_correction(), published_at=K2)
    revocation_record = _correction(
        claim_id="rev-1",
        content_type="ignore",
        ingested_at=K3,
        idempotency_key="rev-key-1",
        revokes="corr-1",
    )
    revocation_record.pop("payload")
    revocation = build_correction(revocation_record, published_at=K3)
    claims = [_claim(), correction, revocation]

    at_k2 = corrected_source_view(claims, source="vendor_backup", as_of=K2)
    at_k3 = corrected_source_view(claims, source="vendor_backup", as_of=K3)

    assert _rows(at_k2)["AAPL|2026-01-02"]["payload"] == payload_text(NEW)
    assert _rows(at_k3)["AAPL|2026-01-02"]["payload"] == payload_text(OLD)
    assert _rows(at_k3)["AAPL|2026-01-02"]["correction"] is None


@pytest.mark.parametrize("content_type", ["overwrite", "append"])
def test_a_declared_digest_that_is_not_the_payloads_is_refused(content_type: str) -> None:
    record = _correction(content_type=content_type, after_digest=payload_hash(OLD))

    with pytest.raises(ValueError, match="after_digest must be the digest of its payload"):
        build_correction(record, published_at=K2)
