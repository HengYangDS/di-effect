"""Repository examples workflow command.

Responsibility: Run the canonical repository example sweep through package-owned workflow control.
Usage: Run through ``di-effect repo workflow examples`` or import ``run_examples`` in tests.
Boundary: Example selection and orchestration only; concrete examples own their behavior.
"""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from typing import List
from typing import Optional
from typing import Sequence

from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.evidence.assumptions import record_assumption
from di_effect_tooling.evidence.location import EVIDENCE_DIR_OPTION
from di_effect_tooling.evidence.location import EVIDENCE_TAG_OPTION
from di_effect_tooling.evidence.location import validate_evidence_options
from di_effect_tooling.evidence.session import EvidenceSession
from di_effect_tooling.evidence.session import finalize_evidence_run
from di_effect_tooling.repo.runtime.arguments.access import namespace_optional_str
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_required_command_plane_tool_command,
)
from di_effect_tooling.repo.runtime.paths.pythonpath import apply_pythonpath
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.workflow.execution.support.evidence import make_evidence_execute
from di_effect_tooling.workflow.execution.support.steps import run_labeled_steps_serial

# ============================================================================
# Types and Constants
# ============================================================================

_DEFAULT_EXAMPLES = (
    'examples/foundations/dependency_injection/injector_basics.py',
    'examples/foundations/dependency_injection/injector_async.py',
    'examples/orchestration/web_flask.py',
    'examples/dsl_and_pipelines/pipeline_hello_world.py',
    'examples/data_ingestion/connectors/dataframe.py',
    'examples/data_ingestion/connectors/rdbms.py',
)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Run the repository examples sweep.', add_completion=False)

_EXAMPLE_OPTION = typer.Option(
    None,
    '--example',
    help='Focused dotted example module or repo-relative example path. Repeatable.',
)


@app.command(help='Run the repository examples sweep.')
def run(
    ctx: typer.Context,
    verbose_output: bool = typer.Option(False, '--verbose-output', help='Print PYTHONPATH.'),
    example: Optional[List[str]] = _EXAMPLE_OPTION,
    evidence_dir: Optional[str] = EVIDENCE_DIR_OPTION,
    evidence_tag: Optional[str] = EVIDENCE_TAG_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the repository examples sweep."""
    return run_local_prepared_command(locals(), runner=run_examples)


# ============================================================================
# Public API
# ============================================================================


def run_examples(args: object, *, root: Optional[Path] = None) -> int:
    """Execute the repository example sweep."""
    validate_evidence_options(
        namespace_optional_str(args, 'evidence_dir'),
        namespace_optional_str(args, 'evidence_tag'),
    )
    root_path = Path(root).resolve() if root is not None else repo_root()
    env = apply_pythonpath(root=root_path)
    evidence = EvidenceSession.from_args(
        root=root_path,
        args=args,
        log_name='examples.log',
        metadata={'tool': 'workflow_examples'},
    )
    selected = tuple(getattr(args, 'example', ()) or ())
    if getattr(args, 'verbose_output', False):
        evidence.emit(f'PYTHONPATH={env["PYTHONPATH"]}')
    if evidence.evidence_dir and not selected:
        record_assumption(
            evidence.evidence_dir,
            context='example list not overridden',
            decision='use default example set',
            alternatives=['pass --example for focused execution'],
            reason='ensure a stable baseline example sweep',
        )
    try:
        steps = _example_steps(root_path, selected_examples=selected)
        execute = make_evidence_execute(evidence)
        exit_code = run_labeled_steps_serial(
            steps,
            cwd=root_path,
            env=env,
            emit=evidence.emit,
            execute=execute,
            emit_failure=False,
        )
        if exit_code != 0:
            finalize_evidence_run(
                evidence,
                'examples',
                exit_code=exit_code,
                extra={'workflow': 'examples'},
            )
            return exit_code
        evidence.emit('Examples completed successfully.')
        finalize_evidence_run(
            evidence,
            'examples',
            exit_code=0,
            extra={'workflow': 'examples'},
        )
        return 0
    except (FileNotFoundError, RuntimeError, TypeError, ValueError) as exc:
        evidence.emit(f'ERROR: {exc}')
        finalize_evidence_run(
            evidence,
            'examples',
            exit_code=1,
            extra={'workflow': 'examples'},
        )
        return 1


# ============================================================================
# Private Helpers
# ============================================================================


def _example_steps(root: Path, *, selected_examples: Sequence[str] = ()) -> list:
    example_paths = tuple(_selected_example_paths(root, selected_examples)) or tuple(
        root / item for item in _DEFAULT_EXAMPLES
    )
    steps = []
    for path in example_paths:
        if not path.exists():
            raise FileNotFoundError(f'Example not found: {path}')
        steps.append({'label': f'Running {path}', 'command': [sys.executable, str(path)]})
    if not selected_examples:
        command = build_required_command_plane_tool_command(
            'repo.workflow.wsgi-service',
            '--smoke-test',
            '--port',
            '0',
            python_executable=sys.executable,
        )
        steps.append({'label': 'Running WSGI service smoke', 'command': command})
    return steps


def _selected_example_paths(root: Path, selected_examples: Sequence[str]) -> list:
    paths = []
    for raw in selected_examples:
        token = str(raw or '').strip()
        if not token:
            continue
        relative = token.replace('.', '/') if '/' not in token and '\\' not in token else token
        if not relative.endswith('.py'):
            relative = f'{relative}.py'
        paths.append(root / relative)
    return paths


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
