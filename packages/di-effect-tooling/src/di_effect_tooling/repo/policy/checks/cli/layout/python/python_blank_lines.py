"""Python blank-line layout check.

Responsibility: fail when Python files contain unowned blank-line runs.
Usage: invoke through ``di-effect repo check layout python-blank-lines`` after format/layout edits.
Boundary: consecutive blank-line detection only; module section taxonomy stays in module-layout.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Sequence
from pathlib import Path
from typing import Annotated

from di_effect_stdlib.io.path_scan import DEFAULT_SKIP_PARTS
from di_effect_stdlib.io.path_scan import DEFAULT_SKIP_ROOTS
from di_effect_stdlib.io.path_scan import iter_paths_by_suffix
from di_effect_stdlib.io.paths import format_path
from di_effect_stdlib.io.paths import stable_paths
from di_effect_stdlib.io.text import read_text_lines
from di_effect_tooling.cli.reporting.checks.report import emit_check_notice
from di_effect_tooling.cli.reporting.checks.report import emit_check_skip
from di_effect_tooling.cli.reporting.checks.result.issues import emit_issue_check_outcome
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import cyclopts
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import cyclopts_app_main
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import prepare_cyclopts_callback_args
from di_effect_tooling.cli.runtime_support.parsing.changed_scope import ChangedScopeCliArgs
from di_effect_tooling.repo.runtime.changed_scope.scope_materialization import (
    resolve_changed_scope_paths,
)
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

CHECK_TITLE = 'Python blank-line layout'
CHECK_HINT = 'remove unowned blank-line runs; formatters may own up to two top-level blanks'
CHECK_USAGE = (
    build_command_plane_tool_text('repo.check.layout.python-blank-lines')
    + ' [--changed-only] [--base REF] [--head REF] [PATH ...]'
)
PUBLIC_COMMAND = build_command_plane_tool_text('repo.check.layout.python-blank-lines')
MAX_CONSECUTIVE_BLANK_LINES = 2
_EXPLICIT_OPTIONS = {
    'changed_only': ('--changed-only',),
    'base': ('--base',),
    'head': ('--head',),
}

# ============================================================================
# CLI
# ============================================================================

app = cyclopts.App(
    name=PUBLIC_COMMAND,
    help='Check Python files for excessive consecutive blank lines.',
    help_formatter='plain',
    version_flags=[],
)


@app.default
def run(
    *paths: Path,
    changed_only: Annotated[
        bool,
        cyclopts.Parameter(
            name='--changed-only',
            negative=False,
            help='Limit the check to changed Python files.',
            show_default=False,
        ),
    ] = False,
    base: Annotated[
        str | None,
        cyclopts.Parameter(
            name='--base',
            help='Base ref for changed-scope resolution.',
            show_default=False,
        ),
    ] = None,
    head: Annotated[
        str | None,
        cyclopts.Parameter(
            name='--head',
            help='Head ref for changed-scope resolution.',
            show_default=False,
        ),
    ] = None,
    config_path: Annotated[
        str | None,
        cyclopts.Parameter(
            name='--config',
            help='Config file path (prefer TOML; JSON only for tool-native machine mappings).',
            show_default=False,
        ),
    ] = None,
    config_section: Annotated[
        str | None,
        cyclopts.Parameter(
            name='--config-section',
            help='Config section path (TOML tables; JSON key path only for compatibility).',
            show_default=False,
        ),
    ] = None,
    log_json: Annotated[
        bool,
        cyclopts.Parameter(
            name='--log-json',
            negative=False,
            help='Emit JSON logs.',
            show_default=False,
        ),
    ] = False,
) -> int:
    """Check Python files for excessive consecutive blank lines."""
    args = prepare_cyclopts_callback_args(
        locals(),
        explicit_options=_EXPLICIT_OPTIONS,
    )
    return _run_python_blank_lines_check(
        ChangedScopeCliArgs(
            changed_only=bool(args.changed_only),
            base=args.base,
            head=args.head,
            paths=tuple(str(path) for path in paths),
        )
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _run_python_blank_lines_check(args: ChangedScopeCliArgs) -> int:
    root = repo_root()
    targets = _resolve_target_files(
        root,
        explicit_paths=tuple(Path(path) for path in args.paths),
        changed_only=args.changed_only,
        base=args.base,
        head=args.head,
    )
    if targets is None:
        return 1
    if args.changed_only and not targets:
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
    base: str | None,
    head: str | None,
) -> list[Path] | None:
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


def _resolve_explicit_python_files(root: Path, paths: Sequence[Path]) -> list[Path]:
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


def _iter_repo_python_files(root: Path) -> list[Path]:
    return stable_paths(
        iter_paths_by_suffix(
            root,
            suffixes=['.py'],
            skip_roots=set(DEFAULT_SKIP_ROOTS),
            skip_parts=_python_scan_skip_parts(),
        )
    )


def _python_scan_skip_parts() -> set[str]:
    skip_parts = set(DEFAULT_SKIP_PARTS)
    skip_parts.discard('var')
    return skip_parts


def _collect_consecutive_blank_line_issues(
    root: Path,
    *,
    targets: Sequence[Path],
) -> list[str]:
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


def _file_blank_line_issues(root: Path, path: Path, lines: Sequence[str]) -> list[str]:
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

main = cyclopts_app_main(app)
