"""E2E runners for the quant daily factor example.

Responsibility: Run end-to-end demo flows and build output payloads.
Usage: Invoked by tests and example entrypoints.
Boundary: Example-only; not part of library APIs.
"""

# ============================================================================
# Imports
# ============================================================================

from examples.quant_scenarios._daily_factor_pipeline._e2e.payload import _build_e2e_payload
from examples.quant_scenarios._daily_factor_pipeline._e2e.runners import (
    _build_quant_daily_e2e_payload,
)
from examples.quant_scenarios._daily_factor_pipeline._e2e.runners import (
    _maybe_run_e2e_dolphindb_factor,
)
from examples.quant_scenarios._daily_factor_pipeline._e2e.runners import _run_quant_daily_cdc_pit
from examples.quant_scenarios._daily_factor_pipeline._e2e.runners import _run_quant_daily_e2e
from examples.quant_scenarios._daily_factor_pipeline._e2e.runners import _run_quant_daily_factor_ddb
from examples.quant_scenarios._daily_factor_pipeline._e2e.scripts import _register_scripts
from examples.quant_scenarios._daily_factor_pipeline._e2e.scripts import _resolve_dos_script_path
from examples.quant_scenarios._daily_factor_pipeline._e2e.state import _E2EPayloadParts
from examples.quant_scenarios._daily_factor_pipeline._e2e.state import _E2ERunState
from examples.quant_scenarios._daily_factor_pipeline._e2e.state import _ensure_pymysql_available
from examples.quant_scenarios._daily_factor_pipeline._e2e.state import _prepare_e2e_state

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    '_E2EPayloadParts',
    '_E2ERunState',
    '_build_e2e_payload',
    '_build_quant_daily_e2e_payload',
    '_ensure_pymysql_available',
    '_maybe_run_e2e_dolphindb_factor',
    '_prepare_e2e_state',
    '_register_scripts',
    '_resolve_dos_script_path',
    '_run_quant_daily_cdc_pit',
    '_run_quant_daily_e2e',
    '_run_quant_daily_factor_ddb',
]
