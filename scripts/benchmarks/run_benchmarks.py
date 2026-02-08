"""Run benchmarks with the repo PYTHONPATH."""

import argparse
import subprocess
import sys
from pathlib import Path

SCRIPT_ROOT = Path(__file__).resolve().parents[2]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))

sys.dont_write_bytecode = True
_PYCACHE_ROOT = SCRIPT_ROOT / 'var' / 'cache' / 'pycache'
if hasattr(sys, 'pycache_prefix') and sys.version_info < (3, 14):
    if sys.pycache_prefix:
        sys.dont_write_bytecode = False
    else:
        try:
            _PYCACHE_ROOT.mkdir(parents=True, exist_ok=True)
        except OSError:
            pass
        else:
            try:
                sys.pycache_prefix = str(_PYCACHE_ROOT)
            except Exception:
                pass
            else:
                sys.dont_write_bytecode = False


from scripts._shared._script_utils import apply_pythonpath  # noqa: E402
from scripts._shared._script_utils import repo_root  # noqa: E402


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description='Run di-effect benchmarks.')
    parser.add_argument('--verbose-output', action='store_true')
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    root = repo_root()
    env = apply_pythonpath()

    if args.verbose_output:
        print(f'PYTHONPATH={env["PYTHONPATH"]}')

    benchmark_script = root / 'benchmarks' / 'run_benchmarks.py'
    if not benchmark_script.exists():
        raise FileNotFoundError(f'Benchmark script not found: {benchmark_script}')

    print('Running benchmarks...')
    return subprocess.run([sys.executable, str(benchmark_script)], check=False, env=env, cwd=str(root)).returncode


if __name__ == '__main__':
    raise SystemExit(main())
