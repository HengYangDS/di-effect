"""Build documentation with Sphinx."""

import argparse
import sys
from pathlib import Path
from typing import List

SCRIPT_ROOT = Path(__file__).resolve().parents[2]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))

from scripts._shared._bootstrap import configure_pycache_prefix  # noqa: E402

configure_pycache_prefix(SCRIPT_ROOT)

from scripts._shared._evidence import EvidenceSession  # noqa: E402
from scripts._shared._evidence import add_evidence_args  # noqa: E402
from scripts._shared._evidence import validate_evidence_args  # noqa: E402
from scripts._shared._script_utils import apply_pythonpath  # noqa: E402
from scripts._shared._script_utils import normalize_path  # noqa: E402
from scripts._shared._script_utils import repo_root  # noqa: E402


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description='Build di-effect docs (Sphinx).')
    parser.add_argument('--builder', default='html')
    parser.add_argument('--source-dir', default='docs')
    parser.add_argument('--output-dir', default='var/artifacts/docs/html')
    parser.add_argument('--no-ssot-counts', action='store_true')
    parser.add_argument('--verbose-output', action='store_true')
    add_evidence_args(parser)
    args, remainder = parser.parse_known_args()
    if remainder:
        parser.error(f'Unexpected arguments: {" ".join(remainder)}')
    validate_evidence_args(args, parser)
    return args


def run_command(command: List[str], env: dict, cwd: Path, evidence: EvidenceSession) -> int:
    return evidence.run_command(command, env=env, cwd=cwd)


def main() -> int:
    args = parse_args()
    root = repo_root()
    env = apply_pythonpath()
    evidence = EvidenceSession.from_args(
        root=root,
        args=args,
        log_name='run-docs.log',
        metadata={'tool': 'run_docs'},
    )

    source_dir = normalize_path(Path(args.source_dir), root)
    output_dir = normalize_path(Path(args.output_dir), root)
    output_dir.mkdir(parents=True, exist_ok=True)

    exit_code = 0
    try:
        if args.verbose_output:
            evidence.emit(f'source_dir={source_dir}')
            evidence.emit(f'output_dir={output_dir}')

        if not args.no_ssot_counts:
            evidence.emit('Updating SSOT counts...')
            exit_code = run_command(
                [sys.executable, 'scripts/sync/update_design_doc_counts.py'],
                env,
                root,
                evidence,
            )
            if exit_code != 0:
                return exit_code

        evidence.emit('Building docs...')
        exit_code = run_command(
            [
                sys.executable,
                '-m',
                'sphinx',
                '-b',
                args.builder,
                str(source_dir),
                str(output_dir),
            ],
            env,
            root,
            evidence,
        )
        return exit_code
    finally:
        status = 'success' if exit_code == 0 else 'failed'
        evidence.record_latest(
            'docs',
            extra={
                'status': status,
                'exit_code': exit_code,
                'builder': args.builder,
                'source_dir': str(source_dir),
                'output_dir': str(output_dir),
            },
        )
        evidence.close(status=status, exit_code=exit_code)


if __name__ == '__main__':
    raise SystemExit(main())
