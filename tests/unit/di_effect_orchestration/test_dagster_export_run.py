"""Run one compiled export pipeline on the real Dagster engine."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_data.pipeline.dsl.steps import pipeline
from di_effect_data.pipeline.dsl.steps import step
from di_effect_orchestration.platforms.dagster import build_dagster_projection_bundle
from di_effect_orchestration.platforms.kubernetes import build_pod_manifest
from di_effect_orchestration.runtime.compilation import compile_orchestration_source
from di_effect_orchestration.runtime.ir import plan_backfill

# ============================================================================
# Constants
# ============================================================================

_ROWS = ("2026-01-02,10.5", "2026-01-02,11.0")


# ============================================================================
# Tests
# ============================================================================


def test_one_export_pipeline_runs_on_dagster_with_a_partition_pod_and_budget(
    tmp_path: Path,
) -> None:
    target_dir = str(tmp_path / "export")
    Path(target_dir).mkdir()

    def _build(out_dir: str) -> object:
        @step(
            name="export_partition",
            outputs=("part_file",),
            metadata={
                "resource.cpu": 2.0,
                "resource.memory_mb": 1024,
                "resource.queue": "daily",
                "resource.service_account": "daily-batch",
                "quality.checks": ["row_count"],
            },
        )
        def _export(target_dir: str = out_dir) -> str:
            path = Path(target_dir) / "bars-2026-01-02.csv"
            path.write_text("\n".join(_ROWS) + "\n", encoding="utf-8")
            return str(path)

        @step(name="count_rows", inputs=("part_file",), outputs=("rows",))
        def _count(part_file: str) -> int:
            return len(Path(part_file).read_text(encoding="utf-8").splitlines())

        return (
            pipeline(
                "bars_export",
                metadata={
                    "audit.sink": "openlineage",
                    "dataset.id": "ds://lake/curated/bars",
                    "partition.key": "dt",
                    "backfill.budget_core_hours": 6.0,
                    "backfill.max_runs": 2,
                    "backfill.window": "2026-01-01/2026-01-31",
                },
            )
            .steps(_export, _count)
            .build()
        )

    source = compile_orchestration_source(_build(target_dir), None, strict=False)
    job = build_dagster_projection_bundle(source, include_job=True).projection("job")
    result = job.execute_in_process()
    assert result.success
    exported = tmp_path / "export" / "bars-2026-01-02.csv"
    assert exported.read_text(encoding="utf-8").splitlines() == list(_ROWS)

    task = source.plan.task("export_partition")
    assert task.resource is not None
    pod = build_pod_manifest(
        task.resource,
        name="bars-export-2026-01-02",
        image="example/lake-engine:1",
        engine_memory_mb=task.resource.memory_mb,
    )
    assert pod["spec"]["serviceAccountName"] == "daily-batch"
    assert pod["spec"]["containers"][0]["resources"]["limits"] == {
        "cpu": "2",
        "memory": "1024Mi",
    }
    backfill = source.plan.backfill
    assert backfill is not None
    assert backfill.max_runs == 2
    assert backfill.budget_core_hours == 6.0
    planned = plan_backfill(
        ["2026-01-01", "2026-01-02", "2026-01-03"],
        resource=task.resource,
        estimate_hours=1.0,
        backfill=backfill,
    )
    assert planned.selected == ("2026-01-01", "2026-01-02", "2026-01-03")
    assert planned.core_hours == 6.0
