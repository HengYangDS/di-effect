#!/usr/bin/env python
"""
Lint script to ensure canonical TypeVars are imported from types.py.

Usage:
    python -m scripts.checks.check_typevar_imports <path> [path ...]

Exit codes:
    0: All checks pass
    1: Violations found
    2: Usage error
"""
# ruff: noqa: E402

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

SCRIPT_ROOT = Path(__file__).resolve().parents[2]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))

from scripts._shared._bootstrap import configure_pycache_prefix
from scripts._shared._config import CONFIG_OPTION
from scripts._shared._config import CONFIG_SECTION_OPTION
from scripts._shared._config import LOG_JSON_OPTION
from scripts._shared._config import apply_cli_options
from scripts._shared._typer import run_app
from scripts._shared._typer import typer

app = typer.Typer(help='Check canonical TypeVar imports.', add_completion=False)

PATHS_ARG = typer.Argument(..., help='Paths to scan.')

# ============================================================================
# Config
# ============================================================================

configure_pycache_prefix(SCRIPT_ROOT)

# ============================================================================
# Helpers
# ============================================================================


class Violation(NamedTuple):
    file: Path
    line: int
    name: str
    message: str


@app.command()
def run(
    ctx: typer.Context,
    paths: List[str] = PATHS_ARG,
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
    return _run(args.paths)


def _is_typevar_call(node: ast.AST) -> bool:
    """Return whether typevar call."""
    if not isinstance(node, ast.Call):
        return False
    func = node.func
    return (isinstance(func, ast.Name) and func.id == 'TypeVar') or (
        isinstance(func, ast.Attribute) and func.attr == 'TypeVar'
    )


def _extract_typevar_names(types_path: Path) -> Set[str]:
    """Internal helper for extract typevar names."""
    try:
        source = types_path.read_text(encoding='utf-8')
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


def find_local_typevars(
    file_path: Path,
    canonical: Set[str],
    types_path: Path,
) -> Iterator[Violation]:
    if file_path.resolve() == types_path.resolve():
        return

    try:
        source = file_path.read_text(encoding='utf-8')
        tree = ast.parse(source)
    except (SyntaxError, UnicodeDecodeError, OSError):
        return

    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and _is_typevar_call(node.value):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id in canonical:
                    yield Violation(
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
            yield Violation(
                file=file_path,
                line=node.lineno,
                name=node.target.id,
                message=(
                    "Canonical TypeVar '{}' should be imported from types.py".format(node.target.id)
                ),
            )


def check_files(paths: List[str]) -> List[Violation]:
    violations: List[Violation] = []
    resolved_paths = [Path(path_str) for path_str in paths]
    types_path = _find_types_path(resolved_paths)
    if types_path is None:
        raise FileNotFoundError('types.py not found in provided paths')

    canonical = _extract_typevar_names(types_path)
    if not canonical:
        raise RuntimeError('Failed to load canonical TypeVars from types.py')

    for path in resolved_paths:
        if path.is_file() and path.suffix == '.py':
            violations.extend(find_local_typevars(path, canonical, types_path))
        elif path.is_dir():
            for py_file in path.rglob('*.py'):
                violations.extend(find_local_typevars(py_file, canonical, types_path))
    return violations


def _run(paths: List[str]) -> int:
    """Internal helper for run."""
    try:
        violations = check_files(paths)
    except (FileNotFoundError, RuntimeError) as exc:
        print(f'ERROR: {exc}', file=sys.stderr)
        return 2

    if violations:
        print('Found {} TypeVar violation(s):\n'.format(len(violations)))
        for violation in violations:
            print(' {}:{}: {}'.format(violation.file, violation.line, violation.message))
        print('\nCanonical TypeVars should be defined in types.py and imported from there.')
        return 1

    print('OK: No canonical TypeVar violations found')
    return 0


def main() -> int:
    return run_app(app)


# ============================================================================
# Main
# ============================================================================

if __name__ == '__main__':
    raise SystemExit(main())
