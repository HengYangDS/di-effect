"""Prefect flow and deployment registration for the quant daily scenario.

Responsibility: expose the quant daily Prefect deployment projection, its registration payload,
and the package-owned flow projection; run the flow or write the registration payload.
Usage: ``python -m examples.data_platform.stacks.prefect.quant_daily_flow run`` runs the flow
(needs the Prefect SDK); ``... deploy [--output PATH]`` writes the deployment registration payload.
The repository root must be on ``sys.path``.
Boundary: projection lookup and the two operations only; the scenario and its compilation stay
under ``examples/``.
"""

# ============================================================================
# Imports
# ============================================================================

import argparse
from collections.abc import Callable
from collections.abc import Mapping
from collections.abc import Sequence
from pathlib import Path
from typing import cast

from di_effect_orchestration.platforms.prefect import build_prefect_deployment_registration_payload
from di_effect_orchestration.runtime.providers.dependencies import provider_available
from di_effect_orchestration.runtime.providers.registry import PROVIDER_PREFECT
from di_effect_stdlib.config.loaders.formats.json.write import write_json_mapping
from di_effect_stdlib.logging.diagnostics import configure_diagnostics
from di_effect_stdlib.logging.diagnostics import diagnostic_logger
from di_effect_stdlib.presentation import emit_frame

# isort: split
from examples.data_platform.quant._daily_factor_pipeline._projections import (
    build_quant_daily_prefect_projection_bundle,
)

# ============================================================================
# Types and Constants
# ============================================================================

_REPO_ROOT = Path(__file__).resolve().parents[4]
_DEFAULT_OUTPUT = Path("build/artifacts/examples/prefect/quant_daily_deployment_registration.json")
_LOGGER = diagnostic_logger(__name__)
_PREFECT_AVAILABLE = provider_available(PROVIDER_PREFECT)
_prefect_projections = build_quant_daily_prefect_projection_bundle(
    checkpoint_path=Path("snapshot_checkpoint.json"),
    trade_date="2026-01-02",
    include_flow=_PREFECT_AVAILABLE,
)
quant_daily_deployment = cast("Mapping[str, object]", _prefect_projections.projection("deployment"))
quant_daily_deployment_registration = build_prefect_deployment_registration_payload(
    quant_daily_deployment
)
_PREFECT_FLOW = _prefect_projections.projection("flow") if _PREFECT_AVAILABLE else None

# ============================================================================
# Public API
# ============================================================================


def quant_daily_flow() -> object:
    """Run the package-owned Prefect flow projection."""
    if not _PREFECT_AVAILABLE or _PREFECT_FLOW is None:
        raise RuntimeError("prefect package is required")
    return cast("Callable[[], object]", _PREFECT_FLOW)()


def write_deployment_registration(output: Path) -> Path:
    """Write the deployment registration payload and return its absolute path."""
    output_path = output if output.is_absolute() else (_REPO_ROOT / output).resolve()
    write_json_mapping(output_path, quant_daily_deployment_registration, ensure_parent=True)
    return output_path


# ============================================================================
# Private Helpers
# ============================================================================


def _build_parser() -> argparse.ArgumentParser:
    """Return the argument parser with the ``run`` and ``deploy`` operations."""
    parser = argparse.ArgumentParser(
        prog="python -m examples.data_platform.stacks.prefect.quant_daily_flow",
        description="Run or register the Prefect flow compiled from the quant daily pipeline spec.",
    )
    operations = parser.add_subparsers(dest="operation", required=True)
    operations.add_parser("run", help="Run the Prefect flow (needs the Prefect SDK).")
    deploy = operations.add_parser("deploy", help="Write the deployment registration payload.")
    deploy.add_argument(
        "--output",
        type=Path,
        default=_DEFAULT_OUTPUT,
        help=f"Output JSON path (default: {_DEFAULT_OUTPUT.as_posix()}).",
    )
    return parser


# ============================================================================
# Main
# ============================================================================


def main(argv: Sequence[str] | None = None) -> int:
    """Run the selected operation and return the process exit code."""
    args = _build_parser().parse_args(argv)
    configure_diagnostics()
    if args.operation == "deploy":
        output_path = write_deployment_registration(args.output)
        emit_frame("quant_daily_flow deploy", "ok", [("output", output_path)])
        return 0
    try:
        quant_daily_flow()
    except RuntimeError:
        _LOGGER.exception(
            "quant_daily_flow run failed", extra={"fields": {"command": "quant_daily_flow run"}}
        )
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
