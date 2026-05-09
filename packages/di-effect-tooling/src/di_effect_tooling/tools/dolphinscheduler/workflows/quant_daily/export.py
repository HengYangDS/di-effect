"""DolphinScheduler quant-daily export command.

Responsibility: export a fine-grained DolphinScheduler payload from the compiled quant-daily source.
Usage: invoke through `di-effect tools dolphinscheduler quant-daily export`.
Boundary: export command only; projection compilation remains under the example scenario.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Mapping
from typing import Optional

from di_effect_stdlib.config.env import get_env
from di_effect_stdlib.config.loaders.formats.json.write import write_json_mapping
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION

# isort: split
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace
from di_effect_tooling.repo.runtime.entrypoints.bootstrap import bootstrap_repo_paths
from di_effect_tooling.runtime.shape import optional_text
from examples.quant_scenarios._daily_factor_pipeline._projections import (
    build_quant_daily_dolphinscheduler_projection_bundle,
)

# ============================================================================
# Bootstrap
# ============================================================================

_REPO_ROOT = bootstrap_repo_paths()

# ============================================================================
# Types and Constants
# ============================================================================

_DEFAULT_OUTPUT = _REPO_ROOT / 'var' / 'artifacts' / 'dolphinscheduler' / 'quant_daily_payload.json'

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Export DolphinScheduler payload', add_completion=False)


@app.command()
def run(
    ctx: typer.Context,
    trade_date: Optional[str] = typer.Option(None, '--trade-date', help='Trade date to export.'),
    output: Optional[str] = typer.Option(None, '--output', help='Output JSON path.'),
    base_url: Optional[str] = typer.Option(None, '--base-url', help='DolphinScheduler base URL.'),
    project_code: Optional[str] = typer.Option(
        None, '--project-code', help='DolphinScheduler project code.'
    ),
    token: Optional[str] = typer.Option(None, '--token', help='DolphinScheduler token.'),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the command."""
    trade_date = trade_date or str(get_env('DI_EFFECT_E2E_TRADE_DATE', default='2026-01-02'))
    output = output or str(get_env('DI_EFFECT_DS_EXPORT_PATH', default=str(_DEFAULT_OUTPUT)))
    base_url = optional_text(base_url or get_env('DI_EFFECT_DS_BASE_URL'))
    project_code = optional_text(project_code or get_env('DI_EFFECT_DS_PROJECT_CODE'))
    token = optional_text(token or get_env('DI_EFFECT_DS_TOKEN'))
    return run_local_prepared_command(locals(), runner=_run)


# ============================================================================
# Private Helpers
# ============================================================================


def _run(args: RuntimeNamespace) -> int:
    bundle = build_quant_daily_dolphinscheduler_projection_bundle(
        checkpoint_path=Path('snapshot_checkpoint.json'),
        trade_date=args.trade_date,
        base_url=args.base_url,
        project_code=args.project_code,
        token=args.token,
    )
    projection_name = 'payload' if bundle.has_projection('payload') else 'definition'
    payload = bundle.projection(projection_name)
    payload_mapping = _string_key_mapping(payload, label=f'DolphinScheduler {projection_name}')
    output_path = Path(args.output)
    if not output_path.is_absolute():
        output_path = (_REPO_ROOT / output_path).resolve()
    write_json_mapping(output_path, payload_mapping, ensure_parent=True)
    emit_line(f'Wrote DolphinScheduler export to {output_path}')
    return 0


def _string_key_mapping(raw: object, *, label: str) -> Mapping[str, object]:
    if not isinstance(raw, Mapping):
        raise TypeError(f'{label} projection must be a mapping.')
    normalized = {}
    for key, value in raw.items():
        if not isinstance(key, str):
            raise TypeError(f'{label} projection keys must be strings.')
        normalized[key] = value
    return normalized


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
