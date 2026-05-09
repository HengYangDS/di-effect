"""Python blank-line layout check.

Responsibility: fail when Python files contain unowned blank-line runs.
Usage: invoke through ``di-effect repo check layout python-blank-lines`` after format/layout edits.
Boundary: consecutive blank-line detection only; module section taxonomy stays in module-layout.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Optional
from typing import Sequence
from typing import Set

from di_effect_stdlib.io.path_scan import DEFAULT_SKIP_PARTS
from di_effect_stdlib.io.path_scan import DEFAULT_SKIP_ROOTS
from di_effect_stdlib.io.path_scan import iter_paths_by_suffix
from di_effect_stdlib.io.paths import format_path
from di_effect_stdlib.io.paths import stable_paths
from di_effect_stdlib.io.text import read_text_lines
from di_effect_tooling.cli.reporting.checks.report import emit_check_notice
from di_effect_tooling.cli.reporting.checks.report import emit_check_skip
from di_effect_tooling.cli.reporting.checks.result.issues import emit_issue_check_outcome
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.contracts.changed_scope import BASE_SCAN_OPTION
from di_effect_tooling.cli.runtime_support.contracts.changed_scope import CHANGED_ONLY_PYTHON_OPTION
from di_effect_tooling.cli.runtime_support.contracts.changed_scope import HEAD_SCAN_OPTION
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.repo.runtime.arguments.namespace import require_runtime_namespace
from di_effect_tooling.repo.runtime.changed_scope.scope_materialization import (
    resolve_changed_scope_paths,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

CHECK_TITLE = 'Python blank-line layout'
CHECK_HINT = 'remove unowned blank-line runs; formatters may own up to two top-level blanks'
MAX_CONSECUTIVE_BLANK_LINES = 2

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Check Python files for excessive consecutive blank lines.',
    add_completion=False,
)

PATHS_ARGUMENT = typer.Argument(
    None,
    help='Explicit Python files or directories to check.',
)


@app.command()
def run(
    ctx: typer.Context,
    changed_only: bool = CHANGED_ONLY_PYTHON_OPTION,
    base: Optional[str] = BASE_SCAN_OPTION,
    head: Optional[str] = HEAD_SCAN_OPTION,
    paths: Optional[List[Path]] = PATHS_ARGUMENT,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the Python blank-line layout check."""
    return run_local_prepared_command(locals(), runner=_run_python_blank_lines_check)


# ============================================================================
# Private Helpers
# ============================================================================


def _run_python_blank_lines_check(args: object) -> int:
    cli_args = require_runtime_namespace(args)
    root = repo_root()
    targets = _resolve_target_files(
        root,
        explicit_paths=tuple(cli_args.paths or ()),
        changed_only=bool(cli_args.changed_only),
        base=cli_args.base,
        head=cli_args.head,
    )
    if targets is None:
        return 1
    if cli_args.changed_only and not targets:
        emit_check_skip(CHECK_TITLE, reason='no changed Python files')
        return 0
    return emit_issue_check_outcome(
        CHECK_TITLE,
        issues=_collect_consecutive_blank_line_issues(root, targets=targets),
        hint=CHECK_HINT,
    )


def _resolve_target_files(
    root: Path,
    *,
    explicit_paths: Sequence[Path],
    changed_only: bool,
    base: Optional[str],
    head: Optional[str],
) -> Optional[List[Path]]:
    if explicit_paths:
        return _resolve_explicit_python_files(root, explicit_paths)
    if not changed_only:
        return _iter_repo_python_files(root)
    try:
        changed = resolve_changed_scope_paths(
            root,
            base=base,
            head=head,
            include_untracked=True,
        )
    except RuntimeError:
        emit_check_notice(
            CHECK_TITLE, notice='unable to resolve git diff; falling back to full scan'
        )
        return _iter_repo_python_files(root)
    targets = []
    for rel_path in changed:
        if not str(rel_path).endswith('.py'):
            continue
        path = (root / rel_path).resolve()
        if path.is_file():
            targets.append(path)
    return stable_paths(targets)


def _resolve_explicit_python_files(root: Path, paths: Sequence[Path]) -> List[Path]:
    targets = []
    for raw_path in paths:
        path = (root / raw_path).resolve() if not raw_path.is_absolute() else raw_path.resolve()
        if path.is_file() and path.suffix == '.py':
            targets.append(path)
        elif path.is_dir():
            targets.extend(
                iter_paths_by_suffix(
                    path,
                    suffixes=['.py'],
                    skip_roots=set(DEFAULT_SKIP_ROOTS),
                    skip_parts=_python_scan_skip_parts(),
                )
            )
    return stable_paths(targets)


def _iter_repo_python_files(root: Path) -> List[Path]:
    return stable_paths(
        iter_paths_by_suffix(
            root,
            suffixes=['.py'],
            skip_roots=set(DEFAULT_SKIP_ROOTS),
            skip_parts=_python_scan_skip_parts(),
        )
    )


def _python_scan_skip_parts() -> Set[str]:
    skip_parts = set(DEFAULT_SKIP_PARTS)
    skip_parts.discard('var')
    return skip_parts


def _collect_consecutive_blank_line_issues(
    root: Path,
    *,
    targets: Sequence[Path],
) -> List[str]:
    issues = []
    for path in stable_paths(targets):
        if not path.is_file():
            continue
        try:
            _text, lines = read_text_lines(path, encoding='utf-8')
        except OSError as exc:
            issues.append(f'{format_path(path, root, resolve=True)}: failed to read file: {exc!s}')
            continue
        issues.extend(_file_blank_line_issues(root, path, lines))
    return issues


def _file_blank_line_issues(root: Path, path: Path, lines: Sequence[str]) -> List[str]:
    issues = []
    index = 0
    while index < len(lines):
        if lines[index].strip():
            index += 1
            continue
        end = index + 1
        while end < len(lines) and not lines[end].strip():
            end += 1
        blank_count = end - index
        if blank_count > MAX_CONSECUTIVE_BLANK_LINES:
            issues.append(
                f'{format_path(path, root, resolve=True)}:{index + 1} has '
                f'{blank_count} consecutive blank lines; maximum is '
                f'{MAX_CONSECUTIVE_BLANK_LINES}'
            )
        index = end
    return issues


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
