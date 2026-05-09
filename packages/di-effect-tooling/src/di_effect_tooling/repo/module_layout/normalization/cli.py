"""Module-layout normalization CLI.

Responsibility: expose module-layout normalization through the module-layout owner namespace.
Usage: invoke via `di-effect repo normalize module-layout`.
Boundary: CLI reporting only; normalization decisions stay in normalization control helpers.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Optional

from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.repo.module_layout.normalization.control import load_module_layout_schema
from di_effect_tooling.repo.module_layout.normalization.control import (
    normalize_module_layout_targets,
)
from di_effect_tooling.repo.module_layout.normalization.control import resolve_module_layout_targets
from di_effect_tooling.repo.runtime.entrypoints.bootstrap import configure_pycache_prefix
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

FULL_APPLY_DRIFT_LIMIT = 200
_NORMALIZATION_POLICY_KEY = 'normalization'
_FULL_APPLY_DRIFT_LIMIT_KEY = 'full_apply_drift_limit'

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Normalize module layout section ordering and divider spacing.',
    add_completion=False,
)

PATHS_ARGUMENT = typer.Argument(
    None,
    help='Explicit Python files or directories to normalize.',
)


@app.command()
def run(  # noqa: PLR0913
    ctx: typer.Context,
    apply: bool = typer.Option(False, '--apply', help='Rewrite files in place.'),
    changed_only: bool = typer.Option(
        False,
        '--changed-only',
        help='Normalize only git-changed governed Python files.',
    ),
    all_files: bool = typer.Option(
        False,
        '--all',
        help='Normalize all governed Python files.',
    ),
    base: Optional[str] = typer.Option(None, '--base', help='Git base ref for changed-only scans.'),
    head: Optional[str] = typer.Option(None, '--head', help='Git head ref for changed-only scans.'),
    rebuild: bool = typer.Option(
        False,
        '--rebuild',
        help='Rebuild section scaffolding from AST before rendering.',
    ),
    allow_large_migration: bool = typer.Option(
        False,
        '--allow-large-migration',
        help='Allow --apply --all to rewrite more than the full-apply drift budget.',
    ),
    paths: List[Path] = PATHS_ARGUMENT,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run module-layout normalization."""
    return run_local_prepared_command(locals(), runner=_run_normalize_module_layout)


# ============================================================================
# Private Helpers
# ============================================================================


def _run_normalize_module_layout(args: object) -> int:
    root = repo_root()
    configure_pycache_prefix(root)
    all_files = bool(getattr(args, 'all_files', False))
    changed_only = bool(getattr(args, 'changed_only', False))
    if all_files and changed_only:
        typer.echo('Use either --all or --changed-only, not both.', err=True)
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
        typer.echo(str(exc), err=True)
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
        typer.echo('No normalization needed.')
        return 0
    _emit_changes(changes, apply=apply_changes)
    return 0 if apply_changes else 1


def _run_full_apply_with_drift_budget(
    args: object,
    root: Path,
    targets: List[Path],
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
        typer.echo('No normalization needed.')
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


def _emit_changes(changes: List[str], *, apply: bool) -> None:
    verb = 'Normalized' if apply else 'Normalization needed'
    typer.echo(f'{verb} {len(changes)} module-layout file(s):')
    for path in changes:
        typer.echo(f'  - {path}')


def _emit_large_drift_guard(changes: List[str], *, drift_limit: int) -> None:
    typer.echo(
        (
            'Refusing full-repo module-layout apply: '
            f'{len(changes)} files exceed drift budget {drift_limit}.'
        ),
        err=True,
    )
    typer.echo(
        'Re-run without --apply to inspect drift, or pass --allow-large-migration '
        'for an intentional repository-wide migration.',
        err=True,
    )
    preview = changes[:10]
    if preview:
        typer.echo('First drift files:', err=True)
        for path in preview:
            typer.echo(f'  - {path}', err=True)


def _emit_warnings(warnings: dict) -> None:
    typer.echo('Module-layout normalization skipped files:', err=True)
    for path in sorted(warnings):
        typer.echo(f'  - {path}', err=True)
        for issue in warnings[path]:
            typer.echo(f'    - {issue}', err=True)


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
