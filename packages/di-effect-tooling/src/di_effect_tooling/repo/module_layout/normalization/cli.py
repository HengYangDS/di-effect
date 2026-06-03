"""Module-layout normalization CLI.

Responsibility: expose module-layout normalization through the module-layout owner namespace.
Usage: invoke via `di-effect repo normalize module-layout`.
Boundary: CLI reporting only; normalization decisions stay in normalization control helpers.
"""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from typing import Annotated

from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import cyclopts
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import cyclopts_app_main
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import prepare_cyclopts_callback_args
from di_effect_tooling.repo.module_layout.normalization.control import load_module_layout_schema
from di_effect_tooling.repo.module_layout.normalization.control import (
    normalize_module_layout_targets,
)
from di_effect_tooling.repo.module_layout.normalization.control import resolve_module_layout_targets
from di_effect_tooling.repo.runtime.arguments.namespace import require_runtime_namespace
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.entrypoints.bootstrap import configure_pycache_prefix
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

FULL_APPLY_DRIFT_LIMIT = 200
_NORMALIZATION_POLICY_KEY = 'normalization'
_FULL_APPLY_DRIFT_LIMIT_KEY = 'full_apply_drift_limit'
PUBLIC_COMMAND = build_command_plane_tool_text('repo.normalize.module-layout')
_EXPLICIT_OPTIONS = {
    'apply': ('--apply',),
    'changed_only': ('--changed-only',),
    'all_files': ('--all',),
    'base': ('--base',),
    'head': ('--head',),
    'rebuild': ('--rebuild',),
    'allow_large_migration': ('--allow-large-migration',),
}

# ============================================================================
# CLI
# ============================================================================

app = cyclopts.App(
    name=PUBLIC_COMMAND,
    help='Normalize module layout section ordering and divider spacing.',
    help_formatter='plain',
    version_flags=[],
)


