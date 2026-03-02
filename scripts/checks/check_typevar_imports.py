#!/usr/bin/env python
"""Lint script to ensure canonical TypeVars are imported from types.py.

Usage:
    python -m scripts.checks.check_typevar_imports <path> [path ...]

Exit codes:
    0: All checks pass
    1: Violations found
    2: Usage error
"""

# ============================================================================
# Imports
# ============================================================================

import ast
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Iterator
from typing import List
from typing import NamedTuple
from typing import Optional
from typing import Set

from di_effect_stdlib.io.path_scan import iter_repo_paths_by_suffix
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.repo.bootstrap import bootstrap_script

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Check canonical TypeVar imports.', add_completion=False)

PATHS_ARG = typer.Argument(..., help='Paths to scan.')


@app.command()
def run(
    ctx: typer.Context,
    paths: List[str] = PATHS_ARG,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the command."""
    args = SimpleNamespace(paths=paths)
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    return _run(args.paths)


# ============================================================================
# Helpers
# ============================================================================


class _Violation(NamedTuple):
    """Violation."""

    file: Path
    line: int
    name: str
    message: str


def _is_typevar_call(node: ast.AST) -> bool:
    """Return whether typevar call."""
    if not isinstance(node, ast.Call):
        return False
    func = node.func
    return (isinstance(func, ast.Name) and func.id == 'TypeVar') or (
        isinstance(func, ast.Attribute) and func.attr == 'TypeVar'
    )


def _extract_typevar_names(types_path: Path) -> Set[str]:
    """Return extract typevar names."""
    try:
        source = read_text(types_path, encoding='utf-8')
        tree = ast.parse(source)
    except (OSError, SyntaxError, UnicodeDecodeError):
        return set()

    names: Set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and _is_typevar_call(node.value):
            for target in node.targets:
                if isinstance(target, ast.Name):
                    names.add(target.id)
        elif (
            isinstance(node, ast.AnnAssign)
            and _is_typevar_call(node.value)
            and isinstance(node.target, ast.Name)
        ):
            names.add(node.target.id)
    return names


def _find_types_path(paths: List[Path]) -> Optional[Path]:
    """Find types path."""
    for path in paths:
        if path.is_file():
            if path.name == 'types.py':
                return path
            candidate = path.parent / 'types.py'
            if candidate.is_file():
                return candidate
        elif path.is_dir():
            candidate = path / 'types.py'
            if candidate.is_file():
                return candidate
    return None


def _find_local_typevars(
    file_path: Path,
    canonical: Set[str],
    types_path: Path,
) -> Iterator[_Violation]:
    """Find local typevars."""
    if file_path.resolve() == types_path.resolve():
        return

    try:
        source = read_text(file_path, encoding='utf-8')
        tree = ast.parse(source)
    except (SyntaxError, UnicodeDecodeError, OSError):
        return

    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and _is_typevar_call(node.value):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id in canonical:
                    yield _Violation(
                        file=file_path,
                        line=node.lineno,
                        name=target.id,
                        message=(
                            "Canonical TypeVar '{}' should be imported from types.py".format(
                                target.id
                            )
                        ),
                    )
        elif (
            isinstance(node, ast.AnnAssign)
            and _is_typevar_call(node.value)
            and isinstance(node.target, ast.Name)
            and node.target.id in canonical
        ):
            yield _Violation(
                file=file_path,
                line=node.lineno,
                name=node.target.id,
                message=(
                    "Canonical TypeVar '{}' should be imported from types.py".format(node.target.id)
                ),
            )


def _check_files(paths: List[str]) -> List[_Violation]:
    """Check files."""
    violations: List[_Violation] = []
    resolved_paths = [Path(path_str) for path_str in paths]
    types_path = _find_types_path(resolved_paths)
    if types_path is None:
        raise FileNotFoundError('types.py not found in provided paths')

    canonical = _extract_typevar_names(types_path)
    if not canonical:
        raise RuntimeError('Failed to load canonical TypeVars from types.py')

    for path in resolved_paths:
        if path.is_file() and path.suffix == '.py':
            violations.extend(_find_local_typevars(path, canonical, types_path))
        elif path.is_dir():
            for py_file in iter_repo_paths_by_suffix(path, suffixes=['.py']):
                violations.extend(_find_local_typevars(py_file, canonical, types_path))
    return violations


def _run(paths: List[str]) -> int:
    """Run."""
    try:
        violations = _check_files(paths)
    except (FileNotFoundError, RuntimeError) as exc:
        emit_line(f'ERROR: {exc}', file=sys.stderr)
        return 2

    if violations:
        emit_line('Found {} TypeVar violation(s):\n'.format(len(violations)))
        for violation in violations:
            emit_line(' {}:{}: {}'.format(violation.file, violation.line, violation.message))
        emit_line('\nCanonical TypeVars should be defined in types.py and imported from there.')
        return 1

    emit_line('OK: No canonical TypeVar violations found')
    return 0


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
