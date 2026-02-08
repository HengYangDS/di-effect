"""Run example scripts with the repo PYTHONPATH."""

import argparse
import sys
from pathlib import Path

SCRIPT_ROOT = Path(__file__).resolve().parents[2]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))

from scripts._shared._bootstrap import configure_pycache_prefix  # noqa: E402

configure_pycache_prefix(SCRIPT_ROOT)

from scripts._shared._evidence import EvidenceSession  # noqa: E402
from scripts._shared._evidence import add_evidence_args  # noqa: E402
from scripts._shared._evidence import validate_evidence_args  # noqa: E402
from scripts._shared._script_utils import apply_pythonpath  # noqa: E402
from scripts._shared._script_utils import repo_root  # noqa: E402


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description='Run di-effect examples.')
    parser.add_argument('--verbose-output', action='store_true')
    add_evidence_args(parser)
    args = parser.parse_args()
    validate_evidence_args(args, parser)
    return args


def main() -> int:
    args = parse_args()
    root = repo_root()
    env = apply_pythonpath()
    evidence = EvidenceSession.from_args(
        root=root,
        args=args,
        log_name='examples.log',
        metadata={'tool': 'run_examples'},
    )

    if args.verbose_output:
        evidence.emit(f'PYTHONPATH={env["PYTHONPATH"]}')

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
        evidence.emit(f'Running {example_path}')
        exit_code = evidence.run_command(command, env=env, cwd=root)
        if exit_code != 0:
            evidence.record_latest(
                'examples',
                extra={'status': 'failed', 'exit_code': exit_code},
            )
            evidence.close(status='failed', exit_code=exit_code)
            return exit_code

    evidence.emit('Examples completed successfully.')
    evidence.record_latest(
        'examples',
        extra={'status': 'success', 'exit_code': 0},
    )
    evidence.close(status='success', exit_code=0)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
