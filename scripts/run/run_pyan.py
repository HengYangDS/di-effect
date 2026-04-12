"""Run pyan call graph generation with repo defaults."""

# ============================================================================
# Imports
# ============================================================================

from fnmatch import fnmatch
from pathlib import Path
from typing import Any
from typing import Iterable
from typing import List
from typing import Optional

from di_effect_stdlib.io.path_scan import DEFAULT_SKIP_PARTS
from di_effect_stdlib.io.path_scan import iter_repo_paths_by_suffix
from di_effect_stdlib.io.text import write_text
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import prepare_cli_args
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.diagrams_artifact_defaults import DIAGRAMS_PYAN_CALL_GRAPH_DOT
from di_effect_tooling.repo.paths.formatting import format_path
from di_effect_tooling.repo.paths.output import ensure_output_file

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
DEFAULT_OUTPUT = SCRIPT_ROOT / Path(DIAGRAMS_PYAN_CALL_GRAPH_DOT)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Run pyan call graph generation.', add_completion=False)

_TARGETS_ARG = typer.Argument(
    ...,
    help='Files or directories to analyze.',
)
_OUTPUT_OPTION = typer.Option(
    DEFAULT_OUTPUT,
    '--output',
    '-o',
    help='Output file path.',
)
_FORMAT_OPTION = typer.Option(
    'dot',
    '--format',
    help='Output format (dot, svg, html).',
)
_USES_OPTION = typer.Option(
    True,
    '--uses/--no-uses',
    help='Include uses edges.',
)
_DEFINES_OPTION = typer.Option(
    False,
    '--defines/--no-defines',
    help='Include defines edges.',
)
_GROUPED_OPTION = typer.Option(
    True,
    '--grouped/--no-grouped',
    help='Group nodes by module.',
)
_COLORED_OPTION = typer.Option(
    True,
    '--colored/--no-colored',
    help='Color nodes by module.',
)
_ANNOTATED_OPTION = typer.Option(
    True,
    '--annotated/--no-annotated',
    help='Annotate nodes with file paths.',
)
_EXCLUDE_OPTION = typer.Option(
    None,
    '--exclude',
    help='Glob pattern(s) to exclude from analysis.',
)


@app.command()
def run(  # noqa: PLR0913 - CLI options surface
    ctx: typer.Context,
    targets: List[Path] = _TARGETS_ARG,
    output: Path = _OUTPUT_OPTION,
    format: str = _FORMAT_OPTION,
    uses: bool = _USES_OPTION,
    defines: bool = _DEFINES_OPTION,
    grouped: bool = _GROUPED_OPTION,
    colored: bool = _COLORED_OPTION,
    annotated: bool = _ANNOTATED_OPTION,
    exclude: Optional[List[str]] = _EXCLUDE_OPTION,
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
        targets=targets,
        output=output,
        format=format,
        uses=uses,
        defines=defines,
        grouped=grouped,
        colored=colored,
        annotated=annotated,
        exclude=exclude,
    )
    return _run(args)


def _run(args) -> int:
    """Execute the prepared command."""
    pyan = _load_pyan()
    if pyan is None:
        emit_line('pyan is not available. Install pyan3 first.')
        return 1

    files = _iter_py_files(
        [Path(path).resolve() for path in args.targets],
        exclude_patterns=args.exclude or [],
    )
    if not files:
        emit_line('No Python files found for pyan targets.')
        return 1

    output_path = ensure_output_file(args.output)

    graph = pyan.create_callgraph(
        filenames=[str(path) for path in files],
        format=args.format,
        draw_uses=args.uses,
        draw_defines=args.defines,
        colored=args.colored,
        grouped=args.grouped,
        nested_groups=args.grouped,
        annotated=args.annotated,
    )

    write_text(output_path, graph, encoding='utf-8')
    emit_line(f'Output: {format_path(output_path, SCRIPT_ROOT)}')
    return 0


# ============================================================================
# Helpers
# ============================================================================


def _should_skip_parts(path: Path) -> bool:
    """Return whether skip parts."""
    return any(part.lower() in DEFAULT_SKIP_PARTS for part in path.parts)


def _matches_exclude(path: Path, *, exclude_patterns: List[str]) -> bool:
    """Matches exclude."""
    if not exclude_patterns:
        return False
    posix_path = path.as_posix()
    return any(fnmatch(posix_path, pattern) for pattern in exclude_patterns)


def _iter_py_files(paths: Iterable[Path], *, exclude_patterns: List[str]) -> List[Path]:
    """Iterate py files."""
    files: List[Path] = []
    for path in paths:
        if path.is_file() and path.suffix == '.py':
            if _should_skip_parts(path) or _matches_exclude(
                path, exclude_patterns=exclude_patterns
            ):
                continue
            files.append(path)
            continue
        if not path.is_dir():
            continue
        if _should_skip_parts(path):
            continue
        for child in iter_repo_paths_by_suffix(path, suffixes=['.py']):
            if _matches_exclude(child, exclude_patterns=exclude_patterns):
                continue
            files.append(child)
    return sorted(set(files))


def _load_pyan() -> Optional[Any]:
    """Load pyan."""
    try:
        import pyan  # type: ignore
    except ImportError:
        return None
    _patch_pyan_inner_scopes(pyan)
    return pyan


def _patch_pyan_inner_scopes(pyan_module: Any) -> None:
    """Patch pyan inner scopes."""
    executor = pyan_module.anutils.ExecuteInInnerScope
    if getattr(executor, '_di_effect_patched', False):
        return

    original_exit = executor.__exit__

    def safe_enter(self) -> Any:
        analyzer = self.analyzer
        scopename = self.scopename
        analyzer.name_stack.append(scopename)
        inner_ns = analyzer.get_node_of_current_namespace().get_name()
        if inner_ns not in analyzer.scopes:
            analyzer.name_stack.pop()
            self._skip_inner_scope = True
            return self
        self._skip_inner_scope = False
        analyzer.scope_stack.append(analyzer.scopes[inner_ns])
        analyzer.context_stack.append(scopename)
        return self

    def safe_exit(self, errtype, errvalue, traceback) -> bool:
        if getattr(self, '_skip_inner_scope', False):
            return False
        return original_exit(self, errtype, errvalue, traceback)

    executor.__enter__ = safe_enter
    executor.__exit__ = safe_exit
    executor._di_effect_patched = True


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
