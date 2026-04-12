"""Run mutation tests using mutmut (optional)."""

# ============================================================================
# Imports
# ============================================================================

import os
from pathlib import Path
from types import SimpleNamespace
from typing import List
from typing import Optional

from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import prepare_cli_args
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.evidence.session import EVIDENCE_DIR_OPTION
from di_effect_tooling.evidence.session import EVIDENCE_TAG_OPTION
from di_effect_tooling.evidence.session import EvidenceSession
from di_effect_tooling.evidence.session import record_assumption
from di_effect_tooling.evidence.session import validate_evidence_options
from di_effect_tooling.process.commands import require_executable
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.layout import CORE_PACKAGE
from di_effect_tooling.repo.packages import package_module_path
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.workflow.evidence import make_evidence_execute
from di_effect_tooling.workflow.steps import run_labeled_command

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Run mutation tests with mutmut.',
    add_completion=False,
    context_settings={'allow_extra_args': True, 'ignore_unknown_options': True},
)

PATHS_OPTION = typer.Option(None, '--paths', help='Paths to mutate.')

RUNNER_OPTION = typer.Option(None, '--runner', help='Mutmut runner command.')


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
    """Run the command."""
    remainder = list(getattr(ctx, 'args', []))
    if remainder and remainder[0] == '--':
        remainder = remainder[1:]
    args = prepare_cli_args(
        ctx,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
        paths=paths,
        runner=runner,
        evidence_dir=evidence_dir,
        evidence_tag=evidence_tag,
        remainder=remainder,
    )
    return _run(args)


def _run(args: SimpleNamespace) -> int:
    """Execute mutation tests with prepared arguments."""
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
    mutmut = require_executable('mutmut', install_hint='Install it with: pip install mutmut')
    if not mutmut:
        evidence.emit('mutmut is not installed. Install it with: pip install mutmut')
        evidence.record_latest(
            'mutation_tests',
            extra={'status': 'failed', 'exit_code': 1, 'reason': 'mutmut_missing'},
        )
        evidence.close(status='failed', exit_code=1)
        return 1

    paths = args.paths or [str(package_module_path(CORE_PACKAGE, root))]
    runner = args.runner or (
        'python -m scripts.run.run_tests --fast --skip-registry-sync --no-env-file '
        '--pytest-args tests/unit/di_effect_core'
    )
    if args.paths is None and evidence.evidence_dir:
        record_assumption(
            evidence.evidence_dir,
            context='mutation paths not provided',
            decision=f'use {CORE_PACKAGE} default path',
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
    cmd.extend(args.remainder)

    execute = make_evidence_execute(evidence)
    exit_code = run_labeled_command(
        'Running mutation tests',
        cmd,
        cwd=root,
        env=env,
        emit=evidence.emit,
        execute=execute,
        emit_failure=False,
    )
    status = 'success' if exit_code == 0 else 'failed'
    evidence.record_latest(
        'mutation_tests',
        extra={'status': status, 'exit_code': exit_code},
    )
    evidence.close(status=status, exit_code=exit_code)
    return exit_code


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
