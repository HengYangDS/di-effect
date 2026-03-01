"""Check Python 3.6 compatibility for source and example code."""

# ============================================================================
# Imports
# ============================================================================

import ast
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_cli.output import emit_line
from di_effect_cli.runtime import run_app
from di_effect_cli.runtime import typer
from di_effect_stdlib.io.path_scan import iter_repo_paths_by_suffix
from di_effect_stdlib.io.text import read_text
from scripts._shared._bootstrap import bootstrap_script
from scripts._shared._config import CONFIG_OPTION
from scripts._shared._config import CONFIG_SECTION_OPTION
from scripts._shared._config import LOG_JSON_OPTION
from scripts._shared._config import apply_cli_options
from scripts._shared._script_utils import package_src_paths
from scripts._shared._script_utils import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Check Python 3.6 compatibility.', add_completion=False)

PATHS_ARGUMENT = typer.Argument(
    None,
    help='Python files or directories to scan.',
)


@app.command()
def run(
    ctx: typer.Context,
    paths: List[Path] = PATHS_ARGUMENT,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Check Python 3.6 compatibility for selected files.

    Args:
        ctx: Typer context.
        paths: Python files or directories to scan.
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
    return _run(args)


# ============================================================================
# Helpers
# ============================================================================


def _has_future_annotations(tree: ast.AST) -> bool:
    """Return True when __future__ annotations are imported."""
    for node in ast.walk(tree):
        if not isinstance(node, ast.ImportFrom):
            continue
        if node.module != '__future__':
            continue
        for alias in node.names:
            if alias.name == 'annotations':
                return True
    return False


def _check_syntax_py36(path: Path) -> Optional[str]:
    """Validate that a file parses as Python 3.6 syntax.

    Args:
        path: Python file path.

    Returns:
        Error message if incompatible, otherwise None.
    """
    try:
        text = read_text(path, encoding='utf-8')
    except UnicodeDecodeError:
        text = read_text(path, encoding='utf-8', errors='ignore')

    try:
        tree = ast.parse(text, filename=str(path))
    except SyntaxError as exc:
        return str(exc)

    if _has_future_annotations(tree):
        return 'from __future__ import annotations requires Python 3.7+'

    try:
        if sys.version_info >= (3, 8):
            ast.parse(text, filename=str(path), feature_version=6)
        else:
            ast.parse(text, filename=str(path))
    except SyntaxError as exc:
        return str(exc)
    return None


def _collect_targets(root: Path) -> List[Path]:
    """Collect default target directories for scanning."""
    targets: List[Path] = []
    targets.extend(package_src_paths(root))
    for extra in ('examples', 'tests', 'scripts'):
        path = root / extra
        if path.exists():
            targets.append(path)
    return targets


def _iter_python_files(root: Path, paths: Optional[List[Path]] = None) -> List[Path]:
    """Resolve Python files to scan.

    Args:
        root: Repository root.
        paths: Optional explicit file or directory paths.

    Returns:
        List of Python file paths.
    """
    if paths:
        return iter_repo_paths_by_suffix(root, paths=paths, suffixes=['.py'])

    candidates: List[Path] = []
    seen = set()
    for target in _collect_targets(root):
        for path in iter_repo_paths_by_suffix(target, suffixes=['.py']):
            resolved = path.resolve()
            if resolved in seen:
                continue
            seen.add(resolved)
            candidates.append(path)
    return candidates


def _format_violation_path(path: Path, root: Path) -> str:
    """Format a path for output."""
    try:
        return str(path.relative_to(root))
    except ValueError:
        return str(path)


def _run(args: SimpleNamespace) -> int:
    """Execute the Python 3.6 compatibility check.

    Args:
        args: Parsed CLI arguments.

    Returns:
        Process exit code, where 0 is success.
    """
    root = repo_root()
    candidates = _iter_python_files(root, args.paths)
    if not candidates:
        emit_line('No Python files to check.')
        return 0

    violations: List[Tuple[Path, str]] = []
    for path in candidates:
        message = _check_syntax_py36(path)
        if message:
            violations.append((path, message))

    if violations:
        emit_line('Python 3.6 compatibility issues found:')
        for path, message in violations:
            rel = _format_violation_path(path, root)
            emit_line(f'- {rel}: {message}')
        return 1

    emit_line('Python 3.6 compatibility check passed.')
    return 0


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Run the CLI entry point."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
