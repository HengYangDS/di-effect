"""Run mutation tests using mutmut (optional)."""

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import List
from typing import Tuple

SCRIPT_ROOT = Path(__file__).resolve().parents[2]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))

from scripts._shared._bootstrap import configure_pycache_prefix  # noqa: E402

configure_pycache_prefix(SCRIPT_ROOT)

from scripts._shared._script_utils import repo_root  # noqa: E402


def parse_args() -> Tuple[argparse.Namespace, List[str]]:
    parser = argparse.ArgumentParser(description='Run mutation tests with mutmut.')
    parser.add_argument('--paths', nargs='*', default=None)
    parser.add_argument('--runner', default=None)
    args, remainder = parser.parse_known_args()
    if remainder and remainder[0] == '--':
        remainder = remainder[1:]
    return args, remainder


def main() -> int:
    args, remainder = parse_args()
    root = repo_root()
    env = dict(os.environ)
    env.setdefault('PYTHONDONTWRITEBYTECODE', '1')
    mutmut = shutil.which('mutmut')
    if not mutmut:
        print('mutmut is not installed. Install it with: pip install mutmut')
        return 1

    paths = args.paths or [str(root / 'packages' / 'di-effect-core' / 'src' / 'di_effect_core')]
    runner = args.runner or (
        'python scripts/run/run_tests.py --fast --skip-registry-sync --no-env-file '
        '--pytest-args tests/unit/di_effect_core'
    )

    cmd = [mutmut, 'run']
    for path in paths:
        cmd.extend(['--paths-to-mutate', path])
    cmd.extend(['--runner', runner])
    cmd.extend(remainder)

    result = subprocess.run(cmd, cwd=str(root), check=False, env=env)
    return result.returncode


if __name__ == '__main__':
    raise SystemExit(main())
