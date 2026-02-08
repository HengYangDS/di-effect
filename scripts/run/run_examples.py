"""Run example scripts with the repo PYTHONPATH."""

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
    parser = argparse.ArgumentParser(description='Run di-effect examples.')
    parser.add_argument('--verbose-output', action='store_true')
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    root = repo_root()
    env = apply_pythonpath()

    if args.verbose_output:
        print(f'PYTHONPATH={env["PYTHONPATH"]}')

    examples = [
        [sys.executable, str(root / 'examples' / 'core' / 'basic_di.py')],
        [sys.executable, str(root / 'examples' / 'core' / 'async_di.py')],
        [sys.executable, str(root / 'examples' / 'orchestration' / 'orchestration_minimal.py')],
        [sys.executable, str(root / 'examples' / 'pipeline' / 'pipeline_mermaid.py')],
        [sys.executable, str(root / 'examples' / 'io' / 'dataframe_io_basic.py')],
        [sys.executable, str(root / 'examples' / 'connectors' / 'connectors_basic.py')],
        [
            sys.executable,
            str(root / 'scripts' / 'run' / 'run_wsgi_service.py'),
            '--smoke-test',
            '--port',
            '0',
        ],
    ]

    for command in examples:
        example_path = Path(command[1])
        if not example_path.exists():
            raise FileNotFoundError(f'Example not found: {example_path}')
        print(f'Running {example_path}')
        exit_code = subprocess.run(command, check=False, env=env, cwd=str(root)).returncode
        if exit_code != 0:
            return exit_code

    print('Examples completed successfully.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
