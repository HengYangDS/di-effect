"""Prefect quant-daily flow projection and run command.

Responsibility: expose the quant-daily Prefect deployment/flow and registration payload.
Usage: invoke through `di-effect tools prefect quant-daily run` or `di-effect tools prefect quant-daily deploy`.
Boundary: Prefect quant-daily projection only; stack lifecycle stays under `di-effect tools stacks`.
"""

# ============================================================================
# Imports
# ============================================================================

import sys
from collections.abc import Callable
from collections.abc import Mapping
from collections.abc import Sequence
from pathlib import Path
from typing import cast

from di_effect_orchestration.platforms.prefect import build_prefect_deployment_registration_payload
from di_effect_orchestration.runtime.providers.dependencies import provider_available
from di_effect_orchestration.runtime.providers.registry import PROVIDER_PREFECT
from di_effect_tooling.cli.runtime_support.parsing.arguments import parse_compact_cli_args
from di_effect_tooling.cli.runtime_support.parsing.no_arguments import parse_no_argument_cli_args
from di_effect_tooling.repo.runtime.artifacts.writing.json_mapping import write_json_mapping_output
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.entrypoints.bootstrap import bootstrap_repo_paths
from examples.data_platform.quant._daily_factor_pipeline._projections import (
    build_quant_daily_prefect_projection_bundle,
)

# ============================================================================
# Bootstrap
# ============================================================================

_REPO_ROOT = bootstrap_repo_paths()

# ============================================================================
# Types and Constants
# ============================================================================

_PREFECT_AVAILABLE = provider_available(PROVIDER_PREFECT)
_prefect_projections = build_quant_daily_prefect_projection_bundle(
    checkpoint_path=Path('snapshot_checkpoint.json'),
    trade_date='2026-01-02',
    include_flow=_PREFECT_AVAILABLE,
)
quant_daily_deployment = cast('Mapping[str, object]', _prefect_projections.projection('deployment'))
quant_daily_deployment_registration = build_prefect_deployment_registration_payload(
    quant_daily_deployment
)
_PREFECT_FLOW = _prefect_projections.projection('flow') if _PREFECT_AVAILABLE else None

# ============================================================================
# Public API
# ============================================================================


def quant_daily_flow() -> object:
    """Run the package-owned Prefect flow projection."""
    _require_prefect()
    return cast('Callable[[], object]', _PREFECT_FLOW)()


def deploy_main(
    argv: Sequence[str] | None = None,
    *,
    command_name: str = build_command_plane_tool_text('tools.prefect.quant-daily.deploy'),
) -> int:
    """Write the Prefect deployment registration payload for the quant-daily flow."""
    parsed = parse_compact_cli_args(
        sys.argv[1:] if argv is None else argv,
        value_options={'--output': 'output'},
        defaults={'output': 'var/artifacts/prefect/quant_daily_deployment_registration.json'},
        missing_value_message='--output requires a path',
        unsupported_option_message='Unsupported argument(s): {option}',
        unexpected_argument_message='Unsupported argument(s): {argument}',
    )
    if parsed.help_requested:
        sys.stdout.write(
            f'Usage: {command_name} [--output PATH]\n\n'
            'Write the Prefect deployment registration payload compiled from the quant daily pipeline spec.\n'
        )
        return 0
    if parsed.error:
        sys.stderr.write(parsed.error + '\n')
        return 2
    output_path = write_json_mapping_output(
        _REPO_ROOT,
        Path(str(parsed.values['output'])),
        quant_daily_deployment_registration,
        ensure_parent=True,
    )
    sys.stdout.write(f'Prefect deployment registration payload: {output_path}\n')
    return 0


# ============================================================================
# Private Helpers
# ============================================================================


def _require_prefect() -> None:
    if not provider_available(PROVIDER_PREFECT) or _PREFECT_FLOW is None:
        raise RuntimeError('prefect package is required')


# ============================================================================
# Main
# ============================================================================


def main(
    argv: Sequence[str] | None = None,
    *,
    command_name: str = build_command_plane_tool_text('tools.prefect.quant-daily.run'),
) -> int:
    """CLI entrypoint."""
    parsed = parse_no_argument_cli_args(sys.argv[1:] if argv is None else argv)
    if parsed.help_requested:
        sys.stdout.write(
            f'Usage: {command_name}\n\n'
            'Run the Prefect flow compiled from the quant daily pipeline spec.\n'
        )
        return 0
    if parsed.error:
        sys.stderr.write(parsed.error + '\n')
        return 2
    try:
        quant_daily_flow()
    except RuntimeError as exc:
        sys.stderr.write(str(exc) + '\n')
        return 1
    return 0
