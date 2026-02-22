"""Export a fine-grained DolphinScheduler payload from PipelineSpec."""

# ============================================================================
# Imports
# ============================================================================

import json
import os
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Optional

from di_effect_orchestration.dolphinscheduler import DolphinSchedulerAdapter
from scripts._shared._config import CONFIG_OPTION
from scripts._shared._config import CONFIG_SECTION_OPTION
from scripts._shared._config import LOG_JSON_OPTION
from scripts._shared._config import apply_cli_options
from scripts._shared._typer import run_app
from scripts._shared._typer import typer

# ============================================================================
# Config
# ============================================================================

REPO_ROOT = Path(__file__).resolve().parents[3]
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
    trade_date = trade_date or _env('DI_EFFECT_E2E_TRADE_DATE', '2026-01-02')
    output = output or _env('DI_EFFECT_DS_EXPORT_PATH', str(DEFAULT_OUTPUT))
    base_url = base_url or _env('DI_EFFECT_DS_BASE_URL')
    project_code = project_code or _env('DI_EFFECT_DS_PROJECT_CODE')
    token = token or _env('DI_EFFECT_DS_TOKEN')
    args = SimpleNamespace(
        trade_date=trade_date,
        output=output,
        base_url=base_url,
        project_code=project_code,
        token=token,
    )
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    return _run(args)


# ============================================================================
# Helpers
# ============================================================================


def _env(name: str, default: Optional[str] = None) -> Optional[str]:
    """Read env."""
    value = os.getenv(name)
    if value:
        return value
    return default


def _bootstrap_pythonpath() -> None:
    """Bootstrap pythonpath."""
    if str(REPO_ROOT) not in sys.path:
        sys.path.insert(0, str(REPO_ROOT))
    packages_dir = REPO_ROOT / 'packages'
    if packages_dir.is_dir():
        for entry in sorted(packages_dir.iterdir()):
            src = entry / 'src'
            if src.is_dir():
                sys.path.insert(0, str(src))


def _build_spec(trade_date: str) -> object:
    """Build spec."""
    _bootstrap_pythonpath()
    from examples.quant_scenarios.daily_factor_pipeline import _build_quant_daily_pipeline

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
    print(f'Wrote DolphinScheduler export to {output_path}')
    return 0


def main() -> int:
    return run_app(app)


# ============================================================================
# Main
# ============================================================================

if __name__ == '__main__':
    raise SystemExit(main())
