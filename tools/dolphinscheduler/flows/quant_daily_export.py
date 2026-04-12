"""Export a fine-grained DolphinScheduler payload from PipelineSpec."""

# ============================================================================
# Imports
# ============================================================================

import json
from pathlib import Path
from types import SimpleNamespace
from typing import Optional

from di_effect_orchestration.dolphinscheduler import DolphinSchedulerAdapter
from di_effect_stdlib.config.env import get_env
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import prepare_cli_args

# ============================================================================
# Local Imports
# ============================================================================

# isort: split
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.repo.bootstrap import bootstrap_repo_paths

# ============================================================================
# Config
# ============================================================================

REPO_ROOT = bootstrap_repo_paths(Path(__file__))
DEFAULT_OUTPUT = REPO_ROOT / 'var' / 'artifacts' / 'dolphinscheduler' / 'quant_daily_payload.json'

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
    trade_date = trade_date or get_env('DI_EFFECT_E2E_TRADE_DATE', default='2026-01-02')
    output = output or get_env('DI_EFFECT_DS_EXPORT_PATH', default=str(DEFAULT_OUTPUT))
    base_url = base_url or get_env('DI_EFFECT_DS_BASE_URL')
    project_code = project_code or get_env('DI_EFFECT_DS_PROJECT_CODE')
    token = token or get_env('DI_EFFECT_DS_TOKEN')
    args = SimpleNamespace(
        trade_date=trade_date,
        output=output,
        base_url=base_url,
        project_code=project_code,
        token=token,
    )
    prepare_cli_args(
        ctx,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
        **vars(args),
    )
    return _run(args)


# ============================================================================
# Helpers
# ============================================================================


def _build_spec(trade_date: str) -> object:
    """Build spec."""
    from examples.quant_scenarios._daily_factor_pipeline.pipeline import _build_quant_daily_pipeline

    return _build_quant_daily_pipeline(
        checkpoint_path=Path('snapshot_checkpoint.json'),
        trade_date=trade_date,
    )


def _run(args) -> int:
    """Run."""
    spec = _build_spec(args.trade_date)
    adapter = DolphinSchedulerAdapter(
        base_url=args.base_url,
        project_code=args.project_code,
        token=args.token,
    )
    export_format = 'payload' if args.base_url and args.project_code else 'dict'
    payload = adapter.export(spec, export_format=export_format)
    output_path = Path(args.output)
    if not output_path.is_absolute():
        output_path = (REPO_ROOT / output_path).resolve()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(payload, indent=2, sort_keys=True), encoding='utf-8')
    emit_line(f'Wrote DolphinScheduler export to {output_path}')
    return 0


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
