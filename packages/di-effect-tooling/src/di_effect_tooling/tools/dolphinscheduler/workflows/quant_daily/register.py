"""DolphinScheduler quant-daily registration command.

Responsibility: register the quant-daily compiled projection as a DolphinScheduler process.
Usage: invoke through `di-effect tools dolphinscheduler quant-daily register`.
Boundary: registration command only; projection compilation remains under the example scenario.
"""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import cast

from di_effect_orchestration.platforms.dolphinscheduler_control import DolphinSchedulerControlClient
from di_effect_stdlib.config.env import get_env
from di_effect_stdlib.config.env import get_env_bool
from di_effect_stdlib.config.env import require_env

# isort: split
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime_support.parsing.no_arguments import parse_no_argument_cli_args
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.entrypoints.bootstrap import bootstrap_repo_paths
from examples.quant_scenarios._daily_factor_pipeline._projections import (
    build_quant_daily_dolphinscheduler_projection_bundle,
)

# ============================================================================
# Types and Constants
# ============================================================================

_REPO_ROOT = bootstrap_repo_paths()

# ============================================================================
# Public API
# ============================================================================


def main(
    argv: Optional[Sequence[str]] = None,
    *,
    command_name: str = build_command_plane_tool_text(
        'tools.dolphinscheduler.quant-daily.register'
    ),
) -> int:
    """Register the quant daily workflow in DolphinScheduler."""
    parsed = parse_no_argument_cli_args(sys.argv[1:] if argv is None else argv)
    if parsed.help_requested:
        sys.stdout.write(
            f'Usage: {command_name}\n\n'
            'Register the quant daily pipeline as a DolphinScheduler process definition.\n'
        )
        return 0
    if parsed.error:
        sys.stderr.write(parsed.error + '\n')
        return 2

    base_url = str(require_env('DOLPHINSCHEDULER_BASE_URL')).rstrip('/')
    username = str(require_env('DOLPHINSCHEDULER_USER'))
    password = str(require_env('DOLPHINSCHEDULER_PASSWORD'))
    project_name = str(get_env('DOLPHINSCHEDULER_PROJECT', default='di_effect_demo'))
    project_desc = str(get_env('DOLPHINSCHEDULER_PROJECT_DESC', default='di-effect demo'))
    trade_date = str(get_env('DI_EFFECT_E2E_TRADE_DATE', default='2026-01-02'))

    bundle = build_quant_daily_dolphinscheduler_projection_bundle(
        checkpoint_path=Path('snapshot_checkpoint.json'),
        trade_date=trade_date,
    )
    definition = cast(Mapping[str, object], bundle.projection('definition'))
    summary = DolphinSchedulerControlClient(
        base_url=base_url,
        username=username,
        password=password,
    ).register_definition(
        project_name=project_name,
        project_description=project_desc,
        definition=definition,
        process_name=bundle.source.plan.name,
        auto_start=get_env_bool('DOLPHINSCHEDULER_AUTO_START', default=True),
    )

    emit_line('DolphinScheduler definition ready:', summary)
    return 0
