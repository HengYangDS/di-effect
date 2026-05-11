"""Repository artifact cleanup CLI.

Responsibility: remove disposable runtime artifacts while preserving canonical live state.
Usage: invoke via ``di-effect repo cleanup artifacts``.
Boundary: cleanup target selection and filesystem deletion only; layout policy lives in
``di_effect_tooling.artifacts.policy``.
"""

# ============================================================================
# Imports
# ============================================================================

import shutil
import sys
from pathlib import Path
from typing import Iterable
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_tooling.artifacts.policy import REPO_POLICY
from di_effect_tooling.artifacts.policy import TOOLS_POLICY
from di_effect_tooling.artifacts.policy import VAR_POLICY
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.repo.artifact_defaults import COMPLETIONS_ARTIFACTS_ROOT
from di_effect_tooling.repo.artifacts.var_runtime import collect_disposable_var_paths
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

VAR_PRESERVED_PREFIXES = (
    Path('var/system'),
    Path('var/tools'),
    Path('var/venvs'),
    Path(COMPLETIONS_ARTIFACTS_ROOT),
    *(Path('var') / 'artifacts' / name for name in VAR_POLICY.artifact_subdirs),
)
PRESERVE_FIRST_PREFIXES = (Path('.idea/shelf'),)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Clean disposable repository artifacts without removing live var/ state.',
    add_completion=False,
)


@app.command()
def run(
    ctx: typer.Context,
    apply: bool = typer.Option(False, '--apply', help='Remove cleanup targets.'),
    include_var: bool = typer.Option(
        False,
        '--include-var',
        help='Include disposable var/ runtime products.',
    ),
    include_tools: bool = typer.Option(
        False,
        '--include-tools',
        help='Include registered tool state roots under tools/.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Clean disposable repository artifacts."""
    return run_local_prepared_command(locals(), runner=_run)


# ============================================================================
# Private Helpers
# ============================================================================


def _run(args: object) -> int:
    root = repo_root()
    targets = _collect_cleanup_targets(
        root,
        include_var=bool(getattr(args, 'include_var', False)),
        include_tools=bool(getattr(args, 'include_tools', False)),
    )
    cleanable, preserve_first = _split_preserve_first_targets(root, targets)
    if preserve_first:
        _emit_preserve_first(preserve_first, root=root)
    if not cleanable:
        emit_line('No cleanup targets found.')
        return 0
    if not bool(getattr(args, 'apply', False)):
        emit_line('Dry-run (use --apply to remove):')
        _emit_targets(cleanable, root=root)
        return 0
    failures = _remove_targets(cleanable, root=root)
    if failures:
        for failure in failures:
            emit_line(failure, file=sys.stderr)
        return 1
    emit_line('Removed cleanup targets:')
    _emit_targets(cleanable, root=root)
    return 0


def _collect_cleanup_targets(
    root: Path,
    *,
    include_var: bool,
    include_tools: bool,
) -> List[Path]:
    targets: List[Path] = []
    targets.extend(_paths_for_patterns(root, REPO_POLICY.cache_patterns))
    targets.extend(_paths_for_patterns(root, TOOLS_POLICY.cache_patterns))
    if include_tools:
        targets.extend(_paths_for_patterns(root, TOOLS_POLICY.state_patterns))
    if include_var:
        targets.extend(collect_disposable_var_paths(root))
        targets.extend(_unregistered_artifact_paths(root))
    return _dedupe_parent_targets(root, targets)


def _paths_for_patterns(root: Path, patterns: Iterable[str]) -> List[Path]:
    paths: List[Path] = []
    for pattern in patterns:
        token = str(pattern or '').strip()
        if not token:
            continue
        for path in root.glob(token):
            if path.exists() and _is_under_root(root, path):
                paths.append(path)
    return paths


def _existing_paths(root: Path, paths: Iterable[Path]) -> List[Path]:
    existing = []
    for relative in paths:
        path = root / relative
        if path.exists() and _is_under_root(root, path):
            existing.append(path)
    return existing


def _unregistered_artifact_paths(root: Path) -> List[Path]:
    artifacts_root = root / 'var' / 'artifacts'
    if not artifacts_root.is_dir():
        return []
    registered = frozenset(VAR_POLICY.artifact_subdirs)
    return [entry for entry in sorted(artifacts_root.iterdir()) if entry.name not in registered]


def _split_preserve_first_targets(
    root: Path,
    paths: Iterable[Path],
) -> Tuple[List[Path], List[Path]]:
    cleanable: List[Path] = []
    preserve_first: List[Path] = []
    for path in _dedupe_parent_targets(root, paths):
        if _is_preserved_var_path(root, path):
            continue
        if _matches_prefix(root, path, PRESERVE_FIRST_PREFIXES):
            preserve_first.append(path)
            continue
        cleanable.append(path)
    return cleanable, preserve_first


def _is_preserved_var_path(root: Path, path: Path) -> bool:
    return _matches_prefix(root, path, VAR_PRESERVED_PREFIXES)


def _matches_prefix(root: Path, path: Path, prefixes: Iterable[Path]) -> bool:
    try:
        relative = path.resolve().relative_to(root.resolve())
    except ValueError:
        return False
    return any(relative == prefix or _is_relative_to(relative, prefix) for prefix in prefixes)


def _dedupe_parent_targets(root: Path, paths: Iterable[Path]) -> List[Path]:
    resolved = []
    seen = set()
    for path in paths:
        candidate = path.resolve()
        if candidate in seen or not _is_under_root(root, candidate):
            continue
        seen.add(candidate)
        resolved.append(candidate)
    selected: List[Path] = []
    for path in sorted(resolved, key=lambda item: len(item.parts)):
        if any(_is_relative_to(path, parent) for parent in selected):
            continue
        selected.append(path)
    return sorted(selected, key=lambda item: item.relative_to(root.resolve()).as_posix())


def _is_under_root(root: Path, path: Path) -> bool:
    try:
        path.resolve().relative_to(root.resolve())
    except ValueError:
        return False
    return True


def _is_relative_to(path: Path, parent: Path) -> bool:
    try:
        path.relative_to(parent)
    except ValueError:
        return False
    return True


def _remove_targets(paths: Iterable[Path], *, root: Path) -> List[str]:
    failures = []
    for path in paths:
        if not _is_under_root(root, path):
            failures.append(f'Skipped outside repo root: {path}')
            continue
        try:
            _remove_path(path)
        except OSError as exc:
            failures.append(f'Failed to remove {_relative(path, root=root)}: {exc}')
    return failures


def _remove_path(path: Path) -> None:
    if path.is_symlink() or path.is_file():
        path.unlink()
        return
    if path.is_dir():
        shutil.rmtree(path)


def _emit_preserve_first(paths: Iterable[Path], *, root: Path) -> None:
    emit_line('Preserved review-first targets:')
    _emit_targets(paths, root=root)


def _emit_targets(paths: Iterable[Path], *, root: Path) -> None:
    for path in paths:
        emit_line(f'- {_relative(path, root=root)}')


def _relative(path: Path, *, root: Path) -> str:
    return path.resolve().relative_to(root.resolve()).as_posix()


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
