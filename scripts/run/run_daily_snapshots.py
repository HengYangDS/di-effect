"""Run daily evidence snapshots for policy and data platform golden path."""

# ============================================================================
# Imports
# ============================================================================

import json
import os
import sys
from datetime import datetime
from datetime import timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import List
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
from scripts._shared._script_utils import repo_root  # noqa: E402
from scripts._shared._typer import run_app  # noqa: E402
from scripts._shared._typer import typer  # noqa: E402


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def _utc_stamp() -> str:
    return datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')


def _safe_id(value: Optional[str]) -> str:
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


app = typer.Typer(help='Run daily SSOT evidence snapshots.', add_completion=False)


def _build_command(base: List[str], evidence_dir: Optional[Path]) -> List[str]:
    command = list(base)
    if evidence_dir:
        command.extend(['--evidence-dir', str(evidence_dir)])
    return command


@app.command()
def run(  # noqa: C901, PLR0912, PLR0913
    ctx: typer.Context,
    snapshot_id: Optional[str] = typer.Option(None, '--snapshot-id', help='Explicit snapshot id.'),
    skip_policy: bool = typer.Option(False, '--skip-policy', help='Skip policy gates snapshot.'),
    skip_golden_path: bool = typer.Option(
        False, '--skip-golden-path', help='Skip golden path snapshot.'
    ),
    include_examples: bool = typer.Option(
        False, '--include-examples', help='Include data platform examples.'
    ),
    include_e2e: bool = typer.Option(False, '--include-e2e', help='Include e2e examples.'),
    env_file: Optional[str] = typer.Option(None, '--env-file', help='Env file for examples.'),
    artifacts_dir: str = typer.Option(
        'var/artifacts/golden_path', '--artifacts-dir', help='Artifacts output path.'
    ),
    continue_on_failure: bool = typer.Option(
        False, '--continue-on-failure', help='Continue even when a step fails.'
    ),
    verbose_output: bool = typer.Option(False, '--verbose-output', help='Print resolved paths.'),
    evidence_dir: Optional[str] = EVIDENCE_DIR_OPTION,
    evidence_tag: Optional[str] = EVIDENCE_TAG_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    args = SimpleNamespace(
        snapshot_id=snapshot_id,
        skip_policy=skip_policy,
        skip_golden_path=skip_golden_path,
        include_examples=include_examples,
        include_e2e=include_e2e,
        env_file=env_file,
        artifacts_dir=artifacts_dir,
        continue_on_failure=continue_on_failure,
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
    evidence = EvidenceSession.from_args(
        root=root,
        args=args,
        log_name='daily-snapshot.log',
        metadata={
            'tool': 'run_daily_snapshots',
            'skip_policy': args.skip_policy,
            'skip_golden_path': args.skip_golden_path,
            'include_examples': args.include_examples,
            'include_e2e': args.include_e2e,
        },
    )

    snapshot_id = _safe_id(args.snapshot_id or args.evidence_tag or _utc_stamp())
    base_evidence_dir = evidence.evidence_dir
    if args.snapshot_id is None and base_evidence_dir:
        record_assumption(
            base_evidence_dir,
            context='snapshot id not provided',
            decision=f'use auto snapshot id {snapshot_id}',
            alternatives=['explicit --snapshot-id'],
            reason='ensure reproducible evidence grouping without manual input',
        )
    if args.verbose_output:
        evidence.emit(f'snapshot_id={snapshot_id}')
        if base_evidence_dir:
            evidence.emit(f'evidence_dir={base_evidence_dir}')

    env = dict(os.environ)
    env.setdefault('PYTHONDONTWRITEBYTECODE', '1')

    steps: List[Dict[str, object]] = []
    started_at = _utc_now()
    exit_code = 0

    def run_step(name: str, command: List[str], evidence_suffix: str) -> int:
        step_dir = base_evidence_dir / evidence_suffix if base_evidence_dir else None
        evidence.emit(f'Running {name}...')
        step_start = _utc_now()
        step_code = evidence.run_command(_build_command(command, step_dir), env=env, cwd=root)
        step_end = _utc_now()
        steps.append(
            {
                'name': name,
                'command': command,
                'evidence_dir': str(step_dir) if step_dir else None,
                'started_at': step_start,
                'finished_at': step_end,
                'exit_code': step_code,
            }
        )
        return step_code

    try:
        if not args.skip_policy:
            code = run_step(
                'policy_gates',
                [sys.executable, 'scripts/run/run_policy.py'],
                'policy',
            )
            if code != 0:
                exit_code = code
                if not args.continue_on_failure:
                    return exit_code

        if not args.skip_golden_path:
            golden_args = [
                sys.executable,
                'scripts/run/run_data_platform_golden_path.py',
                '--artifacts-dir',
                args.artifacts_dir,
                '--run-id',
                snapshot_id,
            ]
            code = run_step('data_platform_golden_path', golden_args, 'golden-path')
            if code != 0:
                exit_code = code
                if not args.continue_on_failure:
                    return exit_code

        if args.include_examples:
            examples_args = [sys.executable, 'scripts/run/run_data_platform_examples.py']
            if args.include_e2e:
                examples_args.append('--include-e2e')
            if args.env_file:
                examples_args.extend(['--env-file', args.env_file])
            code = run_step('data_platform_examples', examples_args, 'examples')
            if code != 0:
                exit_code = code
                if not args.continue_on_failure:
                    return exit_code

        return exit_code
    finally:
        finished_at = _utc_now()
        summary_path = None
        if base_evidence_dir:
            summary_path = base_evidence_dir / 'daily-snapshot.json'
            payload = {
                'snapshot_id': snapshot_id,
                'started_at': started_at,
                'finished_at': finished_at,
                'steps': steps,
            }
            with summary_path.open('w', encoding='utf-8', newline='\n') as handle:
                handle.write(
                    json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=True) + '\n'
                )
        status = 'success' if exit_code == 0 else 'failed'
        evidence.record_latest(
            'daily_snapshot',
            extra={
                'status': status,
                'exit_code': exit_code,
                'snapshot_id': snapshot_id,
                'summary': str(summary_path) if summary_path else None,
            },
        )
        evidence.close(status=status, exit_code=exit_code)


def main() -> int:
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
