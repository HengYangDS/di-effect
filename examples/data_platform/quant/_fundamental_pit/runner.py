"""Runner for the fundamental PIT example."""

# ============================================================================
# Imports
# ============================================================================

import shutil
import tempfile
from pathlib import Path

from di_effect_data.artifacts.snapshots.data_map import build_data_map_snapshot
from di_effect_data.io.runtime.execution.pipeline import run_pipeline_with_io
from di_effect_data.ir.execution.emit import emit_pipeline_ir
from di_effect_data.pipeline.plan.render import export_mermaid
from di_effect_governance.catalog.assets import DataAssetRef
from di_effect_governance.catalog.core import Catalog
from di_effect_governance.catalog.core import CatalogEntry
from di_effect_governance.lineage.openlineage import openlineage_dataset
from di_effect_governance.lineage.openlineage import openlineage_namespace
from di_effect_governance.lineage.openlineage import openlineage_run_event
from di_effect_governance.policy.audit import build_audit_event
from examples.data_platform.quant._fundamental_pit.constants import CATALOG_OWNER
from examples.data_platform.quant._fundamental_pit.constants import DB_FILENAME
from examples.data_platform.quant._fundamental_pit.constants import FACTOR_CSV_NAME
from examples.data_platform.quant._fundamental_pit.constants import FACTOR_DDB_NAME
from examples.data_platform.quant._fundamental_pit.constants import ORDERS_CSV_NAME
from examples.data_platform.quant._fundamental_pit.constants import OUTPUT_DIRNAME
from examples.data_platform.quant._fundamental_pit.constants import OWNERSHIP_TEAM
from examples.data_platform.quant._fundamental_pit.constants import PNL_JSON_NAME
from examples.data_platform.quant._fundamental_pit.constants import RUN_ID
from examples.data_platform.quant._fundamental_pit.pipeline import (
    build_a_share_fundamental_pit_spec,
)
from examples.data_platform.quant._fundamental_pit.runtime.io import _build_io_manager
from examples.data_platform.quant._fundamental_pit.runtime.sqlite import _bootstrap_sqlite

# ============================================================================
# Public API
# ============================================================================


def run_a_share_fundamental_pit(
    *,
    base_dir: Path | None = None,
    keep_artifacts: bool = False,
) -> dict[str, object]:
    """Run the fundamental PIT pipeline and return the execution payload."""
    if base_dir is None:
        tmpdir = tempfile.mkdtemp()
        base_dir = Path(tmpdir)
        cleanup = True
    else:
        base_dir = Path(base_dir)
        base_dir.mkdir(parents=True, exist_ok=True)
        cleanup = not keep_artifacts
    try:
        db_path = base_dir / DB_FILENAME
        _bootstrap_sqlite(str(db_path))
        io_manager = _build_io_manager()
        spec = build_a_share_fundamental_pit_spec(base_dir)
        ir_envelope = emit_pipeline_ir(spec)["envelope"]
        result = run_pipeline_with_io(spec, io_manager)
        data_map = build_data_map_snapshot(spec)
        catalog = Catalog()
        price_asset = DataAssetRef(
            name="a_share_prices",
            version="v1",
            owner=CATALOG_OWNER,
            tags=("prices", "daily"),
        )
        factor_asset = DataAssetRef(
            name="a_share_factors",
            version="v1",
            owner=CATALOG_OWNER,
            tags=("factors", "daily"),
        )
        orders_asset = DataAssetRef(
            name="a_share_orders",
            version="v1",
            owner=CATALOG_OWNER,
            tags=("orders",),
        )
        catalog.register(
            CatalogEntry(
                asset=price_asset,
                description="Daily OHLC for A-share universe",
                schema={"name": "a_share_prices", "version": "v1"},
            )
        )
        catalog.register(
            CatalogEntry(
                asset=factor_asset,
                description="PIT-aligned fundamental factors",
                schema={"name": "a_share_factors", "version": "v1"},
            )
        )
        catalog.register(
            CatalogEntry(
                asset=orders_asset,
                description="Orders emitted by low-frequency strategy",
                schema={"name": "a_share_orders", "version": "v1"},
            )
        )
        sinks_dir = base_dir / OUTPUT_DIRNAME
        openlineage_event = openlineage_run_event(
            "COMPLETE",
            run_id=RUN_ID,
            job_name=spec.name,
            inputs=[
                openlineage_dataset(openlineage_namespace("sqlite", str(db_path)), table)
                for table in ("prices", "fundamentals_pit")
            ],
            outputs=[
                openlineage_dataset(openlineage_namespace("file"), str(sinks_dir / name))
                for name in (FACTOR_CSV_NAME, FACTOR_DDB_NAME, ORDERS_CSV_NAME)
            ],
            ir_envelope=ir_envelope,
        )
        audit_event = build_audit_event(
            "publish",
            actor=OWNERSHIP_TEAM,
            asset=factor_asset,
            run_id=RUN_ID,
            ir=ir_envelope,
            metadata={"source": "pipeline"},
        )
        return {
            "name": spec.name,
            "edges": spec.edges,
            "mermaid": export_mermaid(spec),
            "rows_in": len(result.datasets["prices"]),
            "pit_rows": len(result.datasets["fundamentals_pit"]),
            "factor_rows": len(result.datasets["factors"]),
            "signal_rows": len(result.datasets["backtest"]["signals"]),
            "pnl_rows": len(result.datasets["backtest"]["pnl"]),
            "orders_rows": len(result.datasets["orders"]),
            "quality_reports": {
                "prices": result.datasets.get("prices_quality"),
                "factors": result.datasets.get("factors_quality"),
            },
            "data_map": data_map,
            "catalog_entries": [entry.asset.key for entry in catalog.list_entries()],
            "openlineage_event": openlineage_event,
            "audit_event": audit_event,
            "sinks_written": {
                "factor_csv": (sinks_dir / FACTOR_CSV_NAME).exists(),
                "factor_ddb": (sinks_dir / FACTOR_DDB_NAME).exists(),
                "orders_csv": (sinks_dir / ORDERS_CSV_NAME).exists(),
                "pnl_json": (sinks_dir / PNL_JSON_NAME).exists(),
            },
            "artifacts_dir": str(base_dir),
        }
    finally:
        if cleanup:
            shutil.rmtree(str(base_dir), ignore_errors=True)


def build_a_share_fundamental_payload() -> dict[str, object]:
    """Build the demo payload for the fundamental PIT example."""
    return run_a_share_fundamental_pit()
