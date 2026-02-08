"""Run daily evidence snapshots for policy and data platform golden path."""

import argparse
import json
import os
import sys
from datetime import datetime
from datetime import timezone
from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional

SCRIPT_ROOT = Path(__file__).resolve().parents[2]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))

from scripts._shared._bootstrap import configure_pycache_prefix  # noqa: E402

configure_pycache_prefix(SCRIPT_ROOT)

from scripts._shared._evidence import EvidenceSession  # noqa: E402
from scripts._shared._evidence import add_evidence_args  # noqa: E402
from scripts._shared._evidence import validate_evidence_args  # noqa: E402
from scripts._shared._script_utils import repo_root  # noqa: E402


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


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description='Run daily SSOT evidence snapshots.')
    parser.add_argument('--snapshot-id', default=None)
    parser.add_argument('--skip-policy', action='store_true')
    parser.add_argument('--skip-golden-path', action='store_true')
    parser.add_argument('--include-examples', action='store_true')
    parser.add_argument('--include-e2e', action='store_true')
    parser.add_argument('--env-file', default=None)
    parser.add_argument('--artifacts-dir', default='var/artifacts/golden_path')
    parser.add_argument('--continue-on-failure', action='store_true')
    parser.add_argument('--verbose-output', action='store_true')
    add_evidence_args(parser)
    args = parser.parse_args()
    validate_evidence_args(args, parser)
    return args


def _build_command(base: List[str], evidence_dir: Optional[Path]) -> List[str]:
    command = list(base)
    if evidence_dir:
        command.extend(['--evidence-dir', str(evidence_dir)])
    return command


def main() -> int:
    args = parse_args()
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
            summary_path.write_text(
                json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=True) + '\n',
                encoding='utf-8',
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


if __name__ == '__main__':
    raise SystemExit(main())
