"""Run mutation tests using mutmut (optional)."""

import os
import shutil
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import List
from typing import Optional
from typing import Tuple

SCRIPT_ROOT = Path(__file__).resolve().parents[2]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))

from scripts._shared._bootstrap import configure_pycache_prefix  # noqa: E402

configure_pycache_prefix(SCRIPT_ROOT)

from scripts._shared._evidence import EVIDENCE_DIR_OPTION  # noqa: E402
from scripts._shared._evidence import EVIDENCE_TAG_OPTION  # noqa: E402
from scripts._shared._evidence import EvidenceSession  # noqa: E402
from scripts._shared._evidence import validate_evidence_options  # noqa: E402
from scripts._shared._script_utils import repo_root  # noqa: E402
from scripts._shared._typer import typer  # noqa: E402


app = typer.Typer(
    help='Run mutation tests with mutmut.',
    add_completion=False,
    context_settings={'allow_extra_args': True, 'ignore_unknown_options': True},
)


@app.command()
def run(
    ctx: typer.Context,
    paths: Optional[List[str]] = typer.Option(None, '--paths', help='Paths to mutate.'),
    runner: Optional[str] = typer.Option(None, '--runner', help='Mutmut runner command.'),
    evidence_dir: Optional[str] = EVIDENCE_DIR_OPTION,
    evidence_tag: Optional[str] = EVIDENCE_TAG_OPTION,
) -> int:
    validate_evidence_options(evidence_dir, evidence_tag)
    remainder = list(ctx.args)
    if remainder and remainder[0] == '--':
        remainder = remainder[1:]
    args = SimpleNamespace(
        paths=paths,
        runner=runner,
        evidence_dir=evidence_dir,
        evidence_tag=evidence_tag,
    )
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


def main() -> int:
    return app()


if __name__ == '__main__':
    raise SystemExit(main())
