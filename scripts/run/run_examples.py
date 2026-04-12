"""Run example scripts with the repo PYTHONPATH."""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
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
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.pythonpath import apply_pythonpath
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.workflow.evidence import make_evidence_execute
from di_effect_tooling.workflow.steps import run_labeled_steps_serial

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Run di-effect examples.', add_completion=False)


@app.command()
def run(
    ctx: typer.Context,
    verbose_output: bool = typer.Option(False, '--verbose-output', help='Print PYTHONPATH.'),
    evidence_dir: Optional[str] = EVIDENCE_DIR_OPTION,
    evidence_tag: Optional[str] = EVIDENCE_TAG_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the command."""
    args = prepare_cli_args(
        ctx,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
        verbose_output=verbose_output,
        evidence_dir=evidence_dir,
        evidence_tag=evidence_tag,
    )
    return _run(args)


def _run(args) -> int:
    """Execute the prepared command."""
    validate_evidence_options(args.evidence_dir, args.evidence_tag)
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
        [sys.executable, str(root / 'examples' / 'foundations' / 'injector_basics.py')],
        [sys.executable, str(root / 'examples' / 'foundations' / 'injector_async.py')],
        [sys.executable, str(root / 'examples' / 'orchestration' / 'web_flask.py')],
        [sys.executable, str(root / 'examples' / 'dsl_and_pipelines' / 'pipeline_hello_world.py')],
        [sys.executable, str(root / 'examples' / 'data_ingestion' / 'dataframe_io.py')],
        [sys.executable, str(root / 'examples' / 'data_ingestion' / 'rdbms_connector.py')],
        [
            sys.executable,
            str(root / 'scripts' / 'run' / 'run_wsgi_service.py'),
            '--smoke-test',
            '--port',
            '0',
        ],
    ]
    if evidence.evidence_dir:
        record_assumption(
            evidence.evidence_dir,
            context='example list not overridden',
            decision='use default example set',
            alternatives=['custom example list'],
            reason='ensure a stable baseline example sweep',
        )

    steps = []
    for command in examples:
        example_path = Path(command[1])
        if not example_path.exists():
            raise FileNotFoundError(f'Example not found: {example_path}')
        steps.append({'label': 'Running {0}'.format(example_path), 'command': command})

    execute = make_evidence_execute(evidence)
    exit_code = run_labeled_steps_serial(
        steps,
        cwd=root,
        env=env,
        emit=evidence.emit,
        execute=execute,
        emit_failure=False,
    )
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


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
