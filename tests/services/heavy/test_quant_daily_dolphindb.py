"""Service test of the quant daily example with DolphinDB as its sink (profile ``heavy``)."""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from pathlib import Path

import pytest

from di_effect_adapters.database.dolphindb.sessions.factory import create_dolphindb_session
from examples.data_platform.quant._daily_factor_pipeline._e2e.runners import (
    _build_quant_daily_e2e_payload,
)
from examples.data_platform.quant._daily_factor_pipeline.artifacts.snapshot import _build_symbols

# ============================================================================
# Private Helpers
# ============================================================================


def _read_dolphindb(env: Mapping[str, str], script: str) -> list[dict[str, object]]:
    """Run one query on the stack's DolphinDB and return its rows."""
    session = create_dolphindb_session(
        f"127.0.0.1:{env['DI_EFFECT_IT_DOLPHINDB_PORT']}",
        user=env["DI_EFFECT_IT_DOLPHINDB_USER"],
        password=env["DI_EFFECT_IT_DOLPHINDB_PASSWORD"],
    )
    try:
        return session.run(script).to_dict("records")
    finally:
        session.close()


# ============================================================================
# Tests
# ============================================================================


@pytest.mark.e2e
def test_quant_daily_e2e_example_with_dolphindb(
    integration_stack: Mapping[str, str], monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("DI_EFFECT_E2E_USE_DOLPHINDB", "1")
    monkeypatch.setenv(
        "DI_EFFECT_IT_DOLPHINDB_URL",
        f"127.0.0.1:{integration_stack['DI_EFFECT_IT_DOLPHINDB_PORT']}",
    )
    monkeypatch.setenv("DI_EFFECT_E2E_ARTIFACTS_DIR", str(tmp_path))

    payload = _build_quant_daily_e2e_payload()

    assert payload["dolphindb"] == {"enabled": True, "error": None}
    assert payload["rows_in"] == 6
    assert payload["zipper_rows"] == 9
    assert payload["factor_rows"] == 5
    assert payload["sinks_written"]["zipper"] is True
    assert payload["sinks_written"]["factor_csv"] is True

    # What the server holds: the whole zipper history, and one factor row for each symbol of
    # the first snapshot. The symbol inserted after the 16:00 as-of has no factor.
    zipper = _read_dolphindb(
        integration_stack,
        'select count(*) as n from loadTable("dfs://ods", "a_share_daily_zipper")',
    )
    factor = _read_dolphindb(
        integration_stack,
        'select symbol from loadTable("dfs://factor", "a_share_factor_daily") order by symbol',
    )
    assert zipper == [{"n": 9}]
    assert [row["symbol"] for row in factor] == sorted(_build_symbols())
