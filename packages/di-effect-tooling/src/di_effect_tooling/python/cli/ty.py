"""Package-owned CLI surface for ty type checks.

Responsibility: expose the canonical ty CLI and execute scoped ty checks.
Usage: invoke via `di-effect repo check quality ty`.
Boundary: CLI binding plus scoped command execution only.
"""

# ============================================================================
# Imports
# ============================================================================

import site
import sys
from functools import partial
from pathlib import Path
from typing import Dict
from typing import Iterable
from typing import List
from typing import Optional
from typing import Tuple
from typing import cast

import di_effect_tooling.repo.python.targets as python_targets
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.lint.gate_policy import PYTHON_QUALITY_CHANGED_PACKAGE_ROOTS
from di_effect_tooling.process.commands.discovery import require_executable
from di_effect_tooling.process.commands.execution.run import run_command
from di_effect_tooling.process.commands.results.access import command_exit_code
from di_effect_tooling.process.commands.results.access import command_stderr
from di_effect_tooling.process.commands.results.access import command_stdout
from di_effect_tooling.python.policy import load_python_config
from di_effect_tooling.python.policy import require_python_config_version
from di_effect_tooling.repo.paths.packages import package_src_paths
from di_effect_tooling.repo.python.target_files import apply_scoped_target_paths
from di_effect_tooling.repo.python.target_files import merge_scoped_target_paths
from di_effect_tooling.repo.runtime.paths.pythonpath import apply_pythonpath
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

WINDOWS_MAX_COMMAND_CHARS = 7600
WINDOWS_MIN_BATCH_TARGETS = 2

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Run ty type checks with repository defaults.', add_completion=False)

PATHS_ARGUMENT = typer.Argument(
    None,
    help='Files or directories to type-check (defaults to changed package Python files).',
)

TARGETS_FILE_OPTION = typer.Option(
    None,
    '--targets-file',
    help='File containing newline-delimited target paths.',
)

WARN_ONLY_OPTION = typer.Option(
    False,
    '--warn-only',
    help='Report ty diagnostics without failing the invoking policy step.',
)


