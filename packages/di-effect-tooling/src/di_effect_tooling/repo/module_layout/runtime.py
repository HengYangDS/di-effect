"""Module-layout check runtime helpers.

Responsibility: resolve target scope, collect findings, and render reports for module-layout CLI
surfaces.
Usage: import from module-layout CLI entrypoints and focused package tests.
Boundary: check orchestration only; no bootstrap path setup or CLI argument wiring.
"""

# ============================================================================
# Imports
# ============================================================================

import multiprocessing
import os
from collections.abc import Callable
from collections.abc import Sequence
from concurrent.futures import ProcessPoolExecutor
from multiprocessing.context import BaseContext
from pathlib import Path

from di_effect_stdlib.config.env import get_env_bool
from di_effect_stdlib.runtime.parallel import available_cpu_count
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
    items: list[tuple[Path, list[str]]],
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


def resolve_targets(root: Path, schema: dict) -> list[Path]:
    """Resolve full-scan targets."""
    return iter_module_layout_target_files(root, schema)


def resolve_explicit_target_files(
    root: Path,
    paths: list[Path],
    schema: dict,
) -> list[Path] | None:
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
    base: str | None,
    head: str | None,
    git_changed_files_fn: Callable[
        [Path, str | None, str | None],
        list[str] | None,
    ] = git_changed_files,
) -> list[Path] | None:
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
    target_files: list[Path] | None,
    targets: list[Path],
    *,
    check_file_fn: Callable[..., tuple[list[str], list[str]]] = check_file,
    merge_path_messages_fn: Callable[[list[tuple[Path, list[str]]], Path, list[str]], None]
    | None = None,
) -> tuple[list[tuple[Path, list[str]]], list[tuple[Path, list[str]]]]:
    """Collect checker and topology results for the effective target scope."""
    offenders: list[tuple[Path, list[str]]] = []
    warnings: list[tuple[Path, list[str]]] = []
    paths = target_files if target_files is not None else targets
    existing_paths = [path for path in paths if path.exists() and path.is_file()]
    targeted = target_files is not None
    merge_messages = merge_path_messages_fn or merge_path_messages
    if check_file_fn is check_file and merge_path_messages_fn is None:
        _collect_file_results(
            root=root,
            schema=schema,
            paths=existing_paths,
            targeted=targeted,
            offenders=offenders,
            warnings=warnings,
            merge_messages=merge_messages,
        )
    else:
        _collect_file_results_serial(
            root=root,
            schema=schema,
            paths=existing_paths,
            targeted=targeted,
            offenders=offenders,
            warnings=warnings,
            check_file_fn=check_file_fn,
            merge_messages=merge_messages,
        )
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


def collect_normalization_drift(root: Path, path: Path, schema: dict) -> list[str]:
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
    items: list[tuple[Path, list[str]]],
    path: Path,
    messages: list[str],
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


# ============================================================================
# Private Helpers
# ============================================================================


def _collect_file_results(
    *,
    root: Path,
    schema: dict,
    paths: list[Path],
    targeted: bool,
    offenders: list[tuple[Path, list[str]]],
    warnings: list[tuple[Path, list[str]]],
    merge_messages: Callable[[list[tuple[Path, list[str]]], Path, list[str]], None],
) -> None:
    workers = _module_layout_file_workers(len(paths))
    context = _fork_process_context()
    if workers <= 1 or context is None:
        _collect_file_results_serial(
            root=root,
            schema=schema,
            paths=paths,
            targeted=targeted,
            offenders=offenders,
            warnings=warnings,
            check_file_fn=check_file,
            merge_messages=merge_messages,
        )
        return

    chunks = _chunk_paths(paths, chunk_count=workers * _MODULE_LAYOUT_CHUNKS_PER_WORKER)
    task_args = [
        (root.as_posix(), schema, tuple(path.as_posix() for path in chunk), targeted)
        for chunk in chunks
    ]
    with _open_process_pool(workers=workers, context=context) as executor:
        for chunk_results in executor.map(_collect_file_result_chunk, task_args):
            for path_text, issues, warn, normalization_issues in chunk_results:
                path = Path(path_text)
                if issues:
                    merge_messages(offenders, path, list(issues))
                if warn:
                    merge_messages(warnings, path, list(warn))
                if normalization_issues:
                    merge_messages(offenders, path, list(normalization_issues))


def _collect_file_results_serial(
    *,
    root: Path,
    schema: dict,
    paths: list[Path],
    targeted: bool,
    offenders: list[tuple[Path, list[str]]],
    warnings: list[tuple[Path, list[str]]],
    check_file_fn: Callable[..., tuple[list[str], list[str]]],
    merge_messages: Callable[[list[tuple[Path, list[str]]], Path, list[str]], None],
) -> None:
    for path in paths:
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


def _collect_file_result_chunk(
    args: tuple[str, dict, tuple[str, ...], bool],
) -> list[tuple[str, tuple[str, ...], tuple[str, ...], tuple[str, ...]]]:
    root_text, schema, path_texts, targeted = args
    root = Path(root_text)
    rows: list[tuple[str, tuple[str, ...], tuple[str, ...], tuple[str, ...]]] = []
    for path_text in path_texts:
        path = Path(path_text)
        try:
            issues, warn = check_file(root, path, schema, targeted=targeted)
        except FileNotFoundError:
            continue
        except OSError:
            if not path.exists():
                continue
            raise
        normalization_issues = collect_normalization_drift(root, path, schema)
        rows.append((path_text, tuple(issues), tuple(warn), tuple(normalization_issues)))
    return rows


def _module_layout_file_workers(file_count: int) -> int:
    count = max(0, int(file_count or 0))
    if count <= _MODULE_LAYOUT_PARALLEL_THRESHOLD:
        return 1
    override = _env_int('DI_EFFECT_MODULE_LAYOUT_JOBS')
    if override is not None:
        return min(count, max(1, override))
    cpu_count = available_cpu_count()
    return min(count, max(1, cpu_count // 3))


def _env_int(name: str) -> int | None:
    raw = os.environ.get(name)
    if not raw:
        return None
    try:
        return int(raw)
    except ValueError:
        return None


def _chunk_paths(paths: Sequence[Path], *, chunk_count: int) -> list[list[Path]]:
    if not paths:
        return []
    size = max(1, (len(paths) + max(1, chunk_count) - 1) // max(1, chunk_count))
    return [list(paths[index : index + size]) for index in range(0, len(paths), size)]


def _open_process_pool(*, workers: int, context: BaseContext) -> ProcessPoolExecutor:
    return ProcessPoolExecutor(max_workers=workers, mp_context=context)


def _fork_process_context() -> BaseContext | None:
    if 'fork' not in multiprocessing.get_all_start_methods():
        return None
    return multiprocessing.get_context('fork')


# ============================================================================
# Module State
# ============================================================================

_MODULE_LAYOUT_CHUNKS_PER_WORKER = 4
_MODULE_LAYOUT_PARALLEL_THRESHOLD = 128