@app.default
def run_command(  # noqa: PLR0913
    paths: Annotated[
        tuple[Path, ...],
        cyclopts.Parameter(
            name='*',
            help='Explicit Python files or directories to normalize.',
            show_default=False,
        ),
    ] = (),
    *,
    apply: Annotated[
        bool,
        cyclopts.Parameter(
            name='--apply',
            negative=False,
            help='Rewrite files in place.',
            show_default=False,
        ),
    ] = False,
    changed_only: Annotated[
        bool,
        cyclopts.Parameter(
            name='--changed-only',
            negative=False,
            help='Normalize only git-changed governed Python files.',
            show_default=False,
        ),
    ] = False,
    all_files: Annotated[
        bool,
        cyclopts.Parameter(
            name='--all',
            negative=False,
            help='Normalize all governed Python files.',
            show_default=False,
        ),
    ] = False,
    base: Annotated[
        str | None,
        cyclopts.Parameter(
            name='--base',
            help='Git base ref for changed-only scans.',
            show_default=False,
        ),
    ] = None,
    head: Annotated[
        str | None,
        cyclopts.Parameter(
            name='--head',
            help='Git head ref for changed-only scans.',
            show_default=False,
        ),
    ] = None,
    rebuild: Annotated[
        bool,
        cyclopts.Parameter(
            name='--rebuild',
            negative=False,
            help='Rebuild section scaffolding from AST before rendering.',
            show_default=False,
        ),
    ] = False,
    allow_large_migration: Annotated[
        bool,
        cyclopts.Parameter(
            name='--allow-large-migration',
            negative=False,
            help='Allow --apply --all to rewrite more than the full-apply drift budget.',
            show_default=False,
        ),
    ] = False,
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
    """Run module-layout normalization."""
    raw_paths = tuple(paths)
    args = prepare_cyclopts_callback_args(locals(), explicit_options=_EXPLICIT_OPTIONS)
    if raw_paths:
        args.paths = raw_paths
    return run(args)


# ============================================================================
# Public API
# ============================================================================


def run(args: object) -> int:
    """Run module-layout normalization from a prepared namespace."""
    return _run_normalize_module_layout(require_runtime_namespace(args))


# ============================================================================
# Private Helpers
# ============================================================================


def _run_normalize_module_layout(args: object) -> int:
    root = repo_root()
    configure_pycache_prefix(root)
    all_files = bool(getattr(args, 'all_files', False))
    changed_only = bool(getattr(args, 'changed_only', False))
    if all_files and changed_only:
        emit_line('Use either --all or --changed-only, not both.', file=sys.stderr)
        return 2
    schema = load_module_layout_schema(root=root)
    effective_changed_only = changed_only or not all_files
    try:
        targets = resolve_module_layout_targets(
            root,
            schema,
            paths=tuple(getattr(args, 'paths', None) or ()),
            changed_only=effective_changed_only,
            base=getattr(args, 'base', None),
            head=getattr(args, 'head', None),
        )
    except RuntimeError as exc:
        emit_line(str(exc), file=sys.stderr)
        return 2
    apply_changes = bool(getattr(args, 'apply', False))
    rebuild = bool(getattr(args, 'rebuild', False))
    if apply_changes and all_files and not tuple(getattr(args, 'paths', None) or ()):
        return _run_full_apply_with_drift_budget(args, root, targets, schema, rebuild=rebuild)
    changes, warnings = normalize_module_layout_targets(
        root,
        targets,
        schema,
        apply=apply_changes,
        rebuild=rebuild,
    )
    if warnings:
        _emit_warnings(warnings)
        return 1
    if not changes:
        emit_line('No normalization needed.')
        return 0
    _emit_changes(changes, apply=apply_changes)
    return 0 if apply_changes else 1


def _run_full_apply_with_drift_budget(
    args: object,
    root: Path,
    targets: list[Path],
    schema: dict,
    *,
    rebuild: bool,
) -> int:
    dry_changes, warnings = normalize_module_layout_targets(
        root,
        targets,
        schema,
        apply=False,
        rebuild=rebuild,
    )
    if warnings:
        _emit_warnings(warnings)
        return 1
    if not dry_changes:
        emit_line('No normalization needed.')
        return 0
    allow_large_migration = bool(getattr(args, 'allow_large_migration', False))
    drift_limit = _full_apply_drift_limit(schema)
    if len(dry_changes) > drift_limit and not allow_large_migration:
        _emit_large_drift_guard(dry_changes, drift_limit=drift_limit)
        return 1
    changes, apply_warnings = normalize_module_layout_targets(
        root,
        targets,
        schema,
        apply=True,
        rebuild=rebuild,
    )
    if apply_warnings:
        _emit_warnings(apply_warnings)
        return 1
    _emit_changes(changes, apply=True)
    return 0


def _full_apply_drift_limit(schema: dict) -> int:
    raw_policy = schema.get(_NORMALIZATION_POLICY_KEY)
    if not isinstance(raw_policy, dict):
        return FULL_APPLY_DRIFT_LIMIT
    raw_limit = raw_policy.get(_FULL_APPLY_DRIFT_LIMIT_KEY)
    if isinstance(raw_limit, bool):
        return FULL_APPLY_DRIFT_LIMIT
    if isinstance(raw_limit, int) and raw_limit > 0:
        return raw_limit
    return FULL_APPLY_DRIFT_LIMIT


def _emit_changes(changes: list[str], *, apply: bool) -> None:
    verb = 'Normalized' if apply else 'Normalization needed'
    emit_line(f'{verb} {len(changes)} module-layout file(s):')
    for path in changes:
        emit_line(f'  - {path}')


def _emit_large_drift_guard(changes: list[str], *, drift_limit: int) -> None:
    emit_line(
        (
            'Refusing full-repo module-layout apply: '
            f'{len(changes)} files exceed drift budget {drift_limit}.'
        ),
        file=sys.stderr,
    )
    emit_line(
        'Re-run without --apply to inspect drift, or pass --allow-large-migration '
        'for an intentional repository-wide migration.',
        file=sys.stderr,
    )
    preview = changes[:10]
    if preview:
        emit_line('First drift files:', file=sys.stderr)
        for path in preview:
            emit_line(f'  - {path}', file=sys.stderr)


def _emit_warnings(warnings: dict) -> None:
    emit_line('Module-layout normalization skipped files:', file=sys.stderr)
    for path in sorted(warnings):
        emit_line(f'  - {path}', file=sys.stderr)
        for issue in warnings[path]:
            emit_line(f'    - {issue}', file=sys.stderr)


# ============================================================================
# Main
# ============================================================================

main = cyclopts_app_main(app)
