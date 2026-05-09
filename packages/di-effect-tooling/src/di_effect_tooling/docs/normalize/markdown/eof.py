"""Normalize trailing blank lines in Markdown files."""

# ruff: noqa: I001

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Optional
from di_effect_compat.typing.dynamic import DynamicValue
from di_effect_stdlib.io.path_scan import DEFAULT_SKIP_PARTS
from di_effect_stdlib.io.path_scan import DEFAULT_SKIP_ROOTS
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.docs.runtime.paths import resolve_doc_paths
from di_effect_tooling.repo.runtime.artifacts.writing.text import write_text_path
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.cli.runtime_support.contracts.surface import check_option

# ============================================================================
# Bootstrap
# ============================================================================

ROOT = repo_root()

# ============================================================================
# Types and Constants
# ============================================================================

EXCLUDE_ROOTS = set(DEFAULT_SKIP_ROOTS)
EXCLUDE_PARTS = set(DEFAULT_SKIP_PARTS)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Normalize trailing blank lines in markdown files.', add_completion=False)

PATHS_ARGUMENT = typer.Argument(
    None,
    help='Files or directories to normalize (defaults to repo scan).',
)


@app.command()
def run(
    ctx: typer.Context,
    check: bool = check_option(help_text='Check only; no files are modified.'),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
    paths: List[Path] = PATHS_ARGUMENT,
) -> int:
    """Run the command."""
    return run_local_prepared_command(
        locals(),
        runner=_run,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _iter_markdown_files(paths: List[Path]) -> List[Path]:
    return resolve_doc_paths(
        ROOT,
        paths=paths or [ROOT],
        repo_root=ROOT,
        skip_roots=EXCLUDE_ROOTS,
        skip_parts=EXCLUDE_PARTS,
    )


def _normalize(text: str) -> str:
    lines = text.splitlines()
    while lines and lines[-1] == '':
        lines.pop()
    if not lines:
        return ''
    return '\n'.join(lines) + '\n'


def _run(args: DynamicValue) -> int:
    changed: List[Path] = []
    for path in _iter_markdown_files(args.paths):
        text = read_text(path, encoding='utf-8')
        normalized = _normalize(text)
        if normalized != text:
            changed.append(path)
            if not args.check:
                write_text_path(path, normalized, encoding='utf-8', newline='\n')

    if changed:
        if args.check:
            for path in changed:
                emit_line(f'Needs EOF cleanup: {path.relative_to(ROOT)}')
            return 1
        for path in changed:
            emit_line(f'Normalized EOF: {path.relative_to(ROOT)}')
        return 0
    return 0


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
