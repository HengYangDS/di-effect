"""Backup/residual artifact CLI.

Responsibility: fail when tracked backup artifacts or runtime residue remain in the repository.
Usage: invoke via `di-effect repo check artifacts backup-residue`.
Boundary: CLI and issue collection only; broader governance orchestration stays elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

import atexit
import os
import shutil
from collections.abc import Sequence
from pathlib import Path
from typing import Annotated

import di_effect_tooling.process.control_plane_env as control_plane_env
import di_effect_tooling.repo.policy.model.constants as policy_constants
from di_effect_stdlib.io.path_scan import iter_paths_by_root_glob
from di_effect_tooling.artifacts.policy import REPO_POLICY
from di_effect_tooling.cli.reporting.checks.root_issue_check import RootIssueCheck
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import cyclopts
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import cyclopts_app_main
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import prepare_cyclopts_callback_args
from di_effect_tooling.process.commands.execution.run import run_command
from di_effect_tooling.process.commands.results.access import command_exit_code
from di_effect_tooling.process.commands.results.access import command_stdout
from di_effect_tooling.repo.artifacts.var_runtime import collect_disposable_var_paths
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

_BACKUP_PATTERNS = (
    '*.bak',
    '*.bak_*',
    '*.orig',
    '*.rej',
    '*~',
)
_FORBIDDEN_SEGMENTS = (
    '/__pycache__/',
    '/.pytest_cache/',
)
_REGISTERED_VAR_CLEANUP_ROOTS = set()
_ACTIVE_TEST_ARTIFACT_ENVS = (
    'DI_EFFECT_TEST_REPORT_DIR',
    'DI_EFFECT_JUNIT_XML',
    'DI_EFFECT_COVERAGE_XML',
    'DI_EFFECT_COVERAGE_JSON',
    'DI_EFFECT_ALLURE_RESULTS_DIR',
    'DI_EFFECT_ALLURE_REPORT_DIR',
    'COVERAGE_FILE',
)
_POLICY_RUNTIME_VAR_PATHS = (
    Path('var/cache'),
    Path('var/reports'),
)
PUBLIC_COMMAND = build_command_plane_tool_text('repo.check.artifacts.backup-residue')
_EXPLICIT_OPTIONS: dict[str, tuple[str, ...]] = {}

# ============================================================================
# CLI
# ============================================================================

app = cyclopts.App(
    name=PUBLIC_COMMAND,
    help='Fail when tracked backup artifacts or runtime residue remain in the repository.',
    help_formatter='plain',
    version_flags=[],
)


@app.default
def run(
    *,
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
    """Run the backup/residual artifact check."""
    args = prepare_cyclopts_callback_args(
        locals(),
        explicit_options=_EXPLICIT_OPTIONS,
    )
    return _run_backup_residue_check(args)


# ============================================================================
# Private Helpers
# ============================================================================


def _run_backup_residue_check(_args: object) -> int:
    return _CHECK.run(argv=())


def _tracked_paths(root: Path) -> list[str]:
    result = run_command(
        ['git', 'ls-files', '-z'],
        cwd=root,
        check=False,
        capture_output=True,
    )
    if int(command_exit_code(result)) != 0:
        return []
    raw = str(result.stdout or '')
    items = [token.strip().replace('\\', '/') for token in raw.split('\x00')]
    existing: list[str] = []
    for item in items:
        if not item:
            continue
        if not (root / item).exists():
            continue
        existing.append(item)
    return existing


def _collect_issues(paths: Sequence[str]) -> list[str]:
    issues: list[str] = []
    for raw in paths:
        path = str(raw or '').strip().replace('\\', '/')
        if not path:
            continue
        lower = path.lower()
        for token in _FORBIDDEN_SEGMENTS:
            if token in f'/{lower}':
                issues.append(f'tracked runtime residue path detected: {path}')
                break
        name = Path(path).name
        for pattern in _BACKUP_PATTERNS:
            if Path(name).match(pattern):
                issues.append(f'tracked backup artifact detected: {path}')
                break
    return sorted(set(issues))


def _collect_runtime_residue_dirs(root: Path) -> list[str]:
    labels = {
        path.relative_to(root).as_posix()
        for path in iter_paths_by_root_glob(root, REPO_POLICY.cache_patterns)
    }
    return sorted(labels)


def _collect_disposable_var_residue_dirs(root: Path) -> list[str]:
    return sorted(
        path.relative_to(root).as_posix()
        for path in collect_disposable_var_paths(
            root,
            preserve_paths=_protected_runtime_paths(root),
        )
    )


def _collect_git_stash_residue(root: Path) -> list[str]:
    result = run_command(
        ['git', 'stash', 'list', '--date=iso'],
        cwd=root,
        check=False,
        capture_output=True,
        encoding='utf-8',
    )
    if int(command_exit_code(result)) != 0:
        return []
    return [line.strip() for line in command_stdout(result).splitlines() if line.strip()]


def _cleanup_runtime_residue_dirs(root: Path, residue_dirs: Sequence[str]) -> None:
    for label in residue_dirs:
        candidate = root / label
        if not candidate.is_dir():
            continue
        shutil.rmtree(candidate, ignore_errors=True)


def _cleanup_disposable_var_residue(root: Path) -> None:
    _cleanup_runtime_residue_dirs(root, _collect_disposable_var_residue_dirs(root))


def _protected_control_plane_paths(root: Path) -> list[Path]:
    protected: list[Path] = []
    manifest_token = control_plane_env.governance_facts_manifest_value()
    if manifest_token:
        manifest_path = Path(manifest_token)
        protected.append(manifest_path if manifest_path.is_absolute() else root / manifest_path)
    for target_token in control_plane_env.policy_scoped_target_paths():
        target_path = Path(target_token)
        protected.append(target_path if target_path.is_absolute() else root / target_path)
    return protected


def _protected_runtime_paths(root: Path) -> list[Path]:
    protected = _protected_control_plane_paths(root)
    protected.extend(_protected_active_test_paths(root))
    protected.extend(_protected_policy_runtime_paths(root))
    return protected


def _protected_active_test_paths(root: Path) -> list[Path]:
    protected: list[Path] = []
    for env_name in _ACTIVE_TEST_ARTIFACT_ENVS:
        raw = str(os.environ.get(env_name, '') or '').strip()
        if not raw:
            continue
        candidate = Path(raw)
        protected.append(candidate if candidate.is_absolute() else root / candidate)
    return protected


def _protected_policy_runtime_paths(root: Path) -> list[Path]:
    raw_mode = str(os.environ.get(policy_constants.POLICY_MODE_ENV, '') or '').strip().lower()
    if raw_mode not in policy_constants.POLICY_MODES:
        return []
    return [root / rel_path for rel_path in _POLICY_RUNTIME_VAR_PATHS]


def _register_disposable_var_exit_cleanup(root: Path) -> None:
    resolved = root.resolve()
    if resolved in _REGISTERED_VAR_CLEANUP_ROOTS:
        return
    _REGISTERED_VAR_CLEANUP_ROOTS.add(resolved)
    atexit.register(_cleanup_disposable_var_residue, resolved)


def _cleanup_after_check(argv: Sequence[str] | None) -> bool:
    tokens = tuple(() if argv is None else argv)
    return not tokens


def _cleanup_current_repo_disposable_var_residue() -> None:
    try:
        root = repo_root()
    except (OSError, RuntimeError, ValueError):
        return
    _cleanup_disposable_var_residue(root)


def _collect_root_issues(root: Path) -> list[str]:
    _register_disposable_var_exit_cleanup(root)
    issues = _collect_issues(_tracked_paths(root))
    issues.extend(
        f'git stash residue detected: {stash_entry}'
        for stash_entry in _collect_git_stash_residue(root)
    )
    residue_dirs = _collect_runtime_residue_dirs(root)
    if residue_dirs:
        _cleanup_runtime_residue_dirs(root, residue_dirs)
    issues.extend(
        f'runtime residue directory detected: {path}'
        for path in _collect_runtime_residue_dirs(root)
    )
    var_residue_dirs = _collect_disposable_var_residue_dirs(root)
    if var_residue_dirs:
        _cleanup_runtime_residue_dirs(root, var_residue_dirs)
    return sorted(set(issues))


# ============================================================================
# Module State
# ============================================================================

_CHECK = RootIssueCheck(
    'Backup/residual artifacts',
    collect_issues=_collect_root_issues,
    hint='remove tracked backup/residual files and disposable runtime residue to keep no-residue guarantees',
    usage=PUBLIC_COMMAND,
    description='Fail when tracked backup artifacts or runtime residue remain in the repository.',
)
_run_app = cyclopts_app_main(app)

# ============================================================================
# Main
# ============================================================================


def main(argv: Sequence[str] | None = None) -> int:
    """CLI entrypoint."""
    try:
        return _run_app(argv)
    finally:
        if _cleanup_after_check(argv):
            _cleanup_current_repo_disposable_var_residue()
