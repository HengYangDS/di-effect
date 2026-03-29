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
from pathlib import Path
from types import SimpleNamespace
from typing import Iterator
from typing import List
from typing import NamedTuple
from typing import Optional
from typing import Set

from di_effect_stdlib.io.path_scan import iter_repo_paths_by_suffix
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.check_reporting import emit_check_error
from di_effect_tooling.cli.check_reporting import emit_check_failure_report
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.python_ast_scan import iter_typevar_definitions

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


def _extract_typevar_names(types_path: Path) -> Set[str]:
    """Return extract typevar names."""
    try:
        source = read_text(types_path, encoding='utf-8')
        tree = ast.parse(source)
    except (OSError, SyntaxError, UnicodeDecodeError):
        return set()

    names: Set[str] = set()
    for definition in iter_typevar_definitions(tree):
        names.add(definition.name)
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

    for definition in iter_typevar_definitions(tree):
        if definition.name in canonical:
            yield _Violation(
                file=file_path,
                line=definition.lineno,
                name=definition.name,
                message=(
                    "Canonical TypeVar '{}' should be imported from types.py".format(
                        definition.name
                    )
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


def _display_path(path: Path) -> str:
    """Render one user-facing file path."""
    resolved = path.resolve()
    try:
        return resolved.relative_to(SCRIPT_ROOT).as_posix()
    except ValueError:
        return resolved.as_posix()


def _render_violation(violation: _Violation) -> str:
    """Render one human-facing violation."""
    return '{0}:{1}: {2}'.format(
        _display_path(violation.file),
        violation.line,
        violation.message,
    )


def _run(paths: List[str]) -> int:
    """Run."""
    try:
        violations = _check_files(paths)
    except (FileNotFoundError, RuntimeError) as exc:
        emit_check_error('TypeVar imports', reason=str(exc))
        return 2

    if violations:
        emit_check_failure_report(
            'TypeVar imports',
            rows=[('Files', len({violation.file.resolve() for violation in violations}))],
            issues=[_render_violation(violation) for violation in violations],
            hint='define canonical TypeVars in types.py and import them instead of redefining them',
        )
        return 1

    emit_check_success('TypeVar imports')
    return 0


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
