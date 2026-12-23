"""Tests for the merged dataset contract and its derived fact mode."""

# ============================================================================
# Imports
# ============================================================================

import copy

import pytest

from di_effect_data.cdc.state.claims import as_of_view
from di_effect_data.cdc.state.claims import build_claims
from di_effect_data.contract.dataset import contract_mode
from di_effect_data.contract.dataset import validate_dataset_contract

# ============================================================================
# Test Data
# ============================================================================

_BASE_CONTRACT: dict[str, object] = {
    "schema": "di-effect.dataset-contract.v1",
    "id": "quant.daily_bars",
    "version": "1.0.0",
    "fact_kind": "state",
    "temporal_shape": "point",
    "logical_key": ["instrument_id", "trading_day"],
    "sources": [
        {"id": "vendor_primary", "kind": "vendor", "licence_version": "licence-1.0"},
        {"id": "vendor_backup", "kind": "vendor", "licence_version": "licence-1.0"},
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
            "candidates": ["vendor_primary", "vendor_backup"],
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


def _contract() -> dict[str, object]:
    return copy.deepcopy(_BASE_CONTRACT)


def _codes(report: object) -> set[str]:
    return {str(item.code) for item in report.issues}  # type: ignore[attr-defined]


# ============================================================================
# Tests
# ============================================================================


def test_a_complete_contract_validates() -> None:
    result = validate_dataset_contract(_contract())

    assert result.ok
    assert result.issues == ()


def test_contract_refuses_a_missing_section() -> None:
    contract = _contract()
    del contract["comparison"]

    result = validate_dataset_contract(contract)

    assert not result.ok
    assert "missing_section" in _codes(result)
    assert any(issue.path == ("comparison",) for issue in result.issues)


def test_contract_refuses_an_unknown_source_kind_and_read_mode() -> None:
    contract = _contract()
    contract["sources"] = [{"id": "vendor_primary", "kind": "scraped", "licence_version": "1.0"}]
    contract["read_modes"] = [{"mode": "latest", "authorization": "reader", "audit": "read-event"}]

    result = validate_dataset_contract(contract)

    assert not result.ok
    messages = " ".join(issue.message for issue in result.issues)
    assert "unknown source kind" in messages
    assert "unknown read mode" in messages


@pytest.mark.parametrize("name", ["flip_threshold", "large_batch_threshold"])
@pytest.mark.parametrize("value", [-1, True, "1", 1.5])
def test_contract_refuses_an_invalid_gate_threshold(name: str, value: object) -> None:
    contract = _contract()
    contract["gate"] = {"blocking_scope": "partition", "fail_closed": True, name: value}

    result = validate_dataset_contract(contract)

    assert not result.ok
    (finding,) = [item for item in result.issues if item.code == "invalid_value"]
    assert finding.path == ("gate", name)
    assert repr(value) in finding.message


def test_contract_accepts_gate_thresholds() -> None:
    contract = _contract()
    contract["gate"] = {
        "blocking_scope": "partition",
        "fail_closed": True,
        "flip_threshold": 2,
        "large_batch_threshold": 10,
    }

    result = validate_dataset_contract(contract)

    assert result.ok


def test_contract_refuses_a_gate_that_is_not_fail_closed() -> None:
    contract = _contract()
    contract["gate"] = {"blocking_scope": "partition", "fail_closed": False}

    result = validate_dataset_contract(contract)

    assert not result.ok
    assert "not_fail_closed" in _codes(result)


def test_event_contract_without_row_level_as_of_is_refused() -> None:
    contract = _contract()
    contract["fact_kind"] = "event"
    contract["read_modes"] = [
        {"mode": "final", "authorization": "reader", "audit": "read-event"},
        {"mode": "as_of", "row_level": False, "authorization": "reader", "audit": "read-event"},
    ]

    result = validate_dataset_contract(contract)

    assert not result.ok
    assert "missing_row_level_as_of" in _codes(result)


def test_event_contract_with_row_level_as_of_validates() -> None:
    contract = _contract()
    contract["fact_kind"] = "event"

    result = validate_dataset_contract(contract)

    assert result.ok


def test_contract_mode_follows_fact_kind_and_temporal_shape() -> None:
    assert contract_mode({"fact_kind": "event", "temporal_shape": "point"}) == "append"
    assert contract_mode({"fact_kind": "state", "temporal_shape": "point"}) == "revision"
    assert (
        contract_mode(
            {"fact_kind": "state", "temporal_shape": "point", "payload_kind": "object_ref"}
        )
        == "document"
    )
    assert contract_mode({"fact_kind": "attribute", "temporal_shape": "interval"}) == "interval"


def test_contract_mode_refuses_an_unsupported_pair() -> None:
    with pytest.raises(ValueError, match="unsupported fact_kind"):
        contract_mode({"fact_kind": "state", "temporal_shape": "interval"})
    with pytest.raises(ValueError, match="unsupported fact_kind"):
        contract_mode({"fact_kind": "attribute", "temporal_shape": "point"})


def test_contract_refuses_a_non_finite_threshold() -> None:
    for threshold in ("nan", "inf", "-1"):
        contract = _contract()
        contract["comparison"] = {
            "fields": [
                {
                    "name": "close",
                    "comparator": "decimal",
                    "threshold": threshold,
                    "precision": 2,
                    "null_semantics": "equal",
                }
            ]
        }

        result = validate_dataset_contract(contract)

        assert not result.ok, threshold


def test_contract_refuses_empty_identity_roles_and_quality_checks() -> None:
    contract = _contract()
    contract["id"] = ""
    contract["version"] = " "
    contract["revision"] = {
        **contract["revision"],  # type: ignore[dict-item]
        "approval_roles": ["", "approver"],
    }
    contract["quality"] = {"checks": "row_count"}

    result = validate_dataset_contract(contract)

    messages = " ".join(issue.message for issue in result.issues)
    assert "id must be non-empty text" in messages
    assert "version must be non-empty text" in messages
    assert "approval_roles" in messages
    assert "quality checks must be a list" in messages


def test_a_physical_update_delete_table_with_row_level_as_of_is_refused() -> None:
    contract = _contract()
    contract["mutation"] = "physical_update_delete"

    result = validate_dataset_contract(contract)

    assert "row_level_as_of_requires_immutable_append" in _codes(result)

    derived_with_as_of = _contract()
    derived_with_as_of["mutation"] = "physical_update_delete"
    derived_with_as_of["derived"] = True
    derived_with_as_of["retention"] = {"days": 30, "reproducibility_horizon": "30d"}
    assert "derived_row_level_as_of_refused" in _codes(
        validate_dataset_contract(derived_with_as_of)
    )

    unknown = _contract()
    unknown["mutation"] = "rewrite"
    assert "unknown_value" in _codes(validate_dataset_contract(unknown))


def test_a_derived_table_without_row_level_as_of_and_with_a_horizon_validates() -> None:
    contract = _contract()
    contract["mutation"] = "physical_update_delete"
    contract["derived"] = True
    contract["read_modes"] = [{"mode": "final", "authorization": "reader", "audit": "read-event"}]
    contract["retention"] = {"days": 30, "reproducibility_horizon": "30d"}

    result = validate_dataset_contract(contract)

    assert result.ok, [issue.message for issue in result.issues]


def test_a_derived_table_without_a_reproducibility_horizon_is_refused() -> None:
    contract = _contract()
    contract["mutation"] = "physical_update_delete"
    contract["derived"] = True
    contract["read_modes"] = [{"mode": "final", "authorization": "reader", "audit": "read-event"}]

    result = validate_dataset_contract(contract)

    assert "missing_reproducibility_horizon" in _codes(result)


def test_an_append_only_zipper_with_a_closing_version_is_not_refused() -> None:
    claims = build_claims(
        [
            {
                "pk": "1",
                "op": "c",
                "source_ts": "2026-01-01T00:00:00",
                "source_seq": 1,
                "ingest_ts": "2026-01-01T00:00:10",
                "payload": {"amount": 10.0},
            },
            {
                "pk": "1",
                "op": "u",
                "source_ts": "2026-01-01T00:02:00",
                "source_seq": 2,
                "ingest_ts": "2026-01-01T00:02:10",
                "payload": {"amount": 15.0},
            },
        ]
    )
    spans = as_of_view(claims, as_of="2026-01-01T00:03:00")
    assert [row["valid_to_ts"] for row in spans] == ["2026-01-01T00:02:00", "2099-12-31T23:59:59"]
    contract = _contract()
    contract["mutation"] = "append"

    result = validate_dataset_contract(contract)

    assert result.ok, [issue.message for issue in result.issues]


@pytest.mark.parametrize("lag_window", ["1 day", "P1D", "0d", "d", "1000000000d"])
def test_an_unreadable_lag_window_is_reported(lag_window: str) -> None:
    contract = _contract()
    contract["window"] = {"lag_window": lag_window, "late_policy": "reprocess"}

    result = validate_dataset_contract(contract)

    assert not result.ok
    (finding,) = [item for item in result.issues if item.code == "invalid_value"]
    assert finding.path == ("window", "lag_window")
    assert lag_window in finding.message


@pytest.mark.parametrize("lag_window", ["1d", "2h", "30m", "10s", "1w"])
def test_a_lag_window_duration_validates(lag_window: str) -> None:
    contract = _contract()
    contract["window"] = {"lag_window": lag_window, "late_policy": "reprocess"}

    result = validate_dataset_contract(contract)

    assert result.ok, [issue.message for issue in result.issues]


@pytest.mark.parametrize(
    ("changes", "message"),
    [
        ({"rule_version": "arb-2"}, "shares its known_from"),
        ({"known_from": "2026-01-05T12:00:00"}, "rule_version is repeated"),
        ({"rule_version": "arb-2", "known_from": "yesterday"}, "not a timestamp: 'yesterday'"),
        ({"rule_version": "arb-2", "known_from": None}, "not a timestamp: None"),
        (
            {"rule_version": None, "known_from": "2026-01-05T12:00:00"},
            "rule_version must be non-empty text",
        ),
    ],
)
def test_contract_refuses_rules_without_an_order(changes: dict[str, object], message: str) -> None:
    contract = _contract()
    (rule,) = contract["arbitration"]  # type: ignore[misc]
    contract["arbitration"] = [rule, {**rule, **changes}]

    result = validate_dataset_contract(contract)

    (finding,) = result.issues
    assert finding.path == ("arbitration", "1")
    assert message in finding.message


def test_contract_accepts_rules_ordered_by_knowledge_time() -> None:
    contract = _contract()
    (rule,) = contract["arbitration"]  # type: ignore[misc]
    later = {**rule, "rule_version": "arb-2", "known_from": "2026-01-05T12:00:00"}
    contract["arbitration"] = [later, rule]

    assert validate_dataset_contract(contract).ok
