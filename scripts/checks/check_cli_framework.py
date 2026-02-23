"""Ensure repo CLI scripts do not use argparse."""

# ============================================================================
# Imports
# ============================================================================

import os
import re
import subprocess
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
from scripts._shared._script_utils import CLI_PACKAGE
from scripts._shared._script_utils import PACKAGES_DIRNAME
from scripts._shared._script_utils import SCRIPTS_DIRNAME
from scripts._shared._script_utils import TOOLS_DIRNAME
from scripts._shared._script_utils import repo_root
from scripts._shared._text_io import read_text
from scripts._shared._typer import run_app
from scripts._shared._typer import typer

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))


ARGPARSE_RE = re.compile(r'^\s*(import argparse|from argparse import)\b')
DEFAULT_PATHS = (
    SCRIPTS_DIRNAME,
    TOOLS_DIRNAME,
    f'{PACKAGES_DIRNAME}/{CLI_PACKAGE}',
)
EXCLUDED_DIRS = {
    '.git',
    '.tox',
    '.venv',
    '__pycache__',
    'var',
    'venv',
}

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Ensure CLI scripts use Typer instead of argparse.', add_completion=False)

ROOT_OPT = typer.Option(None, '--root', help='Repo root to scan (default: auto-detect).')

PATHS_OPT = typer.Option(
    None,
    '--path',
    help=f'Paths to scan (defaults to {", ".join(DEFAULT_PATHS)}).',
)


@app.command()
def run(
    ctx: typer.Context,
    root: Optional[str] = ROOT_OPT,
    paths: Optional[List[str]] = PATHS_OPT,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    args = SimpleNamespace(root=root, paths=paths)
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


def _git_ls_files(root: Path, pathspecs: Sequence[str]) -> List[Path]:
    """Return git ls files."""
    result = subprocess.run(
        ['git', 'ls-files', '--', *pathspecs],
        cwd=str(root),
        check=False,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        universal_newlines=True,
    )
    if result.returncode != 0:
        return []
    files: List[Path] = []
    for line in result.stdout.splitlines():
        entry = line.strip()
        if not entry or not entry.endswith('.py'):
            continue
        files.append(root / entry)
    return files


def _walk_paths(root: Path, pathspecs: Sequence[str]) -> Iterable[Path]:
    """Return walk paths."""
    for spec in pathspecs:
        start = root / spec
        if not start.exists():
            continue
        for dirpath, dirnames, filenames in os.walk(str(start), topdown=True):
            dirnames[:] = [name for name in dirnames if name not in EXCLUDED_DIRS]
            for filename in filenames:
                if filename.endswith('.py'):
                    yield Path(dirpath) / filename


def _collect_candidates(root: Path, pathspecs: Sequence[str]) -> List[Path]:
    """Return collect candidates."""
    files = _git_ls_files(root, pathspecs)
    if files:
        return files
    return list(_walk_paths(root, pathspecs))


def _scan_files(root: Path, files: Iterable[Path]) -> List[Tuple[str, int, str]]:
    """Return scan files."""
    violations: List[Tuple[str, int, str]] = []
    for path in files:
        try:
            content = read_text(path, encoding='utf-8-sig')
        except (OSError, UnicodeError):
            continue
        for idx, line in enumerate(content.splitlines(), start=1):
            if ARGPARSE_RE.match(line):
                try:
                    rel_path = path.relative_to(root).as_posix()
                except ValueError:
                    rel_path = str(path)
                violations.append((rel_path, idx, line.strip()))
    return violations


def _run(args) -> int:
    """Run."""
    root = repo_root() if args.root is None else Path(args.root).resolve()
    pathspecs = tuple(args.paths) if args.paths else DEFAULT_PATHS
    candidates = _collect_candidates(root, pathspecs)
    violations = _scan_files(root, candidates)
    if violations:
        emit_line('argparse imports found in CLI paths:')
        for rel_path, lineno, line in violations:
            emit_line(f'- {rel_path}:{lineno}: {line}')
        return 1
    emit_line('CLI framework check passed.')
    return 0


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
