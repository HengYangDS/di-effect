"""Generate architecture graphs and summary reports."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace
from typing import Any
from typing import Dict
from typing import List
from typing import Optional

from di_effect_stdlib.config.loaders.files import write_json_document
from di_effect_stdlib.io.text import write_text
from di_effect_stdlib.logging.formatting import utc_now
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import prepare_cli_args
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.git.commands import git_changed_files
from di_effect_tooling.git.commands import resolve_diff_base
from di_effect_tooling.process.commands import build_module_command
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.paths.formatting import format_path
from di_effect_tooling.repo.paths.output import ensure_output_dir
from di_effect_tooling.repo.paths.output import ensure_output_file
from di_effect_tooling.repo.pythonpath import apply_pythonpath
from di_effect_tooling.workflow.steps import run_labeled_command

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
DEFAULT_PACKAGE = 'di_effect_core'
DEFAULT_SOURCE = SCRIPT_ROOT / 'packages' / 'di-effect-core' / 'src'
DEFAULT_LIKEC4_DIR = SCRIPT_ROOT / 'tools' / 'likec4' / 'models'
DEFAULT_LIKEC4_OUTDIR = SCRIPT_ROOT / 'var' / 'artifacts' / 'diagrams' / 'likec4'
DEFAULT_SUMMARY = SCRIPT_ROOT / 'var' / 'reports' / 'architecture' / 'graph-summary.json'
DEFAULT_SKIP_MARKER = 'architecture-graphs-skip'

# ============================================================================
# CLI
# ============================================================================


def _apply_cli_options(ctx: typer.Context, args: Any) -> Any:
    """Apply global CLI options to the parsed args (Compatibility helper)."""
    return prepare_cli_args(ctx, args)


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


@app.command()
def run(  # noqa: PLR0913 - CLI options surface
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
    """Generate architecture graphs using repo defaults.

    Args:
        ctx: Typer context.
        package: Base package/module name for graph tools.
        source: Source directory for pydeps/pyan.
        likec4_dir: Directory containing LikeC4 models.
        likec4_outdir: LikeC4 Mermaid output directory.
        summary: Summary report output path.
        continue_on_error: Whether to continue after failures.
        changed_only: Whether to skip if no relevant changes are detected.
        base: Git base ref for change detection.
        head: Git head ref for change detection.
        skip_likec4: Skip LikeC4 generation.
        skip_import_linter: Skip Import Linter checks.
        skip_grimp: Skip Grimp export.
        skip_pydeps: Skip pydeps export.
        skip_pyan: Skip pyan export.
        skip_pyreverse: Skip Pyreverse export.
        config_path: Optional configuration file path.
        config_section: Optional configuration section name.
        log_json: When True, emit log output as JSON.

    Returns:
        Process exit code, where 0 is success.
    """
    args = prepare_cli_args(
        ctx,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
        package=package,
        source=source,
        likec4_dir=likec4_dir,
        likec4_outdir=likec4_outdir,
        summary=summary,
        continue_on_error=continue_on_error,
        changed_only=changed_only,
        base=base,
        head=head,
        skip_likec4=skip_likec4,
        skip_import_linter=skip_import_linter,
        skip_grimp=skip_grimp,
        skip_pydeps=skip_pydeps,
        skip_pyan=skip_pyan,
        skip_pyreverse=skip_pyreverse,
    )
    return _run(args)


# ============================================================================
# Helpers
# ============================================================================


def _append_step(
    summary: Dict[str, object],
    *,
    name: str,
    status: str,
    returncode: Optional[int] = None,
    command: Optional[List[str]] = None,
    outputs: Optional[Dict[str, str]] = None,
) -> None:
    """Append a step record to the summary payload."""
    step: Dict[str, object] = {'name': name, 'status': status}
    if returncode is not None:
        step['returncode'] = returncode
    if command is not None:
        step['command'] = command
    if outputs:
        step['outputs'] = outputs
    steps = summary.setdefault('steps', [])
    if isinstance(steps, list):
        steps.append(step)


def _write_summary(summary: Dict[str, object], path: Path) -> None:
    """Write the summary report to disk."""
    output_path = ensure_output_file(path)
    write_json_document(
        output_path,
        summary,
        indent=2,
        sort_keys=True,
        encoding='utf-8',
    )
    emit_line(f'Summary: {format_path(output_path, SCRIPT_ROOT)}')


def _is_under(path: Path, root: Path) -> bool:
    """Return True when a path is under the given root."""
    try:
        path.relative_to(root)
    except ValueError:
        return False
    return True


def _should_skip_changed_only(args) -> bool:
    """Return True when changed-only mode should skip execution."""
    base = resolve_diff_base(SCRIPT_ROOT, args.base)
    changed = git_changed_files(SCRIPT_ROOT, base, args.head)
    if changed is None:
        emit_line('Unable to resolve git diff; running full architecture graphs.')
        return False
    if not changed:
        return True
    targets = [
        SCRIPT_ROOT / 'packages',
        Path(args.likec4_dir).resolve(),
    ]
    for rel in changed:
        path = (SCRIPT_ROOT / rel).resolve()
        if any(_is_under(path, root) for root in targets):
            return False
    return True


def _run(args: SimpleNamespace) -> int:
    """Execute architecture graph generation."""
    env = apply_pythonpath()
    if args.changed_only and _should_skip_changed_only(args):
        emit_line('No relevant architecture changes detected; skipping graph generation.')
        summary: Dict[str, object] = {
            'generated_at': utc_now(),
            'package': args.package,
            'status': 'skipped',
            'reason': 'No relevant architecture changes detected; skipping graph generation.',
            'steps': [{'name': 'change_detection', 'status': 'skipped'}],
        }
        marker_path = ensure_output_file(Path(DEFAULT_SKIP_MARKER))
        write_text(marker_path, f'{summary["reason"]}\n', encoding='utf-8')
        emit_line(f'Skip marker: {format_path(marker_path, SCRIPT_ROOT)}')
        _write_summary(summary, Path(args.summary))
        return 0
    summary: Dict[str, object] = {
        'generated_at': utc_now(),
        'package': args.package,
        'source': str(Path(args.source).resolve()),
        'likec4_dir': str(Path(args.likec4_dir).resolve()),
        'likec4_outdir': str(Path(args.likec4_outdir).resolve()),
        'steps': [],
    }

    likec4_outdir = ensure_output_dir(args.likec4_outdir)
    grimp_dir = ensure_output_dir(SCRIPT_ROOT / 'var' / 'artifacts' / 'diagrams' / 'grimp')
    pydeps_dir = ensure_output_dir(SCRIPT_ROOT / 'var' / 'artifacts' / 'diagrams' / 'pydeps')
    pyan_dir = ensure_output_dir(SCRIPT_ROOT / 'var' / 'artifacts' / 'diagrams' / 'pyan')

    grimp_mermaid = grimp_dir / f'{args.package}.mmd'
    grimp_dot = grimp_dir / f'{args.package}.dot'
    pydeps_dot = pydeps_dir / f'{args.package}.dot'
    pyan_dot = pyan_dir / f'{args.package}-call-graph.dot'

    steps = [
        (
            'likec4',
            args.skip_likec4,
            build_module_command(
                'di_effect_tooling.tools.likec4',
                '--',
                'gen',
                'mermaid',
                str(Path(args.likec4_dir).resolve()),
                '--outdir',
                str(likec4_outdir),
            ),
            {'outdir': str(likec4_outdir)},
        ),
        (
            'import_linter',
            args.skip_import_linter,
            build_module_command('scripts.run.run_import_linter'),
            {},
        ),
        (
            'grimp',
            args.skip_grimp,
            build_module_command(
                'scripts.run.run_grimp',
                args.package,
                '--mermaid',
                str(grimp_mermaid),
                '--graphviz',
                str(grimp_dot),
            ),
            {
                'json': str(grimp_dir / 'import-graph.json'),
                'mermaid': str(grimp_mermaid),
                'dot': str(grimp_dot),
            },
        ),
        (
            'pydeps',
            args.skip_pydeps,
            build_module_command(
                'scripts.run.run_pydeps',
                str(Path(args.source).resolve()),
                '--dot-output',
                str(pydeps_dot),
            ),
            {'dot': str(pydeps_dot)},
        ),
        (
            'pyan',
            args.skip_pyan,
            build_module_command(
                'scripts.run.run_pyan',
                str(Path(args.source).resolve()),
                '--output',
                str(pyan_dot),
            ),
            {'dot': str(pyan_dot)},
        ),
        (
            'pyreverse',
            args.skip_pyreverse,
            build_module_command('scripts.run.run_pyreverse', args.package),
            {'output': str(SCRIPT_ROOT / 'var' / 'artifacts' / 'diagrams' / 'pyreverse')},
        ),
    ]

    for name, skip, command, outputs in steps:
        if skip:
            _append_step(summary, name=name, status='skipped')
            continue
        rc = run_labeled_command(
            'Running {0}'.format(name),
            command,
            cwd=SCRIPT_ROOT,
            env=env,
            emit_failure=False,
        )
        status = 'ok' if rc == 0 else 'failed'
        _append_step(
            summary,
            name=name,
            status=status,
            returncode=rc,
            command=command,
            outputs=outputs or None,
        )
        if rc != 0 and not args.continue_on_error:
            _write_summary(summary, Path(args.summary))
            return rc

    _write_summary(summary, Path(args.summary))
    return 0


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Run the CLI entry point."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
