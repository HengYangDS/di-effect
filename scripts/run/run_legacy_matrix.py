"""Run a fast Python 3.6/3.7 smoke matrix via run_matrix_tests.py."""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from types import SimpleNamespace
from typing import List
from typing import Optional
from typing import Tuple

from scripts._shared._bootstrap import configure_pycache_prefix
from scripts._shared._config import CONFIG_OPTION
from scripts._shared._config import CONFIG_SECTION_OPTION
from scripts._shared._config import LOG_JSON_OPTION
from scripts._shared._config import apply_cli_options
from scripts._shared._evidence import EvidenceSession
from scripts._shared._evidence import record_assumption
from scripts._shared._evidence import validate_evidence_options
from scripts._shared._script_utils import repo_root
from scripts._shared._typer import run_app
from scripts._shared._typer import typer

app = typer.Typer(
    help='Run a fast Python 3.6/3.7 smoke matrix.',
    add_completion=False,
    context_settings={'allow_extra_args': True, 'ignore_unknown_options': True},
)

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

_DEFAULTS = SimpleNamespace(
    envlist='py36,py37',
    pytest_args=None,
    continue_on_missing=True,
    skip_registry_sync=False,
    evidence_dir=None,
    evidence_tag=None,
)

PYTEST_ARGS_OPTION = typer.Option(
    _DEFAULTS.pytest_args,
    '--pytest-args',
    help='Additional pytest args (repeatable).',
)


def _split_args(args: List[str]) -> Tuple[List[str], List[str]]:
    """Internal helper for split args."""
    if '--' not in args:
        return args, []
    idx = args.index('--')
    return args[:idx], args[idx + 1 :]


@app.command(context_settings={'allow_extra_args': True, 'ignore_unknown_options': True})
def run(  # noqa: PLR0913
    ctx: typer.Context,
    envlist: str = typer.Option(
        _DEFAULTS.envlist,
        '--envlist',
        help='Comma-separated tox env list.',
    ),
    pytest_args: Optional[List[str]] = PYTEST_ARGS_OPTION,
    continue_on_missing: bool = typer.Option(
        _DEFAULTS.continue_on_missing,
        '--continue-on-missing/--no-continue-on-missing',
        help='Continue when python version is missing.',
    ),
    skip_registry_sync: bool = typer.Option(
        _DEFAULTS.skip_registry_sync,
        '--skip-registry-sync',
        help='Skip registry sync before run.',
    ),
    evidence_dir: Optional[str] = typer.Option(
        _DEFAULTS.evidence_dir,
        '--evidence-dir',
        help='Evidence directory override.',
    ),
    evidence_tag: Optional[str] = typer.Option(
        _DEFAULTS.evidence_tag,
        '--evidence-tag',
        help='Evidence tag override.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    _, remainder = _split_args(list(ctx.args))
    args = SimpleNamespace(
        envlist=envlist,
        pytest_args=pytest_args,
        continue_on_missing=continue_on_missing,
        skip_registry_sync=skip_registry_sync,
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
    return _run(args, remainder)


def _run(args, remainder: List[str]) -> int:
    """Internal helper for run."""
    root = repo_root()
    evidence = EvidenceSession.from_args(
        root=root,
        args=args,
        log_name='legacy-matrix.log',
        metadata={'tool': 'run_legacy_matrix'},
    )
    if args.envlist == 'py36,py37' and evidence.evidence_dir:
        record_assumption(
            evidence.evidence_dir,
            context='envlist not overridden',
            decision='use legacy default envlist py36,py37',
            alternatives=['explicit --envlist'],
            reason='ensure legacy smoke coverage without manual input',
        )

    run_args = [
        sys.executable,
        'scripts/run/run_matrix_tests.py',
        '--envlist',
        args.envlist,
        '--fast',
        '--no-coverage',
        '--no-cov-fail',
    ]
    if args.continue_on_missing:
        run_args.append('--continue-on-missing')
    if args.skip_registry_sync:
        run_args.append('--skip-registry-sync')
    if args.pytest_args:
        for item in args.pytest_args:
            run_args.extend(['--pytest-args', item])
    if remainder:
        run_args.append('--')
        run_args.extend(remainder)
    if evidence.evidence_dir:
        run_args.extend(['--evidence-dir', str(evidence.evidence_dir)])

    evidence.emit('Running legacy matrix smoke...')
    exit_code = evidence.run_command(run_args, env=None, cwd=root)
    status = 'success' if exit_code == 0 else 'failed'
    evidence.record_latest(
        'legacy_matrix',
        extra={'status': status, 'exit_code': exit_code, 'envlist': args.envlist},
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
