"""Run the data platform golden path scenario."""

import argparse
import json
import shutil
import sys
from datetime import datetime
from datetime import timezone
from pathlib import Path

SCRIPT_ROOT = Path(__file__).resolve().parents[2]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))

from scripts._shared._bootstrap import configure_pycache_prefix  # noqa: E402

configure_pycache_prefix(SCRIPT_ROOT)

from scripts._shared._evidence import EvidenceSession  # noqa: E402
from scripts._shared._evidence import add_evidence_args  # noqa: E402
from scripts._shared._evidence import validate_evidence_args  # noqa: E402
from scripts._shared._script_utils import package_src_paths  # noqa: E402
from scripts._shared._script_utils import repo_root  # noqa: E402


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


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description='Run di-effect data platform golden path.')
    parser.add_argument('--artifacts-dir', default='var/artifacts/golden_path')
    parser.add_argument('--run-id', default=None)
    parser.add_argument('--clean', action='store_true')
    parser.add_argument('--verbose-output', action='store_true')
    add_evidence_args(parser)
    args = parser.parse_args()
    validate_evidence_args(args, parser)
    return args


def main() -> int:
    args = parse_args()
    root = repo_root()
    _bootstrap_sys_path(root)
    from examples.data_platform.scenarios.a_share_fundamental_pit_poc import (  # noqa: E402
        run_a_share_fundamental_pit,
    )
    evidence = EvidenceSession.from_args(
        root=root,
        args=args,
        log_name='data-platform-golden-path.log',
        metadata={'tool': 'run_data_platform_golden_path'},
    )

    run_id = _safe_id(args.run_id or _utc_stamp())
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
        summary_path.write_text(
            json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=True, default=str) + '\n',
            encoding='utf-8',
        )
        evidence.emit('Golden path completed successfully.')
        exit_code = 0
        return exit_code
    except Exception as exc:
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


if __name__ == '__main__':
    raise SystemExit(main())
