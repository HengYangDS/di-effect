"""Normalize trailing blank lines in Markdown files."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace
from typing import List
from typing import Optional

from scripts._shared._bootstrap import bootstrap_script
from scripts._shared._config import CONFIG_OPTION
from scripts._shared._config import CONFIG_SECTION_OPTION
from scripts._shared._config import LOG_JSON_OPTION
from scripts._shared._config import apply_cli_options
from scripts._shared._logging import emit_line
from scripts._shared._text_io import read_text
from scripts._shared._text_io import write_text
from scripts._shared._typer import run_app
from scripts._shared._typer import typer

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

ROOT = SCRIPT_ROOT

EXCLUDE_DIRS = {
    '.git',
    '.venv',
    'venv',
    'node_modules',
    'dist',
    'build',
    '.tox',
    'var',
}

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
    if paths:
        return _expand_paths(paths)
    paths: List[Path] = []
    for path in ROOT.rglob('*.md'):
        rel = path.relative_to(ROOT)
        if any(part in EXCLUDE_DIRS for part in rel.parts):
            continue
        paths.append(path)
    return paths


def _expand_paths(paths: List[Path]) -> List[Path]:
    expanded: List[Path] = []
    seen = set()
    for path in paths:
        resolved = path if path.is_absolute() else (ROOT / path).resolve()
        if resolved.is_dir():
            for md_path in resolved.rglob('*.md'):
                if _is_excluded(md_path):
                    continue
                if md_path not in seen:
                    seen.add(md_path)
                    expanded.append(md_path)
            continue
        if resolved.suffix.lower() != '.md':
            continue
        if _is_excluded(resolved):
            continue
        if resolved not in seen:
            seen.add(resolved)
            expanded.append(resolved)
    return expanded


def _is_excluded(path: Path) -> bool:
    try:
        rel = path.relative_to(ROOT)
    except ValueError:
        return False
    return any(part in EXCLUDE_DIRS for part in rel.parts)


def _normalize(text: str) -> str:
    lines = text.splitlines()
    while lines and lines[-1] == '':
        lines.pop()
    if not lines:
        return ''
    return '\n'.join(lines) + '\n'


def _run(args: SimpleNamespace) -> int:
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
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
