"""Governed Python coverage check.

Responsibility: fail when Python files exist outside module-layout governance.
Usage: invoke through ``di-effect repo check layout governed-python`` before module-layout checks.
Boundary: target coverage validation only; module-layout rule evaluation stays in module-layout.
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
from di_effect_stdlib.io.paths import stable_paths
from di_effect_tooling.cli.reporting.checks.report import emit_check_notice
from di_effect_tooling.cli.reporting.checks.report import emit_check_skip
from di_effect_tooling.cli.reporting.checks.result.issues import emit_issue_check_outcome
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import cyclopts
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import cyclopts_app_main
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import prepare_cyclopts_callback_args
from di_effect_tooling.cli.runtime_support.parsing.changed_scope import ChangedScopeCliArgs
from di_effect_tooling.repo.module_layout.checker import load_schema
from di_effect_tooling.repo.module_layout.normalization.control import DEFAULT_SCHEMA_RELATIVE_PATH
from di_effect_tooling.repo.module_layout.topology.targets.context import is_module_layout_target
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

CHECK_TITLE = 'Governed Python coverage'
CHECK_USAGE = (
    build_command_plane_tool_text('repo.check.layout.governed-python')
    + ' [--changed-only] [--base REF] [--head REF]'
)
PUBLIC_COMMAND = build_command_plane_tool_text('repo.check.layout.governed-python')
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
    help='Check that Python files are covered by module-layout governance.',
    help_formatter='plain',
    version_flags=[],
)


@app.default
def run(
    *,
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
    """Check that Python files are covered by module-layout governance."""
    args = prepare_cyclopts_callback_args(
        locals(),
        explicit_options=_EXPLICIT_OPTIONS,
    )
    return _run_governed_python_check(
        ChangedScopeCliArgs(
            changed_only=bool(args.changed_only),
            base=args.base,
            head=args.head,
        )
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _run_governed_python_check(args: ChangedScopeCliArgs) -> int:
    root = repo_root()
    schema = load_schema(root / DEFAULT_SCHEMA_RELATIVE_PATH, root=root)
    targets = _resolve_target_files(
        root,
        changed_only=args.changed_only,
        base=args.base,
        head=args.head,
    )
    if targets is None:
        return 1
    if args.changed_only and not targets:
        emit_check_skip(CHECK_TITLE, reason='no changed Python files')
        return 0
    issues = _collect_ungoverned_python_files(root, schema, targets=targets)
    return emit_issue_check_outcome(
        CHECK_TITLE,
        issues=[
            f'{path}: Python file is not covered by rules/lint/module_layout.schema.json'
            for path in issues
        ],
        hint='Add the path to module_layout.schema.json or move it under an existing governed surface.',
    )


def _resolve_target_files(
    root: Path,
    *,
    changed_only: bool,
    base: str | None,
    head: str | None,
) -> list[Path] | None:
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


def _iter_repo_python_files(root: Path) -> list[Path]:
    return stable_paths(
        iter_paths_by_suffix(
            root,
            suffixes=['.py'],
            skip_roots=set(DEFAULT_SKIP_ROOTS),
            skip_parts=_module_layout_scan_skip_parts(),
        )
    )


def _module_layout_scan_skip_parts() -> set[str]:
    skip_parts = set(DEFAULT_SKIP_PARTS)
    skip_parts.discard('var')
    return skip_parts


def _collect_ungoverned_python_files(
    root: Path,
    schema: dict,
    *,
    targets: Sequence[Path],
) -> list[str]:
    issues = []
    for path in stable_paths(targets):
        if not path.is_file():
            continue
        if is_module_layout_target(root, path.resolve(), schema):
            continue
        issues.append(path.resolve().relative_to(root.resolve()).as_posix())
    return issues


# ============================================================================
# Main
# ============================================================================

main = cyclopts_app_main(app)
