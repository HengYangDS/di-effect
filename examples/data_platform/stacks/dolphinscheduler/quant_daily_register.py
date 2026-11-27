"""DolphinScheduler registration of the quant daily scenario.

Responsibility: publish the compiled quant daily definition as a DolphinScheduler process
definition through the REST control client.
Usage: ``python -m examples.data_platform.stacks.dolphinscheduler.quant_daily_register`` with
``DOLPHINSCHEDULER_BASE_URL``, ``DOLPHINSCHEDULER_USER`` and ``DOLPHINSCHEDULER_PASSWORD`` set;
``DOLPHINSCHEDULER_PROJECT``, ``DOLPHINSCHEDULER_PROJECT_DESC``, ``DOLPHINSCHEDULER_AUTO_START`` and
``DI_EFFECT_E2E_TRADE_DATE`` are optional.
Boundary: registration only; projection compilation stays under the example scenario and the
HTTP client is ``di_effect_orchestration.platforms.dolphinscheduler_control``.
"""

# ============================================================================
# Imports
# ============================================================================

import argparse
import json
import sys
from collections.abc import Mapping
from collections.abc import Sequence
from pathlib import Path
from typing import cast

from di_effect_orchestration.platforms.dolphinscheduler_control import DolphinSchedulerControlClient
from di_effect_stdlib.config.env import get_env
from di_effect_stdlib.config.env import get_env_bool
from di_effect_stdlib.config.env import require_env

# isort: split
from examples.data_platform.quant._daily_factor_pipeline._projections import (
    build_quant_daily_dolphinscheduler_projection_bundle,
)

# ============================================================================
# Public API
# ============================================================================


def register_quant_daily(
    *,
    base_url: str,
    username: str,
    password: str,
    project_name: str,
    project_description: str,
    trade_date: str,
    auto_start: bool,
) -> dict[str, object]:
    """Register the quant daily definition and return the control client's summary."""
    bundle = build_quant_daily_dolphinscheduler_projection_bundle(
        checkpoint_path=Path("snapshot_checkpoint.json"),
        trade_date=trade_date,
    )
    definition = cast("Mapping[str, object]", bundle.projection("definition"))
    return DolphinSchedulerControlClient(
        base_url=base_url,
        username=username,
        password=password,
    ).register_definition(
        project_name=project_name,
        project_description=project_description,
        definition=definition,
        process_name=bundle.source.plan.name,
        auto_start=auto_start,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _build_parser() -> argparse.ArgumentParser:
    """Return the argument parser; the connection comes from the environment."""
    return argparse.ArgumentParser(
        prog="python -m examples.data_platform.stacks.dolphinscheduler.quant_daily_register",
        description=(
            "Register the quant daily pipeline as a DolphinScheduler process definition. "
            "Reads DOLPHINSCHEDULER_BASE_URL, DOLPHINSCHEDULER_USER, DOLPHINSCHEDULER_PASSWORD, "
            "DOLPHINSCHEDULER_PROJECT, DOLPHINSCHEDULER_PROJECT_DESC, DOLPHINSCHEDULER_AUTO_START "
            "and DI_EFFECT_E2E_TRADE_DATE."
        ),
    )


# ============================================================================
# Main
# ============================================================================


def main(argv: Sequence[str] | None = None) -> int:
    """Register the quant daily workflow in DolphinScheduler and return the exit code."""
    _build_parser().parse_args(argv)
    try:
        summary = register_quant_daily(
            base_url=str(require_env("DOLPHINSCHEDULER_BASE_URL")).rstrip("/"),
            username=str(require_env("DOLPHINSCHEDULER_USER")),
            password=str(require_env("DOLPHINSCHEDULER_PASSWORD")),
            project_name=str(get_env("DOLPHINSCHEDULER_PROJECT", default="di_effect_demo")),
            project_description=str(
                get_env("DOLPHINSCHEDULER_PROJECT_DESC", default="di-effect demo")
            ),
            trade_date=str(get_env("DI_EFFECT_E2E_TRADE_DATE", default="2026-01-02")),
            auto_start=get_env_bool("DOLPHINSCHEDULER_AUTO_START", default=True),
        )
    except RuntimeError as exc:
        sys.stderr.write(f"{exc}\n")
        return 2
    sys.stdout.write(f"DolphinScheduler definition ready: {json.dumps(summary, sort_keys=True)}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
