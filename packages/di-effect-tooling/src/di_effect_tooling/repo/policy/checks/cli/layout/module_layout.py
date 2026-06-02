"""Module-layout CLI.

Responsibility: enforce tracked Python module-layout rules across governed repository surfaces.
Usage: invoke via `di-effect repo check layout module-layout`.
Boundary: validate module layout with zero accepted baseline debt.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Annotated

import di_effect_tooling.repo.module_layout.cache as module_layout_cache
import di_effect_tooling.repo.module_layout.normalization.control as module_layout_normalization
import di_effect_tooling.repo.module_layout.runtime as module_layout_runtime
from di_effect_tooling.cli.reporting.checks.report import emit_check_error
from di_effect_tooling.cli.reporting.checks.report import emit_check_notice
from di_effect_tooling.cli.reporting.checks.report import emit_check_skip
from di_effect_tooling.cli.reporting.checks.report import emit_check_success
from di_effect_tooling.cli.reporting.checks.result.cache import run_fingerprint_check
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import cyclopts
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import cyclopts_app_main
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import prepare_cyclopts_callback_args
from di_effect_tooling.git.commands.changes import git_changed_files
from di_effect_tooling.repo.module_layout.checker import check_file
from di_effect_tooling.repo.module_layout.checker import load_schema as runtime_load_schema
from di_effect_tooling.repo.runtime.arguments.access import namespace_bool
from di_effect_tooling.repo.runtime.arguments.access import namespace_optional_bool
from di_effect_tooling.repo.runtime.arguments.access import namespace_optional_str
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace
from di_effect_tooling.repo.runtime.arguments.namespace import require_runtime_namespace
from di_effect_tooling.repo.runtime.arguments.sequences import namespace_path_list
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.entrypoints.bootstrap import configure_pycache_prefix
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

_ENTRYPOINT_PATH = Path(__file__).resolve()
SCHEMA_PATH = repo_root() / 'rules' / 'lint' / 'module_layout.schema.json'
_MODULE_LAYOUT_PACKAGE_ROOT = Path(module_layout_runtime.__file__).resolve().parent
PUBLIC_COMMAND = build_command_plane_tool_text('repo.check.layout.module-layout')
_EXPLICIT_OPTIONS = {
    'changed_only': ('--changed-only',),
    'base': ('--base',),
    'head': ('--head',),
    'cache': ('--cache', '--no-cache'),
    'cache_path': ('--cache-path',),
}

# ============================================================================
# CLI
# ============================================================================

app = cyclopts.App(
    name=PUBLIC_COMMAND,
    help='Fail if module layout rules are violated in key paths.',
    help_formatter='plain',
    version_flags=[],
)


@app.default
def run_command(
    paths: Annotated[
        tuple[Path, ...],
        cyclopts.Parameter(
            name='*',
            help='Explicit Python files or directories to check.',
            show_default=False,
        ),
    ] = (),
    *,
    changed_only: Annotated[
        bool,
        cyclopts.Parameter(
            name='--changed-only',
            negative=False,
            help='Check only changed files (default unless DI_EFFECT_MODULE_LAYOUT_FULL=1).',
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
    cache: Annotated[
        bool | None,
        cyclopts.Parameter(
            name='--cache',
            negative='--no-cache',
            help='Use cache to skip module layout checks when inputs are unchanged.',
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
    """Run the module layout check."""
    raw_paths = tuple(paths)
    args = prepare_cyclopts_callback_args(locals(), explicit_options=_EXPLICIT_OPTIONS)
    if raw_paths:
        args.paths = raw_paths
    return run(args)


# ============================================================================
# Public API
# ============================================================================


def run(args: object) -> int:
    """Run the module layout check from a prepared namespace."""
    return _run_module_layout_check(require_runtime_namespace(args))


# ============================================================================
# Private Helpers
# ============================================================================


def _module_layout_policy_input_paths() -> list[Path]:
    paths = {
        Path(check_file.__code__.co_filename).resolve(),
        Path(module_layout_normalization.__file__).resolve(),
        Path(module_layout_runtime.__file__).resolve(),
    }
    if _MODULE_LAYOUT_PACKAGE_ROOT.exists():
        paths.update(
            path.resolve() for path in _MODULE_LAYOUT_PACKAGE_ROOT.rglob('*.py') if path.is_file()
        )
    return sorted(paths, key=lambda path: path.as_posix())


def _run_module_layout_check(args: RuntimeNamespace) -> int:  # noqa: C901
    root = repo_root()
    configure_pycache_prefix(root)
    try:
        schema = runtime_load_schema(SCHEMA_PATH, root=root)
    except (FileNotFoundError, OSError, TypeError, ValueError) as exc:
        emit_check_error('Module layout', reason=str(exc))
        return 2
    changed_only = namespace_bool(args, 'changed_only')
    if not changed_only and not module_layout_runtime.full_scan_allowed():
        changed_only = True
        emit_check_notice(
            'Module layout',
            notice=(
                'defaulting to --changed-only; set DI_EFFECT_MODULE_LAYOUT_FULL=1 for full scan'
            ),
        )
    target_files = None
    full_target_files = None
    explicit_target_files = module_layout_runtime.resolve_explicit_target_files(
        root,
        namespace_path_list(args, 'paths'),
        schema,
    )
    if explicit_target_files is not None:
        target_files = explicit_target_files
        if target_files == []:
            emit_check_skip('Module layout', reason='no explicit governed code files')
            return 0
    elif changed_only:
        target_files = module_layout_runtime.resolve_target_files(
            root,
            schema,
            base=namespace_optional_str(args, 'base'),
            head=namespace_optional_str(args, 'head'),
            git_changed_files_fn=git_changed_files,
        )
        if target_files == []:
            return 0
    if target_files is None:
        full_target_files = module_layout_runtime.resolve_targets(root, schema)

    fingerprint_target_files = target_files if target_files is not None else full_target_files
    cache_value = fingerprint_target_files is not None and namespace_optional_bool(args, 'cache')
    save_clean_result = False

    def _fingerprint() -> str | None:
        if fingerprint_target_files is None:
            return None
        return module_layout_cache.compute_fingerprint(
            root,
            fingerprint_target_files,
            schema,
            command_path=_ENTRYPOINT_PATH,
            schema_path=SCHEMA_PATH,
            policy_paths=_POLICY_INPUT_PATHS,
        )

    def _cache_extra(_cache_state: object) -> dict | None:
        repo_state = module_layout_cache.compute_repo_state(
            root,
            schema,
            command_path=_ENTRYPOINT_PATH,
            schema_path=SCHEMA_PATH,
            policy_paths=_POLICY_INPUT_PATHS,
        )
        if repo_state is None:
            return None
        return {'repo_state': repo_state}

    def _run_miss(_cache_state: object) -> int:
        nonlocal save_clean_result
        targets: list[Path] = (
            list(full_target_files or module_layout_runtime.resolve_targets(root, schema))
            if target_files is None
            else []
        )
        offenders, warnings = module_layout_runtime.collect_results(
            root,
            schema,
            target_files,
            targets,
            check_file_fn=check_file,
        )
        module_layout_runtime.emit_module_layout_issue_report(
            'Module Layout Warnings',
            status='warning',
            root=root,
            items=warnings,
        )
        if offenders:
            module_layout_runtime.emit_module_layout_issue_report(
                'Module Layout',
                status='failed',
                root=root,
                items=offenders,
                level='error',
            )
            return 1
        save_clean_result = not warnings
        emit_check_success('Module layout')
        return 0

    return run_fingerprint_check(
        title='Module layout',
        root=root,
        cache_env=module_layout_cache.CACHE_ENV,
        cache_path_env=module_layout_cache.CACHE_PATH_ENV,
        default_path=module_layout_cache.DEFAULT_CACHE_PATH,
        cache_version=module_layout_cache.CACHE_VERSION,
        cache_key=module_layout_cache.CACHE_KEY,
        fingerprint_provider=_fingerprint,
        run_check=_run_miss,
        value=cache_value,
        path_value=namespace_optional_str(args, 'cache_path'),
        save_predicate=lambda _cache_state: save_clean_result,
        save_extra_provider=_cache_extra,
    )


# ============================================================================
# Module State
# ============================================================================

_POLICY_INPUT_PATHS = tuple(_module_layout_policy_input_paths())

# ============================================================================
# Main
# ============================================================================

main = cyclopts_app_main(app)
