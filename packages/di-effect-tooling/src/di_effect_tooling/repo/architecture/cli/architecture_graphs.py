"""Package-owned CLI surface for the architecture graph workflow.

Responsibility: expose the canonical architecture graph workflow command and persist summary
artifacts.
Usage: invoke via `di-effect repo architecture graphs`.
Boundary: CLI option binding plus workflow orchestration only; individual tool execution lives in
sibling package modules.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Callable
from typing import Dict
from typing import List
from typing import Optional
from typing import Tuple

from typing_extensions import TypedDict

import di_effect_tooling.lint.cli.import_linter as import_linter
import di_effect_tooling.repo.architecture.cli.grimp as grimp
import di_effect_tooling.repo.architecture.cli.pyan as pyan
import di_effect_tooling.repo.architecture.cli.pydeps as pydeps
import di_effect_tooling.repo.architecture.cli.pyreverse as pyreverse
import di_effect_tooling.tools.likec4.command as likec4
from di_effect_compat.typing.dynamic import DynamicValue
from di_effect_stdlib.io.paths import format_path
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.git.commands.changes import git_changed_files
from di_effect_tooling.git.commands.changes import resolve_diff_base
from di_effect_tooling.process.commands.argv import build_module_command
from di_effect_tooling.repo.artifact_defaults import DIAGRAMS_GRIMP_DIR
from di_effect_tooling.repo.artifact_defaults import DIAGRAMS_LIKEC4_DIR
from di_effect_tooling.repo.artifact_defaults import DIAGRAMS_PYAN_DIR
from di_effect_tooling.repo.artifact_defaults import DIAGRAMS_PYDEPS_DIR
from di_effect_tooling.repo.artifact_defaults import DIAGRAMS_PYREVERSE_DIR
from di_effect_tooling.repo.paths.output import ensure_output_dir
from di_effect_tooling.repo.paths.resolution import resolve_repo_path
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace
from di_effect_tooling.repo.runtime.artifacts.writing.json_mapping import write_json_mapping_path
from di_effect_tooling.repo.runtime.artifacts.writing.text import write_text_path
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_module_command,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.runtime.shape import mapping_sequence
from di_effect_tooling.workflow.opportunity.reporting import build_report_payload

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_PACKAGE = 'di_effect_core'
DEFAULT_SOURCE = Path('packages/di-effect-core/src')
DEFAULT_LIKEC4_DIR = Path('tools/likec4/models')
DEFAULT_LIKEC4_OUTDIR = Path(DIAGRAMS_LIKEC4_DIR)
DEFAULT_SUMMARY = Path('var/reports/architecture/graph-summary.json')
DEFAULT_SKIP_MARKER = Path('architecture-graphs-skip')
_STEP_EXCEPTION_TYPES = (
    RuntimeError,
    OSError,
    ValueError,
    KeyError,
    TypeError,
    AttributeError,
)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Generate architecture graphs with repo defaults.', add_completion=False)

_PACKAGE_OPTION = typer.Option(
    DEFAULT_PACKAGE,
    '--package',
    help='Base package/module name for graph tools.',
)

_SOURCE_OPTION = typer.Option(
    DEFAULT_SOURCE,
    '--source',
    help='Source directory for pydeps/pyan.',
)

_LIKEC4_DIR_OPTION = typer.Option(
    DEFAULT_LIKEC4_DIR,
    '--likec4-dir',
    help='Directory containing LikeC4 models.',
)

_LIKEC4_OUTDIR_OPTION = typer.Option(
    DEFAULT_LIKEC4_OUTDIR,
    '--likec4-outdir',
    help='LikeC4 Mermaid output directory.',
)

_SUMMARY_OPTION = typer.Option(
    DEFAULT_SUMMARY,
    '--summary',
    help='Summary report path.',
)

_CONTINUE_OPTION = typer.Option(
    False,
    '--continue-on-error',
    help='Continue running steps even when a command fails.',
)

_CHANGED_ONLY_OPTION = typer.Option(
    False,
    '--changed-only',
    help='Skip when no relevant changes are detected.',
)

_BASE_OPTION = typer.Option(
    None,
    '--base',
    help='Base git ref for diff when using --changed-only.',
)

_HEAD_OPTION = typer.Option(
    None,
    '--head',
    help='Head git ref for diff when using --changed-only.',
)

_SKIP_LIKEC4_OPTION = typer.Option(False, '--skip-likec4', help='Skip LikeC4 generation.')

_SKIP_IMPORT_LINTER_OPTION = typer.Option(
    False,
    '--skip-import-linter',
    help='Skip Import Linter checks.',
)

_SKIP_GRIMP_OPTION = typer.Option(False, '--skip-grimp', help='Skip Grimp export.')

_SKIP_PYDEPS_OPTION = typer.Option(False, '--skip-pydeps', help='Skip pydeps export.')

_SKIP_PYAN_OPTION = typer.Option(False, '--skip-pyan', help='Skip pyan export.')

_SKIP_PYREVERSE_OPTION = typer.Option(False, '--skip-pyreverse', help='Skip Pyreverse export.')


@app.command('run')
def run_command(
    ctx: typer.Context,
    package: str = _PACKAGE_OPTION,
    source: Path = _SOURCE_OPTION,
    likec4_dir: Path = _LIKEC4_DIR_OPTION,
    likec4_outdir: Path = _LIKEC4_OUTDIR_OPTION,
    summary: Path = _SUMMARY_OPTION,
    continue_on_error: bool = _CONTINUE_OPTION,
    changed_only: bool = _CHANGED_ONLY_OPTION,
    base: Optional[str] = _BASE_OPTION,
    head: Optional[str] = _HEAD_OPTION,
    skip_likec4: bool = _SKIP_LIKEC4_OPTION,
    skip_import_linter: bool = _SKIP_IMPORT_LINTER_OPTION,
    skip_grimp: bool = _SKIP_GRIMP_OPTION,
    skip_pydeps: bool = _SKIP_PYDEPS_OPTION,
    skip_pyan: bool = _SKIP_PYAN_OPTION,
    skip_pyreverse: bool = _SKIP_PYREVERSE_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Generate architecture graphs using repo defaults."""
    return run_local_prepared_command(
        locals(),
        runner=run,
    )


