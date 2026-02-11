"""Run example scripts with the repo PYTHONPATH."""

import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Optional

SCRIPT_ROOT = Path(__file__).resolve().parents[2]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))

from scripts._shared._bootstrap import configure_pycache_prefix  # noqa: E402

configure_pycache_prefix(SCRIPT_ROOT)

from scripts._shared._evidence import EVIDENCE_DIR_OPTION  # noqa: E402
from scripts._shared._evidence import EVIDENCE_TAG_OPTION  # noqa: E402
from scripts._shared._evidence import EvidenceSession  # noqa: E402
from scripts._shared._evidence import validate_evidence_options  # noqa: E402
from scripts._shared._script_utils import apply_pythonpath  # noqa: E402
from scripts._shared._script_utils import repo_root  # noqa: E402
from scripts._shared._typer import typer  # noqa: E402


app = typer.Typer(help='Run di-effect examples.', add_completion=False)


@app.command()
def run(
    verbose_output: bool = typer.Option(False, '--verbose-output', help='Print PYTHONPATH.'),
    evidence_dir: Optional[str] = EVIDENCE_DIR_OPTION,
    evidence_tag: Optional[str] = EVIDENCE_TAG_OPTION,
) -> int:
    validate_evidence_options(evidence_dir, evidence_tag)
    args = SimpleNamespace(
        verbose_output=verbose_output,
        evidence_dir=evidence_dir,
        evidence_tag=evidence_tag,
    )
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


def main() -> int:
    return app()


if __name__ == '__main__':
    raise SystemExit(main())
