"""Run mutation tests using mutmut (optional)."""

import argparse
import os
import shutil
import sys
from pathlib import Path
from typing import List
from typing import Tuple

SCRIPT_ROOT = Path(__file__).resolve().parents[2]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))

from scripts._shared._bootstrap import configure_pycache_prefix  # noqa: E402

configure_pycache_prefix(SCRIPT_ROOT)

from scripts._shared._evidence import EvidenceSession  # noqa: E402
from scripts._shared._evidence import add_evidence_args  # noqa: E402
from scripts._shared._evidence import validate_evidence_args  # noqa: E402
from scripts._shared._script_utils import repo_root  # noqa: E402


def parse_args() -> Tuple[argparse.Namespace, List[str]]:
    parser = argparse.ArgumentParser(description='Run mutation tests with mutmut.')
    parser.add_argument('--paths', nargs='*', default=None)
    parser.add_argument('--runner', default=None)
    add_evidence_args(parser)
    args, remainder = parser.parse_known_args()
    if remainder and remainder[0] == '--':
        remainder = remainder[1:]
    validate_evidence_args(args, parser)
    return args, remainder


def main() -> int:
    args, remainder = parse_args()
    root = repo_root()
    evidence = EvidenceSession.from_args(
        root=root,
        args=args,
        log_name='mutation-tests.log',
        metadata={'tool': 'run_mutation_tests'},
    )
    env = dict(os.environ)
    env.setdefault('PYTHONDONTWRITEBYTECODE', '1')
    mutmut = shutil.which('mutmut')
    if not mutmut:
        evidence.emit('mutmut is not installed. Install it with: pip install mutmut')
        evidence.record_latest(
            'mutation_tests',
            extra={'status': 'failed', 'exit_code': 1, 'reason': 'mutmut_missing'},
        )
        evidence.close(status='failed', exit_code=1)
        return 1

    paths = args.paths or [str(root / 'packages' / 'di-effect-core' / 'src' / 'di_effect_core')]
    runner = args.runner or (
        'python scripts/run/run_tests.py --fast --skip-registry-sync --no-env-file '
        '--pytest-args tests/unit/di_effect_core'
    )
    evidence.emit(f'paths={",".join(paths)}')
    evidence.emit(f'runner={runner}')

    cmd = [mutmut, 'run']
    for path in paths:
        cmd.extend(['--paths-to-mutate', path])
    cmd.extend(['--runner', runner])
    cmd.extend(remainder)

    exit_code = evidence.run_command(cmd, env=env, cwd=root)
    status = 'success' if exit_code == 0 else 'failed'
    evidence.record_latest(
        'mutation_tests',
        extra={'status': status, 'exit_code': exit_code},
    )
    evidence.close(status=status, exit_code=exit_code)
    return exit_code


if __name__ == '__main__':
    raise SystemExit(main())
