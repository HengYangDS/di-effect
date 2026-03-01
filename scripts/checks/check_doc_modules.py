"""Validate doc commands that invoke local modules."""

# ============================================================================
# Imports
# ============================================================================

import shlex
from pathlib import Path
from types import SimpleNamespace
from typing import Iterable
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_cli.output import emit_line
from di_effect_cli.runtime import run_app
from di_effect_cli.runtime import typer
from di_effect_stdlib.io.text import read_text
from scripts._shared._bootstrap import bootstrap_script
from scripts._shared._config import CONFIG_OPTION
from scripts._shared._config import CONFIG_SECTION_OPTION
from scripts._shared._config import LOG_JSON_OPTION
from scripts._shared._config import apply_cli_options
from scripts._shared._doc_utils import resolve_doc_paths
from scripts._shared._script_utils import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

LOCAL_PREFIXES = ('examples.', 'scripts.')
PLACEHOLDER_MARKERS = ('$', '{', '}', '<', '>', '[', ']')
PLACEHOLDER_TOKENS = ('path.to', 'your_example', 'your.example')

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Validate python -m commands that reference local modules.',
    add_completion=False,
)

_PATHS_ARG = typer.Argument(
    None,
    help='Markdown files or directories to scan (defaults to docs/examples/README).',
)


@app.command()
def run(
    ctx: typer.Context,
    paths: Optional[List[str]] = _PATHS_ARG,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Validate local module references in doc commands.

    Args:
        ctx: Typer context.
        paths: Optional markdown file or directory paths to scan.
        config_path: Optional configuration file path.
        config_section: Optional configuration section name.
        log_json: When True, emit log output as JSON.

    Returns:
        Process exit code, where 0 is success.
    """
    args = SimpleNamespace(paths=paths)
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    root = repo_root()
    raw_paths = [Path(item) for item in (args.paths or [])]
    md_paths = resolve_doc_paths(
        root,
        paths=raw_paths or _default_paths(root),
        repo_root=root,
    )
    if not md_paths:
        emit_line('No markdown files to check.')
        return 0
    missing = _check_modules(md_paths, root)
    if not missing:
        emit_line('Doc module commands look valid.')
        return 0
    emit_line('Doc module commands not found:')
    for line in _format_missing(missing, root):
        emit_line(line)
    return 1


# ============================================================================
# Helpers
# ============================================================================


def _default_paths(root: Path) -> List[Path]:
    """Return the default doc paths to scan."""
    return [root / 'docs', root / 'examples', root / 'README.md']


def _should_check(module: str) -> bool:
    """Return True when the module should be validated."""
    if not module.startswith(LOCAL_PREFIXES):
        return False
    if module.endswith('.'):
        return False
    if any(marker in module for marker in PLACEHOLDER_MARKERS):
        return False
    return not any(token in module for token in PLACEHOLDER_TOKENS)


def _module_exists(root: Path, module: str) -> bool:
    """Return True when the module resolves to a file or package.

    Args:
        root: Repository root.
        module: Module path to validate.

    Returns:
        True when the module exists in the repo.
    """
    rel_path = Path(*module.split('.'))
    return (root / f'{rel_path}.py').exists() or (root / rel_path / '__main__.py').exists()


def _extract_modules(lines: Iterable[str]) -> List[Tuple[str, int, str]]:
    """Extract local module references from python -m lines.

    Args:
        lines: Markdown lines to scan.

    Returns:
        List of (module, line number, line) tuples.
    """
    matches: List[Tuple[str, int, str]] = []
    for idx, line in enumerate(lines, 1):
        if 'python' not in line or '-m' not in line:
            continue
        try:
            tokens = shlex.split(line, posix=True)
        except ValueError:
            continue
        for pos, token in enumerate(tokens):
            if token != '-m' or pos + 1 >= len(tokens):
                continue
            if not any(item.startswith('python') for item in tokens[:pos]):
                continue
            module = tokens[pos + 1]
            matches.append((module, idx, line.rstrip()))
    return matches


def _check_modules(md_paths: Sequence[Path], root: Path) -> List[Tuple[str, Path, int, str]]:
    """Validate module references across markdown files.

    Args:
        md_paths: Markdown file paths to scan.
        root: Repository root.

    Returns:
        List of missing module references with context.
    """
    missing: List[Tuple[str, Path, int, str]] = []
    for md_path in md_paths:
        text = read_text(md_path, errors='ignore')
        for module, line_no, line in _extract_modules(text.splitlines()):
            if not _should_check(module):
                continue
            if not _module_exists(root, module):
                missing.append((module, md_path, line_no, line))
    return missing


def _format_missing(entries: Sequence[Tuple[str, Path, int, str]], root: Path) -> List[str]:
    """Format missing module references for output."""
    lines: List[str] = []
    for module, path, line_no, line in entries:
        rel = path.relative_to(root)
        lines.append(f'- {module} ({rel}:{line_no})')
        lines.append(f'  {line}')
    return lines


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Run the CLI entry point."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
