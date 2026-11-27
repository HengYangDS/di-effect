"""Runtime and environment helpers for the quant daily factor example.

Responsibility: Env loading, timestamps, and Airflow context resolution.
Usage: Imported by example modules.
Boundary: Example-only; not part of library APIs.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from collections.abc import Mapping
from collections.abc import Sequence
from contextlib import suppress
from datetime import UTC
from datetime import datetime
from datetime import timedelta
from pathlib import Path

from di_effect_data.runtime.context import RunContext
from di_effect_orchestration.platforms.xcom import safe_path_component
from di_effect_stdlib.config.env import get_env
from di_effect_stdlib.config.loaders.formats.dotenv import load_env_file_fallback
from examples.data_platform._runtime._run_context import build_run_context
from examples.data_platform._runtime._runtime_environment import resolve_e2e_artifacts_dir
from examples.data_platform.quant._daily_factor_pipeline.constants import ENV_FALLBACK_FILE

# ============================================================================
# Private Helpers
# ============================================================================

# Environment Helpers


def _load_env_file(path: Path) -> bool:
    """Load env file."""
    if not path.is_file():
        return False
    values = load_env_file_fallback(str(path))
    if not values:
        return False
    loaded = False
    for key, value in values.items():
        if not key or key in os.environ:
            continue
        if value is None:
            continue
        os.environ[key] = value
        loaded = True
    return loaded


def _ensure_integration_env(keys: Sequence[str]) -> None:
    """Ensure integration env: the calling environment first, then the stack's env file."""
    if all(get_env(key, default=None) for key in keys):
        return
    _load_env_file(ENV_FALLBACK_FILE)
    missing = [key for key in keys if not get_env(key, default=None)]
    if missing:
        raise RuntimeError(f"Missing required env: {', '.join(missing)}")


def _resolve_artifacts_dir(trade_date: str) -> tuple[Path, bool]:
    """Resolve artifacts dir."""
    return resolve_e2e_artifacts_dir(trade_date, keep_default=False)


# Time Helpers


def _trade_date(base: datetime, days: int = 0) -> str:
    """Return trade date."""
    return (base + timedelta(days=days)).strftime("%Y-%m-%d")


def _ts_for(trade_date: str, minutes: int) -> str:
    """Return timestamp for."""
    return f"{trade_date}T16:{minutes:02d}:00"


def _daily_run_context(trade_date: str, *, run_id: str) -> RunContext:
    """Return the run context of one daily run, as of the 16:00 close of its trade date."""
    return build_run_context(
        trade_date=_ts_for(trade_date, 0),
        run_id=run_id,
        frequency="1d",
        universe_id="CSI300",
        calendar_id="SSE",
        symbology_id="INTERNAL_V1",
    )


# Airflow Helpers


def _resolve_airflow_trade_date(default: str | None = None) -> str:
    """Resolve airflow trade date."""
    override = get_env("DI_EFFECT_E2E_TRADE_DATE")
    if override:
        return override.strip()[:10]
    for key in ("AIRFLOW_CTX_LOGICAL_DATE", "AIRFLOW_CTX_EXECUTION_DATE", "AIRFLOW_CTX_DS"):
        raw = get_env(key)
        if raw:
            return raw.strip()[:10]
    if default:
        return default
    return _trade_date(datetime(2026, 1, 2, tzinfo=UTC))


def _resolve_airflow_run_id(context: Mapping[str, object]) -> str:
    """Resolve airflow run ID."""
    for key in ("AIRFLOW_CTX_DAG_RUN_ID",):
        raw = get_env(key)
        if raw:
            return safe_path_component(raw)
    run_id = context.get("run_id")
    if run_id:
        return safe_path_component(str(run_id))
    dag_run = context.get("dag_run")
    if dag_run is not None:
        run_id = getattr(dag_run, "run_id", None)
        if run_id:
            return safe_path_component(str(run_id))
    return "unknown_run"


def _resolve_airflow_try_number(context: Mapping[str, object]) -> int:
    """Resolve airflow try number."""
    raw = get_env("AIRFLOW_CTX_TRY_NUMBER")
    if raw:
        with suppress(ValueError):
            value = int(raw)
            if value > 0:
                return value
    ti = context.get("ti")
    if ti is not None:
        value = getattr(ti, "try_number", None)
        if isinstance(value, int) and value > 0:
            return value
    return 1
