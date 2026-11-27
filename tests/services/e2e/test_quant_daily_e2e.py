"""Service test of the quant daily example: the whole pipeline against the stack's MySQL."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

from examples.data_platform.quant._daily_factor_pipeline._e2e.runners import (
    _build_quant_daily_e2e_payload,
)
from tests._allure import attach_csv_rows
from tests._allure import attach_json
from tests._allure import attach_markdown
from tests._allure import epic
from tests._allure import feature
from tests._allure import severity
from tests._allure import step
from tests._allure import story

# ============================================================================
# Tests
# ============================================================================


@epic("data-platform")
@feature("examples")
@story("quant-daily-e2e")
@severity("critical")
@pytest.mark.e2e
@pytest.mark.usefixtures("integration_stack")
def test_quant_daily_e2e_example(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    # The example reads the stack's MySQL from the `DI_EFFECT_IT_MYSQL_*` values the fixture
    # exports. MySQL only here: the DolphinDB variant lives in `tests/services/heavy`.
    monkeypatch.delenv("DI_EFFECT_E2E_USE_DOLPHINDB", raising=False)
    monkeypatch.setenv("DI_EFFECT_E2E_ARTIFACTS_DIR", str(tmp_path))

    with step("run a-share daily e2e pipeline"):
        payload = _build_quant_daily_e2e_payload()
    attach_json("payload", payload)
    attach_markdown("mermaid", payload["mermaid"])
    attach_json("checkpoint", payload["checkpoint"])
    attach_json("watermark", payload["watermark"])
    attach_markdown("as_of_ts", f"as_of_ts={payload['as_of_ts']}")
    if payload.get("quality_snapshot"):
        attach_json("quality_snapshot", payload["quality_snapshot"])
    if payload.get("quality_factor"):
        attach_json("quality_factor", payload["quality_factor"])
    if payload.get("factor_sample"):
        attach_csv_rows("factor_sample", payload["factor_sample"])
    if payload.get("zipper_sample"):
        attach_json("zipper_sample", payload["zipper_sample"])

    assert payload["name"] == "a_share_daily_e2e"
    assert payload["rows_in"] == 6
    assert payload["cdc_events"] == 4
    assert payload["zipper_rows"] == 9
    assert payload["factor_rows"] == 5
    assert payload["quality_snapshot"]["ok"] is True
    assert payload["quality_factor"]["ok"] is True
    assert payload["as_of_ts"].endswith("T16:00:00")
    assert payload["checkpoint"]
    assert payload["watermark"]
    assert payload["sinks_written"]["zipper"] is True
    assert payload["sinks_written"]["factor_csv"] is True
    assert payload["sinks_written"]["checkpoint"] is True
    assert payload["sinks_written"]["watermark"] is True
    assert payload["dolphindb"] == {"enabled": False, "error": None}
