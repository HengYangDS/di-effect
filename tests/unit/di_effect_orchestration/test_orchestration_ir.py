"""Tests for the orchestration IR declarations."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_data.io.storage.lakehouse.run_manifest import Cut as LakeCut
from di_effect_data.pipeline.dsl.steps import pipeline
from di_effect_data.pipeline.dsl.steps import step
from di_effect_orchestration.runtime.compilation import compile_orchestration_source
from di_effect_orchestration.runtime.ir import AssetDecl
from di_effect_orchestration.runtime.ir import Backfill
from di_effect_orchestration.runtime.ir import BackfillPlan
from di_effect_orchestration.runtime.ir import Check
from di_effect_orchestration.runtime.ir import Cut
from di_effect_orchestration.runtime.ir import LatePolicy
from di_effect_orchestration.runtime.ir import Resource
from di_effect_orchestration.runtime.ir import plan_backfill

# ============================================================================
# Helpers
# ============================================================================


@step(
    outputs=("bars",),
    metadata={
        "resource.cpu": 2.0,
        "resource.memory_mb": 1024,
        "resource.queue": "daily",
        "resource.priority": "normal",
        "resource.service_account": "daily-batch",
        "quality.checks": ["row_count", "schema"],
    },
)
def export_bars() -> int:
    return 1


@step(
    inputs=("bars",),
    outputs=("report",),
    metadata={"quality.checks": ["freshness"], "quality.severity": "warn"},
)
def report(bars: int) -> int:
    return bars


# ============================================================================
# Tests
# ============================================================================


def test_resource_reads_metadata_and_projects_cpu_memory_queue_priority_identity() -> None:
    resource = Resource.from_metadata(
        {
            "resource.cpu": 1.5,
            "resource.memory_mb": 512,
            "resource.queue": "backfill",
            "resource.priority": "high",
            "resource.service_account": "backfill-batch",
        }
    )
    assert resource == Resource(
        cpu=1.5,
        memory_mb=512,
        queue="backfill",
        priority="high",
        service_account="backfill-batch",
    )
    assert resource.to_payload() == {
        "cpu": 1.5,
        "memory_mb": 512,
        "queue": "backfill",
        "priority": "high",
        "service_account": "backfill-batch",
    }
    assert Resource.from_metadata({"resource.queue": "etl"}) is None
    assert Resource.from_metadata({"resource.cpu": 2.0, "resource.memory_mb": 256}).queue == "daily"


def test_resource_refuses_invalid_values() -> None:
    for kwargs in (
        {"cpu": 0, "memory_mb": 512},
        {"cpu": -1.0, "memory_mb": 512},
        {"cpu": True, "memory_mb": 512},
        {"cpu": 1.0, "memory_mb": 0},
        {"cpu": 1.0, "memory_mb": 512, "queue": "bad queue"},
        {"cpu": 1.0, "memory_mb": 512, "service_account": "Bad_Name"},
        {"cpu": 1.0, "memory_mb": 512, "service_account": "a" * 254},
        {"cpu": 1.0, "memory_mb": 512, "priority": "not valid"},
    ):
        with pytest.raises((ValueError, TypeError)):
            Resource(**kwargs)


def test_late_policy_defaults_to_reprocess_and_quarantine_requires_a_window() -> None:
    assert LatePolicy.from_metadata({}) == LatePolicy(policy="reprocess", window=None)
    quarantine = LatePolicy.from_metadata(
        {"backfill.late_policy": " Quarantine ", "backfill.late_window": "PT24H"}
    )
    assert quarantine == LatePolicy(policy="quarantine", window="PT24H")
    assert quarantine.to_payload() == {"policy": "quarantine", "window": "PT24H"}
    with pytest.raises(ValueError, match="window"):
        LatePolicy(policy="quarantine")
    with pytest.raises(ValueError, match="late policy"):
        LatePolicy(policy="drop_it")


def test_check_declaration_validates_class_timeout_and_blocking() -> None:
    check = Check(
        id="compare_bars",
        target="curated.bars",
        check_class="compare",
        blocking=False,
        timeout_s=60,
        result_table="lake_checks.result",
    )
    assert check.to_payload() == {
        "id": "compare_bars",
        "target": "curated.bars",
        "check_class": "compare",
        "blocking": False,
        "timeout_s": 60,
        "result_table": "lake_checks.result",
    }
    with pytest.raises(ValueError):
        Check(id="x", target="t", check_class="unknown")
    with pytest.raises(ValueError):
        Check(id="x", target="t", check_class="dqc", timeout_s=0)
    with pytest.raises(ValueError):
        Check(id="bad id", target="t", check_class="dqc")


def test_quality_metadata_declares_blocking_dqc_checks() -> None:
    blocking = Check.from_quality_metadata(
        {"quality.checks": ["row_count", "schema"], "quality.severity": "fail"},
        target="export_bars",
    )
    assert [item.id for item in blocking] == ["row_count", "schema"]
    assert all(item.check_class == "dqc" and item.blocking for item in blocking)
    assert all(item.target == "export_bars" for item in blocking)
    warn = Check.from_quality_metadata(
        {"quality.checks": ["freshness"], "quality.severity": "warn"},
        target="report",
    )
    assert warn[0].blocking is False
    assert Check.from_quality_metadata({}, target="x") == ()
    with pytest.raises(ValueError, match="repeat"):
        Check.from_quality_metadata({"quality.checks": ["row_count", "row_count"]}, target="x")


def test_asset_declaration_validates_identity_and_reads_metadata() -> None:
    asset = AssetDecl(
        dataset_id="ds://lake/curated/bars",
        partitions=("dt",),
        contract_version="1.0",
        expected_arrival="00:30Z",
        owner="data-platform",
        classification="internal",
        retention_days=365,
    )
    assert asset.to_payload() == {
        "dataset_id": "ds://lake/curated/bars",
        "partitions": ("dt",),
        "contract_version": "1.0",
        "expected_arrival": "00:30Z",
        "owner": "data-platform",
        "classification": "internal",
        "retention_days": 365,
    }
    assert AssetDecl.from_metadata({"partition.key": "dt"}) is None
    from_metadata = AssetDecl.from_metadata(
        {
            "dataset.id": "ds://lake/curated/bars",
            "partition.key": "dt",
            "dataset.contract_version": "2.1.0",
            "dataset.expected_arrival": "00:30Z",
            "dataset.owner": "data-platform",
            "dataset.classification": "internal",
            "lifecycle.retention_days": 90,
        }
    )
    assert from_metadata is not None
    assert from_metadata.partitions == ("dt",)
    assert from_metadata.contract_version == "2.1.0"
    assert from_metadata.expected_arrival == "00:30Z"
    assert from_metadata.retention_days == 90
    blank = AssetDecl.from_metadata(
        {
            "dataset.id": "ds://lake/curated/bars",
            "dataset.contract_version": "",
            "dataset.owner": " ",
        }
    )
    assert blank is not None
    assert blank.contract_version is None
    assert blank.owner is None
    with pytest.raises(ValueError):
        AssetDecl(dataset_id="bars")
    with pytest.raises(ValueError):
        AssetDecl(dataset_id="ds://lake/bars", retention_days=0)
    with pytest.raises(TypeError):
        AssetDecl(dataset_id="ds://lake/bars", partitions="dt")


def test_backfill_reads_budget_and_concurrency_from_metadata() -> None:
    assert Backfill.from_metadata({"backfill.max_runs": 2}) is None
    backfill = Backfill.from_metadata({"backfill.budget_core_hours": 8.0, "backfill.max_runs": 2})
    assert backfill == Backfill(budget_core_hours=8.0, max_runs=2, order="oldest_first")
    newest = Backfill.from_metadata(
        {"backfill.budget_core_hours": 8.0, "backfill.order": "newest_first"}
    )
    assert newest == Backfill(budget_core_hours=8.0, order="newest_first")
    with pytest.raises(ValueError):
        Backfill(budget_core_hours=0)
    with pytest.raises(ValueError):
        Backfill(budget_core_hours=8, max_runs=0)
    with pytest.raises(ValueError):
        Backfill(budget_core_hours=8, order="random")


def test_plan_backfill_stays_in_budget_and_defers_the_rest() -> None:
    resource = Resource(cpu=2.0, memory_mb=1024)
    backfill = Backfill(budget_core_hours=5.0, max_runs=2)
    plan = plan_backfill(
        ["2026-01-01", "2026-01-02", "2026-01-03"],
        resource=resource,
        estimate_hours=1.0,
        backfill=backfill,
    )
    assert plan == BackfillPlan(
        selected=("2026-01-01", "2026-01-02"),
        deferred=("2026-01-03",),
        core_hours=4.0,
    )
    assert plan.core_hours <= backfill.budget_core_hours
    newest = plan_backfill(
        ["2026-01-01", "2026-01-02", "2026-01-03"],
        resource=Resource(cpu=1.0, memory_mb=512),
        estimate_hours=2.0,
        backfill=Backfill(budget_core_hours=4.0, order="newest_first"),
    )
    assert newest.selected == ("2026-01-03", "2026-01-02")
    assert newest.deferred == ("2026-01-01",)
    assert newest.core_hours == 4.0
    exact = plan_backfill(
        ["a", "b", "c"],
        resource=Resource(cpu=0.1, memory_mb=512),
        estimate_hours=1.0,
        backfill=Backfill(budget_core_hours=0.3),
    )
    assert exact.selected == ("a", "b", "c")
    assert exact.deferred == ()


def test_plan_backfill_refuses_bad_input_and_never_overspends() -> None:
    with pytest.raises(ValueError):
        plan_backfill(
            ["a"],
            resource=Resource(cpu=2.0, memory_mb=1024),
            estimate_hours=0,
            backfill=Backfill(budget_core_hours=5),
        )
    with pytest.raises(ValueError):
        plan_backfill(
            ["a", "a"],
            resource=Resource(cpu=1.0, memory_mb=1024),
            estimate_hours=1,
            backfill=Backfill(budget_core_hours=5),
        )
    with pytest.raises(ValueError):
        plan_backfill(
            [1, "1"],
            resource=Resource(cpu=1.0, memory_mb=1024),
            estimate_hours=1,
            backfill=Backfill(budget_core_hours=5),
        )
    oversize = plan_backfill(
        ["a"],
        resource=Resource(cpu=4.0, memory_mb=1024),
        estimate_hours=2.0,
        backfill=Backfill(budget_core_hours=5.0),
    )
    assert oversize.selected == ()
    assert oversize.deferred == ("a",)
    assert oversize.core_hours == 0.0


def test_cut_is_the_lake_manifest_cut() -> None:
    assert Cut is LakeCut


def test_compilation_carries_the_declarations_and_payload() -> None:
    spec = (
        pipeline(
            "bars_export",
            metadata={
                "audit.sink": "openlineage",
                "dataset.id": "ds://lake/curated/bars",
                "partition.key": "dt",
                "dataset.contract_version": "2.1.0",
                "dataset.owner": "data-platform",
                "backfill.budget_core_hours": 6.0,
                "backfill.max_runs": 2,
                "backfill.window": "2026-01-01/2026-01-31",
                "backfill.late_policy": "quarantine",
                "backfill.late_window": "PT24H",
            },
        )
        .steps(export_bars, report)
        .build()
    )
    source = compile_orchestration_source(spec, None, strict=True)
    plan = source.plan
    assert plan.assets == (
        AssetDecl(
            dataset_id="ds://lake/curated/bars",
            partitions=("dt",),
            contract_version="2.1.0",
            owner="data-platform",
        ),
    )
    assert plan.backfill == Backfill(budget_core_hours=6.0, max_runs=2)
    export_task = plan.task("export_bars")
    assert export_task.resource == Resource(
        cpu=2.0,
        memory_mb=1024,
        queue="daily",
        priority="normal",
        service_account="daily-batch",
    )
    assert export_task.late_policy == LatePolicy(policy="quarantine", window="PT24H")
    assert [check.id for check in export_task.checks] == ["row_count", "schema"]
    assert plan.task("report").checks[0].blocking is False
    payload = plan.to_payload()
    assert payload["backfill"] == {
        "budget_core_hours": 6.0,
        "max_runs": 2,
        "order": "oldest_first",
    }
    assert payload["assets"][0]["dataset_id"] == "ds://lake/curated/bars"
    assert payload["tasks"][0]["resource"]["service_account"] == "daily-batch"
    assert payload["tasks"][0]["late_policy"] == {"policy": "quarantine", "window": "PT24H"}
    assert payload["tasks"][0]["checks"][0]["check_class"] == "dqc"
