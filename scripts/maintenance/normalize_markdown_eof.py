"""Normalize trailing blank lines in Markdown files."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace
from typing import List
from typing import Optional

from di_effect_stdlib.io.path_scan import DEFAULT_SKIP_PARTS
from di_effect_stdlib.io.path_scan import DEFAULT_SKIP_ROOTS
from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.io.text import write_text
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.docs.paths import resolve_doc_paths
from di_effect_tooling.repo.bootstrap import bootstrap_script

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

ROOT = SCRIPT_ROOT

EXCLUDE_ROOTS = DEFAULT_SKIP_ROOTS
EXCLUDE_PARTS = DEFAULT_SKIP_PARTS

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
    check: bool = typer.Option(False, '--check', help='Check only; no files are modified.'),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
    paths: List[Path] = PATHS_ARGUMENT,
) -> int:
    """Run the command."""
    args = SimpleNamespace(check=check, paths=paths)
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    return _run(args)


# ============================================================================
# Helpers
# ============================================================================


def _iter_markdown_files(paths: List[Path]) -> List[Path]:
    """Iterate markdown files."""
    return resolve_doc_paths(
        ROOT,
        paths=paths or [ROOT],
        repo_root=ROOT,
        skip_roots=EXCLUDE_ROOTS,
        skip_parts=EXCLUDE_PARTS,
    )


def _normalize(text: str) -> str:
    """Normalize."""
    lines = text.splitlines()
    while lines and lines[-1] == '':
        lines.pop()
    if not lines:
        return ''
    return '\n'.join(lines) + '\n'


def _run(args: SimpleNamespace) -> int:
    """Run."""
    changed: List[Path] = []
    for path in _iter_markdown_files(args.paths):
        text = read_text(path, encoding='utf-8')
        normalized = _normalize(text)
        if normalized != text:
            changed.append(path)
            if not args.check:
                write_text(path, normalized, encoding='utf-8', newline='\n')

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


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
