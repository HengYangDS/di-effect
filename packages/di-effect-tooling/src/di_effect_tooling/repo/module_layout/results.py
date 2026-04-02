"""Module-layout result helpers.

Responsibility: collect module-layout findings and render one normalized issue report.
Usage: import from module-layout entrypoints that need result aggregation or presentation.
Boundary: operates on already-resolved targets plus provided callbacks; no git or schema loading.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Callable
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_tooling.cli.output import emit_report
from di_effect_tooling.cli.presentation import render_report
from di_effect_tooling.cli.presentation import render_section
from di_effect_tooling.repo.module_layout.namespace_families import (
    collect_module_layout_namespace_family_results,
)

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'collect_module_layout_results',
    'emit_module_layout_issue_report',
]

# ============================================================================
# Public API
# ============================================================================


def collect_module_layout_results(
    root: Path,
    schema: dict,
    target_files: Optional[List[Path]],
    targets: List[Path],
    *,
    check_file: Callable[[Path, Path, dict, bool], Tuple[List[str], List[str]]],
) -> Tuple[List[Tuple[Path, List[str]]], List[Tuple[Path, List[str]]]]:
    """Return module-layout offenders and warnings for one effective path scope.

    Args:
        root (Path): Repository root.
        schema (dict): Loaded module-layout policy.
        target_files (Optional[List[Path]]): Targeted file scope when present.
        targets (List[Path]): Full target list used during full scans.
        check_file (Callable[[Path, Path, dict, bool], Tuple[List[str], List[str]]]): Per-file
            checker callback.

    Returns:
        Tuple[List[Tuple[Path, List[str]]], List[Tuple[Path, List[str]]]]: Error and warning
        result lists.
    """
    offenders: List[Tuple[Path, List[str]]] = []
    warnings: List[Tuple[Path, List[str]]] = []
    paths = target_files if target_files is not None else targets
    targeted = target_files is not None
    for path in paths:
        issues, warn = check_file(root, path, schema, targeted=targeted)
        if issues:
            _merge_path_messages(offenders, path, issues)
        if warn:
            _merge_path_messages(warnings, path, warn)
    family_offenders, family_warnings = collect_module_layout_namespace_family_results(
        root,
        paths,
        schema,
        targeted=targeted,
    )
    for path, issues in family_offenders:
        _merge_path_messages(offenders, path, issues)
    for path, warn in family_warnings:
        _merge_path_messages(warnings, path, warn)
    return offenders, warnings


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


# ============================================================================
# Private Helpers
# ============================================================================


def _merge_path_messages(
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
