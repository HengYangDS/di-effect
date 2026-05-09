"""TypeVar boundary CLI.

Responsibility: ensure canonical TypeVars are defined in `types.py` and imported rather than
redeclared.
Usage: invoke via `di-effect repo check boundaries typevars <path> [path ...]`.
Boundary: scans provided Python paths and emits check results only; no mutation.
"""

# ============================================================================
# Imports
# ============================================================================

import ast
from pathlib import Path
from typing import Iterator
from typing import List
from typing import Optional
from typing import Set

from di_effect_compat.runtime.attrs import frozen
from di_effect_stdlib.io.path_scan import DEFAULT_SKIP_PARTS
from di_effect_stdlib.io.path_scan import iter_repo_paths_by_suffix
from di_effect_stdlib.io.paths import format_path
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.reporting.checks.report import emit_check_error
from di_effect_tooling.cli.reporting.checks.result.issues import emit_issue_check_outcome
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.repo.python_ast.inspection import iter_typevar_definitions
from di_effect_tooling.repo.runtime.arguments.namespace import require_runtime_namespace
from di_effect_tooling.repo.runtime.arguments.sequences import namespace_str_list
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

_CANONICAL_TYPES_PATH = Path('packages/di-effect-core/src/di_effect_core/types.py')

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
    return run_local_prepared_command(locals(), runner=_run_typevar_import_check)


# ============================================================================
# Private Helpers
# ============================================================================


@frozen
class _Violation:
    """Violation."""

    file: Path
    line: int
    name: str
    message: str


def _run_typevar_import_check(args: object) -> int:
    cli_args = require_runtime_namespace(args)
    return _run(namespace_str_list(cli_args, 'paths'))


def _extract_typevar_names(types_path: Path) -> Set[str]:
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
    canonical_repo_types = _find_repo_canonical_types_path(paths)
    if canonical_repo_types is not None:
        return canonical_repo_types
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


def _find_repo_canonical_types_path(paths: List[Path]) -> Optional[Path]:
    root = repo_root()
    canonical = root / _CANONICAL_TYPES_PATH
    if not canonical.is_file():
        return None
    resolved_root = root.resolve()
    for path in paths:
        if _is_repo_scan_target(path, resolved_root):
            return canonical
    return None


def _is_repo_scan_target(path: Path, resolved_root: Path) -> bool:
    try:
        relative = path.resolve().relative_to(resolved_root)
    except ValueError:
        return False
    return not any(part in DEFAULT_SKIP_PARTS for part in relative.parts)


def _find_local_typevars(
    file_path: Path,
    canonical: Set[str],
    types_path: Path,
) -> Iterator[_Violation]:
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
                message=(f"Canonical TypeVar '{definition.name}' should be imported from types.py"),
            )


def _check_files(paths: List[str]) -> List[_Violation]:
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


def _render_violation(violation: _Violation) -> str:
    return f'{_display_path(violation.file)}:{violation.line}: {violation.message}'


def _display_path(path: Path) -> str:
    return format_path(path, repo_root(), resolve=True)


def _run(paths: List[str]) -> int:
    try:
        violations = _check_files(paths)
    except (FileNotFoundError, RuntimeError) as exc:
        emit_check_error('TypeVar imports', reason=str(exc))
        return 2

    return emit_issue_check_outcome(
        'TypeVar imports',
        rows=[('Files', len({violation.file.resolve() for violation in violations}))],
        issues=[_render_violation(violation) for violation in violations],
        hint='define canonical TypeVars in types.py and import them instead of redefining them',
    )


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
