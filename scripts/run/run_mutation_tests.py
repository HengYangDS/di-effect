"""Run mutation tests using mutmut (optional)."""

# ============================================================================
# Imports
# ============================================================================

import os
import shutil
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import List
from typing import Optional

from scripts._shared._bootstrap import configure_pycache_prefix
from scripts._shared._config import CONFIG_OPTION
from scripts._shared._config import CONFIG_SECTION_OPTION
from scripts._shared._config import LOG_JSON_OPTION
from scripts._shared._config import apply_cli_options
from scripts._shared._evidence import EVIDENCE_DIR_OPTION
from scripts._shared._evidence import EVIDENCE_TAG_OPTION
from scripts._shared._evidence import EvidenceSession
from scripts._shared._evidence import record_assumption
from scripts._shared._evidence import validate_evidence_options
from scripts._shared._script_utils import repo_root
from scripts._shared._typer import run_app
from scripts._shared._typer import typer

app = typer.Typer(
    help='Run mutation tests with mutmut.',
    add_completion=False,
    context_settings={'allow_extra_args': True, 'ignore_unknown_options': True},
)

PATHS_OPTION = typer.Option(None, '--paths', help='Paths to mutate.')
RUNNER_OPTION = typer.Option(None, '--runner', help='Mutmut runner command.')

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = Path(__file__).resolve().parents[2]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))
configure_pycache_prefix(SCRIPT_ROOT)

# ============================================================================
# Helpers
# ============================================================================


@app.command()
def run(
    ctx: typer.Context,
    paths: Optional[List[str]] = PATHS_OPTION,
    runner: Optional[str] = RUNNER_OPTION,
    evidence_dir: Optional[str] = EVIDENCE_DIR_OPTION,
    evidence_tag: Optional[str] = EVIDENCE_TAG_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    remainder = list(ctx.args)
    if remainder and remainder[0] == '--':
        remainder = remainder[1:]
    args = SimpleNamespace(
        paths=paths,
        runner=runner,
        evidence_dir=evidence_dir,
        evidence_tag=evidence_tag,
    )
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    validate_evidence_options(args.evidence_dir, args.evidence_tag)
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
    if args.paths is None and evidence.evidence_dir:
        record_assumption(
            evidence.evidence_dir,
            context='mutation paths not provided',
            decision='use di-effect-core default path',
            alternatives=['explicit --paths'],
            reason='run baseline mutation scope without manual input',
        )
    if args.runner is None and evidence.evidence_dir:
        record_assumption(
            evidence.evidence_dir,
            context='mutation runner not provided',
            decision='use default fast core test runner',
            alternatives=['explicit --runner'],
            reason='ensure a stable mutation runner without manual input',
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
    return run_app(app)


# ============================================================================
# Main
# ============================================================================

if __name__ == '__main__':
    raise SystemExit(main())