@app.command('run')
def command(
    ctx: typer.Context,
    paths: Optional[List[Path]] = PATHS_ARGUMENT,
    targets_file: Optional[Path] = TARGETS_FILE_OPTION,
    warn_only: bool = WARN_ONLY_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run ty type checks with repository defaults."""
    return run_local_prepared_command(
        locals(),
        runner=run,
        post_prepare=partial(
            apply_scoped_target_paths,
            merge_target_paths=merge_scoped_target_paths,
        ),
    )


# ============================================================================
# Public API
# ============================================================================


def run(args: object) -> int:
    """Run ty with repo-standard target resolution."""
    root = repo_root()
    min_supported = _load_min_supported_python(root)
    if _should_skip_for_python(min_supported):
        return 0

    targets = _resolve_run_targets(root, getattr(args, 'paths', []))
    if targets is None:
        return 0

    executable = require_executable('ty', install_hint='Install ty first (e.g. pip install ty).')
    if not executable:
        return 1

    env = apply_pythonpath()
    return _run_ty_command_with_target_batches(
        executable=executable,
        root=root,
        targets=targets,
        env=env,
        warn_only=bool(getattr(args, 'warn_only', False)),
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _run_ty_command(command: List[str], *, root: Path, env: Dict[str, str]) -> int:
    emit_line('Running ty...')
    result = run_command(command, cwd=root, env=env, check=False, capture_output=True)
    stdout = command_stdout(result)
    stderr = command_stderr(result)
    if stdout:
        sys.stdout.write(stdout)
    if stderr:
        sys.stderr.write(stderr)
    return command_exit_code(result)


def _run_ty_command_with_target_batches(
    *,
    executable: str,
    root: Path,
    targets: List[str],
    env: Dict[str, str],
    warn_only: bool = False,
) -> int:
    package_batches = python_targets.batch_python_targets_by_package(targets) or [targets]
    if len(package_batches) == 1:
        command = _build_command(
            executable=executable,
            root=root,
            targets=targets,
            warn_only=warn_only,
        )
        return _run_ty_command_with_windows_batches(
            command=command,
            executable=executable,
            root=root,
            targets=targets,
            env=env,
            warn_only=warn_only,
        )
    emit_line(f'Running ty in {len(package_batches)} package batches (targets={len(targets)}).')
    combined_code = 0
    for index, batch in enumerate(package_batches, start=1):
        emit_line(
            f'Running ty package batch {index}/{len(package_batches)} ({len(batch)} targets)...'
        )
        batch_command = _build_command(
            executable=executable,
            root=root,
            targets=batch,
            warn_only=warn_only,
        )
        batch_code = _run_ty_command_with_windows_batches(
            command=batch_command,
            executable=executable,
            root=root,
            targets=batch,
            env=env,
            warn_only=warn_only,
        )
        if batch_code != 0 and combined_code == 0:
            combined_code = batch_code
    return combined_code


def _run_ty_command_with_windows_batches(
    *,
    command: List[str],
    executable: str,
    root: Path,
    targets: List[str],
    env: Dict[str, str],
    warn_only: bool = False,
) -> int:
    if not _should_batch_windows_targets(command=command, target_count=len(targets)):
        return _run_ty_command(command, root=root, env=env)

    command_prefix = _build_command(
        executable=executable,
        root=root,
        targets=[],
        warn_only=warn_only,
    )
    batches = _batch_targets_for_windows(command_prefix=command_prefix, targets=targets)
    emit_line(f'Running ty in {len(batches)} Windows-safe batches (targets={len(targets)}).')
    combined_code = 0
    for index, batch in enumerate(batches, start=1):
        emit_line(f'Running ty batch {index}/{len(batches)} ({len(batch)} targets)...')
        batch_command = list(command_prefix)
        batch_command.extend(batch)
        batch_code = _run_ty_command(batch_command, root=root, env=env)
        if batch_code != 0 and combined_code == 0:
            combined_code = batch_code
    return combined_code


def _should_batch_windows_targets(*, command: List[str], target_count: int) -> bool:
    platform = str(sys.platform)
    if platform != 'win32':
        return False
    if target_count < WINDOWS_MIN_BATCH_TARGETS:
        return False
    return _estimate_command_chars(command) > WINDOWS_MAX_COMMAND_CHARS


def _estimate_command_chars(parts: List[str]) -> int:
    return sum(len(part) + 1 for part in parts)


def _batch_targets_for_windows(*, command_prefix: List[str], targets: List[str]) -> List[List[str]]:
    if not targets:
        return [[]]
    max_chars = WINDOWS_MAX_COMMAND_CHARS
    prefix_chars = _estimate_command_chars(command_prefix)
    if prefix_chars >= max_chars:
        return [list(targets)]

    batches: List[List[str]] = []
    current: List[str] = []
    current_chars = prefix_chars
    for target in targets:
        target_chars = len(target) + 1
        if current and current_chars + target_chars > max_chars:
            batches.append(current)
            current = []
            current_chars = prefix_chars
        current.append(target)
        current_chars += target_chars

    if current:
        batches.append(current)
    return batches


def _resolve_default_targets(root: Path) -> List[str]:
    return python_targets.resolve_changed_python_targets(
        root,
        roots=PYTHON_QUALITY_CHANGED_PACKAGE_ROOTS,
    )


def _build_command(
    *,
    executable: str,
    root: Path,
    targets: List[str],
    warn_only: bool = False,
) -> List[str]:
    command = [executable, 'check', '--project', str(root), '--output-format', 'concise']
    if warn_only:
        command.append('--exit-zero')
    for search_path in _resolve_extra_search_paths(root):
        command.extend(['--extra-search-path', search_path])
    command.extend(targets)
    return command


def _load_min_supported_python(root: Path) -> Tuple[int, int]:
    try:
        return require_python_config_version(load_python_config(root), key='ty')
    except ValueError as exc:
        emit_line(str(exc), file=sys.stderr)
        raise SystemExit(1) from exc


def _resolve_extra_search_paths(root: Path) -> List[str]:
    paths: List[str] = []
    seen = set()
    for src_path in [*package_src_paths(root), *_python_environment_search_paths()]:
        normalized = str(src_path.resolve())
        if normalized in seen:
            continue
        seen.add(normalized)
        paths.append(normalized)
    return paths


def _python_environment_search_paths() -> List[Path]:
    """Return installed-package paths visible to the active Python runtime."""
    candidates: List[Path] = []
    for raw_path in _site_package_paths():
        path = Path(raw_path)
        if path.exists():
            candidates.append(path)
    return candidates


def _site_package_paths() -> List[str]:
    paths: List[str] = []
    getsitepackages = getattr(site, 'getsitepackages', None)
    if callable(getsitepackages):
        paths.extend(str(path) for path in getsitepackages())
    usersite = site.getusersitepackages()
    if isinstance(usersite, str):
        paths.append(usersite)
    for entry in sys.path:
        if 'site-packages' in entry:
            paths.append(entry)
    return paths


def _should_skip_for_python(min_supported: Tuple[int, int]) -> bool:
    if sys.version_info >= min_supported:
        return False
    emit_line(
        f'Skipping ty: current Python {sys.version_info[0]}.{sys.version_info[1]} is below required {min_supported[0]}.{min_supported[1]}.'
    )
    return True


def _resolve_run_targets(root: Path, paths: object) -> Optional[List[str]]:
    explicit_paths = [Path(str(item)) for item in cast(Iterable[object], paths or ())]
    targets = _resolve_targets(root, explicit_paths)
    if targets:
        return targets
    emit_line('Skipping ty: no Python targets resolved (pass paths or make working-tree changes).')
    return None


def _resolve_targets(root: Path, paths: List[Path]) -> List[str]:
    explicit_paths = list(paths or [])
    if explicit_paths:
        return python_targets.resolve_python_targets(root, explicit_paths)
    return _resolve_default_targets(root)


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
