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

from scripts._shared._bootstrap import bootstrap_script
from scripts._shared._config import CONFIG_OPTION
from scripts._shared._config import CONFIG_SECTION_OPTION
from scripts._shared._config import LOG_JSON_OPTION
from scripts._shared._config import apply_cli_options
from scripts._shared._logging import emit_line
from scripts._shared._script_utils import repo_root
from scripts._shared._text_io import read_text
from scripts._shared._typer import run_app
from scripts._shared._typer import typer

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
    md_paths = _expand_paths(raw_paths or _default_paths(root), root)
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


def _normalize_path(path: Path, root: Path) -> Path:
    if path.is_absolute():
        return path
    return (root / path).resolve()


def _expand_paths(paths: Sequence[Path], root: Path) -> List[Path]:
    expanded: List[Path] = []
    seen = set()
    for raw in paths:
        path = _normalize_path(raw, root)
        if path.is_dir():
            for md_path in path.rglob('*.md'):
                if md_path in seen:
                    continue
                seen.add(md_path)
                expanded.append(md_path)
            continue
        if path.is_file() and path.suffix.lower() == '.md' and path not in seen:
            seen.add(path)
            expanded.append(path)
    return sorted(expanded)


def _default_paths(root: Path) -> List[Path]:
    return [root / 'docs', root / 'examples', root / 'README.md']


def _should_check(module: str) -> bool:
    if not module.startswith(LOCAL_PREFIXES):
        return False
    if module.endswith('.'):
        return False
    if any(marker in module for marker in PLACEHOLDER_MARKERS):
        return False
    return not any(token in module for token in PLACEHOLDER_TOKENS)


def _module_exists(root: Path, module: str) -> bool:
    rel_path = Path(*module.split('.'))
    return (root / f'{rel_path}.py').exists() or (root / rel_path / '__main__.py').exists()


def _extract_modules(lines: Iterable[str]) -> List[Tuple[str, int, str]]:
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
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
