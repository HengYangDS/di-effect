"""Module-layout check runtime helpers.

Responsibility: resolve target scope, collect findings, and render reports for module-layout CLI
surfaces.
Usage: import from module-layout CLI entrypoints and focused package tests.
Boundary: check orchestration only; no bootstrap path setup or CLI argument wiring.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Callable
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_stdlib.config.env import get_env_bool
from di_effect_tooling.cli.reporting.checks.report import emit_check_notice
from di_effect_tooling.cli.reporting.checks.report import emit_check_skip
from di_effect_tooling.cli.reporting.output import emit_report
from di_effect_tooling.cli.reporting.presentation import render_report
from di_effect_tooling.cli.reporting.presentation import render_section
from di_effect_tooling.git.commands.changes import git_changed_files
from di_effect_tooling.repo.module_layout.checker import check_file
from di_effect_tooling.repo.module_layout.normalization.control import normalize_module_layout_file
from di_effect_tooling.repo.module_layout.topology.subpackages.control import (
    collect_module_layout_subpackage_results,
)
from di_effect_tooling.repo.module_layout.topology.subpackages.control import (
    expand_module_layout_subpackage_targets,
)
from di_effect_tooling.repo.module_layout.topology.targets.context import (
    resolve_module_layout_context,
)
from di_effect_tooling.repo.module_layout.topology.targets.selection import (
    iter_module_layout_target_files,
)
from di_effect_tooling.repo.module_layout.topology.targets.selection import (
    resolve_module_layout_changed_files,
)
from di_effect_tooling.repo.module_layout.topology.targets.selection import (
    resolve_module_layout_explicit_target_files,
)

# ============================================================================
# Public API
# ============================================================================


def emit_module_layout_issue_report(
    title: str,
    *,
    status: str,
    root: Path,
    items: List[Tuple[Path, List[str]]],
    level: str = 'info',
) -> None:
    """Emit one human-facing module-layout issue report."""
    if not items:
        return
    bullets = []
    for path, messages in items:
        rel = path.relative_to(root).as_posix()
        for message in messages:
            bullets.append(f'{rel}: {message}')
    emit_report(
        render_report(
            title,
            [
                render_section(
                    'Summary',
                    rows=[
                        ('Status', status),
                        ('Files', len(items)),
                        ('Issues', len(bullets)),
                    ],
                ),
                render_section('Issues', bullets=bullets),
            ],
        ),
        level=level,
    )


def full_scan_allowed() -> bool:
    """Return whether full scans are allowed by environment."""
    return get_env_bool('DI_EFFECT_MODULE_LAYOUT_FULL', default=False)


def resolve_targets(root: Path, schema: dict) -> List[Path]:
    """Resolve full-scan targets."""
    return iter_module_layout_target_files(root, schema)


def resolve_explicit_target_files(
    root: Path,
    paths: List[Path],
    schema: dict,
) -> Optional[List[Path]]:
    """Resolve explicit file or directory arguments into governed Python files."""
    target_files = resolve_module_layout_explicit_target_files(
        root,
        paths,
        schema,
    )
    if target_files is None:
        return None
    return expand_module_layout_subpackage_targets(
        root,
        target_files,
        schema,
    )


def resolve_target_files(
    root: Path,
    schema: dict,
    *,
    base: Optional[str],
    head: Optional[str],
    git_changed_files_fn: Callable[
        [Path, Optional[str], Optional[str]],
        Optional[List[str]],
    ] = git_changed_files,
) -> Optional[List[Path]]:
    """Resolve changed-file target scope."""
    changed = git_changed_files_fn(root, base, head)
    if changed is None:
        emit_check_notice(
            'Module layout',
            notice='unable to resolve git diff; falling back to full scan',
        )
        return None
    target_files = resolve_module_layout_changed_files(
        root,
        changed,
        schema,
    )
    if not target_files:
        emit_check_skip('Module layout', reason='no changed governed code files')
        return []
    return expand_module_layout_subpackage_targets(
        root,
        target_files,
        schema,
    )


def collect_results(
    root: Path,
    schema: dict,
    target_files: Optional[List[Path]],
    targets: List[Path],
    *,
    check_file_fn: Callable[..., Tuple[List[str], List[str]]] = check_file,
    merge_path_messages_fn: Optional[
        Callable[[List[Tuple[Path, List[str]]], Path, List[str]], None]
    ] = None,
) -> Tuple[List[Tuple[Path, List[str]]], List[Tuple[Path, List[str]]]]:
    """Collect checker and topology results for the effective target scope."""
    offenders: List[Tuple[Path, List[str]]] = []
    warnings: List[Tuple[Path, List[str]]] = []
    paths = target_files if target_files is not None else targets
    existing_paths = [path for path in paths if path.exists() and path.is_file()]
    targeted = target_files is not None
    merge_messages = merge_path_messages_fn or merge_path_messages
    for path in existing_paths:
        try:
            issues, warn = check_file_fn(root, path, schema, targeted=targeted)
        except FileNotFoundError:
            continue
        except OSError:
            if not path.exists():
                continue
            raise
        if issues:
            merge_messages(offenders, path, issues)
        if warn:
            merge_messages(warnings, path, warn)
        normalization_issues = collect_normalization_drift(root, path, schema)
        if normalization_issues:
            merge_messages(offenders, path, normalization_issues)
    topology_offenders, topology_warnings = collect_module_layout_subpackage_results(
        root,
        existing_paths,
        schema,
        targeted=targeted,
    )
    for path, issues in topology_offenders:
        merge_messages(offenders, path, issues)
    for path, warn in topology_warnings:
        merge_messages(warnings, path, warn)
    return offenders, warnings


def collect_normalization_drift(root: Path, path: Path, schema: dict) -> List[str]:
    """Return canonical fixed-point drift reported by the module-layout normalizer."""
    context = resolve_module_layout_context(root, path, schema)
    if context == 'other':
        return []
    changed, issues = normalize_module_layout_file(
        root,
        path,
        schema,
        context,
        apply=False,
    )
    if issues:
        return [
            f'Module-layout normalizer could not produce canonical layout: {issue}'
            for issue in issues
        ]
    if not changed:
        return []
    return ['Module layout canonical text drift; run the module-layout normalizer with --apply']


def merge_path_messages(
    items: List[Tuple[Path, List[str]]],
    path: Path,
    messages: List[str],
) -> None:
    """Merge messages into one path-keyed result item."""
    for index, (existing_path, existing_messages) in enumerate(items):
        if existing_path != path:
            continue
        merged = list(existing_messages)
        for message in messages:
            if message not in merged:
                merged.append(message)
        items[index] = (existing_path, merged)
        return
    items.append((path, list(messages)))
