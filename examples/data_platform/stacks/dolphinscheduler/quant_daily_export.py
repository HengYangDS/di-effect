"""DolphinScheduler export of the quant daily scenario.

Responsibility: export a fine-grained DolphinScheduler payload or definition from the compiled
quant daily source to a JSON file.
Usage: ``python -m examples.data_platform.stacks.dolphinscheduler.quant_daily_export
[--trade-date DATE] [--output PATH] [--base-url URL] [--project-code CODE] [--token TOKEN]``;
each option falls back to its ``DI_EFFECT_*`` environment variable.
Boundary: export only; projection compilation stays under the example scenario and publication
is ``quant_daily_register``.
"""

# ============================================================================
# Imports
# ============================================================================

import argparse
from collections.abc import Mapping
from collections.abc import Sequence
from pathlib import Path

from di_effect_stdlib.config.env import get_env
from di_effect_stdlib.config.loaders.formats.json.write import write_json_mapping
from di_effect_stdlib.presentation import emit_frame

# isort: split
from examples.data_platform.quant._daily_factor_pipeline._projections import (
    build_quant_daily_dolphinscheduler_projection_bundle,
)

# ============================================================================
# Types and Constants
# ============================================================================

_REPO_ROOT = Path(__file__).resolve().parents[4]
_DEFAULT_OUTPUT = Path("build/artifacts/examples/dolphinscheduler/quant_daily_payload.json")

# ============================================================================
# Public API
# ============================================================================


def export_quant_daily(
    *,
    trade_date: str,
    output: Path,
    base_url: str | None = None,
    project_code: str | None = None,
    token: str | None = None,
) -> Path:
    """Write the DolphinScheduler payload (with API context) or definition and return its path."""
    bundle = build_quant_daily_dolphinscheduler_projection_bundle(
        checkpoint_path=Path("snapshot_checkpoint.json"),
        trade_date=trade_date,
        base_url=base_url,
        project_code=project_code,
        token=token,
    )
    projection_name = "payload" if bundle.has_projection("payload") else "definition"
    payload = _string_key_mapping(
        bundle.projection(projection_name), label=f"DolphinScheduler {projection_name}"
    )
    output_path = output if output.is_absolute() else (_REPO_ROOT / output).resolve()
    write_json_mapping(output_path, payload, ensure_parent=True)
    return output_path


# ============================================================================
# Private Helpers
# ============================================================================


def _optional_text(value: object) -> str | None:
    """Return a stripped non-empty text or ``None``."""
    text = str(value or "").strip()
    return text or None


def _build_parser() -> argparse.ArgumentParser:
    """Return the argument parser; defaults come from the ``DI_EFFECT_*`` environment."""
    parser = argparse.ArgumentParser(
        prog="python -m examples.data_platform.stacks.dolphinscheduler.quant_daily_export",
        description="Export the DolphinScheduler payload compiled from the quant daily pipeline.",
    )
    parser.add_argument(
        "--trade-date",
        default=str(get_env("DI_EFFECT_E2E_TRADE_DATE", default="2026-01-02")),
        help="Trade date to export (DI_EFFECT_E2E_TRADE_DATE).",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path(str(get_env("DI_EFFECT_DS_EXPORT_PATH", default=str(_DEFAULT_OUTPUT)))),
        help="Output JSON path (DI_EFFECT_DS_EXPORT_PATH).",
    )
    parser.add_argument(
        "--base-url",
        default=_optional_text(get_env("DI_EFFECT_DS_BASE_URL")),
        help="DolphinScheduler base URL (DI_EFFECT_DS_BASE_URL).",
    )
    parser.add_argument(
        "--project-code",
        default=_optional_text(get_env("DI_EFFECT_DS_PROJECT_CODE")),
        help="DolphinScheduler project code (DI_EFFECT_DS_PROJECT_CODE).",
    )
    parser.add_argument(
        "--token",
        default=_optional_text(get_env("DI_EFFECT_DS_TOKEN")),
        help="DolphinScheduler token (DI_EFFECT_DS_TOKEN).",
    )
    return parser


def _string_key_mapping(raw: object, *, label: str) -> Mapping[str, object]:
    """Return the projection as a string-keyed mapping or raise ``TypeError``."""
    if not isinstance(raw, Mapping):
        raise TypeError(f"{label} projection must be a mapping.")
    normalized: dict[str, object] = {}
    for key, value in raw.items():
        if not isinstance(key, str):
            raise TypeError(f"{label} projection keys must be strings.")
        normalized[key] = value
    return normalized


# ============================================================================
# Main
# ============================================================================


def main(argv: Sequence[str] | None = None) -> int:
    """Export the quant daily DolphinScheduler payload and return the process exit code."""
    args = _build_parser().parse_args(argv)
    output_path = export_quant_daily(
        trade_date=args.trade_date,
        output=args.output,
        base_url=_optional_text(args.base_url),
        project_code=_optional_text(args.project_code),
        token=_optional_text(args.token),
    )
    emit_frame("quant_daily_export", "ok", [("output", output_path)])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
