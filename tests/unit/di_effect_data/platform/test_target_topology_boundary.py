"""Tests for post-LTS quant target topology boundary."""

from di_effect_data.platform.target_architecture import QuantPlatformTargetArchitecture
from di_effect_data.platform.target_topology_boundary import (
    POST_LTS_TARGET_TOPOLOGY_BOUNDARY_SCHEMA_VERSION,
)
from di_effect_data.platform.target_topology_boundary import build_post_lts_target_topology_boundary


def test_post_lts_target_topology_boundary_blocks_runtime_activation() -> None:
    payload = build_post_lts_target_topology_boundary(
        python312_epoch={"target_epoch": {"status": "active"}}
    )

    assert payload["schema_version"] == POST_LTS_TARGET_TOPOLOGY_BOUNDARY_SCHEMA_VERSION
    assert payload["boundary_status"] == "defined"
    assert payload["activation_status"] == "blocked"
    assert payload["target_topology_active"] is False
    assert payload["python312_epoch_state"] == "active"
    assert payload["support_claim"] == "target-contract-only"
    assert payload["role_membranes"]["count"] == 5
    assert payload["role_membranes"]["all_have_deletion_tests"] is True
    assert payload["role_membranes"]["all_have_forbidden_ownership"] is True
    assert payload["role_membranes"]["ids"] == [
        "membrane.stream.orca",
        "membrane.data.warehouse.dolphindb",
        "membrane.data.lakehouse.ducklake",
        "membrane.governance.catalog.openmetadata",
        "membrane.compute.local.polars",
    ]
    assert payload["runtime_claims"] == {
        "rust_hot_path_runtime": False,
        "provider_execution": False,
        "provider_persistence": False,
        "network_io": False,
        "target_backend_execution": False,
        "target_backend_mutation": False,
        "rollback_execution": False,
    }
    assert [row["gate"] for row in payload["blockers"]] == [
        "rust-hot-path-runtime-boundary",
        "provider-execution-proof",
        "target-backend-execution-proof",
    ]


def test_the_target_boundary_names_repo_owned_evidence_first() -> None:
    payload = build_post_lts_target_topology_boundary(
        python312_epoch={"target_epoch": {"status": "active"}}
    )

    refs = payload["evidence_refs"]
    assert "packages/di-effect-data/src/di_effect_data/platform/target_architecture.py" in refs
    assert "openspec/specs/data-platform/spec.md" in refs
    assert [ref for ref in refs if not ref.startswith(("packages/", "openspec/", "build/"))] == []


def test_post_lts_target_topology_boundary_blocks_invalid_target_contract() -> None:
    payload = build_post_lts_target_topology_boundary(
        python312_epoch={"target_epoch": {"status": "active"}},
        target=QuantPlatformTargetArchitecture(primary_warehouse="duckdb"),
    )

    assert payload["boundary_status"] == "invalid"
    assert payload["activation_status"] == "blocked"
    assert payload["blockers"][0]["gate"] == "target-contract-validation"
    assert payload["blockers"][0]["issues"] == [
        "DolphinDB must be the primary warehouse",
        "primary system of record must match primary warehouse",
    ]
    assert payload["runtime_claims"]["target_backend_execution"] is False


def test_post_lts_target_topology_boundary_requires_active_python312_epoch() -> None:
    payload = build_post_lts_target_topology_boundary(
        python312_epoch={"target_epoch": {"status": "ready-for-epoch-switch"}}
    )

    assert payload["python312_epoch_state"] == "ready-for-epoch-switch"
    assert payload["activation_gates"][0] == {
        "gate": "python312-epoch-active",
        "status": "blocked",
    }
    assert payload["blockers"][0]["gate"] == "python312-epoch-active"