# ============================================================================
# Public API
# ============================================================================


def run(args: DynamicValue) -> int:
    """Run the architecture graph workflow."""
    root = repo_root()
    if bool(args.changed_only) and _should_skip_changed_only(root, args):
        return _write_skip_summary(root, args)

    package = str(args.package)
    source = resolve_repo_path(root, str(args.source))
    likec4_dir = resolve_repo_path(root, str(args.likec4_dir))
    likec4_outdir = ensure_output_dir(resolve_repo_path(root, str(args.likec4_outdir)))
    summary_path = resolve_repo_path(root, str(args.summary))
    grimp_dir = ensure_output_dir(resolve_repo_path(root, str(DIAGRAMS_GRIMP_DIR)))
    pydeps_dir = ensure_output_dir(resolve_repo_path(root, str(DIAGRAMS_PYDEPS_DIR)))
    pyan_dir = ensure_output_dir(resolve_repo_path(root, str(DIAGRAMS_PYAN_DIR)))
    pyreverse_dir = ensure_output_dir(resolve_repo_path(root, str(DIAGRAMS_PYREVERSE_DIR)))

    grimp_mermaid = grimp_dir / f'{package}.mmd'
    grimp_dot = grimp_dir / f'{package}.dot'
    pydeps_dot = pydeps_dir / f'{package}.dot'
    pyan_dot = pyan_dir / f'{package}-call-graph.dot'

    summary: Dict[str, object] = build_report_payload(
        {
            'package': package,
            'source': str(source),
            'likec4_dir': str(likec4_dir),
            'likec4_outdir': str(likec4_outdir.resolve()),
            'status': 'ok',
            'steps': [],
        },
        str_fields=('package', 'source', 'likec4_dir', 'likec4_outdir', 'status'),
        list_fields=('steps',),
    )

    step_specs: Tuple[_StepSpec, ...] = (
        {
            'name': 'likec4',
            'skip': bool(args.skip_likec4),
            'command': _display_command(
                'di_effect_tooling.tools.likec4.command',
                '--',
                'gen',
                'mermaid',
                str(likec4_dir),
                '--outdir',
                str(likec4_outdir),
            ),
            'outputs': {'outdir': str(likec4_outdir)},
            'runner': lambda: likec4.run_prepared(
                RuntimeNamespace(
                    cwd=None,
                    install=True,
                    force_install=False,
                    command=['gen', 'mermaid', str(likec4_dir), '--outdir', str(likec4_outdir)],
                )
            ),
        },
        {
            'name': 'import_linter',
            'skip': bool(args.skip_import_linter),
            'command': _display_command('di_effect_tooling.lint.cli.import_linter'),
            'outputs': {},
            'runner': lambda: import_linter.run(
                RuntimeNamespace(
                    config=root / import_linter.DEFAULT_CONFIG,
                    contract=None,
                    cache_dir=root / import_linter.DEFAULT_CACHE_DIR,
                    cache=True,
                )
            ),
        },
        {
            'name': 'grimp',
            'skip': bool(args.skip_grimp),
            'command': _display_command(
                'di_effect_tooling.repo.architecture.cli.grimp',
                package,
                '--mermaid',
                str(grimp_mermaid),
                '--graphviz',
                str(grimp_dot),
            ),
            'outputs': {
                'json': str(grimp_dir / 'import-graph.json'),
                'mermaid': str(grimp_mermaid),
                'dot': str(grimp_dot),
            },
            'runner': lambda: grimp.run(
                RuntimeNamespace(
                    packages=[package],
                    output=resolve_repo_path(root, str(grimp.DEFAULT_OUTPUT)),
                    include_external=False,
                    include_type_checking=False,
                    cache=True,
                    cache_dir=resolve_repo_path(root, str(grimp.DEFAULT_CACHE_DIR)),
                    mermaid=grimp_mermaid,
                    graphviz=grimp_dot,
                )
            ),
        },
        {
            'name': 'pydeps',
            'skip': bool(args.skip_pydeps),
            'command': _display_command(
                'di_effect_tooling.repo.architecture.cli.pydeps',
                str(source),
                '--dot-output',
                str(pydeps_dot),
            ),
            'outputs': {'dot': str(pydeps_dot)},
            'runner': lambda: pydeps.run(
                RuntimeNamespace(
                    targets=[str(source)],
                    dot_output=pydeps_dot,
                    no_output=True,
                    no_show=True,
                    pylib=False,
                    max_bacon=None,
                    max_module_depth=None,
                )
            ),
        },
        {
            'name': 'pyan',
            'skip': bool(args.skip_pyan),
            'command': _display_command(
                'di_effect_tooling.repo.architecture.cli.pyan',
                str(source),
                '--output',
                str(pyan_dot),
                '--format',
                'dot',
            ),
            'outputs': {'dot': str(pyan_dot)},
            'runner': lambda: pyan.run(
                RuntimeNamespace(
                    targets=[source],
                    output=pyan_dot,
                    output_format='dot',
                    uses=True,
                    defines=False,
                    grouped=True,
                    colored=True,
                    annotated=True,
                    exclude=None,
                )
            ),
        },
        {
            'name': 'pyreverse',
            'skip': bool(args.skip_pyreverse),
            'command': _display_command(
                'di_effect_tooling.repo.architecture.cli.pyreverse',
                package,
                '--format',
                'mmd',
            ),
            'outputs': {'output': str(pyreverse_dir)},
            'runner': lambda: pyreverse.run(
                RuntimeNamespace(
                    packages=[package],
                    output_dir=pyreverse_dir,
                    project='di-effect',
                    output_format='mmd',
                )
            ),
        },
    )

    for spec in step_specs:
        if bool(spec['skip']):
            _append_step(summary, name=str(spec['name']), status='skipped')
            continue

        error_message: Optional[str] = None
        try:
            return_code = spec['runner']()
        except _STEP_EXCEPTION_TYPES as exc:
            return_code = 1
            error_message = _format_step_exception(exc)
            emit_line('{} failed: {}'.format(spec['name'], error_message))
        status = 'ok' if return_code == 0 else 'failed'
        _append_step(
            summary,
            name=str(spec['name']),
            status=status,
            exit_code=int(return_code),
            command=[str(token) for token in spec['command']],
            outputs=spec['outputs'],
            error=error_message,
        )
        if return_code == 0:
            continue
        summary['status'] = 'failed'
        _write_summary(summary, summary_path, root=root)
        if not bool(args.continue_on_error):
            return int(return_code)

    _write_summary(summary, summary_path, root=root)
    return 0


