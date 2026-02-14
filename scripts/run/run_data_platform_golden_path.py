"""Run the data platform golden path scenario."""

# ============================================================================
# Imports
# ============================================================================

import json
import shutil
import sys
from datetime import datetime
from datetime import timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Optional

SCRIPT_ROOT = Path(__file__).resolve().parents[2]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))

from scripts._shared._bootstrap import configure_pycache_prefix  # noqa: E402

configure_pycache_prefix(SCRIPT_ROOT)

from scripts._shared._config import CONFIG_OPTION  # noqa: E402
from scripts._shared._config import CONFIG_SECTION_OPTION  # noqa: E402
from scripts._shared._config import LOG_JSON_OPTION  # noqa: E402
from scripts._shared._config import apply_cli_options  # noqa: E402
from scripts._shared._evidence import EVIDENCE_DIR_OPTION  # noqa: E402
from scripts._shared._evidence import EVIDENCE_TAG_OPTION  # noqa: E402
from scripts._shared._evidence import EvidenceSession  # noqa: E402
from scripts._shared._evidence import record_assumption  # noqa: E402
from scripts._shared._evidence import validate_evidence_options  # noqa: E402
from scripts._shared._script_utils import package_src_paths  # noqa: E402
from scripts._shared._script_utils import repo_root  # noqa: E402
from scripts._shared._typer import run_app  # noqa: E402
from scripts._shared._typer import typer  # noqa: E402


def _utc_stamp() -> str:
    return datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')


def _safe_id(value: str) -> str:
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
    for src_path in package_src_paths(root):
        src_str = str(src_path)
        if src_str not in sys.path:
            sys.path.insert(0, src_str)


app = typer.Typer(help='Run di-effect data platform golden path.', add_completion=False)


@app.command()
def run(  # noqa: PLR0913
    ctx: typer.Context,
    artifacts_dir: str = typer.Option(
        'var/artifacts/golden_path', '--artifacts-dir', help='Artifacts root directory.'
    ),
    run_id: Optional[str] = typer.Option(None, '--run-id', help='Run id for artifacts.'),
    clean: bool = typer.Option(False, '--clean', help='Remove existing artifacts before running.'),
    verbose_output: bool = typer.Option(False, '--verbose-output', help='Print resolved paths.'),
    evidence_dir: Optional[str] = EVIDENCE_DIR_OPTION,
    evidence_tag: Optional[str] = EVIDENCE_TAG_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    args = SimpleNamespace(
        artifacts_dir=artifacts_dir,
        run_id=run_id,
        clean=clean,
        verbose_output=verbose_output,
        evidence_dir=evidence_dir,
        evidence_tag=evidence_tag,
    )
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    validate_evidence_options(args.evidence_dir, args.evidence_tag)
    root = repo_root()
    _bootstrap_sys_path(root)
    from examples.data_platform.scenarios.a_share_fundamental_pit_poc import (
        run_a_share_fundamental_pit,
    )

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
        with summary_path.open('w', encoding='utf-8', newline='\n') as handle:
            handle.write(
                json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=True, default=str) + '\n'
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


def main() -> int:
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
