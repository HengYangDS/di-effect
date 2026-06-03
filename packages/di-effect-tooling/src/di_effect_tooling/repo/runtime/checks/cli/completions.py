"""CLI completion freshness check.

Responsibility: verify generated completion artifacts stay aligned with the current CLI surface.
Usage: run via `di-effect repo check cli completions`.
Boundary: validates completion outputs and cache state only; generation logic stays in `di_effect_tooling.repo.workspace.cli.completions`.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Annotated

import di_effect_tooling.repo.workspace.cli.completions as generate_completions_module
from di_effect_core.runtime.fingerprints.filesystem_content import path_content_fingerprint
from di_effect_stdlib.io.path_scan import iter_paths_by_glob
from di_effect_stdlib.io.path_scan import iter_repo_paths_by_suffix
from di_effect_stdlib.io.paths import normalize_path
from di_effect_tooling.cli.metadata.inventory.discovery import is_completion_cli_command_source
from di_effect_tooling.cli.metadata.inventory.discovery import iter_cli_command_sources
from di_effect_tooling.cli.reporting.checks.result.cache import run_fingerprint_check
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import cyclopts
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import cyclopts_app_main
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import prepare_cyclopts_callback_args
from di_effect_tooling.repo.artifact_defaults import COMPLETIONS_ARTIFACTS_ROOT
from di_effect_tooling.repo.layout.packages import CLI_PACKAGE
from di_effect_tooling.repo.paths.packages import package_module_path
from di_effect_tooling.repo.runtime.arguments.access import namespace_optional_bool
from di_effect_tooling.repo.runtime.arguments.access import namespace_optional_str
from di_effect_tooling.repo.runtime.arguments.access import namespace_str
from di_effect_tooling.repo.runtime.arguments.namespace import require_runtime_namespace
from di_effect_tooling.repo.runtime.arguments.sequences import namespace_path_list
from di_effect_tooling.repo.runtime.arguments.sequences import namespace_str_list
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

CLI_COMPLETIONS_CACHE_ENV = 'DI_EFFECT_CLI_COMPLETIONS_CACHE'
CLI_COMPLETIONS_CACHE_PATH_ENV = 'DI_EFFECT_CLI_COMPLETIONS_CACHE_PATH'
CLI_COMPLETIONS_CACHE_VERSION = 1
CLI_COMPLETIONS_CACHE_DEFAULT = Path('var/cache/cli_completions.json')
PUBLIC_COMMAND = build_command_plane_tool_text('repo.check.cli.completions')
_EXPLICIT_OPTIONS = {
    'output_dir': ('--output-dir',),
    'shells': ('--shell',),
    'cache': ('--cache', '--no-cache'),
    'cache_path': ('--cache-path',),
}

# ============================================================================
# CLI
# ============================================================================

app = cyclopts.App(
    name=PUBLIC_COMMAND,
    help='Check generated CLI completion artifacts.',
    help_formatter='plain',
    version_flags=[],
)


@app.default
def run_command(
    paths: Annotated[
        tuple[Path, ...],
        cyclopts.Parameter(
            name='*',
            help='CLI command source files or directories to limit completion checks.',
            show_default=False,
        ),
    ] = (),
    *,
    output_dir: Annotated[
        str,
        cyclopts.Parameter(
            name='--output-dir',
            help='Completion output directory.',
            show_default=True,
        ),
    ] = COMPLETIONS_ARTIFACTS_ROOT,
    shells: Annotated[
        list[str] | None,
        cyclopts.Parameter(
            name='--shell',
            negative_iterable=(),
            help='Shells to generate (repeat or comma-separated).',
            show_default=False,
        ),
    ] = None,
    cache: Annotated[
        bool | None,
        cyclopts.Parameter(
            name='--cache',
            negative='--no-cache',
            help='Use cache to skip completion checks when unchanged.',
            show_default=False,
        ),
    ] = None,
    cache_path: Annotated[
        str | None,
        cyclopts.Parameter(
            name='--cache-path',
            help='Cache file path override.',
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
    """Run the CLI completion freshness check."""
    raw_paths = tuple(paths)
    args = prepare_cyclopts_callback_args(locals(), explicit_options=_EXPLICIT_OPTIONS)
    if raw_paths:
        args.paths = raw_paths
    return run(args)


# ============================================================================
# Public API
# ============================================================================


def run(args: object) -> int:
    """Run the CLI completion freshness check from a prepared namespace."""
    return _run_cli_completions_check(require_runtime_namespace(args))


# ============================================================================
# Private Helpers
# ============================================================================


def _run_cli_completions_check(args: object) -> int:
    runtime_args = require_runtime_namespace(args)
    root = repo_root()
    output_dir = namespace_str(runtime_args, 'output_dir')
    paths = namespace_path_list(runtime_args, 'paths')
    output_root = Path(output_dir)
    use_check = _has_outputs(output_root)
    return run_fingerprint_check(
        title='CLI completions',
        root=root,
        cache_env=CLI_COMPLETIONS_CACHE_ENV,
        cache_path_env=CLI_COMPLETIONS_CACHE_PATH_ENV,
        default_path=CLI_COMPLETIONS_CACHE_DEFAULT,
        cache_version=CLI_COMPLETIONS_CACHE_VERSION,
        cache_key=_cache_key(),
        fingerprint_provider=lambda: _compute_fingerprint(root, paths),
        value=namespace_optional_bool(runtime_args, 'cache'),
        path_value=namespace_optional_str(runtime_args, 'cache_path'),
        run_check=lambda _cache_state: generate_completions_module._run_generation(
            output_dir=output_dir,
            shells=namespace_str_list(runtime_args, 'shells'),
            check=use_check,
            paths=paths,
        ),
    )


def _has_outputs(path: Path) -> bool:
    if not path.exists():
        return False
    return bool(iter_paths_by_glob(path, ['*'], limit=1))


def _cache_key() -> str:
    return 'cli_completions'


def _collect_cli_files(root: Path, paths: list[Path]) -> list[Path]:
    if paths:
        return _collect_cli_files_for_paths(root, paths)
    return _collect_cli_files_from_inventory(root)


def _collect_cli_files_from_inventory(root: Path) -> list[Path]:
    files: list[Path] = []
    seen = set()
    for path in iter_cli_command_sources(root):
        if not is_completion_cli_command_source(path):
            continue
        resolved = path.resolve()
        if resolved in seen:
            continue
        seen.add(resolved)
        files.append(path)
    doctor_path = package_module_path(CLI_PACKAGE, root) / 'doctor.py'
    if doctor_path.exists():
        resolved = doctor_path.resolve()
        if resolved not in seen:
            files.append(doctor_path)
    return files


def _collect_cli_files_for_paths(root: Path, paths: list[Path]) -> list[Path]:
    resolved_paths = [normalize_path(Path(raw), root) for raw in paths]
    targets, include_cli_package = generate_completions_module.normalize_targets(
        root,
        resolved_paths,
    )
    files: list[Path] = []
    seen = set()

    if include_cli_package:
        doctor_path = package_module_path(CLI_PACKAGE, root) / 'doctor.py'
        if doctor_path.exists():
            _add_paths(files, seen, [doctor_path])

    for target, is_dir in targets:
        if not target.startswith(('tools/', 'packages/')):
            continue
        target_path = (root / target).resolve()
        _add_paths(
            files,
            seen,
            _iter_cli_target_files(target_path, is_dir, target.endswith('.py')),
        )

    return files


def _iter_cli_target_files(target_path: Path, is_dir: bool, is_python_file: bool) -> list[Path]:
    if is_dir:
        return [
            path
            for path in iter_repo_paths_by_suffix(
                target_path, paths=[target_path], suffixes=['.py']
            )
            if is_completion_cli_command_source(path)
        ]
    if not is_python_file or not target_path.exists() or not target_path.is_file():
        return []
    return [target_path] if is_completion_cli_command_source(target_path) else []


def _add_paths(files: list[Path], seen: set, paths: list[Path]) -> None:
    for path in paths:
        resolved = path.resolve()
        if resolved in seen:
            continue
        seen.add(resolved)
        files.append(path)


def _compute_fingerprint(root: Path, paths: list[Path]) -> str | None:
    files = _collect_cli_files(root, paths)
    if not files:
        return None
    return path_content_fingerprint(sorted(files), root=root)


# ============================================================================
# Main
# ============================================================================

main = cyclopts_app_main(app)