# ============================================================================
# Private Helpers
# ============================================================================


class _StepSpec(TypedDict):
    name: str
    skip: bool
    command: List[str]
    outputs: Dict[str, str]
    runner: Callable[[], int]


def _append_step(
    summary: Dict[str, object],
    *,
    name: str,
    status: str,
    exit_code: Optional[int] = None,
    command: Optional[List[str]] = None,
    outputs: Optional[Dict[str, str]] = None,
    error: Optional[str] = None,
) -> None:
    step: Dict[str, object] = {'name': name, 'status': status}
    if exit_code is not None:
        step['exit_code'] = exit_code
    if command is not None:
        step['command'] = command
    if outputs:
        step['outputs'] = outputs
    if error:
        step['error'] = error
    steps = mapping_sequence(summary.get('steps'))
    steps.append(step)
    summary['steps'] = steps


def _display_command(module: str, *args: str) -> List[str]:
    command = build_command_plane_module_command(module, *args)
    if command is not None:
        return command
    return build_module_command(module, *args)


def _format_step_exception(exc: Exception) -> str:
    if isinstance(exc, KeyError) and exc.args:
        return str(exc.args[0])
    message = str(exc)
    if message:
        return message
    return exc.__class__.__name__


def _write_summary(summary: Dict[str, object], path: Path, *, root: Path) -> None:
    output_path = write_json_mapping_path(path, summary, encoding='utf-8')
    emit_line(f'Summary: {format_path(output_path, root)}')


