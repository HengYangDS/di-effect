"""Run the data platform golden path scenario."""

# ============================================================================
# Imports
# ============================================================================

import shutil
from datetime import datetime
from datetime import timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Optional

from di_effect_stdlib.config.loaders.files import write_json_document
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import prepare_cli_args
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.evidence.session import EvidenceSession
from di_effect_tooling.evidence.session import record_assumption
from di_effect_tooling.evidence.session import validate_evidence_options
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.golden_path_artifact_defaults import GOLDEN_PATH_ARTIFACTS_ROOT
from di_effect_tooling.repo.pythonpath import apply_sys_path
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Run di-effect data platform golden path.', add_completion=False)

# Helpers


_DEFAULTS = SimpleNamespace(
    artifacts_dir=GOLDEN_PATH_ARTIFACTS_ROOT,
    run_id=None,
    clean=False,
    verbose_output=False,
    evidence_dir=None,
    evidence_tag=None,
)


@app.command()
def run(
    ctx: typer.Context,
    artifacts_dir: str = typer.Option(
        _DEFAULTS.artifacts_dir,
        '--artifacts-dir',
        help='Artifacts directory root.',
    ),
    run_id: Optional[str] = typer.Option(
        _DEFAULTS.run_id,
        '--run-id',
        help='Run identifier override.',
    ),
    clean: bool = typer.Option(
        _DEFAULTS.clean,
        '--clean',
        help='Clean artifacts directory before running.',
    ),
    verbose_output: bool = typer.Option(
        _DEFAULTS.verbose_output,
        '--verbose-output',
        help='Emit verbose output.',
    ),
    evidence_dir: Optional[str] = typer.Option(
        _DEFAULTS.evidence_dir,
        '--evidence-dir',
        help='Evidence directory override.',
    ),
    evidence_tag: Optional[str] = typer.Option(
        _DEFAULTS.evidence_tag,
        '--evidence-tag',
        help='Evidence tag override.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the command."""
    args = prepare_cli_args(
        ctx,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
        artifacts_dir=artifacts_dir,
        run_id=run_id,
        clean=clean,
        verbose_output=verbose_output,
        evidence_dir=evidence_dir,
        evidence_tag=evidence_tag,
    )
    validate_evidence_options(args.evidence_dir, args.evidence_tag)
    return _run(args)


def _run(args: SimpleNamespace) -> int:
    """Execute the data platform golden path."""
    root = repo_root()
    _bootstrap_sys_path(root)
    from examples.quant_scenarios.fundamental_pit import run_a_share_fundamental_pit

    evidence = EvidenceSession.from_args(
        root=root,
        args=args,
        log_name='data-platform-golden-path.log',
        metadata={'tool': 'run_data_platform_golden_path'},
    )

    run_id = _safe_id(args.run_id or _utc_stamp())
    if args.run_id is None and evidence.evidence_dir:
        record_assumption(
            evidence.evidence_dir,
            context='run id not provided',
            decision=f'use auto run id {run_id}',
            alternatives=['explicit --run-id'],
            reason='ensure artifacts grouped without manual input',
        )
    artifacts_root = Path(args.artifacts_dir)
    if not artifacts_root.is_absolute():
        artifacts_root = root / artifacts_root
    artifacts_dir = artifacts_root / run_id
    if args.clean and artifacts_dir.exists():
        shutil.rmtree(artifacts_dir)
    artifacts_dir.mkdir(parents=True, exist_ok=True)
    summary_path = artifacts_dir / 'golden-path-summary.json'

    if args.verbose_output:
        evidence.emit(f'run_id={run_id}')
        evidence.emit(f'artifacts_dir={artifacts_dir}')

    exit_code = 1
    try:
        payload = run_a_share_fundamental_pit(base_dir=artifacts_dir, keep_artifacts=True)
        write_json_document(
            summary_path,
            payload,
            indent=2,
            sort_keys=True,
            ensure_ascii=True,
            default=str,
            encoding='utf-8',
        )
        evidence.emit('Golden path completed successfully.')
        exit_code = 0
        return 0
    except (OSError, RuntimeError, TypeError, ValueError) as exc:
        evidence.emit(f'ERROR: {exc}')
        return exit_code
    finally:
        status = 'success' if exit_code == 0 else 'failed'
        evidence.record_latest(
            'data_platform_golden_path',
            extra={
                'status': status,
                'exit_code': exit_code,
                'run_id': run_id,
                'artifacts_dir': str(artifacts_dir),
                'summary': str(summary_path),
            },
        )
        evidence.close(status=status, exit_code=exit_code)


# ============================================================================
# Helpers
# ============================================================================


def _utc_stamp() -> str:
    """Return utc stamp."""
    return datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')


def _safe_id(value: str) -> str:
    """Return safe ID."""
    if not value:
        return 'snapshot'
    cleaned = []
    for ch in value:
        if ch.isalnum() or ch in ('-', '_'):
            cleaned.append(ch)
        else:
            cleaned.append('_')
    candidate = ''.join(cleaned).strip('_')
    return candidate or 'snapshot'


def _bootstrap_sys_path(root: Path) -> None:
    """Bootstrap sys path."""
    apply_sys_path(root, include_root=False)


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