def _write_skip_summary(root: Path, args: DynamicValue) -> int:
    reason = 'No relevant architecture changes detected; skipping graph generation.'
    steps: List[Dict[str, object]] = [
        {'name': 'change_detection', 'status': 'skipped'},
    ]
    summary = build_report_payload(
        {
            'package': args.package,
            'status': 'skipped',
            'reason': reason,
            'steps': steps,
        },
        str_fields=('package', 'status', 'reason'),
        list_fields=('steps',),
    )
    marker_path = write_text_path(
        resolve_repo_path(root, str(DEFAULT_SKIP_MARKER)),
        reason + '\n',
        encoding='utf-8',
    )
    emit_line(reason)
    emit_line(f'Skip marker: {format_path(marker_path, root)}')
    _write_summary(summary, resolve_repo_path(root, str(args.summary)), root=root)
    return 0


def _should_skip_changed_only(root: Path, args: DynamicValue) -> bool:
    base = resolve_diff_base(root, args.base)
    changed = git_changed_files(root, base, args.head)
    if changed is None:
        emit_line('Unable to resolve git diff; running full architecture graphs.')
        return False
    if not changed:
        return True
    targets = [
        root / 'packages',
        resolve_repo_path(root, str(args.likec4_dir)),
    ]
    for rel in changed:
        path = (root / rel).resolve()
        if any(_is_under(path, target) for target in targets):
            return False
    return True


def _is_under(path: Path, root: Path) -> bool:
    try:
        path.relative_to(root)
    except ValueError:
        return False
    return True


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
